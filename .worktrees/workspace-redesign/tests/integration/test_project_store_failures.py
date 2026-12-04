import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sqlite3
import os
import numpy as np
from PIL import Image
from core.infrastructure.project_store import ProjectStore, IntegrityError

class ProjectStoreFailureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / 'source.png'
        Image.new('RGB', (3, 2), 'white').save(self.source)
        self.store = ProjectStore.create(self.root / 'project', 'Test')
        self.addCleanup(lambda: self.store.close())
        self.page = self.store.import_page(self.source)
        self.region = self.store.create_region(self.page)

    def test_database_failure_keeps_previous_revision_approved(self):
        mask = np.zeros((2,3), dtype=np.uint8); mask[0,0] = 255
        rev = self.store.save_mask(self.region, mask)
        self.store.approve_mask(self.region, rev)
        self.store._db.execute("CREATE TRIGGER reject_mask BEFORE INSERT ON mask_revisions BEGIN SELECT RAISE(ABORT, 'injected'); END")
        previous_files = set((self.store.root / 'masks').iterdir())
        with self.assertRaises(sqlite3.IntegrityError): self.store.save_mask(self.region, mask)
        self.assertTrue(self.store.load_mask(self.region, rev).approved)
        self.assertEqual(set((self.store.root / 'masks').iterdir()), previous_files)

    def test_rejects_traversal_in_metadata(self):
        self.store._db.execute('UPDATE pages SET source_relpath=? WHERE id=?', ('../source.png', self.page))
        self.store._db.commit()
        with self.assertRaises(IntegrityError): self.store.verify_page(self.page)

    def test_newer_schema_is_rejected(self):
        self.store._db.execute("UPDATE meta SET value='2' WHERE key='schema_version'")
        self.store._db.commit(); self.store.close()
        with self.assertRaises(ValueError): ProjectStore.open(self.root / 'project')

    def test_modified_baseline_icc_is_rejected(self):
        row = self.store._db.execute('SELECT baseline_relpath FROM pages WHERE id=?', (self.page,)).fetchone()
        baseline = self.store.root / row[0]
        with Image.open(baseline) as im:
            pixels = np.array(im)
        Image.fromarray(pixels).save(baseline, icc_profile=b'changed profile')
        with self.assertRaises(IntegrityError): self.store.verify_page(self.page)

    def test_unrecognized_schema_one_database_is_not_assumed_compatible(self):
        self.store._db.execute("DELETE FROM meta WHERE key='m0_store_version'")
        self.store._db.commit(); self.store.close()
        with self.assertRaises(ValueError): ProjectStore.open(self.root / 'project')

    def test_corrupted_write_is_not_committed(self):
        mask = np.zeros((2,3), dtype=np.uint8); mask[0,0] = 255
        with patch('core.infrastructure.project_store.os.fsync', side_effect=lambda fd: os.write(fd, b'x')):
            with self.assertRaises(IntegrityError): self.store.save_mask(self.region, mask)
        self.assertIsNone(self.store.current_revision(self.region))
        self.assertEqual(list((self.store.root / 'masks').iterdir()), [])

    def test_orphan_scan_reports_without_deleting_or_referencing_files(self):
        mask = np.zeros((2,3), dtype=np.uint8); mask[0,0] = 255
        revision = self.store.save_mask(self.region, mask)
        referenced = self.store.mask_path(self.region, revision)
        orphan = self.store.root / 'masks' / 'orphan.png'
        orphan.write_bytes(b'unknown')
        self.assertEqual(self.store.find_orphans(), ('masks/orphan.png',))
        self.assertTrue(orphan.exists())
        self.assertTrue(referenced.exists())

if __name__ == '__main__': unittest.main()
