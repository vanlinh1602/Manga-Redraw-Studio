"""Exploratory CPU timing, five source crops and synthetic masks; no images saved."""
import ctypes
import hashlib
import json
import platform
import statistics
import sys
import time
from ctypes import wintypes
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / 'runtime/g0-probe')]
import cv2
import numpy as np
import PIL
from PIL import Image
from core.engines.opencv_cpu import clean_crop


class ProcessMemoryCounters(ctypes.Structure):
    _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD)] + [
        (name, ctypes.c_size_t) for name in (
            'PeakWorkingSetSize', 'WorkingSetSize', 'QuotaPeakPagedPoolUsage',
            'QuotaPagedPoolUsage', 'QuotaPeakNonPagedPoolUsage',
            'QuotaNonPagedPoolUsage', 'PagefileUsage', 'PeakPagefileUsage')]


def peak_working_set():
    counters = ProcessMemoryCounters()
    counters.cb = ctypes.sizeof(counters)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    psapi = ctypes.WinDLL('psapi', use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(ProcessMemoryCounters), wintypes.DWORD]
    if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
        raise ctypes.WinError(ctypes.get_last_error())
    return counters.PeakWorkingSetSize


def sha(data):
    return hashlib.sha256(data).hexdigest()


manifest_path = ROOT / 'docs/benchmarks/2026-12-03-g0-initial/corpus-manifest.json'
manifest_bytes = manifest_path.read_bytes()
manifest = json.loads(manifest_bytes)
corpus = (ROOT / manifest['corpus_root']).resolve()
seen, cases = set(), []
for entry in manifest['images']:
    group = entry['path'].split('/')[0]
    if group in seen:
        continue
    seen.add(group)
    source = (corpus / entry['path']).resolve()
    if not source.is_relative_to(corpus):
        raise ValueError('Input path outside corpus')
    raw = source.read_bytes()
    if sha(raw) != entry['sha256']:
        raise ValueError('Source hash differs from manifest')
    with Image.open(BytesIO(raw)) as image:
        if image.mode != 'RGB' or min(image.size) < 512:
            raise ValueError('Unsupported sample')
        x, y = (image.width - 512) // 2, (image.height - 512) // 2
        crop = np.array(image.crop((x, y, x + 512, y + 512)))
    del raw
    mask = np.zeros((512, 512), dtype=np.uint8)
    mask[192:320, 192:320] = 255
    crop_hash, mask_hash = sha(crop.tobytes()), sha(mask.tobytes())
    clean_crop(crop, mask, context=32, radius=3)  # One warmup per sample.
    timings, outputs = [], []
    for _ in range(3):
        start = time.perf_counter()
        bbox, patch = clean_crop(crop, mask, context=32, radius=3)
        timings.append(round((time.perf_counter() - start) * 1000, 3))
        if list(bbox) != [160, 160, 352, 352] or patch.shape != (192, 192, 3):
            raise ValueError('Unexpected bbox or shape')
        outputs.append(sha(patch.tobytes()))
    if crop_hash != sha(crop.tobytes()) or mask_hash != sha(mask.tobytes()):
        raise ValueError('Input mutation')
    cases.append({'source_sha256': entry['sha256'], 'crop_xywh': [x, y, 512, 512],
                  'crop_sha256': crop_hash, 'mask_sha256': mask_hash,
                  'patch_sha256': outputs, 'elapsed_ms': timings})
    if len(cases) == 5:
        break
if len(cases) != 5:
    raise ValueError('Five distinct source folders unavailable')
measurements = sorted(ms for case in cases for ms in case['elapsed_ms'])
code = ROOT / 'core/engines/opencv_cpu.py'
crop_code = ROOT / 'core/image_core/crop.py'
report = {'status': 'exploratory', 'backend': 'OpenCV Telea CPU',
          'python': platform.python_version(), 'platform': platform.platform(),
          'opencv': cv2.__version__, 'numpy': np.__version__, 'pillow': PIL.__version__,
          'manifest_sha256': sha(manifest_bytes), 'engine_sha256': sha(code.read_bytes()),
          'crop_module_sha256': sha(crop_code.read_bytes()),
          'mask_kind': 'synthetic rectangle 128x128', 'context': 32, 'radius': 3,
          'warmup_per_case': 1, 'runs_per_case': 3, 'cases': cases,
          'p50_ms': statistics.median(measurements), 'p95_nearest_rank_ms': measurements[-1],
          'process_peak_working_set_bytes': peak_working_set(),
          'vram': None, 'quality': 'not_evaluated', 'end_to_end': 'not_run'}
with (Path(__file__).parent / 'metrics.json').open('x', encoding='utf-8', newline='\n') as output:
    json.dump(report, output, indent=2)
    output.write('\n')
print('15 measurements; p50/p95 ms:', report['p50_ms'], report['p95_nearest_rank_ms'])
print('Peak process working set bytes:', report['process_peak_working_set_bytes'])
