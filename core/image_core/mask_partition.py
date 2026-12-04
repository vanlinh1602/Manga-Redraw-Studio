"""Derive deterministic processing regions from a binary approved mask.

Grouping is a crop-planning operation only; it never dilates write authority.
"""
from dataclasses import dataclass

import cv2
import numpy as np


PARTITION_POLICY_VERSION = 1
GROUP_GAP_PX = 16


@dataclass(frozen=True)
class MaskPart:
    """Original-coordinate half-open bounding box and its binary local mask."""
    bbox: tuple[int, int, int, int]
    mask: np.ndarray


def partition_mask(mask: np.ndarray, gap: int = GROUP_GAP_PX) -> tuple[MaskPart, ...]:
    """Group connected marks separated by at most ``gap`` blank pixels.

    Version 1 expands marks by ``gap / 2`` in the Chebyshev metric solely
    to label 8-connected groups. For even ``gap``, marks with nearest pixel
    Chebyshev distance <= ``gap + 1`` group, including transitively. The
    returned parts contain only original 255 pixels, never the expanded area.
    Their local rectangles can overlap but their foreground pixels cannot.
    """
    if (not isinstance(mask, np.ndarray) or mask.dtype != np.uint8 or mask.ndim != 2
            or not mask.shape[0] or not mask.shape[1] or not np.isin(mask, (0, 255)).all()):
        raise ValueError('Invalid binary mask')
    if type(gap) is not int or gap < 0 or gap % 2:
        raise ValueError('Gap must be a non-negative even integer')
    if not mask.any():
        return ()

    radius = gap // 2
    expanded = cv2.dilate(mask, np.ones((2 * radius + 1, 2 * radius + 1), dtype=np.uint8))
    count, labels, stats, _ = cv2.connectedComponentsWithStats(expanded, connectivity=8)
    parts = []
    for label in range(1, count):
        x, y, width, height = (int(v) for v in stats[label, :4])
        original = mask[y:y + height, x:x + width]
        group = (labels[y:y + height, x:x + width] == label) & (original == 255)
        occupied_rows = np.flatnonzero(group.any(axis=1))
        occupied_cols = np.flatnonzero(group.any(axis=0))
        if not occupied_rows.size:
            raise RuntimeError('Expanded component has no source mask pixels')
        local_x0, local_y0 = int(occupied_cols[0]), int(occupied_rows[0])
        local_x1, local_y1 = int(occupied_cols[-1]) + 1, int(occupied_rows[-1]) + 1
        local_mask = np.where(group[local_y0:local_y1, local_x0:local_x1], 255, 0).astype(np.uint8)
        local_mask.setflags(write=False)
        parts.append(MaskPart((x + local_x0, y + local_y0, x + local_x1, y + local_y1), local_mask))
    return tuple(sorted(parts, key=lambda part: (part.bbox[1], part.bbox[0], part.bbox[3], part.bbox[2])))
