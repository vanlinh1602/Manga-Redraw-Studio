"""Source-coordinate crop, inference resizing/padding, and inverse mapping."""
from dataclasses import dataclass
import numpy as np
from PIL import Image
from core.image_core.compositor import _image, _mask

@dataclass(frozen=True)
class CropPlan:
    bbox_source: tuple[int, int, int, int]
    source_page_wh: tuple[int, int]
    source_crop_wh: tuple[int, int]
    content_wh: tuple[int, int]
    model_input_wh: tuple[int, int]
    pad_ltrb: tuple[int, int, int, int]
    context_px: int
    transform_version: int = 1


def make_crop_plan(mask, context=32, multiple=1, content_wh=None):
    if not isinstance(mask, np.ndarray) or mask.ndim != 2:
        raise ValueError('Invalid mask')
    allowed = _mask(mask, mask.shape)
    if not isinstance(context, int) or context < 0 or not isinstance(multiple, int) or multiple < 1:
        raise ValueError('Invalid crop parameters')
    ys, xs = np.nonzero(allowed)
    if len(xs) == 0: raise ValueError('Empty mask')
    height, width = mask.shape
    x0 = max(0, int(xs.min())-context); x1 = min(width, int(xs.max())+1+context)
    y0 = max(0, int(ys.min())-context); y1 = min(height, int(ys.max())+1+context)
    source_wh = (x1-x0, y1-y0)
    content_wh = source_wh if content_wh is None else tuple(content_wh)
    if len(content_wh) != 2 or any(type(v) is not int or v < 1 for v in content_wh):
        raise ValueError('Invalid content size')
    model_w = ((content_wh[0]+multiple-1)//multiple)*multiple
    model_h = ((content_wh[1]+multiple-1)//multiple)*multiple
    if max(model_w, model_h) > 100000 or model_w * model_h > 100000000:
        raise ValueError('Model input exceeds limit')
    return CropPlan((x0,y0,x1,y1), (width,height), source_wh, content_wh,
                    (model_w,model_h), (0,0,model_w-content_wh[0],model_h-content_wh[1]), context)


def prepare_crop(image, mask, plan):
    _image(image)
    height, width = image.shape[:2]
    allowed = _mask(mask, (height,width))
    if (width,height) != plan.source_page_wh: raise ValueError('Invalid page dimensions')
    x0,y0,x1,y1 = plan.bbox_source
    if not (0 <= x0 < x1 <= width and 0 <= y0 < y1 <= height): raise ValueError('Invalid crop')
    if int(allowed.sum()) != int(allowed[y0:y1,x0:x1].sum()): raise ValueError('Mask exceeds crop')
    rgb = np.ascontiguousarray(image[y0:y1,x0:x1,:3])
    crop_mask = np.ascontiguousarray(mask[y0:y1,x0:x1])
    if plan.content_wh != plan.source_crop_wh:
        rgb = np.array(Image.fromarray(rgb).resize(plan.content_wh, Image.Resampling.BILINEAR))
        crop_mask = np.array(Image.fromarray(crop_mask).resize(plan.content_wh, Image.Resampling.NEAREST))
    left,top,right,bottom = plan.pad_ltrb
    rgb = np.pad(rgb, ((top,bottom),(left,right),(0,0)), mode='edge')
    crop_mask = np.pad(crop_mask, ((top,bottom),(left,right)), mode='constant')
    if rgb.shape[:2] != (plan.model_input_wh[1],plan.model_input_wh[0]): raise ValueError('Invalid crop plan')
    return np.ascontiguousarray(rgb), np.ascontiguousarray(crop_mask)


def restore_patch(patch, plan):
    if not isinstance(patch,np.ndarray) or patch.dtype != np.uint8 or patch.shape != (plan.model_input_wh[1],plan.model_input_wh[0],3):
        raise ValueError('OUTPUT_INVALID')
    left,top,_,_ = plan.pad_ltrb
    content = patch[top:top+plan.content_wh[1], left:left+plan.content_wh[0]]
    if content.shape != (plan.content_wh[1],plan.content_wh[0],3): raise ValueError('Invalid crop plan')
    if plan.content_wh != plan.source_crop_wh:
        content = np.array(Image.fromarray(content).resize(plan.source_crop_wh, Image.Resampling.BILINEAR))
    return np.ascontiguousarray(content)
