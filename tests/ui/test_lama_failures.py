import os
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
from contextlib import ExitStack
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from PIL import Image
import numpy as np
from PySide6.QtWidgets import QApplication

from core.application.workspace import Workspace
from core.engines.lama_backend import LamaBackend
from core.engines.lama_loader import _CHECKPOINT
from core.ui.main_window import MainWindow


class LamaFailureFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_backend_failures_are_visible_without_applying_or_falling_back(self):
        cases = (
            ('MODEL_MISSING', 'thiếu model', 'approved_for_declared_use'),
            ('MODEL_HASH_MISMATCH', 'checksum', 'approved_for_declared_use'),
            ('LICENSE_BLOCKED', 'quyền', 'unreviewed'),
            ('BACKEND_UNAVAILABLE', 'không khả dụng', 'approved_for_declared_use'),
            ('GPU_OOM', 'bộ nhớ', 'approved_for_declared_use'),
        )
        for code, message, status in cases:
            with self.subTest(code=code), tempfile.TemporaryDirectory() as folder:
                root = Path(folder); source = root / 'ảnh.png'
                Image.new('RGB', (32, 32), 'white').save(source)
                backend = LamaBackend(root, status)
                workspace = Workspace(root / 'project', root / 'exports', backend)
                window = MainWindow(workspace)
                try:
                    if code == 'MODEL_HASH_MISMATCH':
                        path = root / 'models' / _CHECKPOINT
                        path.parent.mkdir(parents=True)
                        path.write_bytes(b'incorrect checkpoint')
                    window.open_paths([source])
                    page = window.current_page
                    page.editor.rectangle((4,4), (8,8)); page.save_edit(); window.approve_mask()
                    with ExitStack() as stack:
                        network = stack.enter_context(patch('socket.create_connection', side_effect=AssertionError('network used')))
                        if code in ('MODEL_MISSING', 'MODEL_HASH_MISMATCH', 'LICENSE_BLOCKED'):
                            stack.enter_context(patch.object(backend, '_torch_runtime', return_value=object()))
                        else:
                            stack.enter_context(patch.object(backend, '_run_prepared', side_effect=RuntimeError(code)))
                        window.start_clean()
                        job = window.active_job
                        self.assertIsNotNone(job)
                        with self.assertRaisesRegex((ValueError, RuntimeError), code):
                            job.future.result(timeout=10)
                        window._poll()
                        self.assertIn(message, window.notice.text().lower())
                        network.assert_not_called()
                    self.assertIsNone(window.active_job)
                    self.assertEqual(workspace.store._db.execute('SELECT state FROM m0_attempts WHERE id=?', (job.request.attempt_id,)).fetchone(), ('failed',))
                    self.assertEqual(workspace.store._db.execute('SELECT COUNT(*) FROM m0_candidates').fetchone()[0], 0)
                    page.editor.rectangle((10,10), (12,12)); page.save_edit()
                    window.approve_mask()
                    self.assertIn('đã duyệt', window.notice.text().lower())
                finally:
                    window.close(); workspace.close()

    def test_oversized_mask_explains_crop_limit_and_keeps_editing_available(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); source = root / 'long.png'
            Image.new('RGB', (1100, 128), 'white').save(source)
            backend = LamaBackend(root, 'approved_for_declared_use')
            workspace = Workspace(root / 'project', root / 'exports', backend)
            window = MainWindow(workspace)
            try:
                window.open_paths([source]); page = window.current_page
                page.editor.rectangle((50, 30), (1050, 60)); page.save_edit(); window.approve_mask()
                window.start_clean()
                self.assertIsNone(window.active_job)
                self.assertIn('1024', window.notice.text())
                self.assertIn('mask', window.notice.text().lower())
                self.assertIn('nhỏ', window.notice.text().lower())
                self.assertNotIn('INPUT_INVALID', window.notice.text())
                self.assertEqual(workspace.store._db.execute('SELECT COUNT(*) FROM m0_candidates').fetchone()[0], 0)
                page.editor.rectangle((10, 80), (15, 85)); page.save_edit()
                self.assertIsNotNone(page.editor.mask)
            finally:
                window.close(); workspace.close()

    def test_cancel_running_worker_quarantines_result_and_keeps_mask_editable(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); source = root / 'page.png'
            Image.new('RGB', (32,32), 'white').save(source)
            backend = LamaBackend(root, 'approved_for_declared_use')
            workspace = Workspace(root / 'project', root / 'exports', backend)
            window = MainWindow(workspace)
            entered, release = threading.Event(), threading.Event()
            def runner(crop, mask):
                entered.set(); release.wait(10)
                return np.full_like(crop, 128), {'actual_device':'cuda:0', 'actual_precision':'float32'}
            try:
                window.open_paths([source]); page = window.current_page
                page.editor.rectangle((4,4), (8,8)); page.save_edit(); window.approve_mask()
                with patch.object(backend, '_run_prepared', side_effect=runner):
                    window.start_clean(); job = window.active_job
                    self.assertTrue(entered.wait(5))
                    window.cancel_clean()
                    self.assertIn('yêu cầu hủy', window.notice.text().lower())
                    window._poll()
                    self.assertIs(window.active_job, job)
                    page.editor.rectangle((10,10), (12,12)); page.save_edit()
                    release.set()
                    with self.assertRaisesRegex(ValueError, 'CANCELLED'):
                        job.future.result(timeout=10)
                    window._poll()
                self.assertIsNone(window.active_job)
                self.assertEqual(workspace.store._db.execute('SELECT COUNT(*) FROM m0_candidates').fetchone()[0], 0)
                window.approve_mask()
                self.assertIn('đã duyệt', window.notice.text().lower())
            finally:
                release.set(); window.close(); workspace.close()

    def test_export_disk_full_preserves_source_and_existing_output(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); source = root / 'page.png'
            Image.new('RGB', (32,32), 'white').save(source)
            original = source.read_bytes()
            old = root / 'exports' / 'old' / 'page.png'
            old.parent.mkdir(parents=True); old.write_bytes(b'previous')
            backend = LamaBackend(root, 'approved_for_declared_use')
            workspace = Workspace(root / 'project', root / 'exports', backend)
            window = MainWindow(workspace)
            try:
                window.open_paths([source]); page = window.current_page
                page.editor.rectangle((4,4), (8,8)); page.save_edit(); window.approve_mask()
                def runner(crop, mask):
                    return np.full_like(crop, 128), {'actual_device':'cuda:0', 'actual_precision':'float32'}
                with patch.object(backend, '_run_prepared', side_effect=runner):
                    window.start_clean(); window.active_job.future.result(timeout=10); window._poll()
                window.approve_result()
                with patch.object(Image.Image, 'save', side_effect=OSError(28, 'disk full')):
                    self.assertIsNone(window.export_current())
                self.assertEqual(source.read_bytes(), original)
                self.assertEqual(old.read_bytes(), b'previous')
                self.assertIn('disk full', window.notice.text().lower())
                self.assertFalse(list((root / 'exports').rglob('.png-*.tmp')))
            finally:
                window.close(); workspace.close()
