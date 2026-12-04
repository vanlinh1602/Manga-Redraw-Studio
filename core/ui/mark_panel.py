"""Selection controls for marks derived from the current page mask."""
from concurrent.futures import ThreadPoolExecutor

from PySide6.QtCore import QObject, Qt, Signal, QRect
from PySide6.QtWidgets import QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPushButton, QStyledItemDelegate, QStyleOptionViewItem, QVBoxLayout, QWidget

from core.application.mark_selection import MarkSelection
from core.ui.icons import icon


class _MarkDelegate(QStyledItemDelegate):
    """Keep Qt's native selection and checkbox while reserving an eye target."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.eyes = {False: icon('eye'), True: icon('eye-off')}

    def paint(self, painter, option, index):
        row = QStyleOptionViewItem(option)
        row.rect.adjust(0, 0, -34, 0)
        super().paint(painter, row, index)
        rect = QRect(option.rect.right() - 27, option.rect.center().y() - 8, 16, 16)
        self.eyes[bool(index.data(Qt.ItemDataRole.UserRole + 1))].paint(painter, rect)


class _MarkList(QListWidget):
    eye_clicked = Signal(str)

    def keyPressEvent(self, event):
        if (event.key() == Qt.Key.Key_H and event.modifiers() == Qt.KeyboardModifier.ControlModifier
                and self.currentItem() is not None):
            self.eye_clicked.emit(self.currentItem().data(Qt.ItemDataRole.UserRole))
            event.accept()
            return
        super().keyPressEvent(event)

    def mouseReleaseEvent(self, event):
        item = self.itemAt(event.position().toPoint())
        if item is not None and event.button() == Qt.MouseButton.LeftButton:
            rect = self.visualItemRect(item)
            if event.position().x() >= rect.right() - 34:
                self.eye_clicked.emit(item.data(Qt.ItemDataRole.UserRole))
                return
        super().mouseReleaseEvent(event)


class MarkScanner(QObject):
    """Partition off the UI thread; caller discards outdated generations."""
    finished = Signal(int, str, object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix='mark-scan')
        self._future = None

    def scan(self, generation, page_id, mask):
        if self._future is not None:
            self._future.cancel()
        self._future = self._executor.submit(MarkSelection, mask)
        def done(future):
            if not future.cancelled():
                try:
                    self.finished.emit(generation, page_id, future)
                except RuntimeError:
                    pass  # The window may have closed while the worker was running.
        self._future.add_done_callback(done)

    def shutdown(self):
        self._executor.shutdown(wait=False, cancel_futures=True)


class MarkPanel(QWidget):
    view_requested = Signal(str)
    clean_requested = Signal()
    visibility_requested = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self); layout.setContentsMargins(0, 0, 0, 0); layout.setSpacing(6)
        self.list = _MarkList(); self.list.setItemDelegate(_MarkDelegate(self.list))
        self.list.eye_clicked.connect(self.visibility_requested.emit)
        self.list.setAccessibleName('Danh sách mark trên trang')
        self.list.setToolTip('Đánh dấu mark muốn Clean; nhấn mắt hoặc Ctrl+H để ẩn/hiện mark đang chọn')
        self.list.setMaximumHeight(180); layout.addWidget(self.list)
        self.empty = QLabel('Chưa có mark. Hãy đánh dấu trên ảnh.')
        self.empty.setObjectName('muted'); self.empty.setWordWrap(True); layout.addWidget(self.empty)
        row = QHBoxLayout(); self.view_button = QPushButton('Xem mark')
        self.view_button.setEnabled(False); self.view_button.clicked.connect(self._view_current); row.addWidget(self.view_button)
        self.clean_button = QPushButton('Clean đã chọn'); self.clean_button.setEnabled(False)
        self.clean_button.clicked.connect(self.clean_requested.emit); row.addWidget(self.clean_button); layout.addLayout(row)
        self.list.currentItemChanged.connect(lambda current, previous: self.view_button.setEnabled(current is not None))
        self.list.itemChanged.connect(lambda item: self.clean_button.setEnabled(bool(self.selected_ids())))

    def set_marks(self, marks, statuses=None, hidden_ids=()):
        statuses = statuses or {}
        hidden_ids = set(hidden_ids)
        checked = set(self.selected_ids())
        current = self.list.currentItem()
        current_id = current.data(Qt.ItemDataRole.UserRole) if current else None
        self.list.blockSignals(True); self.list.clear()
        for index, mark in enumerate(marks):
            state = statuses.get(mark.id)
            text = f'Mark {index + 1:02d}' + (f' · {state}' if state else '')
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, mark.id)
            hidden = mark.id in hidden_ids
            item.setData(Qt.ItemDataRole.UserRole + 1, hidden)
            item.setToolTip(f'Tọa độ ảnh gốc: {mark.bbox} · Nhấn biểu tượng mắt hoặc Ctrl+H để {"hiện" if hidden else "ẩn"} mark và kết quả trên ảnh')
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if mark.id in checked else Qt.CheckState.Unchecked)
            self.list.addItem(item)
            if mark.id == current_id:
                self.list.setCurrentItem(item)
        self.list.blockSignals(False)
        self.list.setFixedHeight(min(max(len(marks), 1), 4) * 36 + 8)
        self.empty.setVisible(not bool(marks)); self.list.setVisible(bool(marks))
        self.view_button.setEnabled(self.list.currentItem() is not None)
        self.clean_button.setEnabled(bool(self.selected_ids()))

    def selected_ids(self):
        return [self.list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.list.count())
                if self.list.item(i).checkState() == Qt.CheckState.Checked]

    def _view_current(self):
        item = self.list.currentItem()
        if item is not None:
            self.view_requested.emit(item.data(Qt.ItemDataRole.UserRole))
