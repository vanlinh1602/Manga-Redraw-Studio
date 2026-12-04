"""Compact editor chrome, with no dependency on workspace or backend state.

The SVG paths are supplied by :mod:`core.ui.icons`; their Lucide provenance
has not been established.  Callers connect the controls to application state.
"""
from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (
    QButtonGroup, QFrame, QHBoxLayout, QLabel, QSizePolicy, QSlider,
    QToolButton, QVBoxLayout, QWidget,
)

from core.ui.icons import icon


def _layout(widget, margins=(12, 0, 12, 0), spacing=5):
    layout = QHBoxLayout(widget)
    layout.setContentsMargins(*margins)
    layout.setSpacing(spacing)
    return layout


def _label(text, name=None):
    label = QLabel(text)
    if name:
        label.setObjectName(name)
    return label


def _separator(vertical=True):
    line = QFrame()
    line.setObjectName('chromeSeparator')
    if vertical:
        line.setFixedSize(1, 24)
    else:
        line.setFixedSize(30, 1)
    return line


def _button(glyph, label, shortcut='', *, checkable=False, enabled=True,
            reason='', primary=False):
    button = QToolButton()
    button.setObjectName('chromePrimary' if primary else 'chromeButton')
    button.setIcon(icon(glyph, '#17200f' if primary else '#e6e7e9'))
    button.setIconSize(QSize(19, 19))
    button.setFixedSize(36, 34)
    button.setProperty('iconName', glyph)
    button.setAccessibleName(label)
    tip = f'{label} ({shortcut})' if shortcut else label
    if reason:
        tip += f' — {reason}'
    button.setToolTip(tip)
    button.setStatusTip(tip)
    button.setCheckable(checkable)
    button.setEnabled(enabled)
    return button


class TitleBar(QWidget):
    """Product mark and project identity; settings is unavailable for now."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('titleBar')
        self.setFixedHeight(44)
        layout = _layout(self, spacing=9)
        mark = _label('')
        mark.setObjectName('brandMark')
        mark.setFixedSize(24, 24)
        mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        mark.setPixmap(icon('logo', '#182314').pixmap(16, 16))
        layout.addWidget(mark)
        brand = _label('Manga Redraw Studio', 'brandName')
        layout.addWidget(brand)
        layout.addStretch()
        self.project_label = _label('Dự án hiện tại', 'chromeMuted')
        layout.addWidget(self.project_label)
        layout.addStretch()
        self.buttons = {'settings': _button('settings', 'Cài đặt', enabled=False,
                                            reason='Chưa hỗ trợ')}
        layout.addWidget(self.buttons['settings'])


class OptionsBar(QWidget):
    """Top actions and actual mask display/edit options."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('optionsBar')
        self.setFixedHeight(48)
        layout = _layout(self, spacing=5)
        definitions = [
            ('open', 'folder', 'Mở ảnh / thư mục', 'Ctrl+O', True, ''),
            ('save', 'save', 'Lưu dự án', 'Ctrl+S', False, 'Chưa hỗ trợ mở lại dự án'),
            ('undo', 'undo', 'Hoàn tác', 'Ctrl+Z', True, ''),
            ('redo', 'redo', 'Làm lại', 'Ctrl+Shift+Z', True, ''),
        ]
        self.buttons = {}
        for idx, (name, glyph, label, key, enabled, reason) in enumerate(definitions):
            if idx == 2:
                layout.addWidget(_separator())
            button = _button(glyph, label, key, enabled=enabled, reason=reason)
            self.buttons[name] = button
            layout.addWidget(button)
        layout.addStretch(1)
        self.tool_label = _label('Cọ mask', 'chromeMuted')
        layout.addWidget(self.tool_label)
        layout.addWidget(_separator())
        self.size_label = _label('Kích thước', 'chromeMuted')
        layout.addWidget(self.size_label)
        self.brush_slider = QSlider(Qt.Orientation.Horizontal)
        self.brush_slider.setRange(1, 200)
        self.brush_slider.setValue(1)
        self.brush_slider.setFixedWidth(88)
        self.brush_slider.setToolTip('Kích thước cọ theo pixel ảnh gốc')
        self.brush_slider.setAccessibleName('Kích thước cọ theo pixel ảnh gốc')
        layout.addWidget(self.brush_slider)
        self.brush_value = _label('1 px', 'chromeMuted')
        self.brush_value.setMinimumWidth(38)
        self.brush_slider.valueChanged.connect(lambda v: self.brush_value.setText(f'{v} px'))
        layout.addWidget(self.brush_value)
        layout.addWidget(_separator())
        self.mask_label = _label('Mask', 'chromeMuted')
        layout.addWidget(self.mask_label)
        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(10, 85)
        self.opacity_slider.setValue(45)
        self.opacity_slider.setFixedWidth(65)
        self.opacity_slider.setToolTip('Độ mờ lớp hiển thị mask; không thay đổi quyền ghi')
        self.opacity_slider.setAccessibleName('Độ mờ hiển thị mask')
        layout.addWidget(self.opacity_slider)
        self.opacity_value = _label('45%', 'chromeMuted')
        self.opacity_value.setMinimumWidth(30)
        self.opacity_slider.valueChanged.connect(lambda v: self.opacity_value.setText(f'{v}%'))
        layout.addWidget(self.opacity_value)
        layout.addStretch(1)
        for name, glyph, label, key, enabled, reason, primary in [
            ('detect', 'detect', 'Nhận diện chữ', 'D', False, 'Detector chưa khả dụng', False),
            ('redraw', 'spark', 'Clean LaMa GPU', 'Ctrl+Enter', True, '', True),
            ('queue', 'queue', 'Hàng đợi xử lý', '', False, 'Hàng đợi chưa khả dụng', False),
            ('export', 'export', 'Xuất PNG', 'Ctrl+E', True, '', False),
        ]:
            if name == 'export':
                layout.addWidget(_separator())
            button = _button(glyph, label, key, enabled=enabled, reason=reason, primary=primary)
            self.buttons[name] = button
            layout.addWidget(button)


class ToolRail(QWidget):
    """Vertical tool and view controls."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('toolRail')
        self.setFixedWidth(54)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(9, 9, 9, 9)
        layout.setSpacing(5)
        self.buttons = {}
        self.tool_group = QButtonGroup(self)
        self.tool_group.setExclusive(True)
        groups = [
            [('select', 'pointer', 'Chọn vùng', 'V', False, 'Chưa hỗ trợ chọn trực tiếp'),
             ('rectangle', 'rect', 'Tạo vùng chữ nhật', 'M', True, ''),
             ('polygon', 'lasso', 'Tạo vùng tự do', 'L', True, ''),
             ('brush', 'brush', 'Tô thêm mask', 'B', True, ''),
             ('eraser', 'eraser', 'Xóa khỏi mask', 'E', True, '')],
            [('pan', 'hand', 'Di chuyển canvas', 'H / Space', True, ''),
             ('zoom', 'zoom', 'Phóng to / thu nhỏ', 'Z', False, 'Dùng Ctrl + cuộn hoặc nút zoom')],
        ]
        for group_index, group in enumerate(groups):
            if group_index:
                layout.addWidget(_separator(False), alignment=Qt.AlignmentFlag.AlignHCenter)
            for name, glyph, label, key, enabled, reason in group:
                button = _button(glyph, label, key, checkable=True, enabled=enabled, reason=reason)
                button.setFixedSize(36, 36)
                self.buttons[name] = button
                self.tool_group.addButton(button)
                layout.addWidget(button)
        self.buttons['brush'].setChecked(True)
        layout.addWidget(_separator(False), alignment=Qt.AlignmentFlag.AlignHCenter)
        for name, glyph, label, key, enabled, reason in [
            ('mask', 'eye', 'Hiện / ẩn mask', 'K', True, ''),
            ('compare', 'compare', 'So sánh trước / sau', 'C', False, 'So sánh hai cột chưa khả dụng'),
        ]:
            button = _button(glyph, label, key, checkable=(name == 'mask'), enabled=enabled, reason=reason)
            button.setFixedSize(36, 36)
            self.buttons[name] = button
            layout.addWidget(button)
        self.buttons['mask'].setChecked(True)
        layout.addStretch()
        for name, glyph, label, key in [
            ('pages', 'pages', 'Ẩn / hiện danh sách trang', ''),
            ('inspector', 'panel', 'Ẩn / hiện thuộc tính', ''),
            ('focus', 'maximize', 'Chế độ tập trung', 'F'),
        ]:
            button = _button(glyph, label, key)
            button.setFixedSize(36, 36)
            self.buttons[name] = button
            layout.addWidget(button)


class DocumentBar(QWidget):
    """Current decoded page dimensions and view controls."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('documentBar')
        self.setFixedHeight(40)
        layout = _layout(self, spacing=5)
        file_icon = _label('')
        file_icon.setPixmap(icon('image').pixmap(15, 15))
        layout.addWidget(file_icon)
        self.filename = _label('Chưa mở ảnh', 'documentName')
        layout.addWidget(self.filename)
        self.dimensions = _label('', 'chromeMuted')
        layout.addWidget(self.dimensions)
        layout.addStretch()
        self.buttons = {}
        for name, glyph, label, key, checkable, enabled, reason in [
            ('raw', 'raw', 'Xem ảnh RAW gốc', 'R', True, True, ''),
            ('compare', 'compare', 'So sánh trước / sau', 'C', False, False, 'So sánh hai cột chưa khả dụng'),
            ('minus', 'minus', 'Thu nhỏ', '-', False, True, ''),
            ('plus', 'plus', 'Phóng to', '+', False, True, ''),
            ('fit', 'fit', 'Vừa chiều rộng ảnh', '0', False, True, ''),
        ]:
            if name == 'minus':
                layout.addWidget(_separator())
            button = _button(glyph, label, key, checkable=checkable, enabled=enabled, reason=reason)
            self.buttons[name] = button
            layout.addWidget(button)
            if name == 'minus':
                self.zoom_value = _label('100%', 'zoomValue')
                self.zoom_value.setMinimumWidth(40)
                self.zoom_value.setAlignment(Qt.AlignmentFlag.AlignCenter)
                layout.addWidget(self.zoom_value)


class StatusBar(QWidget):
    """Textual state only; caller supplies verified events and diagnostics."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('statusBar')
        self.setFixedHeight(29)
        layout = _layout(self, spacing=8)
        lock_icon = _label('')
        lock_icon.setPixmap(icon('lock').pixmap(13, 13))
        layout.addWidget(lock_icon)
        self.lock_status = _label('RAW LOCK · Chưa kiểm tra', 'chromeMuted')
        layout.addWidget(self.lock_status)
        layout.addStretch()
        self.coordinates = _label('X — · Y —', 'chromeMuted')
        layout.addWidget(self.coordinates)
        layout.addWidget(_label('·', 'chromeMuted'))
        self.message = _label('Sẵn sàng', 'chromeMuted')
        self.message.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        layout.addWidget(self.message)
        layout.addStretch()
        gpu_icon = _label('')
        gpu_icon.setPixmap(icon('cpu').pixmap(13, 13))
        layout.addWidget(gpu_icon)
        self.gpu_status = _label('GPU · Chưa kiểm tra', 'chromeMuted')
        layout.addWidget(self.gpu_status)
