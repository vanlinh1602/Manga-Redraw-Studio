"""OpenCV CPU crop primitive; caller owns asynchronous execution and approval."""
import cv2
import numpy as np
from core.image_core.compositor import _image, _mask


def clean_crop(image, approved_mask, context=32, radius=3):
    _image(image)
    allowed = _mask(approved_mask, image.shape[:2])
    if not isinstance(context, int) or context < 0 or radius <= 0:
        raise ValueError('Invalid parameters')
    ys, xs = np.nonzero(allowed)
    if not len(xs):
        raise ValueError('Empty mask')
    height, width = image.shape[:2]
    x0, x1 = max(0, int(xs.min())-context), min(width, int(xs.max())+1+context)
    y0, y1 = max(0, int(ys.min())-context), min(height, int(ys.max())+1+context)
    crop = np.ascontiguousarray(image[y0:y1, x0:x1, :3])
    mask = np.ascontiguousarray(approved_mask[y0:y1, x0:x1])
    result = cv2.inpaint(crop, mask, radius, cv2.INPAINT_TELEA)
    if result.dtype != np.uint8 or result.shape != crop.shape:
        raise ValueError('OUTPUT_INVALID')
    return (x0, y0, x1, y1), result
