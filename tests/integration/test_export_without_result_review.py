import json
import tempfile
import unittest
from concurrent.futures import CancelledError
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image

from core.application.workspace import Workspace
from core.infrastructure.project_store import IntegrityError


class ExportWithoutResultReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.pixels = np.full((16, 16, 4), 130, dtype=np.uint8)
        self.pixels[..., 3] = np.arange(16, dtype=np.uint8)[None, :] + 70
        self.source = self.root / 'page.png'
        Image.fromarray(self.pixels).save(self.source)
        self.source_hash = sha256(self.source.read_bytes()).hexdigest()

        def backend(image, mask):
            return (0, 0, 16, 16), np.zeros((16, 16, 3), dtype=np.uint8)

        self.workspace = Workspace(self.root / 'project', self.root / 'exports', backend)
        self.addCleanup(self.workspace.close)
        self.page = self.workspace.page(self.workspace.import_files([self.source])[0].page_id)

    def clean_region(self, start, end):
        self.page.editor.rectangle(start, end)
        self.page.save_edit()
        self.page.session.approve_mask()
        job = self.workspace.clean(self.page)
        job.future.result(timeout=10)
        self.workspace.collect(self.page, job)

    def test_unreviewed_candidate_exports_without_inventing_approval(self):
        self.clean_region((2, 3), (5, 7))
        output = self.workspace.export(self.page)
        with Image.open(output) as image:
            result = np.array(image)
        mask = self.page.editor.mask != 0
        np.testing.assert_array_equal(result[~mask], self.pixels[~mask])
        np.testing.assert_array_equal(result[..., 3], self.pixels[..., 3])
        self.assertTrue(np.all(result[mask, :3] == 0))
        self.assertEqual(sha256(self.source.read_bytes()).hexdigest(), self.source_hash)
        self.assertEqual(self.workspace.store._db.execute('SELECT COUNT(*) FROM m0_compositions').fetchone()[0], 0)
        manifest = json.loads((output.parent / 'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['m0_manifest_version'], 3)
        self.assertEqual(manifest['pages'][0]['quality_review_status'], 'not_checked')
        selected = manifest['pages'][0]['selected_patches']
        self.assertEqual(len(selected), 1)
        self.assertEqual(selected[0]['region_id'], self.page.region)
        self.assertEqual(selected[0]['mask_revision'], self.workspace.store.current_revision(self.page.region))
        self.assertTrue(selected[0]['candidate_id'])
        self.assertEqual(len(selected[0]['mask_sha256']), 64)
        self.assertEqual(len(selected[0]['patch_sha256']), 64)
        self.assertEqual(selected[0]['provenance'], manifest['pages'][0]['selected_patch_provenance'])
        first_bytes = output.read_bytes()
        second = self.workspace.export(self.page)
        self.assertNotEqual(output, second)
        self.assertEqual(output.read_bytes(), first_bytes)

    def test_multi_region_requires_each_current_candidate(self):
        self.clean_region((1, 1), (4, 4))
        self.page.add_region()
        with self.assertRaisesRegex(ValueError, 'No current candidate'):
            self.workspace.export(self.page)
        self.clean_region((8, 8), (12, 12))
        output = self.workspace.export(self.page)
        with Image.open(output) as image:
            result = np.array(image)
        np.testing.assert_array_equal(result[0, 0], self.pixels[0, 0])
        np.testing.assert_array_equal(result[..., 3], self.pixels[..., 3])
        self.assertTrue((result[2, 2, :3] == 0).all())
        self.assertTrue((result[9, 9, :3] == 0).all())
        manifest = json.loads((output.parent / 'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(len(manifest['pages'][0]['selected_patches']), 2)
        self.assertEqual(self.workspace.store._db.execute('SELECT COUNT(*) FROM m0_page_compositions').fetchone()[0], 0)

    def test_edited_mask_invalidates_candidate_for_export(self):
        self.clean_region((1, 1), (4, 4))
        self.page.editor.rectangle((8, 8), (10, 10)); self.page.save_edit()
        with self.assertRaises(ValueError):
            self.workspace.export(self.page)

    def test_tampered_candidate_blocks_export(self):
        self.clean_region((1, 1), (4, 4))
        self.workspace.store.current_candidate_path(self.page.region).write_bytes(b'tampered')
        with self.assertRaises(IntegrityError):
            self.workspace.export(self.page)

    def test_revoked_mask_approval_blocks_export(self):
        self.clean_region((1, 1), (4, 4))
        self.workspace.store._db.execute('UPDATE mask_revisions SET approved_at=NULL WHERE region_id=?', (self.page.region,))
        self.workspace.store._db.commit()
        with self.assertRaisesRegex(ValueError, 'STALE_REVISION'):
            self.workspace.export(self.page)

    def test_changed_project_source_blocks_export(self):
        self.clean_region((1, 1), (4, 4))
        self.workspace.store.page_source_path(self.page.page_id).write_bytes(b'tampered')
        with self.assertRaises(IntegrityError):
            self.workspace.export(self.page)

    def test_running_or_cancelled_attempt_cannot_export_previous_candidate(self):
        self.clean_region((1, 1), (4, 4))
        job = self.workspace.clean(self.page)
        with self.assertRaises(ValueError):
            self.workspace.export(self.page)
        self.workspace.cancel(job)
        try:
            job.future.result(timeout=10)
        except CancelledError:
            pass
        with self.assertRaises(ValueError):
            self.workspace.collect(self.page, job)
        with self.assertRaises(ValueError):
            self.workspace.export(self.page)
