"""OpenCV CPU crop primitive; caller owns asynchronous execution and approval."""
import cv2
from core.image_core.crop import make_crop_plan, prepare_crop, restore_patch


def clean_crop(image, approved_mask, context=32, radius=3):
    if radius <= 0:
        raise ValueError('Invalid parameters')
    plan = make_crop_plan(approved_mask, context=context)
    crop, mask = prepare_crop(image, approved_mask, plan)
    result = cv2.inpaint(crop, mask, radius, cv2.INPAINT_TELEA)
    return plan.bbox_source, restore_patch(result, plan)
