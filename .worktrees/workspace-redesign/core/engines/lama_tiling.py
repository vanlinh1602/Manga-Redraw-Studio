"""Deterministic overlapping inference on a padded original crop."""
import numpy as np


def infer_tiled(image, mask, runner, *, tile_size=1024, overlap=64, check_cancel=None):
    if (not isinstance(image, np.ndarray) or image.dtype != np.uint8 or image.ndim != 3
            or image.shape[2] != 3 or not isinstance(mask, np.ndarray)
            or mask.dtype != np.uint8 or mask.shape != image.shape[:2]
            or not np.all((mask == 0) | (mask == 255))
            or tile_size != 1024 or overlap != 64 or any(n % 8 for n in mask.shape)):
        raise ValueError('INPUT_INVALID: tile input')
    height, width = mask.shape
    if height < 1 or width < 1 or height * width > 100_000_000:
        raise ValueError('INPUT_INVALID: tile dimensions')
    total = np.zeros((height, width, 3), dtype=np.uint16)
    count = np.zeros((height, width), dtype=np.uint8)
    tiles = []
    stride = tile_size - overlap
    for y0 in range(0, max(1, height - overlap), stride):
        for x0 in range(0, max(1, width - overlap), stride):
            x1, y1 = min(width, x0 + tile_size), min(height, y0 + tile_size)
            tile_mask = mask[y0:y1, x0:x1]
            if not tile_mask.any():
                continue
            if check_cancel is not None:
                check_cancel()
            crop = np.array(image[y0:y1, x0:x1], copy=True, order='C')
            result = runner(crop, np.array(tile_mask, copy=True, order='C'))
            if not isinstance(result, np.ndarray) or result.dtype != np.uint8 or result.shape != crop.shape:
                raise ValueError('OUTPUT_INVALID: tile')
            total[y0:y1, x0:x1] += result
            count[y0:y1, x0:x1] += 1
            tiles.append({'bbox': [x0, y0, x1, y1]})
    if not tiles or np.any((mask == 255) & (count == 0)):
        raise ValueError('OUTPUT_INVALID: missing tile coverage')
    output = image.copy()
    covered = count != 0
    divisor = count[covered].astype(np.uint16)
    output[covered] = ((total[covered] + divisor[:, None] // 2) // divisor[:, None]).astype(np.uint8)
    return output, tiles
