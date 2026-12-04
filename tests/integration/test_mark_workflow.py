import tempfile
import unittest
from threading import Event
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image

from core.application.mark_selection import MarkSelection
from core.application.workspace import Workspace
from core.engines.lama_backend import LamaBackend


class MarkWorkflowTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name); source = root / 'page.png'
        self.original = np.full((120, 120, 4), 200, np.uint8); self.original[..., 3] = 91
        Image.fromarray(self.original).save(source)
        def backend(image, mask):
            self.assertTrue(np.array_equal(image, self.original))
            return (0, 0, 120, 120), np.zeros((120, 120, 3), np.uint8)
        self.workspace = Workspace(root / 'project', root / 'exports', backend)
        self.addCleanup(self.workspace.close)
        self.page = self.workspace.page(self.workspace.import_files([source])[0].page_id)
        self.page.editor.rectangle((5, 5), (9, 9)); self.page.editor.rectangle((90, 90), (94, 94))
        self.page.save_edit()

    def test_clean_marks_separately_preserves_previous_results(self):
        self.page.session.approve_mask()
        marks = MarkSelection(self.page.editor.mask)
        self.workspace.sync_marks(self.page, marks)
        job = self.workspace.clean_mark(self.page, marks.marks[0].id)
        job.future.result(timeout=10); self.workspace.collect(self.page, job)
        first = self.workspace.preview(self.page)
        self.assertTrue((first[6, 6, :3] == 0).all())
        np.testing.assert_array_equal(first[91, 91], self.original[91, 91])
        job = self.workspace.clean_mark(self.page, marks.marks[1].id)
        job.future.result(timeout=10); self.workspace.collect(self.page, job)
        result = self.workspace.preview(self.page)
        self.assertTrue((result[6, 6, :3] == 0).all())
        self.assertTrue((result[91, 91, :3] == 0).all())
        output = self.workspace.export(self.page)
        with Image.open(output) as image:
            exported = np.array(image)
        self.assertTrue(np.array_equal(exported, result))
        np.testing.assert_array_equal(exported[..., 3], self.original[..., 3])

    def test_editing_one_mark_keeps_unchanged_mark_candidate(self):
        self.page.session.approve_mask()
        marks = MarkSelection(self.page.editor.mask); self.workspace.sync_marks(self.page, marks)
        for mark in marks.marks:
            job = self.workspace.clean_mark(self.page, mark.id)
            job.future.result(timeout=10); self.workspace.collect(self.page, job)
        self.page.editor.rectangle((6, 9), (8, 11)); self.page.save_edit()
        self.page.session.approve_mask()
        updated = MarkSelection(self.page.editor.mask); self.workspace.sync_marks(self.page, updated)
        result = self.workspace.preview(self.page)
        np.testing.assert_array_equal(result[6, 6], self.original[6, 6])
        self.assertTrue((result[91, 91, :3] == 0).all())

    def test_cancelled_mark_never_replaces_previous_mark_or_ingests_late_result(self):
        self.page.session.approve_mask()
        marks = MarkSelection(self.page.editor.mask); self.workspace.sync_marks(self.page, marks)
        job = self.workspace.clean_mark(self.page, marks.marks[0].id)
        job.future.result(timeout=10); self.workspace.collect(self.page, job)
        entered, release = Event(), Event()
        original_backend = self.workspace._worker._backend
        def delayed(image, mask):
            entered.set(); release.wait(5)
            return original_backend(image, mask)
        self.workspace._worker._backend = delayed
        try:
            job = self.workspace.clean_mark(self.page, marks.marks[1].id)
            self.assertTrue(entered.wait(5))
            with self.assertRaisesRegex(ValueError, 'JOB_RUNNING'):
                self.workspace.export(self.page)
            self.workspace.cancel(job)
            with self.assertRaisesRegex(ValueError, 'JOB_RUNNING'):
                self.workspace.export(self.page)
            release.set()
            job.future.result(timeout=10)
            with self.assertRaises(ValueError): self.workspace.collect(self.page, job)
            result = self.workspace.preview(self.page)
            self.assertTrue((result[6, 6, :3] == 0).all())
            np.testing.assert_array_equal(result[91, 91], self.original[91, 91])
        finally:
            release.set()

    def test_lama_contract_only_processes_selected_mark_from_original(self):
        root = self.workspace.store.root.parent
        source = root / 'lama.png'; Image.fromarray(self.original).save(source)
        backend = LamaBackend(root, 'approved_for_declared_use')
        workspace = Workspace(root / 'lama-project', root / 'lama-exports', backend)
        self.addCleanup(workspace.close)
        page = workspace.page(workspace.import_files([source])[0].page_id)
        page.editor.rectangle((5, 5), (9, 9)); page.editor.rectangle((90, 90), (94, 94))
        page.save_edit(); page.session.approve_mask()
        marks = MarkSelection(page.editor.mask); workspace.sync_marks(page, marks)
        calls = []
        def runner(crop, inference_mask):
            calls.append((crop.copy(), inference_mask.copy()))
            return np.zeros_like(crop), {'actual_device': 'cuda:0', 'actual_precision': 'float32'}
        with patch.object(backend, '_run_prepared', side_effect=runner):
            job = workspace.clean_mark(page, marks.marks[0].id)
            job.future.result(timeout=10); workspace.collect(page, job)
        self.assertEqual(len(calls), 1)
        self.assertTrue((calls[0][0] == 200).all())
        self.assertEqual(np.count_nonzero(calls[0][1]), 16)
        result = workspace.preview(page)
        self.assertTrue((result[6, 6, :3] == 0).all())
        np.testing.assert_array_equal(result[91, 91], self.original[91, 91])

    def test_async_group_sync_rejects_mask_edited_while_preparing(self):
        import core.image_core.mask_partition as partition_module
        self.page.session.approve_mask()
        marks = MarkSelection(self.page.editor.mask)
        revision = self.workspace.store.current_revision(self.page.region)
        entered, release = Event(), Event()
        original = partition_module.partition_mask
        def slow_partition(*args, **kwargs):
            entered.set()
            if not release.wait(10):
                raise RuntimeError('test timeout')
            return original(*args, **kwargs)
        with patch.object(partition_module, 'partition_mask', side_effect=slow_partition):
            future = self.workspace.sync_marks_async(self.page, marks, revision)
            try:
                self.assertTrue(entered.wait(5))
                self.page.editor.rectangle((50, 50), (53, 53))
                self.page.save_edit()
            finally:
                release.set()
            with self.assertRaisesRegex(ValueError, 'STALE_REVISION'):
                future.result(timeout=10)
        self.assertFalse(self.workspace.store.has_mark_groups(self.page.page_id))
