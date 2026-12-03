import unittest
import numpy as np
from core.image_core.crop import make_crop_plan, prepare_crop, restore_patch
from core.image_core.compositor import Patch, compose

class CropTests(unittest.TestCase):
    def test_corner_one_pixel_mask_context_and_stitch(self):
        original = np.arange(7*9*4, dtype=np.uint8).reshape(7,9,4)
        for x,y in [(0,0),(8,0),(0,6),(8,6)]:
            with self.subTest(x=x,y=y):
                mask = np.zeros((7,9), np.uint8); mask[y,x] = 255
                plan = make_crop_plan(mask, context=2, multiple=1)
                image, infer_mask = prepare_crop(original, mask, plan)
                self.assertEqual(int((infer_mask == 255).sum()), 1)
                patch = restore_patch(np.full_like(image, 201), plan)
                result, union = compose(original, [Patch('a', 0, plan.bbox_source, patch, mask)])
                self.assertEqual(result[y,x,0], 201)
                np.testing.assert_array_equal(result[...,3], original[...,3])
                np.testing.assert_array_equal(result[mask==0], original[mask==0])

    def test_odd_crop_pad_resize_and_inverse_shape(self):
        original = np.full((7,9,3), 77, np.uint8)
        mask = np.zeros((7,9), np.uint8); mask[2:5,3:8] = 255
        plan = make_crop_plan(mask, context=0, multiple=8, content_wh=(10,6))
        image, inference_mask = prepare_crop(original, mask, plan)
        self.assertEqual(image.shape, (8,16,3))
        self.assertEqual(inference_mask.shape, (8,16))
        self.assertTrue((inference_mask[:6,:10] == 255).all())
        self.assertTrue((inference_mask[6:,:] == 0).all())
        self.assertTrue((inference_mask[:,10:] == 0).all())
        restored = restore_patch(image, plan)
        self.assertEqual(restored.shape, (3,5,3))
        self.assertTrue((restored == 77).all())

    def test_wrong_patch_shape_is_rejected(self):
        mask = np.zeros((2,2), np.uint8); mask[0,0] = 255
        plan = make_crop_plan(mask, context=0, multiple=8)
        with self.assertRaises(ValueError): restore_patch(np.zeros((7,8,3),np.uint8),plan)

    def test_inverse_excludes_padding_even_when_padding_has_different_pixels(self):
        mask = np.zeros((10,10), np.uint8); mask[2:5,3:8] = 255
        plan = make_crop_plan(mask, context=0, multiple=8, content_wh=(10,6))
        patch = np.full((8,16,3), 250, np.uint8)
        patch[:6,:10] = 17
        restored = restore_patch(patch, plan)
        self.assertEqual(restored.shape, (3,5,3))
        self.assertTrue((restored == 17).all())

if __name__ == '__main__': unittest.main()
