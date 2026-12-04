import unittest
import numpy as np
from core.engines.opencv_cpu import clean_crop

class OpenCVTests(unittest.TestCase):
    def test_crop_is_source_sized_and_input_unchanged(self):
        image = np.zeros((10, 12, 4), dtype=np.uint8); image[..., :3] = 100; image[..., 3] = 42
        mask = np.zeros((10, 12), dtype=np.uint8); mask[4:6, 5:7] = 255
        before = image.copy()
        bbox, patch = clean_crop(image, mask, context=2)
        self.assertEqual(bbox, (3, 2, 9, 8))
        self.assertEqual(patch.shape, (6, 6, 3))
        self.assertTrue(np.array_equal(before, image))

    def test_empty_mask_is_rejected(self):
        with self.assertRaises(ValueError): clean_crop(np.zeros((2, 2, 3), dtype=np.uint8), np.zeros((2, 2), dtype=np.uint8))

if __name__ == '__main__': unittest.main()
