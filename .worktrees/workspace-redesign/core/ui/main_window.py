"""Vietnamese M0 desktop workflow."""
from pathlib import Path
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (QComboBox, QFileDialog, QHBoxLayout, QLabel, QListWidget,
    QMainWindow, QPushButton, QScrollArea, QSpinBox, QSplitter, QVBoxLayout, QWidget)
from core.ui.canvas import MaskCanvas
from core.ui.theme import load_theme, save_theme, stylesheet

class MainWindow(QMainWindow):
    def __init__(self, workspace, config_dir=None):
        super().__init__()
        self.workspace = workspace
        self.current_page = None
        self.canvas = None
        self.active_job = None
        self._job_page = None
        self.config_dir = Path(config_dir) if config_dir else Path(__file__).resolve().parents[2] / 'config'
        self.theme_name = load_theme(self.config_dir)
        self.setWindowTitle('Manga Redraw Studio — M0 thử nghiệm')
        self.resize(1200, 760)
        root = QWidget(); self.setCentralWidget(root)
        layout = QVBoxLayout(root); layout.setContentsMargins(12, 10, 12, 10); layout.setSpacing(8)
        header = QHBoxLayout(); layout.addLayout(header)
        title = QLabel('Manga Redraw Studio'); title.setObjectName('heading'); header.addWidget(title)
        subtitle = QLabel('Bàn làm việc • M0 thử nghiệm'); subtitle.setObjectName('muted'); header.addWidget(subtitle)
        header.addStretch()
        self.left_toggle = QPushButton('Trang'); self.left_toggle.setToolTip('Thu gọn hoặc mở danh sách trang'); header.addWidget(self.left_toggle)
        self.right_toggle = QPushButton('Công cụ'); self.right_toggle.setToolTip('Thu gọn hoặc mở bảng công cụ'); header.addWidget(self.right_toggle)
        self.theme_selector = QComboBox(); self.theme_selector.addItems(['Tối xanh', 'Sáng xanh']); self.theme_selector.setToolTip('Chọn giao diện cho toàn ứng dụng'); header.addWidget(self.theme_selector)
        controls = QHBoxLayout(); layout.addLayout(controls)
        self.open_button = QPushButton('Mở ảnh'); self.open_button.clicked.connect(self.open_dialog); controls.addWidget(self.open_button)
        self.folder_button = QPushButton('Mở thư mục'); self.folder_button.clicked.connect(self.open_folder); controls.addWidget(self.folder_button)
        controls.addSpacing(16)
        self.tools = QComboBox(); self.tools.addItems(['Cọ', 'Tẩy', 'Hình chữ nhật', 'Đa giác']); self.tools.currentIndexChanged.connect(self._set_tool); controls.addWidget(self.tools)
        controls.addWidget(QLabel('Cỡ cọ'))
        self.brush_size = QSpinBox(); self.brush_size.setRange(1,200); self.brush_size.setValue(1); self.brush_size.valueChanged.connect(self._set_tool); controls.addWidget(self.brush_size)
        undo = QPushButton('Hoàn tác'); undo.setToolTip('Hoàn tác mask (Ctrl+Z)'); undo.clicked.connect(lambda: self.canvas and self.canvas.undo()); controls.addWidget(undo)
        redo = QPushButton('Làm lại'); redo.setToolTip('Làm lại mask (Ctrl+Y)'); redo.clicked.connect(lambda: self.canvas and self.canvas.redo()); controls.addWidget(redo)
        grow = QPushButton('Mở rộng 1 px'); grow.clicked.connect(lambda: self.canvas and self.canvas.grow(1)); controls.addWidget(grow)
        controls.addStretch()
        self.zoom = QComboBox(); self.zoom.addItems(['25%', '100%', '400%']); self.zoom.setCurrentIndex(1)
        self.zoom.currentIndexChanged.connect(self._set_zoom); controls.addWidget(self.zoom)
        splitter = QSplitter(); self.splitter = splitter; layout.addWidget(splitter, 1)
        self.left_panel = QWidget(); self.left_panel.setObjectName('panel'); left_layout = QVBoxLayout(self.left_panel)
        left_title = QLabel('Trang'); left_title.setObjectName('heading'); left_layout.addWidget(left_title)
        self.pages = QListWidget(); self.pages.currentRowChanged.connect(self._select_page); left_layout.addWidget(self.pages)
        left_hint = QLabel('Chọn một trang để chỉnh mask.'); left_hint.setWordWrap(True); left_hint.setObjectName('muted'); left_layout.addWidget(left_hint)
        splitter.addWidget(self.left_panel)
        self.center = QWidget(); self.center_layout = QVBoxLayout(self.center); self.center_layout.setContentsMargins(0,0,0,0)
        self.empty = QLabel('Bắt đầu với một trang\n\nMở ảnh hoặc thư mục để chỉnh mask và làm sạch.'); self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter); self.empty.setWordWrap(True); self.center_layout.addWidget(self.empty)
        splitter.addWidget(self.center)
        self.right_panel = QScrollArea(); self.right_panel.setWidgetResizable(True)
        panel = QWidget(); panel.setObjectName('panel'); panel_layout = QVBoxLayout(panel)
        self.right_panel.setWidget(panel)
        panel_title = QLabel('Vùng & xử lý'); panel_title.setObjectName('heading'); panel_layout.addWidget(panel_title)
        self.details = QLabel('Chưa có ảnh'); self.details.setWordWrap(True); panel_layout.addWidget(self.details)
        panel_layout.addWidget(QLabel('Vùng đang chỉnh'))
        self.regions = QComboBox(); self.regions.currentIndexChanged.connect(self._select_region); panel_layout.addWidget(self.regions)
        for label, callback in [('Thêm vùng', self.add_region), ('Đưa vùng lên', lambda: self.move_region(-1)),
                                ('Đưa vùng xuống', lambda: self.move_region(1))]:
            button = QPushButton(label); button.clicked.connect(callback); panel_layout.addWidget(button)
        for text, callback in [('Duyệt mask',self.approve_mask),('Clean LaMa GPU',self.start_clean),('Hủy Clean',self.cancel_clean),('Xem ảnh gốc',self.show_original),('Xem kết quả',self.show_result),('Duyệt kết quả',self.approve_result),('Xuất PNG',self.export_current)]:
            button = QPushButton(text); button.clicked.connect(callback); panel_layout.addWidget(button)
            if text == 'Clean LaMa GPU': button.setObjectName('primary')
        future = QLabel('Sắp tới'); future.setObjectName('muted'); panel_layout.addWidget(future)
        future_items = QLabel('Project · Detector · Candidate\nQC · FLUX · Batch\nChưa khả dụng trong M0')
        future_items.setWordWrap(True); future_items.setObjectName('muted')
        future_items.setToolTip('Các luồng này sẽ được bổ sung khi dịch vụ tương ứng sẵn sàng.')
        panel_layout.addWidget(future_items)
        help_text = QLabel('Đa giác: nhấn chuột phải để kết thúc. Kéo bằng nút chuột giữa để pan. Cuộn chuột để zoom.')
        help_text.setWordWrap(True); panel_layout.addWidget(help_text)
        panel_layout.addStretch(); splitter.addWidget(self.right_panel); splitter.setSizes([200,760,260])
        self.coordinates = QLabel('x: ?  y: ?'); layout.addWidget(self.coordinates)
        self.notice = QLabel('Sẵn sàng. LaMa GPU thử nghiệm; FLUX chưa khả dụng.'); self.notice.setWordWrap(True); layout.addWidget(self.notice)
        self._ids = []
        self.left_toggle.clicked.connect(lambda: self.left_panel.setVisible(self.left_panel.isHidden()))
        self.right_toggle.clicked.connect(lambda: self.right_panel.setVisible(self.right_panel.isHidden()))
        self.theme_selector.setCurrentIndex(0 if self.theme_name == 'dark' else 1)
        self.theme_selector.currentIndexChanged.connect(self._change_theme)
        self.setStyleSheet(stylesheet(self.theme_name))
        self._timer = QTimer(self); self._timer.timeout.connect(self._poll)
        for shortcut, action in [('Ctrl+Z',lambda: self.canvas and self.canvas.undo()),('Ctrl+Y',lambda: self.canvas and self.canvas.redo())]:
            a = QAction(self); a.setShortcut(QKeySequence(shortcut)); a.triggered.connect(action); self.addAction(a)

    def _change_theme(self, index):
        self.theme_name = ('dark', 'light')[index]
        self.setStyleSheet(stylesheet(self.theme_name))
        try:
            save_theme(self.config_dir, self.theme_name)
        except OSError:
            self.notice.setText('Không lưu được giao diện; hãy kiểm tra quyền ghi thư mục config.')

    def _error(self, exc):
        message = str(exc)
        actions = {
            'crop exceeds 1024 pixels': 'Vùng bao quanh toàn bộ mask, kể cả ngữ cảnh, vượt 1024 px. Hãy xóa bớt mask để vùng nhỏ hơn rồi duyệt lại; bản thử chưa hỗ trợ chia tile.',
            'MASK_NOT_APPROVED': 'Hãy chỉnh và duyệt mask trước khi Clean.',
            'Empty mask': 'Mask đang rỗng; hãy vẽ vùng cần làm sạch.',
            'STALE_REVISION': 'Mask đã thay đổi; hãy duyệt và chạy Clean lại.',
            'Result not approved': 'Hãy xem và duyệt kết quả trước khi xuất.',
            'No current candidate': 'Chưa có kết quả; hãy duyệt mask và chạy Clean.',
            'RAW_LOCK_VIOLATION': 'Kiểm tra pixel thất bại; xuất đã bị chặn.',
            'PROJECT_LOCKED': 'Project đang được mở để ghi ở nơi khác.',
            'OUTPUT_INVALID': 'Kết quả không hợp lệ; hãy chạy Clean lại.'
            ,'BACKEND_UNAVAILABLE': 'LaMa GPU không khả dụng; kiểm tra runtime và GPU NVIDIA.'
            ,'MODEL_MISSING': 'Thiếu model LaMa; hãy chuẩn bị model cục bộ.'
            ,'MODEL_HASH_MISMATCH': 'Model LaMa sai checksum; hãy kiểm tra model.'
            ,'LICENSE_BLOCKED': 'Quyền dùng model chưa được xác nhận.'
            ,'GPU_OOM': 'GPU không đủ bộ nhớ; hãy giảm vùng xử lý và chạy lại.'
            ,'CANCELLED': 'Tác vụ đã hủy; kết quả không được áp dụng.'
            ,'TIMEOUT': 'Quá thời gian chờ; kết quả muộn đã bị cách ly. Hãy thử lại.'
        }
        for code, action in actions.items():
            if code in message:
                self.notice.setText(action)
                return
        self.notice.setText('Không thể thực hiện: ' + message)

    def open_dialog(self):
        paths, _ = QFileDialog.getOpenFileNames(self, 'Mở ảnh', '', 'Ảnh (*.png *.jpg *.jpeg *.webp)')
        if paths: self.open_paths(paths)

    def open_folder(self):
        path = QFileDialog.getExistingDirectory(self, 'Mở thư mục ảnh')
        if path: self.open_paths([path])

    def open_paths(self, paths):
        try:
            report = self.workspace.import_files(paths)
            failures = []
            for item in report:
                if item.page_id:
                    self._ids.append(item.page_id); self.pages.addItem(item.name)
                else: failures.append(item.name + ': ' + str(item.error))
            if self.current_page is None and self._ids: self.pages.setCurrentRow(0)
            self.notice.setText('Đã nhập ' + str(sum(x.page_id is not None for x in report)) + ' ảnh.' + (' Lỗi: ' + '; '.join(failures) if failures else ''))
        except Exception as exc: self._error(exc)

    def _select_page(self, row):
        if row < 0 or row >= len(self._ids): return
        try:
            page = self.workspace.page(self._ids[row])
            canvas = MaskCanvas(page)
            canvas.changed.connect(lambda: self.notice.setText('Mask đã thay đổi; cần duyệt lại.'))
            canvas.problem.connect(lambda message: self._error(message))
            canvas.coordinateChanged.connect(lambda x,y: self.coordinates.setText(f'x: {x}  y: {y}'))
            canvas.zoomChanged.connect(self._sync_zoom)
            if self.canvas is not None:
                self.center_layout.removeWidget(self.canvas); self.canvas.deleteLater()
            self.empty.hide(); self.center_layout.addWidget(canvas)
            self.canvas = canvas; self.current_page = page
            self.regions.blockSignals(True)
            self.regions.clear()
            self.regions.addItems([f'Vùng {index + 1}' for index in range(len(page.regions))])
            self.regions.setCurrentIndex(page.regions.index(page.region))
            self.regions.blockSignals(False)
            shape = page.editor.mask.shape
            self.details.setText(f'{page.name}\nKích thước gốc: {shape[1]} × {shape[0]} px\nMask và kết quả cần được duyệt riêng.')
            self._set_tool()
            self._set_zoom()
        except Exception as exc: self._error(exc)

    def _select_region(self, index):
        if self.current_page is None or index < 0: return
        if self.active_job is not None:
            self.notice.setText('Clean đang chạy; vui lòng chờ trước khi đổi vùng.')
            self.regions.blockSignals(True)
            self.regions.setCurrentIndex(self.current_page.regions.index(self.current_page.region))
            self.regions.blockSignals(False)
            return
        try:
            self.current_page.select_region(index)
            self._select_page(self.pages.currentRow())
        except Exception as exc: self._error(exc)

    def add_region(self):
        if self.current_page is None: return
        if self.active_job is not None:
            self.notice.setText('Clean đang chạy; vui lòng chờ trước khi thêm vùng.'); return
        try:
            self.current_page.add_region()
            self._select_page(self.pages.currentRow())
            self.notice.setText('Đã thêm vùng; hãy chỉnh và duyệt mask.')
        except Exception as exc: self._error(exc)

    def move_region(self, offset):
        if self.current_page is None: return
        if self.active_job is not None:
            self.notice.setText('Clean đang chạy; vui lòng chờ trước khi đổi thứ tự.'); return
        try:
            if self.current_page.move_region(offset):
                self._select_page(self.pages.currentRow())
                self.notice.setText('Đã đổi thứ tự ghép; cần duyệt lại kết quả trang.')
        except Exception as exc: self._error(exc)

    def _sync_zoom(self, factor):
        levels = [0.25, 1.0, 4.0]
        if factor in levels:
            self.zoom.setCurrentIndex(levels.index(factor))

    def _set_zoom(self):
        if self.canvas:
            self.canvas.set_zoom([0.25, 1.0, 4.0][self.zoom.currentIndex()])

    def _set_tool(self):
        if self.canvas:
            self.canvas.tool = ['brush','eraser','rectangle','polygon'][self.tools.currentIndex()]
            self.canvas.brush_size = self.brush_size.value()

    def approve_mask(self):
        if self.current_page is None: return
        try:
            if not self.current_page.editor.mask.any():
                raise ValueError('Empty mask')
            self.current_page.session.approve_mask(); self.notice.setText('Đã duyệt mask hiện tại.')
        except Exception as exc: self._error(exc)

    def start_clean(self):
        if self.current_page is None: return
        if self.active_job is not None:
            self.notice.setText('Clean đang chạy; vui lòng chờ.'); return
        try:
            self._job_page = self.current_page
            self.active_job = self.workspace.clean(self.current_page)
            self.notice.setText('Đang Clean…'); self._timer.start(50)
        except Exception as exc: self._error(exc)

    def cancel_clean(self):
        if self.active_job is None: return
        confirmed = self.workspace.cancel(self.active_job)
        self.notice.setText('Đã hủy tác vụ.' if confirmed else 'Đã yêu cầu hủy; đang chờ tác vụ dừng.')

    def _poll(self):
        if self.active_job is None: return
        status = self.workspace.poll(self.active_job)
        if status == 'timeout_waiting':
            self.notice.setText('Quá thời gian chờ; đang chờ tác vụ GPU thực sự dừng.')
            return
        if status == 'running': return
        job, page = self.active_job, self._job_page
        self._timer.stop(); self.active_job = None; self._job_page = None
        try:
            self.workspace.collect(page, job)
            if page is self.current_page and not self.show_result(): return
            warnings = []
            if len(page.regions) > 1 and self.workspace.store.page_has_overlap(page.page_id):
                warnings.append('Các vùng chồng nhau; vùng ở sau thắng.')
            if any('TILE_SEAM_REVIEW' in (self.workspace.store.candidate_provenance(region) or {}).get('warnings', [])
                   for region in page.regions):
                warnings.append('Hãy kiểm tra đường nối tile.')
            self.notice.setText(' '.join(warnings + ['Hãy xem và duyệt kết quả trước khi xuất.']))
        except Exception as exc: self._error(exc)

    def show_original(self):
        if self.canvas: self.canvas.show_original()

    def show_result(self):
        if self.current_page is None: return
        try:
            self.canvas.show_result(self.workspace.preview(self.current_page))
            if len(self.current_page.regions) > 1 and self.workspace.store.page_has_overlap(self.current_page.page_id):
                self.notice.setText('Các vùng có phần chồng nhau; vùng ở sau thắng. Hãy kiểm tra trước khi duyệt.')
            return True
        except Exception as exc:
            self._error(exc)
            return False

    def approve_result(self):
        if self.current_page is None: return
        try:
            self.current_page.session.approve_result(); self.notice.setText('Đã duyệt kết quả hiện tại.')
        except Exception as exc: self._error(exc)

    def export_current(self):
        if self.current_page is None: return None
        try:
            path = self.workspace.export(self.current_page); self.notice.setText('Đã xuất PNG: ' + str(path)); return path
        except Exception as exc: self._error(exc); return None
