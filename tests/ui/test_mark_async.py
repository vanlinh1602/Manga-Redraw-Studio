import os
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
import tempfile
import unittest
from pathlib import Path
from threading import Event

from PIL import Image
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from core.application.workspace import Workspace
from core.ui.main_window import MainWindow


class MarkAsyncTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_cancel_during_sync_keeps_ui_responsive_and_never_submits(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); source = root / 'page.png'
            Image.new('RGB', (100, 100), 'white').save(source)
            entered, release, submitted = Event(), Event(), Event()
            def backend(image, mask):
                submitted.set()
                raise AssertionError('cancelled job submitted')
            workspace = Workspace(root / 'project', root / 'exports', backend)
            window = MainWindow(workspace, config_dir=root / 'config')
            original = workspace.store.sync_mark_groups_in_worker
            def delayed(*args):
                entered.set()
                if not release.wait(10):
                    raise RuntimeError('test timeout')
                return original(*args)
            workspace.store.sync_mark_groups_in_worker = delayed
            try:
                window.open_paths([source]); page = window.current_page
                page.editor.rectangle((3, 3), (8, 8)); page.save_edit(); window._mask_changed()
                for _ in range(250):
                    QTest.qWait(20)
                    if window._mark_model is not None: break
                self.assertIsNotNone(window._mark_model)
                window.inspector.mark_panel.list.item(0).setCheckState(Qt.CheckState.Checked)
                window.start_clean_selected()
                self.assertTrue(entered.wait(5))
                self.assertIsNone(window.export_current())
                window.cancel_clean()
                release.set()
                for _ in range(500):
                    QTest.qWait(20)
                    if window._mark_batch is None: break
                self.assertIsNone(window._mark_batch)
                self.assertFalse(submitted.is_set())
            finally:
                release.set(); window.close(); workspace.close()
