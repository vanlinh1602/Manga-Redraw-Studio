import hashlib
import json
import os
import statistics
import sys
import time
from pathlib import Path

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / 'runtime' / 'g0-probe'))
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ['TEMP'] = os.environ['TMP'] = str(root / 'temp')
Path(os.environ['TEMP']).mkdir(exist_ok=True)
import cv2
import numpy as np
from PIL import Image
import PySide6
from PySide6.QtWidgets import QApplication

app = QApplication([])
folder = root / 'temp' / 'Ảnh thử 한글'
folder.mkdir(exist_ok=True)
path = folder / 'mẫu 01.png'
source = np.full((32, 32, 3), 200, dtype=np.uint8)
Image.fromarray(source).save(path)
decoded = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_COLOR)
assert decoded is not None and np.array_equal(decoded, source)
records = []
for size in (512, 768, 1024):
    for sample in range(5):
        y, x = np.indices((size, size))
        img = np.stack(((x + sample * 7) % 256, (y + sample * 11) % 256, (x + y) % 256), axis=2).astype(np.uint8)
        mask = np.zeros((size, size), np.uint8)
        cv2.rectangle(mask, (size // 3, size // 3), (size // 3 + 25 + sample * 4, size // 3 + 15), 255, -1)
        before = hashlib.sha256(img.tobytes() + mask.tobytes()).hexdigest()
        cv2.inpaint(img, mask, 3, cv2.INPAINT_TELEA)
        for repeat in range(3):
            started = time.perf_counter()
            out = cv2.inpaint(img, mask, 3, cv2.INPAINT_TELEA)
            ms = (time.perf_counter() - started) * 1000
            assert out.shape == img.shape and out.dtype == img.dtype
            assert before == hashlib.sha256(img.tobytes() + mask.tobytes()).hexdigest()
            records.append({'size': size, 'sample': sample + 1, 'repeat': repeat + 1, 'inference_ms': round(ms, 4), 'status': 'pass'})
data = {'kind': 'synthetic_cpu_library_spike', 'python': sys.version.split()[0], 'opencv': cv2.__version__, 'numpy': np.__version__, 'pillow': Image.__version__, 'pyside': PySide6.__version__, 'unicode_path_decode': 'pass', 'qt_offscreen_init': 'pass', 'measurements': records}
destination = root / 'temp' / 'g0-opencv-rerun.json'
with destination.open('x', encoding='utf-8') as output:
    json.dump(data, output, indent=2)
print(json.dumps({k: v for k, v in data.items() if k != 'measurements'}, ensure_ascii=False))
for size in (512, 768, 1024):
    vals = [r['inference_ms'] for r in records if r['size'] == size]
    print(size, 'n=', len(vals), 'p50_ms=', round(statistics.median(vals), 3), 'min_ms=', min(vals), 'max_ms=', max(vals))
