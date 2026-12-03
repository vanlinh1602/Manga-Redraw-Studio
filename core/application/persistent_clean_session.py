"""Use the persistent project store to coordinate one region's Clean workflow."""
from hashlib import sha256
import json
from uuid import uuid4
from core.application.clean_session import CleanRequest, StaleResult
from core.infrastructure.project_store import StaleRevision

class PersistentCleanSession:
    def __init__(self, store, region):
        self._store = store
        self._region = region
        self._attempt = None

    def edit_mask(self, mask):
        self._store.save_mask(self._region, mask)
        self._attempt = None

    def approve_mask(self):
        self._store.approve_mask(self._region, self._store.current_revision(self._region))
        self._attempt = None

    def start_clean(self):
        attempt_id = str(uuid4())
        revision = self._store.begin_attempt(self._region, attempt_id)
        image = self._store.baseline_for_region(self._region)
        mask = self._store.load_mask(self._region, revision).pixels
        request = CleanRequest(attempt_id, revision, sha256(mask.tobytes()).hexdigest(), image, mask)
        self._attempt = request
        return request

    def accept_clean(self, request, bbox, rgb, provenance=None):
        if self._attempt is not request:
            raise StaleResult('STALE_REVISION')
        try:
            if provenance is not None:
                provenance = dict(provenance)
                provenance.update({'attempt_id': request.attempt_id, 'region_id': self._region,
                                   'approved_mask_revision': request.revision,
                                   'approved_mask_pixel_sha256': request.mask_hash})
                snapshot = {key: provenance.get(key) for key in ('attempt_id', 'region_id',
                    'approved_mask_revision', 'approved_mask_pixel_sha256', 'source_pixel_sha256',
                    'model_sha256', 'backend_id', 'bbox_source', 'context_px', 'input_multiple',
                    'requested_device', 'requested_precision', 'seed')}
                fingerprint = json.dumps(snapshot, sort_keys=True, separators=(',', ':'), allow_nan=False)
                provenance['request_snapshot'] = snapshot
                provenance['request_fingerprint'] = sha256(fingerprint.encode('utf-8')).hexdigest()
            self._store.save_candidate(self._region, request.attempt_id, bbox, rgb, provenance=provenance)
        except StaleRevision as exc:
            raise StaleResult('STALE_REVISION') from exc
        self._attempt = None

    def cancel_clean(self, request):
        self._store.cancel_attempt(self._region, request.attempt_id)
        if self._attempt is request:
            self._attempt = None

    def fail_clean(self, request):
        self._store.fail_attempt(self._region, request.attempt_id)
        if self._attempt is request:
            self._attempt = None

    def approve_result(self):
        self._store.approve_candidate(self._region)

    def approved_composition(self):
        return self._store.approved_composition(self._region)
