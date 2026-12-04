import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
import numpy as np
from PIL import Image
from core.application.workspace import Workspace
from core.engines.lama_backend import LamaBackend


class LamaContractPipelineTests(unittest.TestCase):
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
