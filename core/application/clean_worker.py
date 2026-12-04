"""Submit CPU work to an executor; collect results on the owning thread."""
from dataclasses import dataclass
from hashlib import sha256
import json
import math
import time
from io import BytesIO
import numpy as np
from PIL import Image
from core.application.clean_session import StaleResult
from core.engines.opencv_cpu import clean_crop

@dataclass
class CleanJob:
    request: object
    future: object
    session: object
    request_snapshot_json: str
    request_fingerprint: str
    submitted_at: float
    timeout_s: float | None
    cancelled: bool = False
    collected: bool = False
    timed_out: bool = False
    finished_at: float | None = None
    backend_handle: object = None

class CleanWorker:
    def __init__(self, executor, backend=clean_crop, timeout_s=None):
        self._executor = executor
        self._backend = backend
        self._timeout_s = timeout_s if timeout_s is not None else getattr(backend, 'timeout_s', None)
        if self._timeout_s is not None and (not isinstance(self._timeout_s, (int, float))
                or isinstance(self._timeout_s, bool) or not math.isfinite(self._timeout_s) or self._timeout_s <= 0):
            raise ValueError('INPUT_INVALID: timeout')

    def submit(self, session):
        request = session.start_clean()
        try:
            image, mask = request.image.copy(), request.mask.copy()
            if hasattr(self._backend, 'prepare_request') and hasattr(session, 'request_context'):
                contract = self._backend.prepare_request(request, session.request_context(request))
                session.save_request_snapshot(request, contract.canonical_json, contract.fingerprint)
                submitted_at = time.monotonic()
                handle = self._backend.submit(contract)
                job = CleanJob(request, handle.future, session, contract.canonical_json,
                               contract.fingerprint, submitted_at, self._timeout_s, backend_handle=handle)
                handle.future.add_done_callback(lambda _: setattr(job, 'finished_at', time.monotonic()))
                return job
            parameters = (self._backend.request_parameters()
                          if hasattr(self._backend, 'request_parameters') else {})
            snapshot = {'snapshot_version': 'm0-1', 'attempt_id': request.attempt_id,
                        'approved_mask_revision': request.revision,
                        'approved_mask_pixel_sha256': sha256(mask.tobytes()).hexdigest(),
                        'source_pixel_sha256': sha256(image.tobytes()).hexdigest(),
                        'backend_parameters': parameters, 'timeout_s': self._timeout_s}
            if hasattr(session, 'request_context'):
                snapshot['context'] = session.request_context(request)
            if snapshot['approved_mask_pixel_sha256'] != request.mask_hash:
                raise ValueError('STALE_REVISION')
            encoded = json.dumps(snapshot, sort_keys=True, separators=(',', ':'),
                                 ensure_ascii=False, allow_nan=False)
            fingerprint = sha256(encoded.encode('utf-8')).hexdigest()
            if hasattr(session, 'save_request_snapshot'):
                session.save_request_snapshot(request, encoded, fingerprint)
            submitted_at = time.monotonic()
            future = self._executor.submit(self._backend, image, mask)
            job = CleanJob(request, future, session, encoded, fingerprint, submitted_at, self._timeout_s)
            future.add_done_callback(lambda _: setattr(job, 'finished_at', time.monotonic()))
            return job
        except BaseException:
            if hasattr(session, 'fail_clean'):
                session.fail_clean(request)
            raise

    def cancel(self, job):
        job.cancelled = True
        if hasattr(job.session, 'cancel_clean'):
            job.session.cancel_clean(job.request)
        if job.backend_handle is not None:
            return self._backend.cancel(job.backend_handle).confirmed
        return job.future.cancel()

    def poll(self, job):
        if job.timed_out:
            return 'timed_out' if job.future.done() else 'timeout_waiting'
        done = job.future.done()
        observed_at = job.finished_at if done and job.finished_at is not None else time.monotonic()
        if job.timeout_s is not None and observed_at - job.submitted_at >= job.timeout_s:
            if hasattr(job.session, 'interrupt_clean'):
                job.session.interrupt_clean(job.request)
            job.timed_out = True
            if job.backend_handle is not None:
                self._backend.cancel(job.backend_handle)
            else:
                job.future.cancel()
            return 'timed_out' if job.future.done() else 'timeout_waiting'
        return 'finished' if done else 'running'

    def collect(self, session, job):
        self.poll(job)
        if job.timed_out:
            raise StaleResult('TIMEOUT')
        if job.cancelled or job.collected:
            raise StaleResult('CANCELLED or already collected')
        if not job.future.done():
            raise RuntimeError('Job is still running')
        job.collected = True
        try:
            if job.backend_handle is None:
                result = job.future.result()
            else:
                result = self._backend.fetch_result(job.backend_handle)
        except BaseException:
            if hasattr(session, 'fail_clean'):
                session.fail_clean(job.request)
            raise
        try:
            if job.backend_handle is not None:
                submitted = json.loads(job.request_snapshot_json)
                if (result.crop_plan != submitted['crop_plan']
                        or tuple(result.patch_wh) != tuple(submitted['crop_plan']['source_crop_wh'])
                        or result.provenance.get('request_fingerprint') != job.request_fingerprint
                        or result.provenance.get('request_snapshot') != submitted
                        or result.provenance.get('backend_id') != submitted['backend_id']
                        or result.provenance.get('model_id') != submitted['model_id']
                        or result.provenance.get('model_sha256') != submitted['model_sha256']
                        or result.provenance.get('resolved_parameters') != submitted['resolved_parameters']
                        or result.provenance.get('actual_device') != submitted['resolved_parameters']['device']
                        or result.provenance.get('actual_precision') != submitted['resolved_parameters']['precision']):
                    raise ValueError('OUTPUT_INVALID: backend result mismatch')
                path = self._backend._local_path(result.patch_path)
                if path.parent != self._backend._local_path(submitted['output_temp_dir']):
                    raise ValueError('OUTPUT_INVALID: backend result path')
                with path.open('rb') as stream:
                    limit = max(8 * 1024 * 1024, result.patch_wh[0] * result.patch_wh[1] * 4 + 65536)
                    data = stream.read(limit + 1)
                if len(data) > limit:
                    raise ValueError('OUTPUT_INVALID: patch too large')
                if sha256(data).hexdigest() != result.patch_sha256:
                    raise ValueError('OUTPUT_INVALID')
                with Image.open(BytesIO(data)) as image:
                    if image.format != 'PNG' or image.mode != 'RGB' or image.size != result.patch_wh:
                        raise ValueError('OUTPUT_INVALID')
                    rgb = np.array(image)
                provenance = dict(result.provenance)
                provenance['request_snapshot'] = json.loads(job.request_snapshot_json)
                provenance['request_fingerprint'] = job.request_fingerprint
                session.accept_clean(job.request, result.crop_plan['bbox_source'], rgb, provenance=provenance)
            elif len(result) == 3:
                bbox, rgb, provenance = result
                provenance = dict(provenance)
                provenance['request_snapshot'] = json.loads(job.request_snapshot_json)
                provenance['request_fingerprint'] = job.request_fingerprint
                session.accept_clean(job.request, bbox, rgb, provenance=provenance)
            else:
                bbox, rgb = result
                session.accept_clean(job.request, bbox, rgb)
        except BaseException:
            if hasattr(session, 'fail_clean'):
                session.fail_clean(job.request)
            raise
