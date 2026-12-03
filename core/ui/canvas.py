"""Original-coordinate mask canvas for the experimental desktop workspace."""
import numpy as np
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QImage, QPixmap, QPainter, QTransform
from PySide6.QtWidgets import QGraphicsScene, QGraphicsView

class MaskCanvas(QGraphicsView):
    changed = Signal()
    coordinateChanged = Signal(int, int)
    zoomChanged = Signal(float)
    problem = Signal(str)

    def __init__(self, page):
        super().__init__()
        self.page = page
        self.tool = 'brush'
        self.brush_size = 1
        self._points = []
        self._polygon = []
        self._panning = False
        self._pan_pos = None
        self.setScene(QGraphicsScene(self))
        self.setMouseTracking(True)
        self.viewport().setMouseTracking(True)
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        original = page.store.baseline_for_region(page.region)
        original = np.ascontiguousarray(original)
        h,w,c = original.shape
        fmt = QImage.Format.Format_RGBA8888 if c == 4 else QImage.Format.Format_RGB888
        image = QImage(original.data, w, h, original.strides[0], fmt).copy()
        self._original_image = image
        self._base = self.scene().addPixmap(QPixmap.fromImage(image))
        self._overlay = self.scene().addPixmap(QPixmap())
        self.scene().setSceneRect(0,0,w,h)
        self._refresh()

    def show_original(self):
        self._base.setPixmap(QPixmap.fromImage(self._original_image))
        self._overlay.setVisible(True)

    def show_result(self, pixels):
        pixels = np.ascontiguousarray(pixels)
        h,w,c = pixels.shape
        fmt = QImage.Format.Format_RGBA8888 if c == 4 else QImage.Format.Format_RGB888
        image = QImage(pixels.data,w,h,pixels.strides[0],fmt).copy()
        self._base.setPixmap(QPixmap.fromImage(image))
        self._overlay.setVisible(False)

    def set_zoom(self, factor):
        self.setTransform(QTransform().scale(factor, factor))
        self.zoomChanged.emit(factor)

    def _refresh(self):
        mask = self.page.editor.mask
        h,w = mask.shape
        rgba = np.zeros((h,w,4), dtype=np.uint8)
        rgba[...,0] = 255
        rgba[...,3] = np.where(mask, 105, 0).astype(np.uint8)
        image = QImage(rgba.data, w, h, rgba.strides[0], QImage.Format.Format_RGBA8888).copy()
        self._overlay.setPixmap(QPixmap.fromImage(image))

    def _point(self, event):
        p = self.mapToScene(event.position().toPoint())
        return int(p.x() // 1), int(p.y() // 1)

    def _commit(self, revert=None):
        self.show_original()
        try:
            self.page.save_edit()
        except Exception as exc:
            (revert or self.page.editor.undo)()
            self._refresh()
            self.problem.emit(str(exc))
            return
        self._refresh()
        self.changed.emit()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.MiddleButton:
            self._panning = True
            self._pan_pos = event.position().toPoint()
            return
        if self.tool == 'polygon' and event.button() == Qt.MouseButton.RightButton:
            if len(self._polygon) >= 3:
                self.page.editor.polygon(self._polygon)
                self._polygon = []
                self._commit()
            return
        if event.button() == Qt.MouseButton.LeftButton:
            point = self._point(event)
            if self.tool == 'polygon':
                self._polygon.append(point)
            else:
                self._points = [point]
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        x,y = self._point(event)
        if 0 <= x < self.scene().width() and 0 <= y < self.scene().height():
            self.coordinateChanged.emit(x,y)
        if self._panning:
            pos = event.position().toPoint()
            delta = pos - self._pan_pos
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value()-delta.x())
            self.verticalScrollBar().setValue(self.verticalScrollBar().value()-delta.y())
            self._pan_pos = pos
            return
        if self._points and self.tool in ('brush','eraser'):
            self._points.append(self._point(event))
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.MiddleButton and self._panning:
            self._panning = False
            return
        if event.button() == Qt.MouseButton.LeftButton and self._points:
            end = self._point(event)
            if self.tool in ('brush','eraser'):
                self._points.append(end)
                self.page.editor.stroke(self._points, self.brush_size, self.tool == 'eraser')
            elif self.tool == 'rectangle':
                start = self._points[0]
                self.page.editor.rectangle((min(start[0],end[0]),min(start[1],end[1])), (max(start[0],end[0])+1,max(start[1],end[1])+1))
            self._points = []
            self._commit()
            return
        super().mouseReleaseEvent(event)

    def wheelEvent(self, event):
        levels = (0.25, 1.0, 4.0)
        current = min(range(len(levels)), key=lambda i: abs(levels[i]-self.transform().m11()))
        step = 1 if event.angleDelta().y() > 0 else -1
        self.set_zoom(levels[max(0, min(len(levels)-1, current+step))])
        event.accept()

    def undo(self):
        if self.page.editor.undo():
            self._commit(self.page.editor.redo)

    def redo(self):
        if self.page.editor.redo():
            self._commit(self.page.editor.undo)

    def grow(self, radius):
        self.page.editor.grow(radius)
        self._commit()
