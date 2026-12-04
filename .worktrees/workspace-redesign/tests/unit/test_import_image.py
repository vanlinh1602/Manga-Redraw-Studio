import io
import tempfile
import unittest
from pathlib import Path
import numpy as np
from PIL import Image
from core.image_core.import_image import import_image

class ImportTests(unittest.TestCase):
    def test_source_copy_and_palette_baseline(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'ảnh 한글.png'
            im = Image.new('P', (3, 2), 1)
            im.putpalette([0, 0, 0, 255, 0, 0] + [0]*762)
            im.save(source, transparency=0)
            before = source.read_bytes()
            page = import_image(source, root / 'project')
            self.assertEqual(source.read_bytes(), before)
            self.assertEqual(page.source.read_bytes(), before)
            with Image.open(page.baseline) as baseline:
                self.assertEqual(baseline.mode, 'RGBA')
                self.assertEqual(baseline.size, (3, 2))
            self.assertEqual(len(page.pixel_sha256), 64)

    def test_rejects_16bit_and_cmyk(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p = root / '16.png'
            Image.fromarray(np.ones((2, 2), dtype=np.uint16)).save(p)
            with self.assertRaises(ValueError): import_image(p, root / 'project')
            p = root / 'cmyk.jpg'
            Image.new('CMYK', (2, 2)).save(p)
            with self.assertRaises(ValueError): import_image(p, root / 'project')

if __name__ == '__main__': unittest.main()
