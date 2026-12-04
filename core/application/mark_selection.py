"""Describe and select groups derived from one immutable page mask snapshot."""
from dataclasses import dataclass
from hashlib import sha256

import numpy as np

from core.image_core.mask_partition import PARTITION_POLICY_VERSION, partition_mask


@dataclass(frozen=True)
class Mark:
    id: str
    bbox: tuple[int, int, int, int]
    mask: np.ndarray


class MarkSelection:
    """Stable group identities and exact selected-pixel masks, without UI state."""

    def __init__(self, mask):
        parts = partition_mask(mask)
        self._shape = mask.shape
        self.marks = tuple(
            Mark(sha256((f'{PARTITION_POLICY_VERSION}:{part.bbox}:').encode('ascii')
                        + part.mask.tobytes()).hexdigest(), part.bbox, part.mask)
            for part in parts
        )

    def mask_for(self, mark_ids):
        ids = tuple(mark_ids)
        known = {mark.id: mark for mark in self.marks}
        if not ids or len(set(ids)) != len(ids) or any(mark_id not in known for mark_id in ids):
            raise ValueError('INVALID_MARK_SELECTION')
        result = np.zeros(self._shape, dtype=np.uint8)
        for mark_id in ids:
            mark = known[mark_id]
            x0, y0, x1, y1 = mark.bbox
            np.maximum(result[y0:y1, x0:x1], mark.mask, out=result[y0:y1, x0:x1])
        return result
