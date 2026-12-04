import os
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
import unittest
import tempfile
from concurrent.futures import Future
from threading import Event
from pathlib import Path
import numpy as np
from PIL import Image
from PySide6.QtCore import Qt, QPoint
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest

from core.application.mark_selection import MarkSelection
from core.application.workspace import Workspace
from core.ui.mark_panel import MarkPanel
from core.ui.main_window import MainWindow


class MarkPanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_lists_real_groups_and_returns_checked_ids(self):
        mask = np.zeros((100, 100), np.uint8); mask[2, 2] = mask[80, 80] = 255
        groups = MarkSelection(mask)
        panel = MarkPanel(); self.addCleanup(panel.close)
        panel.set_marks(groups.marks)
        self.assertEqual(panel.list.count(), 2)
        self.assertEqual(panel.selected_ids(), [])
        panel.list.item(1).setCheckState(Qt.CheckState.Checked)
        self.assertEqual(panel.selected_ids(), [groups.marks[1].id])

    def test_refresh_discards_selection_for_changed_mark(self):
        mask = np.zeros((100, 100), np.uint8); mask[2, 2] = mask[80, 80] = 255
        groups = MarkSelection(mask)
        panel = MarkPanel(); self.addCleanup(panel.close)
        panel.set_marks(groups.marks)
        panel.list.item(0).setCheckState(Qt.CheckState.Checked)
        mask[3, 3] = 255
        panel.set_marks(MarkSelection(mask).marks)
        self.assertEqual(panel.selected_ids(), [])

    def test_eye_can_be_activated_with_mouse_and_keyboard(self):
        mask = np.zeros((40, 40), np.uint8); mask[2, 2] = 255
        mark = MarkSelection(mask).marks[0]
        panel = MarkPanel(); self.addCleanup(panel.close)
        panel.set_marks((mark,)); panel.resize(300, 150); panel.show()
        self.app.processEvents()
        events = []
        panel.visibility_requested.connect(events.append)
        rect = panel.list.visualItemRect(panel.list.item(0))
        QTest.mouseClick(panel.list.viewport(), Qt.MouseButton.LeftButton,
                         pos=rect.center() + QPoint(rect.width() // 2 - 15, 0))
        panel.list.setCurrentRow(0)
        QTest.keyClick(panel.list, Qt.Key.Key_H, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(events, [mark.id, mark.id])

    def test_editor_finds_marks_and_ignores_old_scan_results(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name); source = root / 'page.png'
        Image.new('RGB', (120, 120), 'white').save(source)
        workspace = Workspace(root / 'project', root / 'exports'); self.addCleanup(workspace.close)
        window = MainWindow(workspace, config_dir=root / 'config'); self.addCleanup(window.close)
        window.open_paths([source]); page = window.current_page
        page.editor.rectangle((2, 2), (5, 5)); page.editor.rectangle((90, 90), (94, 94)); page.save_edit()
        window._mask_changed()
        for _ in range(50):
            QTest.qWait(20)
            if window._mark_model is not None:
                break
        self.assertIsNotNone(window._mark_model)
        self.assertEqual(window.inspector.mark_panel.list.count(), 2)
        old = Future(); old.set_result(MarkSelection(np.zeros((120, 120), np.uint8)))
        window._marks_ready(window._mark_generation - 1, page.page_id, old)
        self.assertEqual(window.inspector.mark_panel.list.count(), 2)

    def test_clean_selected_marks_preserves_other_results_and_shows_comparison(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name); source = root / 'page.png'
        Image.new('RGB', (120, 120), 'white').save(source)
        def backend(image, mask):
            return (0, 0, 120, 120), np.zeros((120, 120, 3), np.uint8)
        workspace = Workspace(root / 'project', root / 'exports', backend); self.addCleanup(workspace.close)
        window = MainWindow(workspace, config_dir=root / 'config'); self.addCleanup(window.close)
        window.open_paths([source]); page = window.current_page
        page.editor.rectangle((2, 2), (5, 5)); page.editor.rectangle((90, 90), (94, 94)); page.save_edit()
        window._mask_changed()
        def wait_for_scan():
            for _ in range(500):
                QTest.qWait(20)
                if window._mark_model is not None:
                    return
            self.fail('Mark scan did not complete')
        def wait_for_job():
            for _ in range(500):
                QTest.qWait(20)
                if window.active_job is None and window._mark_batch is None:
                    return
            self.fail('Mark clean did not complete')
        wait_for_scan(); panel = window.inspector.mark_panel
        panel.list.item(0).setCheckState(Qt.CheckState.Checked)
        window.inspector.clean_button.click(); wait_for_job(); wait_for_scan()
        first = workspace.preview(page)
        self.assertTrue((first[3, 3] == 0).all()); self.assertTrue((first[91, 91] == 255).all())
        window.canvas.show_edit()
        self.assertEqual(window.canvas._base.pixmap().toImage().pixelColor(3, 3).red(), 0)
        panel.list.item(0).setCheckState(Qt.CheckState.Unchecked)
        panel.list.item(1).setCheckState(Qt.CheckState.Checked)
        panel.clean_button.click(); wait_for_job(); wait_for_scan()
        both = workspace.preview(page)
        self.assertTrue((both[3, 3] == 0).all()); self.assertTrue((both[91, 91] == 0).all())
        window.show_result()
        mark_id = window._mark_model.marks[0].id
        panel.list.eye_clicked.emit(mark_id)
        displayed = window.canvas._base.pixmap().toImage()
        self.assertEqual(displayed.pixelColor(3, 3).red(), 255)
        self.assertEqual(displayed.pixelColor(91, 91).red(), 0)
        window.canvas.show_edit()
        overlay = window.canvas._overlay.pixmap().toImage()
        self.assertEqual(overlay.pixelColor(3, 3).alpha(), 0)
        self.assertEqual(overlay.pixelColor(91, 91).alpha(), 255)
        self.assertEqual(page.editor.mask[3, 3], 255)
        window.show_result()
        np.testing.assert_array_equal(workspace.preview(page), both)
        with Image.open(workspace.export(page)) as exported:
            np.testing.assert_array_equal(np.array(exported), both)
        panel.list.eye_clicked.emit(mark_id)
        self.assertEqual(window.canvas._base.pixmap().toImage().pixelColor(3, 3).red(), 0)
        panel.list.setCurrentRow(0); panel.view_button.click()
        self.assertIsNotNone(window._comparison)

    def test_adding_mark_keeps_unchanged_result_visible_and_exports_it(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name); source = root / 'page.png'
        Image.new('RGB', (120, 120), 'white').save(source)
        def backend(image, mask):
            return (0, 0, 120, 120), np.zeros((120, 120, 3), np.uint8)
        workspace = Workspace(root / 'project', root / 'exports', backend); self.addCleanup(workspace.close)
        window = MainWindow(workspace, config_dir=root / 'config'); self.addCleanup(window.close)
        window.open_paths([source]); page = window.current_page
        def wait_until(predicate):
            for _ in range(500):
                QTest.qWait(20)
                if predicate(): return
            self.fail('Timed out waiting for mark operation')
        page.editor.rectangle((2, 2), (6, 6)); page.save_edit(); window._mask_changed()
        wait_until(lambda: window._mark_model is not None)
        window.inspector.mark_panel.list.item(0).setCheckState(Qt.CheckState.Checked)
        window.start_clean_selected()
        wait_until(lambda: window._mark_batch is None and window._mark_model is not None)
        window.canvas.show_edit()
        self.assertEqual(window.canvas._base.pixmap().toImage().pixelColor(3, 3).red(), 0)
        page.editor.rectangle((90, 90), (94, 94)); page.save_edit(); window._mask_changed()
        wait_until(lambda: window._mark_model is not None)
        self.assertEqual(window.canvas._base.pixmap().toImage().pixelColor(3, 3).red(), 0)
        panel = window.inspector.mark_panel
        panel.list.item(0).setCheckState(Qt.CheckState.Unchecked)
        panel.list.item(1).setCheckState(Qt.CheckState.Checked)
        window.start_clean_selected()
        wait_until(lambda: window._mark_batch is None and window._mark_model is not None)
        with Image.open(workspace.export(page)) as exported:
            pixels = np.array(exported)
        self.assertEqual(pixels[3, 3, 0], 0)
        self.assertEqual(pixels[91, 91, 0], 0)
        # Editing an existing mark invalidates only that mark's cached preview.
        window.canvas.show_edit()
        page.editor.rectangle((4, 5), (7, 7)); page.save_edit(); window._mask_changed()
        wait_until(lambda: window._mark_model is not None)
        shown = window.canvas._base.pixmap().toImage()
        self.assertEqual(shown.pixelColor(3, 3).red(), 255)
        self.assertEqual(shown.pixelColor(91, 91).red(), 0)

    def test_mark_checks_do_not_carry_over_to_another_page(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        for name in ('a.png', 'b.png'):
            Image.new('RGB', (50, 50), 'white').save(root / name)
        workspace = Workspace(root / 'project', root / 'exports'); self.addCleanup(workspace.close)
        window = MainWindow(workspace, config_dir=root / 'config'); self.addCleanup(window.close)
        window.open_paths([root / 'a.png', root / 'b.png'])
        first = window.current_page; first.editor.rectangle((1, 1), (4, 4)); first.save_edit(); window._mask_changed()
        for _ in range(100):
            QTest.qWait(20)
            if window._mark_model is not None: break
        window.inspector.mark_panel.list.item(0).setCheckState(Qt.CheckState.Checked)
        window.pages.setCurrentRow(1)
        second = window.current_page; second.editor.rectangle((1, 1), (4, 4)); second.save_edit(); window._mask_changed()
        for _ in range(100):
            QTest.qWait(20)
            if window._mark_model is not None: break
        self.assertEqual(window.inspector.mark_panel.selected_ids(), [])

    def test_export_is_blocked_while_selected_mark_is_running(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name); source = root / 'page.png'
        Image.new('RGB', (50, 50), 'white').save(source)
        entered, release = Event(), Event()
        def backend(image, mask):
            entered.set(); release.wait(5)
            return (0, 0, 50, 50), np.zeros((50, 50, 3), np.uint8)
        workspace = Workspace(root / 'project', root / 'exports', backend); self.addCleanup(workspace.close)
        self.addCleanup(release.set)
        window = MainWindow(workspace, config_dir=root / 'config'); self.addCleanup(window.close)
        window.open_paths([source]); page = window.current_page
        page.editor.rectangle((1, 1), (4, 4)); page.save_edit(); window._mask_changed()
        for _ in range(100):
            QTest.qWait(20)
            if window._mark_model is not None: break
        window.inspector.mark_panel.list.item(0).setCheckState(Qt.CheckState.Checked)
        window.start_clean_selected()
        for _ in range(250):
            if entered.is_set(): break
            QTest.qWait(20)
        self.assertTrue(entered.is_set())
        self.assertIsNone(window.export_current())
        self.assertIn('đang', window.notice.text().lower())
        release.set(); window.active_job.future.result(timeout=10); window._poll()
