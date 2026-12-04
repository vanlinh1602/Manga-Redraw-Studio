"""Inspector widgets for the desktop editing workspace.

The panel only presents state. Commands and job/model status come from the
application controller; it does not run inference or approve results itself.
"""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QHBoxLayout, QLabel, QListWidget, QPushButton, QSizePolicy,
    QToolButton, QVBoxLayout, QWidget,
)

from core.ui.icons import icon
from core.ui.mark_panel import MarkPanel


class MaskSwitch(QCheckBox):
    """Compact switch that retains Qt checkbox keyboard and accessibility behavior."""

    def __init__(self):
        super().__init__()
        self.setFixedSize(32, 20)

    def hitButton(self, position):
        return self.rect().contains(position)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor('#a3c879' if self.isChecked() else '#53565e'))
        painter.drawRoundedRect(QRectF(1, 2, 30, 16), 8, 8)
        painter.setBrush(QColor('#17200f' if self.isChecked() else '#e6e7e9'))
        painter.drawEllipse(QRectF(18 if self.isChecked() else 4, 5, 10, 10))
        if self.hasFocus():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor('#a3c879'), 1, Qt.PenStyle.DotLine))
            painter.drawRoundedRect(QRectF(.5, .5, 31, 19), 9, 9)


class CollapsibleSection(QWidget):
    """Compact, keyboard-operable inspector section."""

    def __init__(self, title, parent=None, glyph=None):
        super().__init__(parent)
        self.setObjectName('inspectorSection')
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)
        heading_row = QHBoxLayout(); heading_row.setContentsMargins(0, 0, 0, 0)
        heading_row.setSpacing(4)
        self.heading = QToolButton()
        self.heading.setObjectName('inspectorHeading')
        self.heading.setText(title)
        self.heading.setToolTip(f'Thu gọn hoặc mở mục {title}')
        self.heading.setAccessibleName(f'Thu gọn hoặc mở mục {title}')
        self.heading.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.heading.setCheckable(True)
        self.heading.setChecked(True)
        self.heading.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        heading_row.addWidget(self.heading)
        heading_row.addStretch()
        self.trailing = QLabel(); self.trailing.setObjectName('inspectorMeta')
        if glyph:
            self.trailing.setPixmap(icon(glyph, '#b4b6bd').pixmap(15, 15))
        heading_row.addWidget(self.trailing)
        layout.addLayout(heading_row)
        self.body = QWidget()
        self.content = QVBoxLayout(self.body)
        self.content.setContentsMargins(0, 0, 0, 0)
        self.content.setSpacing(9)
        layout.addWidget(self.body)
        self.heading.toggled.connect(self._set_expanded)

    def _set_expanded(self, expanded):
        self.body.setVisible(expanded)
        self.heading.setToolTip(f'{"Thu gọn" if expanded else "Mở"} mục {self.heading.text()}')


def _icon_button(name, label):
    control = QPushButton()
    control.setObjectName('iconButton')
    control.setIcon(icon(name))
    control.setProperty('iconName', name)
    control.setToolTip(label)
    control.setAccessibleName(label)
    return control


def _info_row(label, value):
    row = QHBoxLayout()
    caption = QLabel(label)
    caption.setObjectName('muted')
    row.addWidget(caption)
    row.addStretch()
    row.addWidget(value)
    return row


class Inspector(QWidget):
    """Collapsible property panel; all exposed controls are wired by MainWindow."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('panel')
        self.setMinimumWidth(230)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QWidget()
        header.setObjectName('inspectorHeader')
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(12, 8, 12, 8)
        title = QLabel('Thuộc tính')
        title.setObjectName('sectionTitle')
        header_layout.addWidget(title)
        header_layout.addStretch()
        self.collapse_button = _icon_button('panel', 'Ẩn bảng thuộc tính')
        header_layout.addWidget(self.collapse_button)
        layout.addWidget(header)

        redraw = CollapsibleSection('Redraw', glyph='spark')
        layout.addWidget(redraw)
        self.model_selector = QComboBox()
        self.model_selector.addItem('LaMa · Clean GPU')
        self.model_selector.setToolTip('Backend LaMa GPU thử nghiệm; tình trạng được xác định khi chạy')
        self.model_selector.setAccessibleName('Model làm sạch')
        redraw.content.addWidget(self.model_selector)
        description = QLabel('Làm sạch vùng mask đã chọn bằng model cục bộ.')
        description.setObjectName('muted')
        description.setWordWrap(True)
        redraw.content.addWidget(description)
        self.clean_button = QPushButton('Clean vùng chọn')
        self.clean_button.setObjectName('primary')
        self.clean_button.setIcon(icon('spark', '#17200f'))
        self.clean_button.setToolTip('Clean các mark đã chọn; nếu chưa chọn, Clean tất cả')
        redraw.content.addWidget(self.clean_button)
        self.cancel_button = QPushButton('Hủy tác vụ')
        self.cancel_button.setToolTip('Yêu cầu hủy tác vụ đang chạy')
        self.cancel_button.hide()
        redraw.content.addWidget(self.cancel_button)

        regions = CollapsibleSection('Vùng chỉnh sửa')
        self.region_section = regions
        self.region_count = regions.trailing
        self.region_count.setText('00')
        layout.addWidget(regions)
        self.details = QLabel('Chưa có ảnh')
        self.details.setObjectName('muted')
        self.details.setWordWrap(True)
        regions.content.addWidget(self.details)
        self.details.hide()  # Document bar already shows the current filename and dimensions.
        self.layer_list = QListWidget()
        self.layer_list.setObjectName('layerList')
        self.layer_list.setToolTip('Chọn vùng; biểu tượng con mắt ẩn hoặc hiện kết quả khi xem')
        self.layer_list.setAccessibleName('Danh sách vùng chỉnh sửa')
        self.layer_list.setFixedHeight(42)
        regions.content.addWidget(self.layer_list)
        region_actions = QHBoxLayout()
        region_actions.setSpacing(3)
        self.add_button = _icon_button('plus', 'Thêm vùng mask')
        self.up_button = _icon_button('up', 'Đưa vùng lên')
        self.down_button = _icon_button('down', 'Đưa vùng xuống')
        region_actions.addWidget(self.add_button)
        region_actions.addWidget(self.up_button)
        region_actions.addWidget(self.down_button)
        region_actions.addStretch()
        regions.content.addLayout(region_actions)
        # Keep legacy controls addressable for old sessions, but new work uses
        # a single page mask and groups it automatically inside the backend.
        regions.hide()

        marks = CollapsibleSection('Mark trên trang')
        self.mark_panel = MarkPanel()
        marks.content.addWidget(self.mark_panel)
        layout.addWidget(marks)

        raw = CollapsibleSection('RAW LOCK', glyph='lock')
        layout.addWidget(raw)
        self.raw_dimensions = QLabel('—')
        self.raw_status = QLabel('Chưa kiểm tra')
        raw.content.addLayout(_info_row('Kích thước xuất', self.raw_dimensions))
        raw.content.addLayout(_info_row('Pixel ngoài mask', self.raw_status))
        self.mask_toggle = MaskSwitch()
        self.mask_toggle.setObjectName('maskToggle')
        self.mask_toggle.setChecked(True)
        self.mask_toggle.setToolTip('Hiện hoặc ẩn lớp mask; không thay đổi dữ liệu mask')
        self.mask_toggle.setAccessibleName('Hiện mask')
        raw.content.addLayout(_info_row('Hiện mask', self.mask_toggle))
        raw_hint = QLabel('Kiểm tra được thực hiện khi ghép và xuất PNG.')
        raw_hint.setObjectName('muted')
        raw_hint.setWordWrap(True)
        raw.content.addWidget(raw_hint)

        queue = CollapsibleSection('Hàng đợi', glyph='queue')
        layout.addWidget(queue)
        self.job_status = QLabel('Chưa có tác vụ')
        self.job_status.setObjectName('muted')
        self.job_status.setWordWrap(True)
        queue.content.addWidget(self.job_status)
        layout.addStretch()
