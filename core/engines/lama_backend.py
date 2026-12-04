"""Experimental single-GPU Big LaMa backend for the M0 workspace."""
import hashlib
import io
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4
import numpy as np
from PIL import Image
from core.application.backend_request import InpaintRequest
from core.image_core.crop import make_crop_plan, prepare_crop
from core.image_core.mask_partition import partition_mask
from core.engines.lama_crop import infer_crop
from core.engines.lama_cuda import CudaRunner
from core.engines.lama_tiling import infer_tiled
from core.engines.lama_loader import load_generator, model_files, verified_sources
from core.infrastructure.lama_checkpoint import CHECKPOINT_SHA256
from core.infrastructure.lama_registry import validate_model

_GPU_LEASE = threading.RLock()
_ADAPTER_VERSION = '0.3'
_GROUPING_VERSION = 1
_GROUPING_GAP = 16


@dataclass(frozen=True)
class BackendCapabilities:
    id: str = 'lama.big_places2'
    adapter_version: str = _ADAPTER_VERSION
    modes: tuple = ('inpaint',)
    device_types: tuple = ('cuda',)
    supported_input_modes: tuple = ('RGB', 'RGBA')
    input_multiple: int = 8
    max_input_wh: tuple = (1024, 1024)
    seed_supported: bool = False
    cancel_scope: str = 'none'


@dataclass(frozen=True)
class HealthReport:
    status: str
    code: str | None
    message: str


@dataclass
class BackendHandle:
    opaque_handle: str
    attempt_id: str
    backend_job_id: str
    process_instance_id: str
    submitted_at: float
    timeout_s: float
    future: object = None
    cancelled: bool = False
    timed_out: bool = False
    finished_at: float | None = None


@dataclass(frozen=True)
class JobSnapshot:
    state: str
    completed_units: int = 0
    total_units: int | None = None
    progress_message: str = ''
    retryable: bool = False
    error: str | None = None


@dataclass(frozen=True)
class CancelAck:
    requested: bool
    confirmed: bool
    unsupported: bool


@dataclass(frozen=True)
class PatchResult:
    candidate_id: str
    patch_path: str
    patch_sha256: str
    patch_wh: tuple
    crop_plan: dict
    provenance: dict
    warnings: tuple = ()


class LamaBackend:
    timeout_s = 600

    def __init__(self, root, usage_status='unreviewed'):
        self.root = Path(root).resolve()
        self.usage_status = usage_status
        self._runner = None
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix='lama-contract')
        self._handles = {}
        self._instance_id = str(uuid4())
        self._lock = threading.RLock()

    def close(self):
        self._executor.shutdown(wait=True, cancel_futures=True)

    def _local_path(self, relative):
        path = (self.root / relative).resolve()
        temp = (self.root / 'temp').resolve()
        if not temp.is_relative_to(self.root) or not path.is_relative_to(temp) or path == temp:
            raise ValueError('INPUT_INVALID: path outside temp')
        return path

    def prepare_request(self, request, context):
        """Stage a private model-input crop and freeze its v1 request."""
        plan = make_crop_plan(request.mask, context=32, multiple=8)
        crop, mask = prepare_crop(request.image, request.mask, plan)
        job_id = str(uuid4())
        temp = self.root / 'temp'
        temp.mkdir(exist_ok=True)
        if temp.is_symlink() or not temp.resolve().is_relative_to(self.root):
            raise ValueError('INPUT_INVALID: temp directory')
        directory = temp / ('lama-' + job_id)
        directory.mkdir(exist_ok=False)
        hashes = []
        for name, pixels in (('crop.png', crop), ('mask.png', mask)):
            path = directory / name
            with path.open('xb') as stream:
                Image.fromarray(pixels).save(stream, format='PNG')
            hashes.append(hashlib.sha256(path.read_bytes()).hexdigest())
        prefix = directory.relative_to(self.root).as_posix()
        crop_plan = {'bbox_source': list(plan.bbox_source), 'context_px': plan.context_px,
                     'pad_ltrb': list(plan.pad_ltrb), 'source_crop_wh': list(plan.source_crop_wh),
                     'model_input_wh': list(plan.model_input_wh), 'scale_xy': [1, 1],
                     'transform_version': plan.transform_version}
        if max(plan.model_input_wh) > 1024:
            crop_plan.update({'tile_size': 1024, 'tile_overlap': 64, 'tile_plan_version': 1})
        return InpaintRequest.create(job_id=job_id, attempt_id=request.attempt_id,
            project_id=context['project_id'], page_id=context['page_id'], region_id=context['region_id'],
            source_pixel_sha256=hashlib.sha256(request.image.tobytes()).hexdigest(),
            approved_mask_revision=request.revision, approved_mask_sha256=context['approved_mask_sha256'],
            crop_plan=crop_plan,
            crop_image_ref=prefix + '/crop.png', inference_mask_ref=prefix + '/mask.png',
            backend_id='lama.big_places2', model_id='big-lama', model_sha256=CHECKPOINT_SHA256,
            workflow_id=None, workflow_sha256=None, preset_id='lama-m0', preset_version=2,
            resolved_parameters={'device':'cuda:0', 'precision':'float32', 'crop_sha256':hashes[0],
                                 'inference_mask_sha256':hashes[1],
                                 'grouping_version':_GROUPING_VERSION, 'grouping_gap_px':_GROUPING_GAP}, seed=None, timeout_s=self.timeout_s,
            output_temp_dir=prefix + '/result')

    def _request(self, request):
        if not isinstance(request, InpaintRequest):
            raise ValueError('INPUT_INVALID: request')
        try:
            data = request.snapshot()
            values = dict(data)
            version = values.pop('contract_version')
            checked = InpaintRequest.create(**values)
            if version != 1 or checked != request:
                raise ValueError('INPUT_INVALID: request fingerprint')
        except (ValueError, TypeError, KeyError):
            raise ValueError('INPUT_INVALID: request') from None
        params = data['resolved_parameters']
        if (data['backend_id'] != 'lama.big_places2' or data['model_id'] != 'big-lama'
                or data['model_sha256'] != CHECKPOINT_SHA256 or data['workflow_id'] is not None
                or data['preset_id'] != 'lama-m0' or data['preset_version'] not in (1, 2)
                or data['seed'] is not None or params.get('device') != 'cuda:0'
                or params.get('precision') != 'float32'
                or set(params) != ({'device', 'precision', 'crop_sha256', 'inference_mask_sha256'}
                    if data['preset_version'] == 1 else
                    {'device', 'precision', 'crop_sha256', 'inference_mask_sha256', 'grouping_version', 'grouping_gap_px'})):
            raise ValueError('INPUT_INVALID: unsupported preset')
        if data['preset_version'] == 2 and (type(params['grouping_version']) is not int
                or params['grouping_version'] != _GROUPING_VERSION
                or type(params['grouping_gap_px']) is not int or params['grouping_gap_px'] != _GROUPING_GAP):
            raise ValueError('INPUT_INVALID: unsupported grouping policy')
        for key in ('crop_sha256', 'inference_mask_sha256'):
            if not isinstance(params[key], str) or len(params[key]) != 64 or any(c not in '0123456789abcdef' for c in params[key]):
                raise ValueError('INPUT_INVALID: input hash')
        plan = data['crop_plan']
        tiled = max(plan['model_input_wh']) > 1024
        if (plan['transform_version'] != 1 or plan['scale_xy'] != [1, 1]
                or any(x % 8 or x > 100000 for x in plan['model_input_wh'])
                or plan['model_input_wh'][0] * plan['model_input_wh'][1] > 100_000_000
                or (tiled and (plan.get('tile_size'), plan.get('tile_overlap'), plan.get('tile_plan_version')) != (1024, 64, 1))
                or plan['source_crop_wh'][0] + plan['pad_ltrb'][0] + plan['pad_ltrb'][2] != plan['model_input_wh'][0]
                or plan['source_crop_wh'][1] + plan['pad_ltrb'][1] + plan['pad_ltrb'][3] != plan['model_input_wh'][1]):
            raise ValueError('INPUT_INVALID: unsupported crop plan')
        crop_path = self._local_path(data['crop_image_ref'])
        mask_path = self._local_path(data['inference_mask_ref'])
        output_path = self._local_path(data['output_temp_dir'])
        if (crop_path == mask_path or crop_path.parent != mask_path.parent
                or output_path.parent != crop_path.parent):
            raise ValueError('INPUT_INVALID: job paths')
        return data

    def submit(self, request):
        data = self._request(request)
        with self._lock:
            if any(item.attempt_id == data['attempt_id'] for item in self._handles.values()):
                raise ValueError('INPUT_INVALID: duplicate attempt')
            if any(not item.future.done() for item in self._handles.values()):
                raise RuntimeError('BACKEND_UNAVAILABLE: GPU busy')
            opaque = str(uuid4())
            handle = BackendHandle(opaque, data['attempt_id'], opaque, self._instance_id, time.monotonic(), data['timeout_s'])
            self._handles[opaque] = handle
            handle.future = self._executor.submit(self._execute_request, request, data, handle)
            handle.future.add_done_callback(lambda _: setattr(handle, 'finished_at', time.monotonic()))
            return handle

    def _known(self, handle):
        if not isinstance(handle, BackendHandle) or self._handles.get(handle.opaque_handle) is not handle:
            raise ValueError('INPUT_INVALID: backend handle')

    def poll(self, handle):
        with self._lock:
            self._known(handle)
            observed = handle.finished_at if handle.future.done() and handle.finished_at is not None else time.monotonic()
            if not handle.cancelled and observed - handle.submitted_at >= handle.timeout_s:
                handle.timed_out = True
            if handle.timed_out:
                return JobSnapshot('interrupted', error='TIMEOUT')
            if not handle.future.done():
                return JobSnapshot('running', progress_message=('Đã yêu cầu hủy; đang chờ tác vụ dừng.'
                                                                  if handle.cancelled else 'Đang xử lý.'))
            if handle.cancelled:
                return JobSnapshot('cancelled', progress_message='Kết quả đã cách ly.')
            if handle.future.cancelled():
                return JobSnapshot('cancelled')
            error = handle.future.exception()
            if error is not None:
                return JobSnapshot('failed', error=str(error).split(':', 1)[0])
            return JobSnapshot('succeeded', completed_units=1, total_units=1)

    def cancel(self, handle):
        with self._lock:
            self._known(handle)
            handle.cancelled = True
            confirmed = handle.future.cancel()
            return CancelAck(True, confirmed, not confirmed and not handle.future.done())

    def fetch_result(self, handle):
        with self._lock:
            self._known(handle)
            self.poll(handle)
            if handle.cancelled:
                raise ValueError('CANCELLED')
            if handle.timed_out:
                raise ValueError('TIMEOUT')
            if not handle.future.done():
                raise RuntimeError('BACKEND_UNAVAILABLE: job running')
            return handle.future.result()

    def _run_prepared(self, crop, mask):
        if not _GPU_LEASE.acquire(blocking=False):
            raise RuntimeError('BACKEND_UNAVAILABLE: GPU busy')
        try:
            if self._runner is None:
                torch = self._torch_runtime()
                self._runner = CudaRunner(torch, load_generator(self.root, torch, self.usage_status))
            result = self._runner(crop, mask)
            return result, {'actual_device': str(next(self._runner.generator.parameters()).device),
                            'actual_precision': 'float32', 'runtime_version': self._runner.torch.__version__}
        finally:
            _GPU_LEASE.release()

    def _run_groups(self, arrays, plan, handle, timeout_s):
        """Infer each group from an unmodified source crop and merge only mask pixels."""
        left, top, _, _ = plan['pad_ltrb']
        width, height = plan['source_crop_wh']
        original = arrays[0][top:top + height, left:left + width]
        mask = arrays[1][top:top + height, left:left + width]
        parts = partition_mask(mask, gap=_GROUPING_GAP)
        if not parts:
            raise ValueError('INPUT_INVALID: empty mask')
        output = arrays[0].copy()
        coverage = np.zeros(mask.shape, dtype=np.uint8)
        records, tiles, actual_records = [], [], []
        source_x, source_y = plan['bbox_source'][:2]

        def check_cancel():
            with self._lock:
                if handle.cancelled:
                    raise ValueError('CANCELLED')
                if handle.timed_out or time.monotonic() - handle.submitted_at >= timeout_s:
                    handle.timed_out = True
                    raise ValueError('TIMEOUT')

        if not _GPU_LEASE.acquire(blocking=False):
            raise RuntimeError('BACKEND_UNAVAILABLE: GPU busy')
        try:
            for part in parts:
                check_cancel()
                px0, py0, px1, py1 = part.bbox
                if (not (0 <= px0 < px1 <= width and 0 <= py0 < py1 <= height)
                        or not isinstance(part.mask, np.ndarray) or part.mask.dtype != np.uint8
                        or part.mask.shape != (py1 - py0, px1 - px0)
                        or not np.all((part.mask == 0) | (part.mask == 255))):
                    raise ValueError('INPUT_INVALID: grouping output')
                allowed = part.mask == 255
                if not allowed.any() or np.any(coverage[py0:py1, px0:px1][allowed]):
                    raise ValueError('INPUT_INVALID: overlapping groups')
                coverage[py0:py1, px0:px1][allowed] = 255
                x0, y0 = max(0, px0 - 32), max(0, py0 - 32)
                x1, y1 = min(width, px1 + 32), min(height, py1 + 32)
                source = np.ascontiguousarray(original[y0:y1, x0:x1])
                ph = (-source.shape[0]) % 8; pw = (-source.shape[1]) % 8
                group_image = np.pad(source, ((0, ph), (0, pw), (0, 0)), mode='edge')
                group_mask = np.zeros(group_image.shape[:2], dtype=np.uint8)
                group_mask[py0-y0:py1-y0, px0-x0:px1-x0] = part.mask
                started = time.monotonic(); group_tiles = []; group_actual = []

                def run_tile(crop, crop_mask):
                    check_cancel()
                    tile_start = time.monotonic()
                    value, actual = self._run_prepared(crop, crop_mask)
                    group_actual.append(actual)
                    group_tiles.append({'duration_s': time.monotonic() - tile_start,
                        'actual_device': actual.get('actual_device'), 'actual_precision': actual.get('actual_precision'),
                        'output_pixel_sha256': hashlib.sha256(value.tobytes()).hexdigest() if isinstance(value, np.ndarray) else None})
                    return value

                if max(group_image.shape[:2]) > 1024:
                    patch, tile_boxes = infer_tiled(group_image, group_mask, run_tile, check_cancel=check_cancel)
                    for tile, metrics in zip(tile_boxes, group_tiles):
                        tx0, ty0, tx1, ty1 = tile['bbox']
                        tile.update(metrics)
                        tile['bbox_source'] = [source_x + x0 + tx0, source_y + y0 + ty0,
                                               source_x + min(x1, x0 + tx1), source_y + min(y1, y0 + ty1)]
                        tiles.append(tile)
                else:
                    patch = run_tile(group_image, group_mask)
                if not isinstance(patch, np.ndarray) or patch.dtype != np.uint8 or patch.shape != group_image.shape:
                    raise ValueError('OUTPUT_INVALID: group patch')
                if not group_actual or any(item != group_actual[0] for item in group_actual):
                    raise ValueError('OUTPUT_INVALID: inconsistent group device')
                actual_records.append(group_actual[0])
                target = output[top + py0:top + py1, left + px0:left + px1]
                local = patch[py0-y0:py1-y0, px0-x0:px1-x0]
                target[allowed] = local[allowed]
                records.append({'mask_bbox_source': [source_x + px0, source_y + py0, source_x + px1, source_y + py1],
                    'bbox_source': [source_x + x0, source_y + y0, source_x + x1, source_y + y1],
                    'mask_pixel_sha256': hashlib.sha256(part.mask.tobytes()).hexdigest(),
                    'output_pixel_sha256': hashlib.sha256(local[allowed].tobytes()).hexdigest(),
                    'model_input_wh': [group_image.shape[1], group_image.shape[0]],
                    'pad_ltrb': [0, 0, pw, ph], 'duration_s': time.monotonic() - started,
                    'actual_device': group_actual[0].get('actual_device'),
                    'actual_precision': group_actual[0].get('actual_precision'),
                    'tiles': tile_boxes if max(group_image.shape[:2]) > 1024 else []})
            check_cancel()
        finally:
            _GPU_LEASE.release()
        if not np.array_equal(coverage, mask):
            raise ValueError('INPUT_INVALID: grouping coverage')
        if any(item != actual_records[0] for item in actual_records[1:]):
            raise ValueError('OUTPUT_INVALID: inconsistent group device')
        return output, actual_records[0], tiles, records

    def _execute_request(self, request, data, handle):
        start = time.monotonic()
        arrays = []
        for ref, expected, mode in ((data['crop_image_ref'], data['resolved_parameters']['crop_sha256'], 'RGB'),
                                    (data['inference_mask_ref'], data['resolved_parameters']['inference_mask_sha256'], 'L')):
            try:
                limit = max(8 * 1024 * 1024, data['crop_plan']['model_input_wh'][0] * data['crop_plan']['model_input_wh'][1] * 4 + 65536)
                with self._local_path(ref).open('rb') as stream:
                    raw = stream.read(limit + 1)
                if len(raw) > limit:
                    raise ValueError('INPUT_INVALID: input too large')
                if hashlib.sha256(raw).hexdigest() != expected:
                    raise ValueError('INPUT_INVALID: input hash')
                with Image.open(io.BytesIO(raw)) as im:
                    if im.format != 'PNG' or im.mode != mode or list(im.size) != data['crop_plan']['model_input_wh']:
                        raise ValueError('INPUT_INVALID: input image')
                    arrays.append(np.array(im))
            except OSError as exc:
                raise ValueError('INPUT_INVALID: input image') from exc
        if not np.all((arrays[1] == 0) | (arrays[1] == 255)):
            raise ValueError('INPUT_INVALID: mask')
        left, top, right, bottom = data['crop_plan']['pad_ltrb']
        mask = arrays[1]
        if ((top and mask[:top].any()) or (bottom and mask[-bottom:].any())
                or (left and mask[:, :left].any()) or (right and mask[:, -right:].any())):
            raise ValueError('INPUT_INVALID: padded mask')
        w, h = data['crop_plan']['model_input_wh']
        tiles, groups = [], []
        if data['preset_version'] == 2:
            patch, actual, tiles, groups = self._run_groups(arrays, data['crop_plan'], handle, data['timeout_s'])
        elif max(w, h) > 1024:
            actual_records = []
            tile_metrics = []
            def check_cancel():
                with self._lock:
                    if handle.cancelled:
                        raise ValueError('CANCELLED')
                    if handle.timed_out or time.monotonic() - handle.submitted_at >= data['timeout_s']:
                        handle.timed_out = True
                        raise ValueError('TIMEOUT')
            def run_tile(crop, mask):
                started = time.monotonic()
                value, actual = self._run_prepared(crop, mask)
                actual_records.append(actual)
                if isinstance(value, np.ndarray):
                    tile_metrics.append({'output_pixel_sha256': hashlib.sha256(value.tobytes()).hexdigest(),
                                         'duration_s': time.monotonic() - started,
                                         'actual_device': actual.get('actual_device'),
                                         'actual_precision': actual.get('actual_precision')})
                return value
            if not _GPU_LEASE.acquire(blocking=False):
                raise RuntimeError('BACKEND_UNAVAILABLE: GPU busy')
            try:
                patch, tiles = infer_tiled(*arrays, run_tile, check_cancel=check_cancel)
            finally:
                _GPU_LEASE.release()
            if not actual_records or any(item != actual_records[0] for item in actual_records[1:]):
                raise ValueError('OUTPUT_INVALID: inconsistent tile device')
            actual = actual_records[0]
            source_x0, source_y0, source_x1, source_y1 = data['crop_plan']['bbox_source']
            pad_left, pad_top, _, _ = data['crop_plan']['pad_ltrb']
            for tile, metrics in zip(tiles, tile_metrics):
                tile.update(metrics)
                x0, y0, x1, y1 = tile['bbox']
                tile['bbox_source'] = [max(source_x0, source_x0 + x0 - pad_left),
                                       max(source_y0, source_y0 + y0 - pad_top),
                                       min(source_x1, source_x0 + x1 - pad_left),
                                       min(source_y1, source_y0 + y1 - pad_top)]
        else:
            patch, actual = self._run_prepared(*arrays)
        if not isinstance(patch, np.ndarray) or patch.dtype != np.uint8 or patch.shape != (h, w, 3):
            raise ValueError('OUTPUT_INVALID')
        left, top, _, _ = data['crop_plan']['pad_ltrb']
        width, height = data['crop_plan']['source_crop_wh']
        cropped = np.ascontiguousarray(patch[top:top+height, left:left+width])
        with self._lock:
            if handle.cancelled:
                raise ValueError('CANCELLED')
            if handle.timed_out or time.monotonic() - handle.submitted_at >= data['timeout_s']:
                handle.timed_out = True
                raise ValueError('TIMEOUT')
            directory = self._local_path(data['output_temp_dir'])
            directory.mkdir(parents=False, exist_ok=False)
            candidate = str(uuid4())
            path = directory / (candidate + '.png')
            with path.open('xb') as stream:
                Image.fromarray(cropped).save(stream, format='PNG')
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
        warnings = ['TILE_SEAM_REVIEW'] if len(tiles) > 1 else []
        provenance = {'request_fingerprint': request.fingerprint, 'request_snapshot': data,
                      'backend_id': data['backend_id'], 'adapter_version': _ADAPTER_VERSION,
                      'model_id': data['model_id'], 'model_sha256': data['model_sha256'],
                      'model_files': [{'relative_path': item.relative_path, 'sha256': item.sha256} for item in model_files()],
                      'workflow_sha256': None, 'resolved_parameters': data['resolved_parameters'],
                      'requested_device': 'cuda:0', 'requested_precision': 'float32',
                      'requested_seed': None, 'actual_seed': None, 'duration_s': time.monotonic() - start,
                      'tiles': tiles, 'groups': groups, 'warnings': warnings, **actual}
        return PatchResult(candidate, path.relative_to(self.root).as_posix(), digest,
                           (width, height), data['crop_plan'], provenance, tuple(warnings))

    def capabilities(self):
        return BackendCapabilities()

    def _torch_runtime(self):
        runtime = self.root / 'runtime/lama-cuda-probe'
        if not runtime.is_dir():
            raise RuntimeError('BACKEND_UNAVAILABLE: CUDA runtime missing')
        if str(runtime) not in sys.path:
            sys.path.insert(0, str(runtime))
        try:
            import torch
        except ImportError as exc:
            raise RuntimeError('BACKEND_UNAVAILABLE: PyTorch missing') from exc
        if (torch.__version__ != '2.7.1+cu126'
                or not Path(torch.__file__).resolve().is_relative_to(runtime.resolve())):
            raise RuntimeError('BACKEND_UNAVAILABLE: unsupported PyTorch version')
        return torch

    def healthcheck(self):
        """Check local artifacts and device without loading weights or downloading."""
        try:
            validate_model(self.root / 'models', model_files(), self.usage_status)
            verified_sources(self.root / 'runtime/lama-upstream/saicinpainting/training/modules')
            torch = self._torch_runtime()
            if not torch.cuda.is_available():
                raise RuntimeError('BACKEND_UNAVAILABLE: CUDA unavailable')
        except (OSError, ValueError, RuntimeError) as exc:
            error = str(exc).split(':', 1)[0]
            if error not in ('LICENSE_BLOCKED', 'MODEL_MISSING', 'MODEL_HASH_MISMATCH', 'BACKEND_UNAVAILABLE'):
                error = 'BACKEND_UNAVAILABLE'
            messages = {'LICENSE_BLOCKED': 'Quyền sử dụng model chưa được xác nhận.',
                        'MODEL_MISSING': 'Thiếu model LaMa cục bộ.',
                        'MODEL_HASH_MISMATCH': 'Checksum model LaMa không khớp.',
                        'BACKEND_UNAVAILABLE': 'Runtime hoặc GPU CUDA không khả dụng.'}
            return HealthReport('unavailable', error, messages[error])
        return HealthReport('available', None, 'Model và CUDA sẵn sàng để thử tải.')

    def request_parameters(self):
        return {'backend_id': 'lama.big_places2', 'adapter_version': _ADAPTER_VERSION,
                'model_sha256': CHECKPOINT_SHA256, 'context_px': 32,
                'input_multiple': 8, 'requested_device': 'cuda:0',
                'requested_precision': 'float32', 'seed': None}

    def __call__(self, image, mask):
        if not _GPU_LEASE.acquire(blocking=False):
            raise RuntimeError('BACKEND_UNAVAILABLE: GPU busy')
        try:
            start = time.monotonic()
            if self._runner is None:
                torch = self._torch_runtime()
                self._runner = CudaRunner(torch, load_generator(self.root, torch, self.usage_status))
            def run(rgb, inference_mask):
                if max(rgb.shape[:2]) > 1024:
                    raise ValueError('INPUT_INVALID: crop exceeds 1024 pixels')
                return self._runner(rgb, inference_mask)
            bbox, rgb = infer_crop(image, mask, run, context=32, multiple=8)
            torch = self._runner.torch
            provenance = {'backend_id': 'lama.big_places2', 'adapter_version': _ADAPTER_VERSION,
                          'model_sha256': CHECKPOINT_SHA256, 'runtime_version': torch.__version__,
                          'source_pixel_sha256': hashlib.sha256(image.tobytes()).hexdigest(),
                          'mask_pixel_sha256': hashlib.sha256(mask.tobytes()).hexdigest(),
                          'bbox_source': list(bbox), 'context_px': 32, 'input_multiple': 8,
                          'requested_device': 'cuda:0', 'actual_device': str(next(self._runner.generator.parameters()).device),
                          'requested_precision': 'float32', 'actual_precision': 'float32',
                          'seed': None, 'duration_s': time.monotonic() - start}
            return bbox, rgb, provenance
        finally:
            _GPU_LEASE.release()
