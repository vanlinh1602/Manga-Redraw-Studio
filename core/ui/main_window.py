"""Vietnamese M0 desktop workflow."""
from pathlib import Path
from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QAction, QIcon, QImageReader, QKeySequence, QPixmap
from PySide6.QtWidgets import (QButtonGroup, QComboBox, QFileDialog, QHBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QMainWindow, QPushButton, QScrollArea, QSpinBox, QSplitter, QToolButton, QVBoxLayout, QWidget)
from core.ui.canvas import MaskCanvas
from core.ui.compare_view import CompareView
from core.ui.workspace_layout import build_workspace
from core.ui.mark_panel import MarkScanner
from core.ui.icons import icon
from core.ui.theme import PALETTES, load_theme, save_theme, stylesheet

class MainWindow(QMainWindow):
    def __init__(self, workspace, config_dir=None):
        super().__init__()
        self.workspace = workspace
        self.current_page = None
        self.canvas = None
        self.active_job = None
        self._job_page = None
        self._hidden_layers = {}
        self._hidden_marks = {}
        self._mark_statuses = {}
        self._view_states = {}
        self._comparison = None
        self._comparison_view_state = None
        self._mark_model = None
        self._mark_generation = 0
        self._mark_batch = None
        self._edit_snapshots = {}
        self._mark_sync_future = None
        self.config_dir = Path(config_dir) if config_dir else Path(__file__).resolve().parents[2] / 'config'
        self.theme_name = load_theme(self.config_dir)
        self.setWindowTitle('Manga Redraw Studio — M0 thử nghiệm')
        self.resize(1200, 760)
        self._ids = []
        build_workspace(self)
        self._mark_scanner = MarkScanner(self)
        self._mark_scanner.finished.connect(self._marks_ready)
        self._mark_timer = QTimer(self); self._mark_timer.setSingleShot(True)
        self._mark_timer.timeout.connect(self._scan_marks)
        self.inspector.mark_panel.view_requested.connect(self._view_mark)
        self.inspector.mark_panel.clean_requested.connect(self.start_clean_selected)
        self.inspector.mark_panel.visibility_requested.connect(self._toggle_mark_visibility)
        self._set_page_controls(False)
        self._timer = QTimer(self); self._timer.timeout.connect(self._poll)
        self._sync_timer = QTimer(self); self._sync_timer.timeout.connect(self._poll_mark_sync)

    def closeEvent(self, event):
        self._mark_timer.stop()
        self._sync_timer.stop()
        self._timer.stop()
        if self._mark_batch is not None:
            self._mark_batch['cancelled'] = True
        if self.active_job is not None:
            self.workspace.cancel(self.active_job)
        self._mark_scanner.shutdown()
        super().closeEvent(event)

    def _schedule_mark_scan(self):
        self._mark_generation += 1
        self._mark_model = None
        self.inspector.mark_panel.setEnabled(False)
        self._mark_timer.start(200)

    def _scan_marks(self):
        if self.current_page is None:
            return
        page = self.current_page
        self._mark_scanner.scan(self._mark_generation, page.page_id, page.editor.mask)

    def _marks_ready(self, generation, page_id, future):
        if (self.current_page is None or self.current_page.page_id != page_id
                or generation != self._mark_generation):
            return
        try:
            self._mark_model = future.result()
            snapshot = self._edit_snapshots.get(page_id)
            if snapshot is not None:
                pixels, old_marks = snapshot
                current_ids = {mark.id for mark in self._mark_model.marks}
                retained = tuple(mark for mark in old_marks if mark.id in current_ids)
                preview = self.canvas._original_pixels.copy()
                for mark in retained:
                    x0, y0, x1, y1 = mark.bbox
                    chosen = mark.mask != 0
                    preview[y0:y1, x0:x1][chosen] = pixels[y0:y1, x0:x1][chosen]
                self._edit_snapshots[page_id] = (preview, retained)
                self.canvas.set_edit_pixels(preview)
            statuses = {}
            if self.workspace.store.has_mark_groups(page_id):
                try:
                    statuses = {item['fingerprint']: 'Đã Clean' for item in self.workspace.store.list_mark_groups(page_id)
                                if item['has_candidate']}
                except ValueError as exc:
                    if 'STALE_REVISION' not in str(exc):
                        raise
            self._mark_statuses = statuses
            hidden = self._hidden_marks.setdefault(page_id, set())
            hidden.intersection_update(mark.id for mark in self._mark_model.marks)
            self.inspector.mark_panel.set_marks(self._mark_model.marks, statuses, hidden)
            self.canvas.set_hidden_marks(tuple(mark for mark in self._mark_model.marks if mark.id in hidden))
            self.inspector.mark_panel.setEnabled(True)
        except Exception as exc:
            self.inspector.mark_panel.set_marks(())
            self._error(exc)

    def _toggle_mark_visibility(self, mark_id):
        if self.current_page is None or self._mark_model is None:
            return
        hidden = self._hidden_marks.setdefault(self.current_page.page_id, set())
        if mark_id in hidden:
            hidden.remove(mark_id)
        else:
            hidden.add(mark_id)
        self.inspector.mark_panel.set_marks(self._mark_model.marks, self._mark_statuses, hidden)
        self.canvas.set_hidden_marks(tuple(mark for mark in self._mark_model.marks if mark.id in hidden))
        self.notice.setText('Ẩn/hiện mark chỉ ảnh hưởng chế độ xem; nội dung xuất không đổi.')

    def _view_mark(self, mark_id):
        if self._mark_model is None or self.current_page is None:
            return
        mark = next((item for item in self._mark_model.marks if item.id == mark_id), None)
        if mark is None:
            return
        x0, y0, x1, y1 = mark.bbox
        try:
            groups = self.workspace.store.list_mark_groups(self.current_page.page_id)
            group = next((item for item in groups if item['fingerprint'] == mark_id and item['has_candidate']), None)
            if group:
                pixels = self.workspace.store.candidate_preview(group['child_region'])
                self._close_compare()
                self.raw_button.setChecked(False)
                self._comparison_view_state = (self.canvas.transform().m11(),
                    self.canvas.horizontalScrollBar().value(), self.canvas.verticalScrollBar().value())
                fit = max(.05, (self.center.width() - 32) / (2 * self.canvas.scene().width()))
                if self.canvas.transform().m11() > fit:
                    self.canvas.set_zoom(fit)
                self.center_layout.removeWidget(self.canvas)
                self._comparison = CompareView(self.canvas, self.current_page, pixels)
                self.center_layout.addWidget(self._comparison, 1)
                self._set_compare_buttons(True)
                target = self._comparison
                QTimer.singleShot(0, lambda: self.canvas.centerOn((x0 + x1) / 2, (y0 + y1) / 2)
                                  if self._comparison is target else None)
                self.notice.setText('So sánh RAW và kết quả của mark đã chọn.')
            else:
                self._close_compare(); self.canvas.show_edit()
                self.canvas.centerOn((x0 + x1) / 2, (y0 + y1) / 2)
                self.notice.setText('Mark này chưa được Clean.')
        except Exception as exc:
            self._error(exc)

    def _set_icon(self, control, name):
        control.setProperty('iconName', name)
        control.setIcon(icon(name, PALETTES[self.theme_name]['text']))

    def _toggle_focus(self):
        if self._focus_visibility is None:
            self._focus_visibility = (not self.left_panel.isHidden(), not self.right_panel.isHidden())
            self.left_panel.hide(); self.right_panel.hide()
        else:
            left, right = self._focus_visibility
            self._focus_visibility = None
            self.left_panel.setVisible(left); self.right_panel.setVisible(right)

    def _choose_tool(self, index):
        self._close_compare()
        self.tools.setCurrentIndex(index)
        self._set_tool()
        if self.canvas and index < 4:
            self.raw_button.setChecked(False)
            self.canvas.show_edit()

    def _set_raw_view(self, checked):
        if self.canvas:
            self._close_compare()
            self.canvas.show_original() if checked else self.canvas.show_edit()

    def _set_compare_buttons(self, checked):
        for button in (self.rail.buttons['compare'], self.document_bar.buttons['compare']):
            button.blockSignals(True); button.setChecked(checked); button.blockSignals(False)

    def _toggle_compare(self, checked):
        if not checked:
            self._close_compare()
            return
        if self._comparison is not None:
            self._set_compare_buttons(True)
            return
        if self.current_page is None:
            self._set_compare_buttons(False)
            self.notice.setText('Hãy mở ảnh và tạo kết quả trước khi so sánh.')
            return
        try:
            pixels = self.workspace.preview(self.current_page)
            self.raw_button.setChecked(False)
            self._comparison_view_state = (self.canvas.transform().m11(),
                self.canvas.horizontalScrollBar().value(), self.canvas.verticalScrollBar().value())
            fit = max(.05, (self.center.width() - 32) / (2 * self.canvas.scene().width()))
            if self.canvas.transform().m11() > fit:
                self.canvas.set_zoom(fit)
            self.center_layout.removeWidget(self.canvas)
            self._comparison = CompareView(self.canvas, self.current_page, pixels)
            self.center_layout.addWidget(self._comparison, 1)
            self._set_compare_buttons(True)
            self.notice.setText('So sánh ảnh gốc và kết quả hiện tại.')
        except Exception as exc:
            if self.canvas.parent() is None:
                self.center_layout.addWidget(self.canvas, 1)
            if self._comparison_view_state:
                zoom, horizontal, vertical = self._comparison_view_state
                self._comparison_view_state = None
                self.canvas.set_zoom(zoom)
                self.canvas.horizontalScrollBar().setValue(horizontal); self.canvas.verticalScrollBar().setValue(vertical)
            self._set_compare_buttons(False)
            self._error(exc)

    def _close_compare(self):
        if self._comparison is None:
            return
        comparison, self._comparison = self._comparison, None
        self.center_layout.removeWidget(comparison)
        canvas = comparison.take_primary()
        self.center_layout.addWidget(canvas, 1)
        comparison.deleteLater()
        if self._comparison_view_state:
            zoom, horizontal, vertical = self._comparison_view_state
            self._comparison_view_state = None
            canvas.set_zoom(zoom)
            canvas.horizontalScrollBar().setValue(horizontal); canvas.verticalScrollBar().setValue(vertical)
        self._set_compare_buttons(False)

    def _zoom_by(self, factor):
        if self.canvas:
            self.canvas.set_zoom(max(.05, min(16., self.canvas.transform().m11() * factor)))

    def _set_page_controls(self, enabled):
        for button in (self.options.buttons['redraw'], self.options.buttons['export'],
                       self.inspector.clean_button, self.inspector.add_button,
                       self.inspector.up_button, self.inspector.down_button,
                       self.raw_button, self.result_button):
            button.setEnabled(enabled)

    def _change_theme(self, index):
        self.theme_name = ('dark', 'light')[index]
        self.setStyleSheet(stylesheet(self.theme_name))
        for control in self.findChildren(QWidget):
            name = control.property('iconName')
            if name:
                self._set_icon(control, name)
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
            'No current candidate': 'Chưa có kết quả; hãy duyệt mask và chạy Clean.',
            'LEGACY_RESULT': 'Trang có kết quả cũ; chưa hỗ trợ chuyển sang mark riêng. Kết quả cũ vẫn được giữ.',
            'LEGACY_MULTI_REGION': 'Trang nhiều vùng cũ chưa hỗ trợ chuyển tự động; dữ liệu cũ vẫn được giữ.',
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
                    self._ids.append(item.page_id)
                    page = self.workspace.page(item.page_id)
                    reader = QImageReader(str(page.store.page_source_path(page.page_id)))
                    size = reader.size(); size.scale(QSize(100, 104), Qt.AspectRatioMode.KeepAspectRatio)
                    reader.setScaledSize(size)
                    thumbnail = QPixmap.fromImage(reader.read())
                    thumbnail_icon = QIcon(thumbnail)
                    thumbnail_icon.addPixmap(thumbnail, QIcon.Mode.Selected, QIcon.State.On)
                    thumbnail_icon.addPixmap(thumbnail, QIcon.Mode.Selected, QIcon.State.Off)
                    entry = QListWidgetItem(thumbnail_icon, item.name)
                    entry.setToolTip(item.name); self.pages.addItem(entry)
                else: failures.append(item.name + ': ' + str(item.error))
            self.page_count.setText(f'{len(self._ids):02d}')
            if self.current_page is None and self._ids: self.pages.setCurrentRow(0)
            self.notice.setText('Đã nhập ' + str(sum(x.page_id is not None for x in report)) + ' ảnh.' + (' Lỗi: ' + '; '.join(failures) if failures else ''))
        except Exception as exc: self._error(exc)

    def _select_page(self, row):
        if row < 0 or row >= len(self._ids): return
        try:
            self._close_compare()
            if self.canvas is not None and self.current_page is not None:
                self._view_states[self.current_page.page_id] = (self.canvas.transform().m11(),
                    self.canvas.horizontalScrollBar().value(), self.canvas.verticalScrollBar().value())
            page = self.workspace.page(self._ids[row])
            if self.current_page is not page:
                self.inspector.mark_panel.set_marks(())
            canvas = MaskCanvas(page)
            canvas.changed.connect(self._mask_changed)
            canvas.problem.connect(lambda message: self._error(message))
            canvas.coordinateChanged.connect(lambda x,y: self.coordinates.setText(f'x: {x}  y: {y}'))
            canvas.zoomChanged.connect(self._sync_zoom)
            if self.canvas is not None:
                self.center_layout.removeWidget(self.canvas); self.canvas.deleteLater()
            self.empty.hide(); self.center_layout.addWidget(canvas)
            self.canvas = canvas; self.current_page = page
            self._set_page_controls(True)
            canvas.set_mask_visible(self.rail.buttons['mask'].isChecked())
            canvas.set_mask_opacity(self.options.opacity_slider.value() / 100)
            self.raw_button.setChecked(False)
            self.regions.blockSignals(True)
            self.regions.clear()
            self.regions.addItems([f'Vùng {index + 1}' for index in range(len(page.regions))])
            self.regions.setCurrentIndex(page.regions.index(page.region))
            self.regions.blockSignals(False)
            self._refresh_layers()
            shape = page.editor.mask.shape
            self.details.setText(f'{page.name}\n{shape[1]} × {shape[0]} px')
            self.document_bar.filename.setText(page.name)
            self.document_bar.dimensions.setText(f'· {shape[1]} × {shape[0]}')
            self.inspector.raw_dimensions.setText(f'{shape[1]} × {shape[0]}')
            self.inspector.raw_status.setText('Chưa kiểm tra')
            self.status.lock_status.setText('RAW LOCK · Chưa kiểm tra')
            self._set_tool()
            self._schedule_mark_scan()
            state = self._view_states.get(page.page_id)
            if state:
                canvas.set_zoom(state[0]); canvas.horizontalScrollBar().setValue(state[1]); canvas.verticalScrollBar().setValue(state[2])
            else:
                self._set_zoom()
        except Exception as exc: self._error(exc)

    def _mask_changed(self):
        if self.canvas is not None:
            self.canvas.set_edit_pixels(None)
        self.notice.setText('Vùng chọn đã thay đổi; nhấn Clean để xử lý.')
        self.inspector.raw_status.setText('Chưa kiểm tra')
        self.status.lock_status.setText('RAW LOCK · Chưa kiểm tra')
        if self._mark_batch is not None and self.current_page is self._mark_batch['page']:
            self._mark_batch['cancelled'] = True
            if self.active_job is not None:
                self.workspace.cancel(self.active_job)
        self._schedule_mark_scan()

    def _refresh_layers(self):
        if self.current_page is None: return
        page = self.current_page
        hidden = self._hidden_layers.setdefault(page.page_id, set())
        self.inspector.region_count.setText(f'{len(page.regions):02d}')
        self.layer_list.setFixedHeight(min(max(len(page.regions), 1), 3) * 44)
        self.layer_list.blockSignals(True)
        self.layer_list.clear()
        for index, region in enumerate(page.regions):
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, region)
            self.layer_list.addItem(item)
            row = QWidget(); row_layout = QHBoxLayout(row); row_layout.setContentsMargins(7, 2, 7, 2); row_layout.setSpacing(8)
            badge = QLabel(f'{index + 1:02d}'); badge.setObjectName('regionBadge'); badge.setFixedSize(22, 22)
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter); badge.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents); row_layout.addWidget(badge)
            label = QLabel(f'Vùng {index + 1}'); label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents); row_layout.addWidget(label); row_layout.addStretch()
            eye = QPushButton(); self._set_icon(eye, 'eye-off' if region in hidden else 'eye'); eye.setObjectName('layerVisibility')
            eye.setToolTip('Hiện kết quả layer' if region in hidden else 'Ẩn kết quả layer')
            eye.setAccessibleName(eye.toolTip()); eye.clicked.connect(lambda checked=False, layer=region: self._toggle_layer_visibility(layer))
            row_layout.addWidget(eye)
            item.setSizeHint(QSize(0, 42)); self.layer_list.setItemWidget(item, row)
        self.layer_list.setCurrentRow(page.regions.index(page.region))
        self.layer_list.blockSignals(False)

    def _layer_selected(self, row):
        if row >= 0:
            self.regions.setCurrentIndex(row)

    def _toggle_layer_visibility(self, region):
        if self.current_page is None: return
        self._close_compare()
        hidden = self._hidden_layers.setdefault(self.current_page.page_id, set())
        if region in hidden:
            hidden.discard(region)
        else:
            hidden.add(region)
        self._refresh_layers()
        try:
            self.raw_button.setChecked(False)
            visible = set(self.current_page.regions) - hidden
            self.canvas.show_result(self.workspace.preview_visible(self.current_page, visible))
            self.notice.setText('Ẩn/hiện chỉ áp dụng khi xem; hãy hiện tất cả layer trước khi xuất.')
        except Exception as exc: self._error(exc)

    def _select_region(self, index):
        if self.current_page is None or index < 0: return
        if self.active_job is not None or self._mark_batch is not None:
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
        if self.active_job is not None or self._mark_batch is not None:
            self.notice.setText('Clean đang chạy; vui lòng chờ trước khi thêm vùng.'); return
        try:
            self.current_page.add_region()
            self._select_page(self.pages.currentRow())
            self._invalidate_raw_status()
            self.notice.setText('Đã thêm vùng; vẽ vùng cần làm sạch.')
        except Exception as exc: self._error(exc)

    def move_region(self, offset):
        if self.current_page is None: return
        if self.active_job is not None or self._mark_batch is not None:
            self.notice.setText('Clean đang chạy; vui lòng chờ trước khi đổi thứ tự.'); return
        try:
            if self.current_page.move_region(offset):
                self._select_page(self.pages.currentRow())
                self._invalidate_raw_status()
                self.notice.setText('Đã đổi thứ tự ghép; hãy kiểm tra kết quả trang.')
        except Exception as exc: self._error(exc)

    def _sync_zoom(self, factor):
        text = f'{factor * 100:.0f}%'
        self.document_bar.zoom_value.setText(text)
        self.zoom.blockSignals(True)
        index = self.zoom.findText(text)
        if index < 0:
            self.zoom.addItem(text)
            index = self.zoom.count() - 1
        self.zoom.setCurrentIndex(index)
        self.zoom.blockSignals(False)

    def _invalidate_raw_status(self):
        self.inspector.raw_status.setText('Chưa kiểm tra')
        self.status.lock_status.setText('RAW LOCK · Chưa kiểm tra')

    def _set_zoom(self):
        if self.canvas:
            self.canvas.set_zoom(float(self.zoom.currentText().rstrip('%')) / 100)

    def _set_tool(self):
        name = ['brush','eraser','rectangle','polygon','pan','zoom'][self.tools.currentIndex()]
        if hasattr(self, 'tool_buttons'):
            self.tool_buttons[name].setChecked(True)
        self.options.tool_label.setText(['Cọ mask', 'Tẩy mask', 'Chữ nhật', 'Lasso', 'Di chuyển', 'Zoom'][self.tools.currentIndex()])
        for control in (self.options.size_label, self.options.brush_slider, self.options.brush_value):
            control.setVisible(name in ('brush', 'eraser'))
        if self.canvas:
            self.canvas.tool = 'hand' if name == 'pan' else name
            self.canvas.brush_size = self.brush_size.value()

    def approve_mask(self):
        if self.current_page is None: return
        try:
            if not self.current_page.editor.mask.any():
                raise ValueError('Empty mask')
            self.current_page.session.approve_mask(); self.notice.setText('Đã duyệt mask hiện tại.')
        except Exception as exc: self._error(exc)

    def start_clean_selected(self):
        if self.current_page is None or self._mark_model is None:
            self.notice.setText('Đang xác định mark; vui lòng chờ.')
            return
        selected = self.inspector.mark_panel.selected_ids()
        if not selected:
            self.notice.setText('Hãy chọn ít nhất một mark để Clean.')
            return
        self._close_compare()
        self._start_mark_batch(selected)

    def clean_from_ui(self):
        if self.current_page is None:
            return
        if self._mark_model is None:
            self.notice.setText('Đang xác định mark; vui lòng chờ.')
            return
        selected = self.inspector.mark_panel.selected_ids()
        if not selected:
            selected = [mark.id for mark in self._mark_model.marks]
        if not selected:
            self.notice.setText('Mask đang rỗng; hãy đánh dấu vùng cần làm sạch.')
            return
        self._close_compare()
        self._start_mark_batch(selected)

    def _start_mark_batch(self, selected):
        if self.active_job is not None or self._mark_batch is not None:
            self.notice.setText('Clean đang chạy; vui lòng chờ.')
            return
        page = self.current_page
        try:
            if len(page.regions) != 1:
                raise ValueError('Dự án nhiều vùng cũ chưa hỗ trợ chọn mark tự động.')
            if not set(selected).issubset({mark.id for mark in self._mark_model.marks}):
                raise ValueError('STALE_REVISION')
            page.session.approve_mask()
            self._mark_batch = {'page': page, 'revision': self.workspace.store.current_revision(page.region),
                                'queue': list(selected), 'total': len(selected), 'done': 0, 'cancelled': False}
            self._invalidate_raw_status()
            self._mark_sync_future = self.workspace.sync_marks_async(page, self._mark_model, self._mark_batch['revision'])
            self.inspector.cancel_button.show()
            self.inspector.job_status.setText('Đang chuẩn bị mark…')
            self.notice.setText('Đang chuẩn bị mark để Clean…')
            self._sync_timer.start(50)
        except Exception as exc:
            self._mark_batch = None
            self._error(exc)

    def _poll_mark_sync(self):
        future = self._mark_sync_future
        if future is None or not future.done():
            return
        self._sync_timer.stop()
        self._mark_sync_future = None
        batch = self._mark_batch
        try:
            future.result()
            if batch is None or batch['cancelled']:
                raise ValueError('CANCELLED')
            if self.workspace.store.current_revision(batch['page'].region) != batch['revision']:
                raise ValueError('STALE_REVISION')
            self._submit_next_mark()
        except Exception as exc:
            self._mark_batch = None
            self.inspector.cancel_button.hide()
            self.inspector.job_status.setText('Tác vụ chưa hoàn tất')
            if str(exc) == 'CANCELLED':
                self.notice.setText('Đã hủy tác vụ.')
            else:
                self._error(exc)

    def _submit_next_mark(self):
        batch = self._mark_batch
        if batch is None:
            return
        if not batch['queue']:
            self._mark_batch = None
            self.inspector.cancel_button.hide()
            self.inspector.job_status.setText('Đã Clean các mark được chọn')
            self.notice.setText('Đã Clean các mark được chọn; các mark khác giữ nguyên.')
            if self.current_page is batch['page']:
                self.show_result(); self._schedule_mark_scan()
            return
        mark_id = batch['queue'].pop(0)
        self._job_page = batch['page']
        self.active_job = self.workspace.clean_mark(batch['page'], mark_id)
        self.inspector.cancel_button.show()
        self.inspector.job_status.setText(f'Đang Clean mark {batch["done"] + 1}/{batch["total"]}…')
        self.notice.setText('Đang Clean các mark đã chọn…')
        self._timer.start(50)

    def _poll_mark_batch(self):
        batch = self._mark_batch
        status = self.workspace.poll(self.active_job)
        if status in ('running', 'timeout_waiting'):
            if status == 'timeout_waiting':
                self.notice.setText('Quá thời gian chờ; đang chờ tác vụ GPU thực sự dừng.')
            return
        job, page = self.active_job, self._job_page
        self._timer.stop(); self.active_job = None; self._job_page = None
        try:
            if batch['cancelled'] or self.workspace.store.current_revision(page.region) != batch['revision']:
                self.workspace.cancel(job)
                raise ValueError('STALE_REVISION' if not batch['cancelled'] else 'CANCELLED')
            self.workspace.collect(page, job)
            batch['done'] += 1
            self._submit_next_mark()
        except Exception as exc:
            self._mark_batch = None
            self.inspector.cancel_button.hide()
            self.inspector.job_status.setText('Tác vụ chưa hoàn tất')
            if self.current_page is page:
                self._schedule_mark_scan()
            self._error(exc)

    def start_clean(self):
        if self.current_page is None: return
        self._close_compare()
        if self.active_job is not None or self._mark_batch is not None:
            self.notice.setText('Clean đang chạy; vui lòng chờ.'); return
        selected = self.inspector.mark_panel.selected_ids()
        if selected:
            self.start_clean_selected(); return
        if self.workspace.store.has_mark_groups(self.current_page.page_id):
            if self._mark_model is None:
                self.notice.setText('Đang xác định mark; vui lòng chờ.'); return
            self._start_mark_batch([mark.id for mark in self._mark_model.marks]); return
        try:
            if not self.current_page.editor.mask.any():
                raise ValueError('Empty mask')
            self.current_page.session.approve_mask()
            self._job_page = self.current_page
            self.active_job = self.workspace.clean(self.current_page)
            self._invalidate_raw_status()
            self.inspector.cancel_button.show()
            self.inspector.job_status.setText('Đang xử lý LaMa GPU…')
            self.notice.setText('Đang Clean…'); self._timer.start(50)
        except Exception as exc: self._error(exc)

    def cancel_clean(self):
        if self.active_job is None:
            if self._mark_batch is not None:
                self._mark_batch['cancelled'] = True
                self.notice.setText('Đang hủy chuẩn bị mark…')
            return
        if self._mark_batch is not None:
            self._mark_batch['cancelled'] = True
        confirmed = self.workspace.cancel(self.active_job)
        self.inspector.job_status.setText('Đang hủy tác vụ…')
        self.notice.setText('Đã hủy tác vụ.' if confirmed else 'Đã yêu cầu hủy; đang chờ tác vụ dừng.')

    def _poll(self):
        if self.active_job is None: return
        if self._mark_batch is not None:
            self._poll_mark_batch(); return
        status = self.workspace.poll(self.active_job)
        if status == 'timeout_waiting':
            self.notice.setText('Quá thời gian chờ; đang chờ tác vụ GPU thực sự dừng.')
            return
        if status == 'running': return
        job, page = self.active_job, self._job_page
        self._timer.stop(); self.active_job = None; self._job_page = None
        self.inspector.cancel_button.hide()
        try:
            self.workspace.collect(page, job)
            self.inspector.job_status.setText('Tác vụ hoàn tất')
            if page is self.current_page and not self.show_result(): return
            warnings = []
            if len(page.regions) > 1 and self.workspace.store.page_has_overlap(page.page_id):
                warnings.append('Các vùng chồng nhau; vùng ở sau thắng.')
            if any('TILE_SEAM_REVIEW' in (self.workspace.store.candidate_provenance(region) or {}).get('warnings', [])
                   for region in page.regions):
                warnings.append('Hãy kiểm tra đường nối tile.')
            self.notice.setText(' '.join(warnings + ['Đã có kết quả; có thể xem hoặc xuất PNG.']))
        except Exception as exc:
            self.inspector.job_status.setText('Tác vụ không hoàn tất')
            self._error(exc)

    def show_original(self):
        if self.canvas: self.canvas.show_original()

    def show_result(self):
        if self.current_page is None: return
        try:
            self.raw_button.setChecked(False)
            pixels = self.workspace.preview(self.current_page)
            if self._mark_model is not None:
                groups = self.workspace.store.list_mark_groups(self.current_page.page_id)
                done = {group['fingerprint'] for group in groups if group['has_candidate']}
                marks = tuple(mark for mark in self._mark_model.marks if mark.id in done)
                self._edit_snapshots[self.current_page.page_id] = (pixels.copy(), marks)
                self.canvas.set_edit_pixels(pixels)
            self.canvas.show_result(pixels)
            if len(self.current_page.regions) > 1 and self.workspace.store.page_has_overlap(self.current_page.page_id):
                self.notice.setText('Các vùng có phần chồng nhau; vùng ở sau thắng.')
            return True
        except Exception as exc:
            self._error(exc)
            return False

    def export_current(self):
        if self.current_page is None: return None
        if self._mark_batch is not None and self._mark_batch['page'] is self.current_page:
            self.notice.setText('Trang đang được Clean; hãy chờ tác vụ hoàn tất trước khi xuất.')
            return None
        if self.active_job is not None and self._job_page is self.current_page:
            self.notice.setText('Trang đang được Clean; hãy chờ tác vụ hoàn tất trước khi xuất.')
            return None
        if self._hidden_layers.get(self.current_page.page_id):
            self.notice.setText('Hãy hiện tất cả layer trước khi xuất; ẩn layer chỉ dùng để so sánh.')
            return None
        try:
            path = self.workspace.export(self.current_page)
            self.inspector.raw_status.setText('Đã kiểm tra')
            self.status.lock_status.setText('RAW LOCK · Đã kiểm tra')
            self.notice.setText('Đã xuất PNG'); self.notice.setToolTip(str(path)); return path
        except Exception as exc: self._error(exc); return None
