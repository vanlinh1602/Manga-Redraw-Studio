"""Prepare source-coordinate crops for an isolated LaMa inference runner."""
from core.image_core.crop import make_crop_plan, prepare_crop, restore_patch


def infer_crop(image, approved_mask, runner, context=32, multiple=8):
    plan = make_crop_plan(approved_mask, context=context, multiple=multiple)
    crop, mask = prepare_crop(image, approved_mask, plan)
    result = runner(crop, mask)
    return plan.bbox_source, restore_patch(result, plan)
