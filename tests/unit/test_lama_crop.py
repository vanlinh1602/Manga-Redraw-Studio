import unittest
import numpy as np
from core.engines.lama_crop import infer_crop


class LamaCropTest(unittest.TestCase):
    def test_crop_padding_and_restore(self):
        image = np.zeros((7, 9, 4), dtype=np.uint8)
        mask = np.zeros((7, 9), dtype=np.uint8)
        mask[0, 8] = 255
        def runner(rgb, inference_mask):
            self.assertEqual(rgb.shape, (4, 4, 3))
            self.assertEqual(inference_mask[0, 0], 0)
            return np.full(rgb.shape, 42, dtype=np.uint8)
        bbox, patch = infer_crop(image, mask, runner, context=1, multiple=4)
        self.assertEqual(bbox, (7, 0, 9, 2))
        self.assertEqual(patch.shape, (2, 2, 3))
        self.assertTrue((patch == 42).all())

    def test_reject_invalid_output(self):
        image = np.zeros((4, 4, 3), dtype=np.uint8)
        mask = np.full((4, 4), 255, dtype=np.uint8)
        with self.assertRaisesRegex(ValueError, 'OUTPUT_INVALID'):
            infer_crop(image, mask, lambda image, mask: image.astype(float))
