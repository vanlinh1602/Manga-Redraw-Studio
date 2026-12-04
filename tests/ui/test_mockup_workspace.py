import os
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
import tempfile
import unittest
from threading import Event
from pathlib import Path
from PIL import Image
import numpy as np
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from core.application.workspace import Workspace
from core.ui.main_window import MainWindow


class MockupWorkspaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_page_and_inspector_reflect_real_workspace(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        workspace = Workspace(root / 'project', root / 'exports'); self.addCleanup(workspace.close)
        window = MainWindow(workspace, config_dir=root / 'config'); self.addCleanup(window.close)
        self.assertEqual(window.page_count.text(), '00')
        self.assertIn('chưa', window.inspector.raw_status.text().lower())
        source = root / 'page.png'; Image.new('RGB', (80, 200), 'white').save(source)
        window.open_paths([source])
        self.assertEqual(window.page_count.text(), '01')
        self.assertIn('80', window.inspector.raw_dimensions.text())
        self.assertIn('200', window.inspector.raw_dimensions.text())
        self.assertFalse(window.pages.item(0).icon().isNull())
        self.assertIn('page.png', window.document_bar.filename.text())

    def test_inspector_regions_and_job_controls_follow_real_state(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        release = Event(); self.addCleanup(release.set)
        def backend(image, mask):
            release.wait(5)
            return (0, 0, 20, 30), np.zeros((30, 20, 3), np.uint8)
        workspace = Workspace(root / 'project', root / 'exports', backend); self.addCleanup(workspace.close)
        window = MainWindow(workspace, config_dir=root / 'config'); self.addCleanup(window.close)
        source = root / 'page.png'; Image.new('RGB', (20, 30), 'white').save(source)
        window.show(); window.open_paths([source]); self.app.processEvents()
        self.assertTrue(window.inspector.region_section.isHidden())
        self.assertTrue(window.inspector.cancel_button.isHidden())
        page = window.current_page; page.editor.rectangle((1, 1), (5, 5)); page.save_edit()
        window.start_clean(); self.assertFalse(window.inspector.cancel_button.isHidden())
        release.set(); window.active_job.future.result(timeout=10); window._poll()
        self.assertTrue(window.inspector.cancel_button.isHidden())

    def test_inspector_mask_switch_tracks_canvas_and_toolbar(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        workspace = Workspace(root / 'project', root / 'exports'); self.addCleanup(workspace.close)
        window = MainWindow(workspace, config_dir=root / 'config'); self.addCleanup(window.close)
        source = root / 'page.png'; Image.new('RGB', (20, 30), 'white').save(source)
        window.open_paths([source])
        window.inspector.mask_toggle.setChecked(False)
        self.assertFalse(window.rail.buttons['mask'].isChecked())
        self.assertFalse(window.canvas._overlay.isVisible())
        window.rail.buttons['mask'].click()
        self.assertTrue(window.inspector.mask_toggle.isChecked())
        window.show(); self.app.processEvents()
        QTest.mouseClick(window.inspector.mask_toggle, Qt.MouseButton.LeftButton, pos=QPoint(28, 10))
        self.assertFalse(window.rail.buttons['mask'].isChecked())

    def test_marks_share_page_mask_without_manual_region_controls(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        workspace = Workspace(root / 'project', root / 'exports'); self.addCleanup(workspace.close)
        window = MainWindow(workspace, config_dir=root / 'config'); self.addCleanup(window.close)
        source = root / 'page.png'; Image.new('RGB', (20, 30), 'white').save(source)
        window.open_paths([source]); page = window.current_page
        page.editor.rectangle((1, 1), (4, 4)); page.editor.rectangle((14, 20), (18, 25)); page.save_edit()
        self.assertTrue(window.inspector.region_section.isHidden())
        self.assertEqual(len(page.regions), 1)
        self.assertEqual(page.editor.mask[2, 2], 255)
        self.assertEqual(page.editor.mask[22, 16], 255)

    def test_mask_display_does_not_change_pixels(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        workspace = Workspace(root / 'project', root / 'exports'); self.addCleanup(workspace.close)
        window = MainWindow(workspace, config_dir=root / 'config'); self.addCleanup(window.close)
        source = root / 'page.png'; Image.new('RGB', (20, 30), 'white').save(source)
        window.open_paths([source]); page = window.current_page
        page.editor.rectangle((1, 1), (5, 5)); page.save_edit()
        before = page.editor.mask.copy()
        window.rail.buttons['mask'].click()
        self.assertFalse(window.canvas._overlay.isVisible())
        window.rail.buttons['mask'].click()
        self.assertTrue(window.canvas._overlay.isVisible())
        self.assertTrue((before == page.editor.mask).all())

    def test_switching_pages_restores_zoom(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        workspace = Workspace(root / 'project', root / 'exports'); self.addCleanup(workspace.close)
        window = MainWindow(workspace, config_dir=root / 'config'); self.addCleanup(window.close)
        first = root / 'a.png'; second = root / 'b.png'
        Image.new('RGB', (100, 100), 'white').save(first)
        Image.new('RGB', (100, 100), 'white').save(second)
        window.open_paths([first, second]); window.canvas.set_zoom(4.0)
        window.pages.setCurrentRow(1); window.canvas.set_zoom(.25)
        window.pages.setCurrentRow(0)
        self.assertAlmostEqual(window.canvas.transform().m11(), 4.0)

    def test_compare_uses_current_candidate_and_closes_for_edit(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        def backend(image, mask):
            return (0, 0, 20, 30), np.zeros((30, 20, 3), np.uint8)
        workspace = Workspace(root / 'project', root / 'exports', backend); self.addCleanup(workspace.close)
        window = MainWindow(workspace, config_dir=root / 'config'); self.addCleanup(window.close)
        source = root / 'page.png'; Image.new('RGB', (20, 30), 'white').save(source)
        window.open_paths([source]); page = window.current_page
        page.editor.rectangle((1, 1), (5, 5)); page.save_edit()
        window.start_clean(); window.active_job.future.result(timeout=10); window._poll()
        window.raw_button.setChecked(True)
        window.show_result()
        self.assertFalse(window.raw_button.isChecked())
        window.inspector.raw_status.setText('Đã kiểm tra PNG')
        window.start_clean()
        self.assertEqual(window.inspector.raw_status.text(), 'Chưa kiểm tra')
        window.active_job.future.result(timeout=10); window._poll()
        window.rail.buttons['compare'].click()
        self.assertIsNotNone(window._comparison)
        self.assertTrue(window.document_bar.buttons['compare'].isChecked())
        window.tool_buttons['eraser'].click()
        self.assertIsNone(window._comparison)
        self.assertEqual(window.canvas.tool, 'eraser')
