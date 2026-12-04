"""Assemble the editor chrome and bind it to the existing controller."""
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (QComboBox, QHBoxLayout, QLabel, QListView, QListWidget,
    QPushButton, QScrollArea, QSpinBox, QSplitter, QToolButton, QVBoxLayout, QWidget)

from core.ui.chrome import TitleBar, OptionsBar, ToolRail, DocumentBar, StatusBar
from core.ui.inspector import Inspector
from core.ui.theme import stylesheet


def build_workspace(window):
    root = QWidget(); root.setObjectName('workspace'); window.setCentralWidget(root)
    layout = QVBoxLayout(root); layout.setContentsMargins(0, 0, 0, 0); layout.setSpacing(0)
    window.title_bar = TitleBar(); layout.addWidget(window.title_bar)
    window.options = OptionsBar(); layout.addWidget(window.options)
    workspace = QHBoxLayout(); workspace.setSpacing(0); layout.addLayout(workspace, 1)
    window.rail = ToolRail(); workspace.addWidget(window.rail)
    window.splitter = QSplitter(); workspace.addWidget(window.splitter, 1)

    window.left_panel = QWidget(); window.left_panel.setObjectName('panel')
    left = QVBoxLayout(window.left_panel); left.setContentsMargins(8, 8, 8, 8); left.setSpacing(8)
    heading = QHBoxLayout(); heading.addWidget(QLabel('Trang')); heading.addStretch()
    window.page_count = QLabel('00'); window.page_count.setObjectName('chromeMuted'); heading.addWidget(window.page_count)
    left.addLayout(heading)
    window.pages = QListWidget(); window.pages.setObjectName('pageList')
    window.pages.setToolTip('Chọn trang để chỉnh sửa')
    window.pages.setViewMode(QListView.ViewMode.IconMode)
    window.pages.setResizeMode(QListView.ResizeMode.Adjust)
    window.pages.setMovement(QListView.Movement.Static)
    window.pages.setIconSize(QSize(100, 104)); window.pages.setGridSize(QSize(124, 142))
    window.pages.currentRowChanged.connect(window._select_page); left.addWidget(window.pages)
    window.splitter.addWidget(window.left_panel)

    window.center = QWidget(); window.center.setObjectName('canvasArea')
    window.center_layout = QVBoxLayout(window.center); window.center_layout.setContentsMargins(0, 0, 0, 0); window.center_layout.setSpacing(0)
    window.document_bar = DocumentBar(); window.center_layout.addWidget(window.document_bar)
    window.empty = QWidget(); window.empty.setObjectName('canvasArea'); empty = QVBoxLayout(window.empty)
    empty.addStretch(); title = QLabel('Bắt đầu với một trang'); title.setObjectName('emptyTitle'); title.setAlignment(Qt.AlignmentFlag.AlignCenter); empty.addWidget(title)
    description = QLabel('Mở ảnh truyện để đánh dấu vùng cần làm sạch.'); description.setObjectName('muted'); description.setAlignment(Qt.AlignmentFlag.AlignCenter); empty.addWidget(description)
    actions = QHBoxLayout(); actions.addStretch()
    window.empty_open_button = QPushButton('Mở ảnh'); window.empty_open_button.setObjectName('primary'); window.empty_open_button.clicked.connect(window.open_dialog); actions.addWidget(window.empty_open_button)
    folder = QPushButton('Mở thư mục'); folder.clicked.connect(window.open_folder); actions.addWidget(folder); actions.addStretch(); empty.addLayout(actions); empty.addStretch()
    window.center_layout.addWidget(window.empty, 1); window.splitter.addWidget(window.center)

    window.right_panel = QScrollArea(); window.right_panel.setWidgetResizable(True)
    window.inspector = Inspector(); window.right_panel.setWidget(window.inspector)
    window.details = window.inspector.details; window.layer_list = window.inspector.layer_list
    window.layer_list.currentRowChanged.connect(window._layer_selected)
    window.splitter.addWidget(window.right_panel)
    window.splitter.setStretchFactor(0, 0); window.splitter.setStretchFactor(1, 1); window.splitter.setStretchFactor(2, 0)
    window.splitter.setSizes([142, 780, 276])
    window.status = StatusBar(); layout.addWidget(window.status)
    window.coordinates = window.status.coordinates; window.notice = window.status.message

    window.tools = QComboBox(window); window.tools.addItems(['Cọ', 'Tẩy', 'Hình chữ nhật', 'Đa giác', 'Di chuyển', 'Zoom']); window.tools.hide()
    window.tools.currentIndexChanged.connect(window._set_tool)
    window.brush_size = QSpinBox(window); window.brush_size.setRange(1, 200); window.brush_size.setValue(1); window.brush_size.hide()
    window.options.brush_slider.valueChanged.connect(window.brush_size.setValue)
    window.brush_size.valueChanged.connect(window.options.brush_slider.setValue)
    window.brush_size.valueChanged.connect(window._set_tool)
    window.options.opacity_slider.valueChanged.connect(lambda value: window.canvas and window.canvas.set_mask_opacity(value / 100))
    window.regions = QComboBox(window); window.regions.hide(); window.regions.currentIndexChanged.connect(window._select_region)
    window.zoom = QComboBox(window); window.zoom.addItems(['25%', '100%', '400%']); window.zoom.setCurrentIndex(1); window.zoom.hide(); window.zoom.currentIndexChanged.connect(window._set_zoom)

    window.tool_buttons = {key: window.rail.buttons[key] for key in ('brush', 'eraser', 'rectangle', 'polygon', 'pan', 'zoom')}
    for index, name in enumerate(('brush', 'eraser', 'rectangle', 'polygon', 'pan', 'zoom')):
        window.tool_buttons[name].clicked.connect(lambda checked=False, i=index: window._choose_tool(i))
    window.rail.buttons['zoom'].setEnabled(True); window.rail.buttons['zoom'].setToolTip('Phóng to / thu nhỏ (Z)')
    window.left_toggle = window.rail.buttons['pages']; window.right_toggle = window.rail.buttons['inspector']
    window.left_toggle.clicked.connect(lambda: window.left_panel.setVisible(window.left_panel.isHidden()))
    window.right_toggle.clicked.connect(lambda: window.right_panel.setVisible(window.right_panel.isHidden()))
    window.inspector.collapse_button.clicked.connect(window.right_toggle.click)
    window.rail.buttons['focus'].clicked.connect(window._toggle_focus)
    window.rail.buttons['mask'].toggled.connect(lambda visible: window.canvas and window.canvas.set_mask_visible(visible))
    window.rail.buttons['mask'].toggled.connect(window.inspector.mask_toggle.setChecked)
    window.inspector.mask_toggle.toggled.connect(window.rail.buttons['mask'].setChecked)
    for button in (window.rail.buttons['compare'], window.document_bar.buttons['compare']):
        button.setEnabled(True); button.setCheckable(True)
        button.setToolTip('So sánh RAW với kết quả hiện tại (C)')
        button.toggled.connect(window._toggle_compare)

    for key, callback in [('open', window.open_dialog), ('undo', lambda: window.canvas and window.canvas.undo()), ('redo', lambda: window.canvas and window.canvas.redo()), ('redraw', window.clean_from_ui), ('export', window.export_current)]:
        window.options.buttons[key].clicked.connect(callback)
    for control, callback in [(window.inspector.add_button, window.add_region), (window.inspector.up_button, lambda: window.move_region(-1)), (window.inspector.down_button, lambda: window.move_region(1)), (window.inspector.clean_button, window.clean_from_ui), (window.inspector.cancel_button, window.cancel_clean)]:
        control.clicked.connect(callback)
    window.raw_button = window.document_bar.buttons['raw']; window.raw_button.toggled.connect(window._set_raw_view)
    window.document_bar.buttons['minus'].clicked.connect(lambda: window._zoom_by(1 / 1.2))
    window.document_bar.buttons['plus'].clicked.connect(lambda: window._zoom_by(1.2))
    window.document_bar.buttons['fit'].clicked.connect(lambda: window.canvas and window.canvas.fit_width())

    # Retain programmatic controls used by existing integrations while the visible
    # chrome uses icon buttons.
    window.result_button = QToolButton(); window.result_button.setObjectName('chromeButton'); window._set_icon(window.result_button, 'image'); window.result_button.setFixedSize(36, 34); window.result_button.setToolTip('Xem kết quả đã xử lý'); window.result_button.setAccessibleName('Xem kết quả đã xử lý'); window.result_button.clicked.connect(window.show_result)
    window.document_bar.layout().insertWidget(5, window.result_button)
    window.export_button = QPushButton('Xuất PNG', window); window.export_button.hide(); window.export_button.clicked.connect(window.export_current)
    window.theme_selector = QComboBox(window); window.theme_selector.addItems(['Tối graphite', 'Sáng']); window.theme_selector.hide()
    window.theme_selector.setCurrentIndex(0 if window.theme_name == 'dark' else 1); window.theme_selector.currentIndexChanged.connect(window._change_theme)
    window.setStyleSheet(stylesheet(window.theme_name))
    window._focus_visibility = None
    window.focus_action = QAction('Chế độ tập trung', window); window.focus_action.setShortcut(QKeySequence('F')); window.focus_action.triggered.connect(window._toggle_focus); window.addAction(window.focus_action)
    for sequence, callback in [('Ctrl+O', window.open_dialog), ('Ctrl+E', window.export_current), ('Ctrl+Return', window.clean_from_ui), ('Ctrl+Z', lambda: window.canvas and window.canvas.undo()), ('Ctrl+Shift+Z', lambda: window.canvas and window.canvas.redo()), ('K', window.rail.buttons['mask'].click), ('R', window.raw_button.click), ('C', window.rail.buttons['compare'].click), ('0', lambda: window.canvas and window.canvas.fit_width()), ('+', lambda: window._zoom_by(1.2)), ('-', lambda: window._zoom_by(1 / 1.2))]:
        action = QAction(window); action.setShortcut(QKeySequence(sequence)); action.triggered.connect(callback); window.addAction(action)
    for key, index in [('B', 0), ('E', 1), ('M', 2), ('L', 3), ('H', 4), ('Z', 5)]:
        action = QAction(window); action.setShortcut(QKeySequence(key)); action.triggered.connect(lambda checked=False, i=index: window._choose_tool(i)); window.addAction(action)
