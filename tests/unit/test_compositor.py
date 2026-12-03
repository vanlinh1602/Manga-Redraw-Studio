import unittest
import numpy as np
from core.image_core.compositor import Patch, compose, verify_raw_lock

class CompositorTests(unittest.TestCase):
    def test_mask_limits_changes_and_preserves_alpha(self):
        original = np.arange(4*5*4, dtype=np.uint8).reshape(4,5,4)
        mask = np.zeros((4,5), dtype=np.uint8)
        mask[1,2] = 255
        patch = Patch('a', 0, (1,0,5,4), np.full((4,4,3), 200, dtype=np.uint8), mask)
        result, union = compose(original, [patch])
        self.assertTrue(np.array_equal(result[1,2,:3], [200,200,200]))
        self.assertTrue(np.array_equal(result[...,3], original[...,3]))
        self.assertEqual(np.count_nonzero(union), 1)
        verify_raw_lock(original, result, union)

    def test_overlap_order_and_outside_violation(self):
        original = np.zeros((2,2,3), dtype=np.uint8)
        mask = np.full((2,2), 255, dtype=np.uint8)
        a = Patch('a', 0, (0,0,2,2), np.full((2,2,3), 12, dtype=np.uint8), mask)
        b = Patch('b', 0, (0,0,2,2), np.full((2,2,3), 42, dtype=np.uint8), mask)
        result, _ = compose(original, [b,a])
        self.assertTrue((result == 42).all())
        with self.assertRaises(ValueError):
            verify_raw_lock(original, result, np.zeros((2,2), dtype=np.uint8))

    def test_invalid_mask_and_patch_are_rejected(self):
        original = np.zeros((2,2,3), dtype=np.uint8)
        with self.assertRaises(ValueError):
            compose(original, [Patch('a', 0, (0,0,2,2), original, np.ones((2,2), dtype=np.uint8))])
        with self.assertRaises(ValueError):
            compose(original, [Patch('a', 0, (0,0,2,2), original[:1], np.zeros((2,2), dtype=np.uint8))])

if __name__ == '__main__': unittest.main()
