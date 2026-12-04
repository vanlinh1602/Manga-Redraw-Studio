import os
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
import time
import numpy as np
from PIL import Image
from PySide6.QtWidgets import QApplication
from core.application.workspace import Workspace
from core.ui.main_window import MainWindow

class WindowFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app = QApplication.instance() or QApplication([])

    def test_open_edit_clean_export_without_result_review(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name); source = root / 'han.png'
        img = np.full((700,450,3), 180, np.uint8); img[6:8,6:8] = 0
        Image.fromarray(img).save(source)
        workspace = Workspace(root / 'project',root / 'exports'); self.addCleanup(workspace.close)
        window = MainWindow(workspace); self.addCleanup(window.close)
        window.open_paths([source]); window.show(); self.app.processEvents()
        self.assertIsNotNone(window.current_page)
        window.grab(); self.app.processEvents()
        self.assertGreater(window.center.width(), 350)
        page = window.current_page
        page.editor.rectangle((6,6),(8,8)); page.save_edit()
        window.approve_mask(); window.start_clean()
        deadline = time.monotonic() + 10
        while window.active_job is not None and time.monotonic() < deadline:
            self.app.processEvents(); time.sleep(0.01)
        self.assertIsNone(window.active_job)
        self.assertFalse(hasattr(window.inspector, 'review_button'))
        output = window.export_current()
        self.assertTrue(output.is_file())
        with Image.open(output) as result:
            arr = np.array(result)
        self.assertTrue(np.array_equal(arr[0,0], img[0,0]))
        self.assertTrue((arr[6:8,6:8] != 0).any())

    def test_region_controls_keep_edits_separate_and_change_order(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name); source = root/'test.png'
        Image.new('RGB',(16,16),'white').save(source)
        workspace = Workspace(root/'project',root/'exports'); self.addCleanup(workspace.close)
        window = MainWindow(workspace); self.addCleanup(window.close)
        window.open_paths([source]); page = window.current_page
        page.editor.rectangle((1,1),(4,4)); page.save_edit()
        window.add_region()
        self.assertEqual(len(page.regions), 2)
        self.assertFalse(page.editor.mask.any())
        page.editor.rectangle((8,8),(12,12)); page.save_edit()
        second = page.region
        window.move_region(-1)
        self.assertEqual(page.regions[0], second)
        window.regions.setCurrentIndex(1)
        self.assertEqual(page.editor.mask[1,1], 255)
        self.assertEqual(page.editor.mask[8,8], 0)

    def test_two_regions_export_without_review_and_show_overlap_warning(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name); source = root/'test.png'
        Image.new('RGB',(16,16),'white').save(source)
        def backend(image, mask):
            return (0,0,16,16), np.zeros((16,16,3), np.uint8)
        workspace = Workspace(root/'project',root/'exports', backend); self.addCleanup(workspace.close)
        window = MainWindow(workspace); self.addCleanup(window.close)
        window.open_paths([source]); page = window.current_page
        page.editor.rectangle((1,1),(8,8)); page.save_edit(); window.approve_mask()
        window.start_clean(); window.active_job.future.result(timeout=10); window._poll()
        window.add_region()
        page.editor.rectangle((5,5),(12,12)); page.save_edit(); window.approve_mask()
        window.start_clean(); window.active_job.future.result(timeout=10); window._poll()
        self.assertIn('chồng nhau', window.notice.text())
        self.assertTrue(window.export_current().is_file())
        window.move_region(-1)
        self.assertTrue(window.export_current().is_file())

    def test_preview_error_remains_visible_after_worker_finishes(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name); source = root / 'a.png'
        Image.new('RGB',(16,16),'white').save(source)
        workspace = Workspace(root/'project',root/'exports'); self.addCleanup(workspace.close)
        window = MainWindow(workspace); window.show(); self.addCleanup(window.close)
        window.open_paths([source]); self.app.processEvents()
        page = window.current_page
        page.editor.rectangle((3,3),(5,5)); page.save_edit(); window.approve_mask()
        with patch.object(workspace, 'preview', side_effect=ValueError('preview failed')):
            window.start_clean(); window.active_job.future.result(timeout=10)
            window._poll()
        self.assertIn('preview failed', window.notice.text())

    def test_zoom_indicator_tracks_canvas_scale(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name); source = root/'test.png'
        Image.new('RGB',(100,100),'white').save(source)
        workspace = Workspace(root/'project',root/'exports'); self.addCleanup(workspace.close)
        window = MainWindow(workspace); window.show(); self.addCleanup(window.close)
        window.open_paths([source]); self.app.processEvents()
        window.canvas.set_zoom(4.0)
        self.assertEqual(window.zoom.currentText(), '400%')
        window.zoom.setCurrentIndex(0)
        self.assertAlmostEqual(window.canvas.transform().m11(), .25)

    def test_clean_without_mask_approval_shows_actionable_message(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name); source = root/'test.png'
        Image.new('RGB',(10,10),'white').save(source)
        workspace = Workspace(root/'project',root/'exports'); self.addCleanup(workspace.close)
        window = MainWindow(workspace); window.show(); self.addCleanup(window.close)
        window.open_paths([source]); window.start_clean()
        self.assertNotIn('MASK_NOT_APPROVED', window.notice.text())
        self.assertIn('mask', window.notice.text().lower())
        self.assertIsNone(window.active_job)

    def test_clean_approves_current_mask_and_visibility_is_preview_only(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name); source = root/'test.png'
        Image.new('RGB', (16,16), 'white').save(source)
        def backend(image, mask):
            return (0,0,16,16), np.zeros((16,16,3), np.uint8)
        workspace = Workspace(root/'project',root/'exports', backend); self.addCleanup(workspace.close)
        window = MainWindow(workspace); self.addCleanup(window.close)
        window.open_paths([source]); page = window.current_page
        page.editor.rectangle((1,1),(4,4)); page.save_edit()
        window.start_clean(); window.active_job.future.result(timeout=10); window._poll()
        self.assertTrue(workspace.store.load_mask(page.region, workspace.store.current_revision(page.region)).approved)
        window._toggle_layer_visibility(page.region)
        self.assertEqual(workspace.preview_visible(page, set())[1,1,0], 255)
        self.assertIsNone(window.export_current())
        self.assertIn('hiện tất cả', window.notice.text())
        window._toggle_layer_visibility(page.region)
        self.assertEqual(workspace.preview_visible(page, {page.region})[1,1,0], 0)

    def test_approve_empty_mask_shows_actionable_message(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name); source = root/'test.png'
        Image.new('RGB',(10,10),'white').save(source)
        workspace = Workspace(root/'project',root/'exports'); self.addCleanup(workspace.close)
        window = MainWindow(workspace); window.show(); self.addCleanup(window.close)
        window.open_paths([source]); window.approve_mask()
        self.assertIn('mask', window.notice.text().lower())
        self.assertNotIn('None', window.notice.text())

    def test_timeout_waits_for_worker_and_never_shows_candidate(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name); source = root/'test.png'
        Image.new('RGB',(10,10),'white').save(source)
        workspace = Workspace(root/'project',root/'exports'); self.addCleanup(workspace.close)
        window = MainWindow(workspace); self.addCleanup(window.close)
        window.open_paths([source])
        sentinel = object()
        window.active_job = sentinel
        window._job_page = window.current_page
        with patch.object(workspace, 'poll', return_value='timeout_waiting'), patch.object(workspace, 'collect') as collect:
            window._poll()
            self.assertIs(window.active_job, sentinel)
            self.assertIn('chờ', window.notice.text())
            collect.assert_not_called()
        with patch.object(workspace, 'poll', return_value='timed_out'), patch.object(workspace, 'collect', side_effect=ValueError('TIMEOUT')):
            window._poll()
            self.assertIsNone(window.active_job)
            self.assertIn('Quá thời gian', window.notice.text())

if __name__ == '__main__': unittest.main()
