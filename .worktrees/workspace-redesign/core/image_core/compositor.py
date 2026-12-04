"""Pixel-limited composition on the canonical, unmodified baseline."""
from dataclasses import dataclass
import numpy as np

@dataclass(frozen=True)
class Patch:
    id: str
    order_index: int
    bbox: tuple[int, int, int, int]
    rgb: np.ndarray
    approved_mask: np.ndarray


def _image(image):
    if not isinstance(image, np.ndarray) or image.dtype != np.uint8 or image.ndim != 3 or image.shape[2] not in (3, 4) or not image.shape[0] or not image.shape[1]:
        raise ValueError('Invalid canonical image')


def _mask(mask, shape):
    if not isinstance(mask, np.ndarray) or mask.dtype != np.uint8 or mask.shape != shape or not np.isin(mask, (0, 255)).all():
        raise ValueError('Invalid approved mask')
    return mask == 255


def verify_raw_lock(original, result, union):
    _image(original)
    if not isinstance(result, np.ndarray) or result.dtype != np.uint8 or result.shape != original.shape:
        raise ValueError('RAW_LOCK_VIOLATION: dimensions or mode')
    allowed = _mask(union, original.shape[:2])
    if np.any(np.any(original != result, axis=2) & ~allowed):
        raise ValueError('RAW_LOCK_VIOLATION: outside approved mask')
    if original.shape[2] == 4 and not np.array_equal(original[..., 3], result[..., 3]):
        raise ValueError('RAW_LOCK_VIOLATION: alpha')


def compose(original, patches):
    _image(original)
    height, width = original.shape[:2]
    result = original.copy()
    union = np.zeros((height, width), dtype=np.uint8)
    for patch in sorted(patches, key=lambda p: (p.order_index, p.id)):
        x0, y0, x1, y1 = patch.bbox
        if not (0 <= x0 < x1 <= width and 0 <= y0 < y1 <= height):
            raise ValueError('Invalid crop bounds')
        if not isinstance(patch.rgb, np.ndarray) or patch.rgb.dtype != np.uint8 or patch.rgb.shape != (y1-y0, x1-x0, 3):
            raise ValueError('Invalid patch shape or mode')
        allowed = _mask(patch.approved_mask, (height, width))
        crop_mask = allowed[y0:y1, x0:x1]
        if np.count_nonzero(allowed) != np.count_nonzero(crop_mask):
            raise ValueError('Approved mask extends beyond crop')
        result[y0:y1, x0:x1, :3][crop_mask] = patch.rgb[crop_mask]
        union[allowed] = 255
    verify_raw_lock(original, result, union)
    return result, union
