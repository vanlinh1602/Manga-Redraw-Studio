import tempfile
import threading
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
import numpy as np
from PIL import Image
from core.application.workspace import Workspace
from core.engines.lama_backend import LamaBackend


class LamaContractPipelineTests(unittest.TestCase):
    def test_tiled_job_holds_shared_gpu_lease_until_all_tiles_finish(self):
        from core.engines.lama_backend import _GPU_LEASE
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); source = root / 'long.png'
            Image.new('RGB', (1200,64), 'white').save(source)
            backend = LamaBackend(root, 'approved_for_declared_use')
            workspace = Workspace(root / 'project', root / 'exports', backend)
            entered, release = threading.Event(), threading.Event()
            try:
                page = workspace.page(workspace.import_files([source])[0].page_id)
                page.editor.rectangle((10,10), (1190,50)); page.save_edit(); page.session.approve_mask()
                def runner(crop, mask):
                    entered.set(); release.wait(10)
                    return np.zeros_like(crop), {'actual_device':'cuda:0', 'actual_precision':'float32'}
                with patch.object(backend, '_run_prepared', side_effect=runner):
                    job = workspace.clean(page); self.assertTrue(entered.wait(5))
                    acquired = _GPU_LEASE.acquire(blocking=False)
                    if acquired: _GPU_LEASE.release()
                    self.assertFalse(acquired)
                    release.set(); job.future.result(timeout=10); workspace.collect(page, job)
                acquired = _GPU_LEASE.acquire(blocking=False)
                self.assertTrue(acquired)
                if acquired: _GPU_LEASE.release()
            finally:
                release.set(); workspace.close()

    def test_failed_second_tile_never_creates_candidate(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); source = root / 'long.png'
            Image.new('RGB', (1200,64), 'white').save(source)
            backend = LamaBackend(root, 'approved_for_declared_use')
            workspace = Workspace(root / 'project', root / 'exports', backend)
            calls = []
            try:
                page = workspace.page(workspace.import_files([source])[0].page_id)
                page.editor.rectangle((10,10), (1190,50)); page.save_edit(); page.session.approve_mask()
                def runner(crop, mask):
                    calls.append(1)
                    if len(calls) == 2: raise RuntimeError('GPU_OOM')
                    return np.zeros_like(crop), {'actual_device':'cuda:0', 'actual_precision':'float32'}
                with patch.object(backend, '_run_prepared', side_effect=runner):
                    job = workspace.clean(page)
                    with self.assertRaisesRegex(RuntimeError, 'GPU_OOM'): job.future.result(timeout=10)
                    with self.assertRaisesRegex(RuntimeError, 'GPU_OOM'): workspace.collect(page, job)
                self.assertEqual(len(calls), 2)
                self.assertEqual(workspace.store._db.execute('SELECT COUNT(*) FROM m0_candidates').fetchone()[0], 0)
                self.assertEqual(workspace.store._db.execute('SELECT state FROM m0_attempts WHERE id=?', (job.request.attempt_id,)).fetchone(), ('failed',))
            finally:
                workspace.close()

    def test_cancel_between_tiles_does_not_ingest_late_output(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); source = root / 'long.png'
            Image.new('RGB', (1200,64), 'white').save(source)
            backend = LamaBackend(root, 'approved_for_declared_use')
            workspace = Workspace(root / 'project', root / 'exports', backend)
            entered, release = threading.Event(), threading.Event()
            calls = []
            try:
                page = workspace.page(workspace.import_files([source])[0].page_id)
                page.editor.rectangle((10,10), (1190,50)); page.save_edit(); page.session.approve_mask()
                def runner(crop, mask):
                    calls.append(1); entered.set(); release.wait(10)
                    return np.zeros_like(crop), {'actual_device':'cuda:0', 'actual_precision':'float32'}
                with patch.object(backend, '_run_prepared', side_effect=runner):
                    job = workspace.clean(page); self.assertTrue(entered.wait(5))
                    self.assertFalse(workspace.cancel(job)); release.set()
                    with self.assertRaisesRegex(ValueError, 'CANCELLED'): job.future.result(timeout=10)
                    with self.assertRaisesRegex(ValueError, 'CANCELLED'): workspace.collect(page, job)
                self.assertEqual(len(calls), 1)
                self.assertEqual(workspace.store._db.execute('SELECT COUNT(*) FROM m0_candidates').fetchone()[0], 0)
            finally:
                release.set(); workspace.close()

    def test_large_rgba_mask_uses_tiles_and_preserves_raw_lock_after_png(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); source = root / 'long.png'
            original = np.full((64, 1200, 4), 70, np.uint8); original[..., 3] = 123
            Image.fromarray(original).save(source)
            backend = LamaBackend(root, 'approved_for_declared_use')
            workspace = Workspace(root / 'project', root / 'exports', backend)
            calls = []
            try:
                page = workspace.page(workspace.import_files([source])[0].page_id)
                page.editor.rectangle((0,0), (1200,64))
                page.editor.rectangle((990,20), (1000,30), erase=True); page.save_edit()
                mask = page.editor.mask.copy(); page.session.approve_mask()
                def runner(crop, mask):
                    calls.append(crop.shape)
                    return np.full_like(crop, 200), {'actual_device':'cuda:0', 'actual_precision':'float32'}
                with patch.object(backend, '_run_prepared', side_effect=runner):
                    job = workspace.clean(page); job.future.result(timeout=10); workspace.collect(page, job)
                page.session.approve_result(); output = workspace.export(page)
                with Image.open(output) as image: actual = np.array(image)
                self.assertGreater(len(calls), 1)
                self.assertTrue(all(max(shape[:2]) <= 1024 for shape in calls))
                self.assertTrue(np.array_equal(actual[mask == 0], original[mask == 0]))
                self.assertTrue(np.array_equal(actual[..., 3], original[..., 3]))
                self.assertTrue(np.all(actual[mask == 255, :3] == 200))
                provenance = workspace.store.candidate_provenance(page.region)
                self.assertGreater(len(provenance['tiles']), 1)
                self.assertIn('TILE_SEAM_REVIEW', provenance['warnings'])
                self.assertTrue(all(len(tile['output_pixel_sha256']) == 64 for tile in provenance['tiles']))
                self.assertEqual(provenance['request_snapshot']['crop_plan']['tile_plan_version'], 1)
            finally:
                workspace.close()

    def test_v1_request_is_persisted_before_adapter_and_used_for_export(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / 'page.png'
            Image.fromarray(np.zeros((16,16,4), np.uint8)).save(source)
            backend = LamaBackend(root, 'approved_for_declared_use')
            workspace = Workspace(root / 'project', root / 'exports', backend)
            try:
                page = workspace.page(workspace.import_files([source])[0].page_id)
                page.editor.rectangle((3,3), (5,5)); page.save_edit(); page.session.approve_mask()
                def fake(crop, mask):
                    return np.full_like(crop, 120), {'actual_device':'cuda:0', 'actual_precision':'float32'}
                with patch.object(backend, '_run_prepared', side_effect=fake):
                    job = workspace.clean(page)
                    job.future.result(timeout=10)
                    workspace.collect(page, job)
                page.session.approve_result()
                workspace.export(page)
                provenance = workspace.store.candidate_provenance(page.region)
                self.assertEqual(provenance['request_snapshot']['contract_version'], 1)
                self.assertEqual(provenance['request_fingerprint'], job.request_fingerprint)
                saved = workspace.store.attempt_snapshot(job.request.attempt_id)
                self.assertEqual(saved, (job.request_snapshot_json, job.request_fingerprint))
            finally:
                workspace.close()

    def test_adapter_cannot_replace_request_crop_plan_at_ingest(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); source = root / 'page.png'
            Image.new('RGB', (16,16), 'white').save(source)
            backend = LamaBackend(root, 'approved_for_declared_use')
            workspace = Workspace(root / 'project', root / 'exports', backend)
            try:
                page = workspace.page(workspace.import_files([source])[0].page_id)
                page.editor.rectangle((3,3), (5,5)); page.save_edit(); page.session.approve_mask()
                with patch.object(backend, '_run_prepared', return_value=(np.zeros((16,16,3), np.uint8), {'actual_device':'cuda:0', 'actual_precision':'float32'})):
                    job = workspace.clean(page); actual = job.future.result(timeout=10)
                    changed = dict(actual.crop_plan, context_px=99)
                    with patch.object(backend, 'fetch_result', return_value=replace(actual, crop_plan=changed)):
                        with self.assertRaisesRegex(ValueError, 'OUTPUT_INVALID'):
                            workspace.collect(page, job)
                self.assertEqual(workspace.store._db.execute('SELECT COUNT(*) FROM m0_candidates').fetchone()[0], 0)
            finally:
                workspace.close()
