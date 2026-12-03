import tempfile
import unittest
from pathlib import Path
import numpy as np
from PIL import Image
from core.image_core.export_png import export_png

class ExportTests(unittest.TestCase):
    def test_verified_png_and_no_replace(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = np.zeros((3, 4, 4), dtype=np.uint8)
            original[..., 3] = 123
            output = original.copy(); output[1, 2, :3] = 90
            mask = np.zeros((3, 4), dtype=np.uint8); mask[1, 2] = 255
            path = root / 'out.png'
            export_png(path, original, output, mask)
            with Image.open(path) as image:
                self.assertTrue(np.array_equal(np.asarray(image), output))
            before = path.read_bytes()
            with self.assertRaises(FileExistsError): export_png(path, original, output, mask)
            self.assertEqual(before, path.read_bytes())

    def test_outside_mask_is_rejected_before_publish(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'out.png'
            original = np.zeros((2, 2, 3), dtype=np.uint8)
            bad = original.copy(); bad[0,0,0] = 1
            with self.assertRaises(ValueError):
                export_png(path, original, bad, np.zeros((2,2), dtype=np.uint8))
            self.assertFalse(path.exists())

if __name__ == '__main__': unittest.main()
