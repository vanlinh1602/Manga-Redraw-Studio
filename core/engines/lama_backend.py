"""Experimental single-GPU Big LaMa backend for the M0 workspace."""
import hashlib
import sys
import threading
import time
from pathlib import Path
from core.engines.lama_crop import infer_crop
from core.engines.lama_cuda import CudaRunner
from core.engines.lama_loader import load_generator
from core.infrastructure.lama_checkpoint import CHECKPOINT_SHA256

_GPU_LEASE = threading.Lock()


class LamaBackend:
    def __init__(self, root, usage_status='unreviewed'):
        self.root = Path(root).resolve()
        self.usage_status = usage_status
        self._runner = None

    def __call__(self, image, mask):
        if not _GPU_LEASE.acquire(blocking=False):
            raise RuntimeError('BACKEND_UNAVAILABLE: GPU busy')
        try:
            start = time.monotonic()
            if self._runner is None:
                runtime = self.root / 'runtime/lama-cuda-probe'
                if not runtime.is_dir():
                    raise RuntimeError('BACKEND_UNAVAILABLE: CUDA runtime missing')
                sys.path.insert(0, str(runtime))
                try:
                    import torch
                except ImportError as exc:
                    raise RuntimeError('BACKEND_UNAVAILABLE: PyTorch missing') from exc
                if (torch.__version__ != '2.7.1+cu126'
                        or not Path(torch.__file__).resolve().is_relative_to(runtime.resolve())):
                    raise RuntimeError('BACKEND_UNAVAILABLE: unsupported PyTorch version')
                self._runner = CudaRunner(torch, load_generator(self.root, torch, self.usage_status))
            def run(rgb, inference_mask):
                if max(rgb.shape[:2]) > 1024:
                    raise ValueError('INPUT_INVALID: crop exceeds 1024 pixels')
                return self._runner(rgb, inference_mask)
            bbox, rgb = infer_crop(image, mask, run, context=32, multiple=8)
            torch = self._runner.torch
            provenance = {'backend_id': 'lama.big_places2', 'adapter_version': '0.1',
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
