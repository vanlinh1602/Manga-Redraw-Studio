"""CPU feasibility on five source pages; writes only metrics, never image pixels."""
import hashlib
import json
import os
import platform
import sys
import time
from io import BytesIO
from pathlib import Path

root = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(root), str(root / 'runtime/g0-probe')]
import cv2
import numpy as np
import PIL
from PIL import Image
from core.engines.opencv_cpu import clean_crop

manifest = json.loads((root / 'docs/benchmarks/2026-12-03-g0-initial/corpus-manifest.json').read_text(encoding='utf-8'))
seen = set()
cases = []
for entry in manifest['images']:
    group = entry['path'].split('/')[0]
    if group in seen:
        continue
    seen.add(group)
    source = (root / manifest['corpus_root'] / entry['path']).resolve()
    if not source.is_relative_to((root / manifest['corpus_root']).resolve()):
        raise ValueError('Input path outside corpus')
    raw = source.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != entry['sha256']:
        raise ValueError('Source hash differs from manifest')
    with Image.open(BytesIO(raw)) as image:
        if image.mode != 'RGB' or image.width < 512 or image.height < 512:
            raise ValueError('Unsupported sample')
        x = (image.width - 512) // 2
        y = (image.height - 512) // 2
        crop = np.array(image.crop((x,y,x+512,y+512)))
    mask = np.zeros((512,512), dtype=np.uint8)
    mask[192:320,192:320] = 255
    crop_hash = hashlib.sha256(crop.tobytes()).hexdigest()
    start = time.perf_counter()
    bbox, patch = clean_crop(crop, mask, context=32, radius=3)
    elapsed = (time.perf_counter() - start) * 1000
    if crop_hash != hashlib.sha256(crop.tobytes()).hexdigest() or patch.shape != (192,192,3):
        raise ValueError('Input mutation or invalid output')
    cases.append({'source_sha256':digest, 'crop_xywh':[x,y,512,512],
                  'crop_sha256':crop_hash, 'mask_kind':'synthetic_rectangle',
                  'inpaint_bbox':list(bbox), 'patch_sha256':hashlib.sha256(patch.tobytes()).hexdigest(),
                  'elapsed_ms':round(elapsed, 3)})
    if len(cases) == 5:
        break
if len(cases) != 5:
    raise ValueError('Five distinct source folders unavailable')
report = {'status':'exploratory', 'device':'CPU', 'backend':'OpenCV Telea',
          'radius':3, 'context_px':32, 'python':platform.python_version(),
          'opencv':cv2.__version__, 'numpy':np.__version__, 'pillow':PIL.__version__,
          'platform':platform.platform(), 'case_count':len(cases), 'cases':cases,
          'quality':'not_evaluated', 'vram':'not_run', 'peak_ram':'not_run',
          'note':'Five real source crops with synthetic masks; no quality or acceptance claim.'}
with (root / 'docs/benchmarks/2026-12-03-g0-opencv-real/metrics.json').open('x', encoding='utf-8', newline='\n') as stream:
    json.dump(report, stream, indent=2)
    stream.write('\n')
print('Measured', len(cases), 'CPU crops; milliseconds:', [case['elapsed_ms'] for case in cases])
