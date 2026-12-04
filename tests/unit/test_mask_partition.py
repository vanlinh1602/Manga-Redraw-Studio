import unittest

import numpy as np

from core.image_core.mask_partition import partition_mask


class MaskPartitionTests(unittest.TestCase):
    def assert_partition(self, original, parts):
        union = np.zeros_like(original)
        for part in parts:
            x0, y0, x1, y1 = part.bbox
            self.assertTrue(0 <= x0 < x1 <= original.shape[1])
            self.assertTrue(0 <= y0 < y1 <= original.shape[0])
            self.assertEqual(part.mask.shape, (y1 - y0, x1 - x0))
            self.assertEqual(part.mask.dtype, np.uint8)
            view = union[y0:y1, x0:x1]
            self.assertFalse(np.any((view != 0) & (part.mask != 0)))
            np.maximum(view, part.mask, out=view)
        np.testing.assert_array_equal(union, original)

    def test_empty_single_pixel_and_edges(self):
        mask = np.zeros((100, 100), dtype=np.uint8)
        self.assertEqual(partition_mask(mask), ())
        mask[0, 0] = 255
        mask[-1, -1] = 255
        parts = partition_mask(mask)
        self.assertEqual([part.bbox for part in parts], [(0, 0, 1, 1), (99, 99, 100, 100)])
        self.assert_partition(mask, parts)

    def test_nearby_components_group_without_expanding_mask(self):
        mask = np.zeros((100, 100), dtype=np.uint8)
        mask[2, 2] = 255
        mask[2, 19] = 255  # 16 empty pixels between foreground pixels.
        mask[50, 50] = 255
        mask[50, 68] = 255  # 17 empty pixels: not grouped.
        parts = partition_mask(mask)
        self.assertEqual([part.bbox for part in parts], [(2, 2, 20, 3), (50, 50, 51, 51), (68, 50, 69, 51)])
        self.assert_partition(mask, parts)

    def test_grouping_transitive_and_diagonal(self):
        mask = np.zeros((70, 70), dtype=np.uint8)
        mask[1, 1] = mask[18, 18] = mask[35, 35] = 255
        parts = partition_mask(mask)
        self.assertEqual(len(parts), 1)
        self.assertEqual(parts[0].bbox, (1, 1, 36, 36))
        self.assert_partition(mask, parts)

    def test_holes_and_nested_components_remain_disjoint(self):
        mask = np.zeros((100, 100), dtype=np.uint8)
        mask[5:95, 5] = mask[5:95, 94] = 255
        mask[5, 5:95] = mask[94, 5:95] = 255
        mask[50, 50] = 255
        parts = partition_mask(mask)
        self.assertEqual([p.bbox for p in parts], [(5, 5, 95, 95), (50, 50, 51, 51)])
        self.assertEqual(parts[0].mask[45, 45], 0)
        self.assert_partition(mask, parts)

    def test_dense_mask_preserves_every_pixel(self):
        mask = np.full((257, 137), 255, dtype=np.uint8)
        parts = partition_mask(mask)
        self.assertEqual(len(parts), 1)
        self.assertEqual(parts[0].bbox, (0, 0, 137, 257))
        self.assert_partition(mask, parts)

    def test_deterministic_and_input_unchanged(self):
        rng = np.random.default_rng(14)
        mask = np.zeros((200, 200), dtype=np.uint8)
        for y, x in rng.integers(0, 200, (30, 2)):
            mask[y, x] = 255
        original = mask.copy()
        first, second = partition_mask(mask), partition_mask(mask.copy())
        self.assertEqual([p.bbox for p in first], [p.bbox for p in second])
        for left, right in zip(first, second):
            np.testing.assert_array_equal(left.mask, right.mask)
        np.testing.assert_array_equal(mask, original)
        self.assert_partition(mask, first)

    def test_rejects_nonbinary_and_wrong_shapes(self):
        for mask in (np.array([[1]], dtype=np.uint8), np.zeros((2, 2), np.float32),
                     np.zeros((2, 2, 1), np.uint8), np.zeros((0, 2), np.uint8), [[0]]):
            with self.subTest(mask=type(mask)):
                with self.assertRaises(ValueError):
                    partition_mask(mask)


if __name__ == '__main__':
    unittest.main()
