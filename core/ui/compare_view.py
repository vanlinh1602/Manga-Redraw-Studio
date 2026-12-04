"""Linked RAW and candidate preview using the existing image canvas."""

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QSplitter, QVBoxLayout, QWidget

from core.ui.canvas import MaskCanvas


class CompareView(QWidget):
    """Host the existing canvas alongside a read-only original canvas.

    ``pixels`` must be an actual candidate preview from the application
    service, in the page's canonical size and channel format. Call
    ``take_primary()`` before deleting this widget when the caller wants to
    keep using the primary canvas in its ordinary layout.
    """

    def __init__(self, primary, page, pixels, parent=None):
        super().__init__(parent)
        if primary.page is not page:
            raise ValueError('Comparison canvas belongs to a different page')
        original = page.store.baseline_for_region(page.region)
        if not isinstance(pixels, np.ndarray) or pixels.dtype != np.uint8 or pixels.shape != original.shape:
            raise ValueError('Candidate preview does not match the original image')
        self.primary = primary
        self._primary_was_read_only = primary.read_only
        primary.set_read_only(True)
        self.raw = MaskCanvas(page)
        self.raw.show_original()
        self._syncing = False
        self._connections = []

        container = QVBoxLayout(self)
        container.setContentsMargins(0, 0, 0, 0)
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        container.addWidget(self.splitter)
        for title, view in [('RAW gốc', self.raw), ('Kết quả', self.primary)]:
            pane = QWidget()
            layout = QVBoxLayout(pane)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(0)
            label = QLabel(title)
            label.setObjectName('muted')
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(label)
            layout.addWidget(view, 1)
            self.splitter.addWidget(pane)
        self.splitter.setSizes([1, 1])

        self.primary.show_result(pixels)
        self.raw.set_zoom(self.primary.transform().m11())
        for source, target in ((self.raw, self.primary), (self.primary, self.raw)):
            self._connect(source.zoomChanged, lambda value, src=source, dst=target: self._sync_zoom(src, dst, value))
            for getter in ('horizontalScrollBar', 'verticalScrollBar'):
                left, right = getattr(source, getter)(), getattr(target, getter)()
                self._connect(left.valueChanged, lambda value, dst=right: self._sync_scroll(dst, value))
        self._sync_scroll(self.raw.horizontalScrollBar(), self.primary.horizontalScrollBar().value())
        self._sync_scroll(self.raw.verticalScrollBar(), self.primary.verticalScrollBar().value())

    def _connect(self, signal, callback):
        signal.connect(callback)
        self._connections.append((signal, callback))

    def _sync_scroll(self, destination, value):
        if self._syncing:
            return
        self._syncing = True
        try:
            destination.setValue(value)
        finally:
            self._syncing = False

    def _sync_zoom(self, source, destination, value):
        if self._syncing:
            return
        self._syncing = True
        try:
            destination.set_zoom(value)
            destination.horizontalScrollBar().setValue(source.horizontalScrollBar().value())
            destination.verticalScrollBar().setValue(source.verticalScrollBar().value())
        finally:
            self._syncing = False

    def take_primary(self):
        """Detach and return the original canvas; disconnect every linked signal."""
        if self.primary is None:
            raise RuntimeError('Primary canvas already detached')
        for signal, callback in self._connections:
            signal.disconnect(callback)
        self._connections.clear()
        primary, self.primary = self.primary, None
        primary.set_read_only(self._primary_was_read_only)
        primary.setParent(None)
        return primary
