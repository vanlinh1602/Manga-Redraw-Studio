"""In-memory mask revision and approval lifecycle; persistence is separate."""
from hashlib import sha256
import numpy as np
from core.image_core.compositor import _mask

class MaskState:
    def __init__(self, width, height):
        if width <= 0 or height <= 0:
            raise ValueError('Invalid dimensions')
        self._mask = np.zeros((height, width), dtype=np.uint8)
        self._undo = []
        self._redo = []
        self.revision = 0
        self.approved_hash = None
        self.candidate = None
        self.result_approved = False

    @property
    def mask(self):
        return self._mask.copy()

    def _change(self, mask):
        self._mask = mask.copy()
        self.revision += 1
        self.approved_hash = None
        self.candidate = None
        self.result_approved = False

    def edit(self, mask):
        _mask(mask, self._mask.shape)
        self._undo.append(self._mask.copy())
        self._redo.clear()
        self._change(mask)

    def undo(self):
        if self._undo:
            self._redo.append(self._mask.copy())
            self._change(self._undo.pop())

    def redo(self):
        if self._redo:
            self._undo.append(self._mask.copy())
            self._change(self._redo.pop())

    def approve_mask(self):
        self.approved_hash = sha256(self._mask.tobytes()).hexdigest()
        self.candidate = None
        self.result_approved = False

    def set_candidate(self, candidate):
        if self.approved_hash is None:
            raise ValueError('MASK_NOT_APPROVED')
        self.candidate = candidate
        self.result_approved = False

    def approve_result(self):
        if self.candidate is None:
            raise ValueError('No candidate')
        self.result_approved = True
