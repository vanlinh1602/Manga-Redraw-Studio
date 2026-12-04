import tempfile
import unittest
from unittest.mock import patch
import os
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

    def test_decoded_png_with_changed_outside_pixel_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'out.png'
            original = np.zeros((4,4,3), dtype=np.uint8)
            result = original.copy(); result[1,1] = 128
            mask = np.zeros((4,4), dtype=np.uint8); mask[1,1] = 255
            save = Image.Image.save
            def save_corrupt(image, stream, *args, **kwargs):
                pixels = np.array(image); pixels[0,0] = 1
                return save(Image.fromarray(pixels), stream, *args, **kwargs)
            with patch.object(Image.Image, 'save', new=save_corrupt):
                with self.assertRaises(ValueError): export_png(path, original, result, mask)
            self.assertFalse(path.exists())
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_publish_race_never_replaces_winner(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'out.png'
            original = np.zeros((2,2,3), dtype=np.uint8)
            mask = np.zeros((2,2), dtype=np.uint8)
            link = os.link
            def race(src, dst):
                Path(dst).write_bytes(b'winner')
                return link(src, dst)
            with patch('core.image_core.export_png.os.link', side_effect=race):
                with self.assertRaises(FileExistsError): export_png(path, original, original, mask)
            self.assertEqual(path.read_bytes(), b'winner')
            self.assertEqual(list(Path(tmp).iterdir()), [path])

    def test_disk_full_leaves_no_published_or_temp_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'out.png'
            original = np.zeros((2,2,3), dtype=np.uint8)
            mask = np.zeros((2,2), dtype=np.uint8)
            with patch.object(Image.Image, 'save', side_effect=OSError(28, 'disk full')):
                with self.assertRaises(OSError): export_png(path, original, original, mask)
            self.assertFalse(path.exists())
            self.assertEqual(list(Path(tmp).iterdir()), [])

if __name__ == '__main__': unittest.main()
