import unittest
import numpy as np
from core.engines.lama_tiling import infer_tiled


class LamaTilingTests(unittest.TestCase):
    def test_large_mask_uses_original_tiles_and_blends_overlap(self):
        image = np.zeros((16, 1104, 3), np.uint8)
        image[:, :, 0] = np.arange(1104, dtype=np.uint16) % 251
        mask = np.full((16, 1104), 255, np.uint8)
        calls = []
        def runner(crop, tile_mask):
            calls.append((crop.copy(), tile_mask.copy()))
            return np.full_like(crop, 40 if len(calls) == 1 else 120)
        output, tiles = infer_tiled(image, mask, runner)
        self.assertEqual(len(calls), 2)
        self.assertTrue(np.array_equal(calls[0][0], image[:, :1024]))
        self.assertTrue(np.array_equal(calls[1][0], image[:, 960:]))
        self.assertTrue(np.all(output[:, :960] == 40))
        self.assertTrue(np.all(output[:, 960:1024] == 80))
        self.assertTrue(np.all(output[:, 1024:] == 120))
        self.assertEqual(tiles[0]['bbox'], [0, 0, 1024, 16])
        self.assertEqual(tiles[1]['bbox'], [960, 0, 1104, 16])

    def test_empty_tiles_are_skipped_and_masked_pixels_have_coverage(self):
        image = np.full((16, 3000, 3), 17, np.uint8)
        mask = np.zeros((16, 3000), np.uint8); mask[4, 2990] = 255
        calls = []
        def runner(crop, tile_mask):
            calls.append(tile_mask.copy())
            return np.full_like(crop, 200)
        result, tiles = infer_tiled(image, mask, runner)
        self.assertEqual(len(calls), 1)
        self.assertEqual(len(tiles), 1)
        self.assertTrue(np.all(result[4,2990] == 200))

    def test_invalid_tile_output_is_rejected(self):
        image = np.zeros((8, 1032, 3), np.uint8)
        mask = np.full((8, 1032), 255, np.uint8)
        with self.assertRaisesRegex(ValueError, 'OUTPUT_INVALID'):
            infer_tiled(image, mask, lambda image, mask: np.zeros((1,1,3), np.uint8))

    def test_four_tile_intersection_is_deterministic(self):
        image = np.zeros((1032, 1032, 3), np.uint8)
        mask = np.full((1032, 1032), 255, np.uint8)
        def run_once():
            calls = []
            def runner(crop, tile_mask):
                calls.append(1)
                return np.full_like(crop, len(calls) * 40)
            return infer_tiled(image, mask, runner)
        first, tiles = run_once(); second, repeated = run_once()
        self.assertEqual([x['bbox'] for x in tiles], [[0,0,1024,1024], [960,0,1032,1024],
                                                     [0,960,1024,1032], [960,960,1032,1032]])
        self.assertEqual(tiles, repeated)
        self.assertTrue(np.array_equal(first, second))
        self.assertTrue(np.all(first[1000,1000] == 100))

    def test_empty_mask_rejected(self):
        image = np.zeros((8, 1032, 3), np.uint8)
        mask = np.zeros((8, 1032), np.uint8)
        with self.assertRaisesRegex(ValueError, 'OUTPUT_INVALID'):
            infer_tiled(image, mask, lambda image, mask: image)

    def test_mutating_backend_cannot_change_inputs_for_later_tiles(self):
        image = np.full((1104, 16, 3), 17, np.uint8)
        mask = np.full((1104, 16), 255, np.uint8)
        calls = []
        def runner(crop, tile_mask):
            calls.append((crop.copy(), tile_mask.copy()))
            crop[:] = 200; tile_mask[:] = 0
            return crop
        infer_tiled(image, mask, runner)
        self.assertEqual(len(calls), 2)
        self.assertTrue(np.all(calls[1][0] == 17))
        self.assertTrue(np.all(calls[1][1] == 255))
        self.assertTrue(np.all(image == 17))
        self.assertTrue(np.all(mask == 255))
