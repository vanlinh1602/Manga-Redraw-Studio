import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
from core.application.clean_session import CleanSession
from core.application.clean_worker import CleanWorker
from core.image_core.import_image import import_image
from core.image_core.export_png import export_png

class CpuPipelineTests(unittest.TestCase):
    def test_import_cpu_review_and_verified_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'Ảnh 한글.png'
            image = np.full((32, 32, 4), 150, dtype=np.uint8)
            image[..., 3] = np.arange(32, dtype=np.uint8)[:, None]
            image[14:18, 14:18, :3] = 0
            Image.fromarray(image).save(source)
            before = source.read_bytes()
            page = import_image(source, root / 'project')
            with Image.open(page.baseline) as baseline:
                pixels = np.array(baseline)
            session = CleanSession(pixels)
            mask = np.zeros((32, 32), dtype=np.uint8); mask[14:18, 14:18] = 255
            session.edit_mask(mask); session.approve_mask()
            with ThreadPoolExecutor(max_workers=1) as executor:
                worker = CleanWorker(executor)
                job = worker.submit(session)
                job.future.result(timeout=10)
                worker.collect(session, job)
            session.approve_result()
            result, union = session.approved_composition()
            target = root / 'out.png'
            export_png(target, pixels, result, union, page.icc)
            with Image.open(target) as output:
                decoded = np.array(output)
            self.assertTrue(np.array_equal(decoded, result))
            self.assertTrue(np.array_equal(decoded[mask == 0], pixels[mask == 0]))
            self.assertTrue(np.array_equal(decoded[..., 3], pixels[..., 3]))
            self.assertTrue(np.any(decoded[mask != 0, :3] != pixels[mask != 0, :3]))
            self.assertEqual(source.read_bytes(), before)
            self.assertEqual(page.source.read_bytes(), before)

if __name__ == '__main__': unittest.main()
