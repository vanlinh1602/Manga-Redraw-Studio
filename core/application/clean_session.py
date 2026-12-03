"""Coordinate a single page's mask, CPU attempt and review lifecycle."""
from dataclasses import dataclass
from uuid import uuid4
import numpy as np
from core.image_core.compositor import Patch, _image, compose
from core.image_core.mask_state import MaskState

class StaleResult(ValueError):
    """A result belongs to a superseded attempt or mask revision."""

@dataclass(frozen=True)
class CleanRequest:
    attempt_id: str
    revision: int
    mask_hash: str
    image: np.ndarray
    mask: np.ndarray

class CleanSession:
    def __init__(self, image):
        _image(image)
        self._original = image.copy()
        self._mask = MaskState(image.shape[1], image.shape[0])
        self._attempt = None
        self._candidate = None
        self._result_approved = False

    @property
    def candidate(self):
        return self._candidate is not None and 'available' or None

    def _invalidate(self):
        self._attempt = None
        self._candidate = None
        self._result_approved = False

    def edit_mask(self, mask):
        self._mask.edit(mask)
        self._invalidate()

    def approve_mask(self):
        self._mask.approve_mask()
        self._invalidate()

    def start_clean(self):
        if self._mask.approved_hash is None:
            raise ValueError('MASK_NOT_APPROVED')
        self._invalidate()
        request = CleanRequest(str(uuid4()), self._mask.revision,
                               self._mask.approved_hash,
                               self._original.copy(), self._mask.mask)
        self._attempt = request
        return request

    def accept_clean(self, request, bbox, rgb):
        if (self._attempt is not request or request.revision != self._mask.revision
                or request.mask_hash != self._mask.approved_hash):
            raise StaleResult('STALE_REVISION')
        patch = Patch(request.attempt_id, 0, tuple(bbox), np.array(rgb, copy=True), self._mask.mask)
        compose(self._original, [patch])  # Validate shape, mask and crop before review.
        self._candidate = patch
        self._attempt = None
        self._result_approved = False

    def approve_result(self):
        if self._candidate is None:
            raise ValueError('No candidate')
        self._result_approved = True

    def approved_composition(self):
        if not self._result_approved or self._candidate is None:
            raise ValueError('Result not approved')
        return compose(self._original, [self._candidate])
