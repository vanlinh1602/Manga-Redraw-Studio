"""Original-coordinate mask canvas for the experimental desktop workspace."""
import numpy as np
from PySide6.QtCore import Qt, Signal, QRectF
from PySide6.QtGui import QImage, QPixmap, QPainter, QTransform, QPen, QColor, QPainterPath
from PySide6.QtWidgets import QGraphicsScene, QGraphicsView

class MaskCanvas(QGraphicsView):
    changed = Signal()
    coordinateChanged = Signal(int, int)
    zoomChanged = Signal(float)
    problem = Signal(str)

    def __init__(self, page):
        super().__init__()
        self.page = page
        self._tool = 'brush'
        self.brush_size = 1
        self._points = []
        self._polygon = []
        self._panning = False
        self._pan_pos = None
        self._space_pan = False
        self._raw_view = False
        self._read_only = False
        self._view_mode = 'edit'
        self._mask_visible = True
        self._hidden_marks = ()
        self._result_pixels = None
        self._edit_pixels = None
        self.setScene(QGraphicsScene(self))
        self.setMouseTracking(True)
        self.viewport().setMouseTracking(True)
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        original = page.store.baseline_for_region(page.region)
        original = np.ascontiguousarray(original)
        self._original_pixels = original
        h,w,c = original.shape
        fmt = QImage.Format.Format_RGBA8888 if c == 4 else QImage.Format.Format_RGB888
        image = QImage(original.data, w, h, original.strides[0], fmt).copy()
        self._original_image = image
        self._base = self.scene().addPixmap(QPixmap.fromImage(image))
        self._overlay = self.scene().addPixmap(QPixmap())
        self._overlay.setOpacity(0.45)
        pen = QPen(QColor('#ffffff')); pen.setStyle(Qt.PenStyle.DashLine); pen.setCosmetic(True)
        self._selection_preview = self.scene().addRect(QRectF(), pen)
        self._selection_preview.setZValue(10)
        self._selection_preview.hide()
        self._path_preview = self.scene().addPath(QPainterPath(), pen)
        self._path_preview.setZValue(10)
        self._path_preview.hide()
        self.scene().setSceneRect(0,0,w,h)
        self._refresh()

    def show_original(self):
        self._base.setPixmap(QPixmap.fromImage(self._original_image))
        self._overlay.setVisible(False)
        self._raw_view = True
        self._view_mode = 'raw'
        self._clear_preview()

    def show_edit(self):
        if self._edit_pixels is None:
            self._base.setPixmap(QPixmap.fromImage(self._original_image))
        else:
            self._set_base_pixels(self._edit_pixels)
        self._view_mode = 'edit'
        self._overlay.setVisible(self._mask_visible)
        self._raw_view = False

    @property
    def tool(self):
        return self._tool

    @tool.setter
    def tool(self, value):
        if value != self._tool:
            self._clear_preview()
        self._tool = value

    def _clear_preview(self):
        self._points = []
        self._polygon = []
        self._selection_preview.hide()
        self._path_preview.hide()
        self._path_preview.setPath(QPainterPath())

    def set_hidden_marks(self, marks):
        """Filter the display only; never alter the page mask or exported candidate."""
        marks = tuple(marks)
        if tuple(mark.id for mark in marks) == tuple(mark.id for mark in self._hidden_marks):
            return
        self._hidden_marks = marks
        self._refresh()
        if self._view_mode == 'result' and self._result_pixels is not None:
            self._show_result_pixels()
        elif self._view_mode == 'edit' and self._edit_pixels is not None:
            self._set_base_pixels(self._edit_pixels)

    def set_edit_pixels(self, pixels):
        self._edit_pixels = None if pixels is None else np.ascontiguousarray(pixels).copy()
        if self._view_mode == 'edit':
            self.show_edit()

    def set_mask_visible(self, visible):
        """Change preview visibility without modifying mask or current view mode."""
        self._mask_visible = bool(visible)
        self._overlay.setVisible(self._mask_visible and self._view_mode == 'edit')

    @property
    def read_only(self):
        return self._read_only

    def set_read_only(self, read_only):
        """Lock edit commands while preserving pan and zoom for comparisons."""
        self._read_only = bool(read_only)
        if self._read_only:
            self._clear_preview()

    def set_mask_opacity(self, opacity):
        """Set preview opacity in [0, 1], independently of export alpha."""
        opacity = float(opacity)
        if not 0.0 <= opacity <= 1.0:
            raise ValueError('Mask opacity must be between 0 and 1')
        self._overlay.setOpacity(opacity)

    def show_result(self, pixels):
        self._clear_preview()
        self._result_pixels = np.ascontiguousarray(pixels).copy()
        self._show_result_pixels()
        self._overlay.setVisible(False)
        self._raw_view = False
        self._view_mode = 'result'

    def _show_result_pixels(self):
        self._set_base_pixels(self._result_pixels)

    def _set_base_pixels(self, source):
        pixels = source.copy() if self._hidden_marks else source
        for mark in self._hidden_marks:
            x0, y0, x1, y1 = mark.bbox
            selected = mark.mask != 0
            pixels[y0:y1, x0:x1][selected] = self._original_pixels[y0:y1, x0:x1][selected]
        h,w,c = pixels.shape
        fmt = QImage.Format.Format_RGBA8888 if c == 4 else QImage.Format.Format_RGB888
        image = QImage(pixels.data,w,h,pixels.strides[0],fmt).copy()
        self._base.setPixmap(QPixmap.fromImage(image))

    def set_zoom(self, factor):
        self.setTransform(QTransform().scale(factor, factor))
        self.zoomChanged.emit(factor)

    def fit_width(self):
        self.set_zoom(self.viewport().width() / self.scene().width())

    def _refresh(self):
        mask = self.page.editor.mask
        h,w = mask.shape
        rgba = np.empty((h,w,4), dtype=np.uint8)
        rgba[...,0] = 255
        rgba[...,1] = 113
        rgba[...,2] = 132
        # Editor masks are already binary uint8 (0/255); avoid a full-page
        # temporary array on every stroke, especially for long pages.
        rgba[...,3] = mask
        for mark in self._hidden_marks:
            x0, y0, x1, y1 = mark.bbox
            rgba[y0:y1, x0:x1, 3][mark.mask != 0] = 0
        image = QImage(rgba.data, w, h, rgba.strides[0], QImage.Format.Format_RGBA8888).copy()
        self._overlay.setPixmap(QPixmap.fromImage(image))

    def _point(self, event):
        p = self.mapToScene(event.position().toPoint())
        return int(p.x() // 1), int(p.y() // 1)

    def _commit(self, revert=None):
        self.show_edit()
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
        if event.button() == Qt.MouseButton.MiddleButton or ((self._space_pan or self.tool == 'hand') and event.button() == Qt.MouseButton.LeftButton):
            self._panning = True
            self._pan_pos = event.position().toPoint()
            return
        if self.tool == 'zoom' and event.button() == Qt.MouseButton.LeftButton:
            self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
            multiplier = 1 / 1.2 if event.modifiers() & Qt.KeyboardModifier.AltModifier else 1.2
            self.set_zoom(max(0.05, min(16.0, self.transform().m11() * multiplier)))
            return
        if self._raw_view or self._read_only:
            return
        if self.tool == 'polygon' and event.button() == Qt.MouseButton.RightButton:
            if len(self._polygon) >= 3:
                self.page.editor.polygon(self._polygon)
                self._clear_preview()
                self._commit()
            return
        if event.button() == Qt.MouseButton.LeftButton and self.tool in ('brush', 'eraser', 'rectangle', 'polygon'):
            point = self._point(event)
            if self.tool == 'polygon':
                self._polygon.append(point)
                self._update_polygon_preview(point)
            else:
                self._points = [point]
                if self.tool in ('brush', 'eraser'):
                    pen = QPen(QColor('#ff7184') if self.tool == 'brush' else QColor('#ffffff'))
                    pen.setWidthF(max(1, self.brush_size)); pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
                    self._path_preview.setPen(pen)
                    path = QPainterPath(); path.moveTo(*point); path.lineTo(point[0] + 0.01, point[1])
                    self._path_preview.setPath(path); self._path_preview.show()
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
            path = self._path_preview.path(); path.lineTo(x, y); self._path_preview.setPath(path)
            return
        if self._points and self.tool == 'rectangle':
            start = self._points[0]
            self._selection_preview.setRect(QRectF(start[0], start[1], x - start[0], y - start[1]).normalized())
            self._selection_preview.show()
            return
        if self._polygon and self.tool == 'polygon':
            self._update_polygon_preview((x, y))
            return
        super().mouseMoveEvent(event)

    def _update_polygon_preview(self, point):
        path = QPainterPath(); path.moveTo(*self._polygon[0])
        for vertex in self._polygon[1:]:
            path.lineTo(*vertex)
        path.lineTo(*point)
        pen = QPen(QColor('#ffffff')); pen.setStyle(Qt.PenStyle.DashLine); pen.setCosmetic(True)
        self._path_preview.setPen(pen); self._path_preview.setPath(path); self._path_preview.show()

    def mouseReleaseEvent(self, event):
        if event.button() in (Qt.MouseButton.MiddleButton, Qt.MouseButton.LeftButton) and self._panning:
            self._panning = False
            return
        if event.button() == Qt.MouseButton.LeftButton and self._points:
            self._selection_preview.hide()
            end = self._point(event)
            if self.tool in ('brush','eraser'):
                self._points.append(end)
                self.page.editor.stroke(self._points, self.brush_size, self.tool == 'eraser')
            elif self.tool == 'rectangle':
                start = self._points[0]
                self.page.editor.rectangle((min(start[0],end[0]),min(start[1],end[1])), (max(start[0],end[0])+1,max(start[1],end[1])+1))
            self._clear_preview()
            self._commit()
            return
        super().mouseReleaseEvent(event)

    def wheelEvent(self, event):
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            delta = event.angleDelta().y()
            if delta:
                self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
                self.set_zoom(max(0.05, min(16.0, self.transform().m11() * (1.2 ** (delta / 120)))))
            event.accept()
        else:
            super().wheelEvent(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape and (self._points or self._polygon):
            self._clear_preview()
            event.accept()
            return
        if event.key() == Qt.Key.Key_Space and not event.isAutoRepeat():
            self._space_pan = True
            self.setCursor(Qt.CursorShape.OpenHandCursor)
            event.accept()
            return
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event):
        if event.key() == Qt.Key.Key_Space and not event.isAutoRepeat():
            self._space_pan = False
            self._panning = False
            self.unsetCursor()
            event.accept()
            return
        super().keyReleaseEvent(event)

    def focusOutEvent(self, event):
        self._space_pan = False
        self._panning = False
        self.unsetCursor()
        super().focusOutEvent(event)

    def undo(self):
        if not self._raw_view and not self._read_only and self.page.editor.undo():
            self._commit(self.page.editor.redo)

    def redo(self):
        if not self._raw_view and not self._read_only and self.page.editor.redo():
            self._commit(self.page.editor.undo)

    def grow(self, radius):
        if self._raw_view or self._read_only:
            return
        self.page.editor.grow(radius)
        self._commit()
