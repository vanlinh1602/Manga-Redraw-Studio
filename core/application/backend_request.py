"""Immutable, canonical v1 backend request metadata; no model imports."""
from dataclasses import dataclass
from hashlib import sha256
import json
import math
from pathlib import PurePosixPath
import re


def _relative_temp(value):
    if not isinstance(value, str) or not value or '\\' in value or ':' in value:
        raise ValueError('INPUT_INVALID: invalid tool path')
    path = PurePosixPath(value)
    if path.is_absolute() or '..' in path.parts or not path.parts or path.parts[0] != 'temp':
        raise ValueError('INPUT_INVALID: invalid tool path')


def _hash(value):
    if not isinstance(value, str) or re.fullmatch('[0-9a-f]{64}', value) is None:
        raise ValueError('INPUT_INVALID: invalid hash')


def _positive_int(value):
    return type(value) is int and value > 0


def _crop(value):
    if not isinstance(value, dict):
        raise ValueError('INPUT_INVALID: invalid crop plan')
    try:
        bbox, source = value['bbox_source'], value['source_crop_wh']
        model, pad, scale = value['model_input_wh'], value['pad_ltrb'], value['scale_xy']
        if (len(bbox) != 4 or any(type(x) is not int or x < 0 for x in bbox)
                or bbox[0] >= bbox[2] or bbox[1] >= bbox[3]
                or len(source) != 2 or any(not _positive_int(x) for x in source)
                or list(source) != [bbox[2] - bbox[0], bbox[3] - bbox[1]]
                or len(model) != 2 or any(not _positive_int(x) for x in model)
                or len(pad) != 4 or any(type(x) is not int or x < 0 for x in pad)
                or pad[0] + pad[2] >= model[0] or pad[1] + pad[3] >= model[1]
                or len(scale) != 2 or any(type(x) not in (int, float) or not math.isfinite(x) or x <= 0 for x in scale)
                or type(value['context_px']) is not int or value['context_px'] < 0
                or not _positive_int(value['transform_version'])):
            raise ValueError('INPUT_INVALID: invalid crop plan')
    except (KeyError, TypeError):
        raise ValueError('INPUT_INVALID: invalid crop plan') from None


@dataclass(frozen=True)
class InpaintRequest:
    """Serialized snapshot prevents callers mutating nested request parameters."""
    canonical_json: str
    fingerprint: str

    @classmethod
    def create(cls, *, job_id, attempt_id, project_id, page_id, region_id,
               source_pixel_sha256, approved_mask_revision, approved_mask_sha256,
               crop_plan, crop_image_ref, inference_mask_ref, backend_id, model_id,
               model_sha256, workflow_id, workflow_sha256, preset_id, preset_version,
               resolved_parameters, seed, timeout_s, output_temp_dir):
        values = locals().copy()
        values.pop('cls')
        for name in ('job_id', 'attempt_id', 'project_id', 'page_id', 'region_id',
                     'backend_id', 'model_id', 'preset_id'):
            if not isinstance(values[name], str) or not values[name].strip():
                raise ValueError('INPUT_INVALID: missing identifier')
        for value in (source_pixel_sha256, approved_mask_sha256, model_sha256):
            _hash(value)
        if (workflow_id is None) != (workflow_sha256 is None):
            raise ValueError('INPUT_INVALID: incomplete workflow')
        if workflow_id is not None:
            if not isinstance(workflow_id, str) or not workflow_id.strip():
                raise ValueError('INPUT_INVALID: invalid workflow')
            _hash(workflow_sha256)
        if (not _positive_int(approved_mask_revision) or not _positive_int(preset_version)
                or type(timeout_s) not in (int, float) or not math.isfinite(timeout_s) or timeout_s <= 0
                or (seed is not None and type(seed) is not int)
                or not isinstance(resolved_parameters, dict)):
            raise ValueError('INPUT_INVALID: invalid request parameters')
        _crop(crop_plan)
        for path in (crop_image_ref, inference_mask_ref, output_temp_dir):
            _relative_temp(path)
        values['contract_version'] = 1
        try:
            encoded = json.dumps(values, sort_keys=True, separators=(',', ':'),
                                 ensure_ascii=False, allow_nan=False)
        except (ValueError, TypeError):
            raise ValueError('INPUT_INVALID: request is not serializable') from None
        return cls(encoded, sha256(encoded.encode('utf-8')).hexdigest())

    def snapshot(self):
        return json.loads(self.canonical_json)
