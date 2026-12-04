import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path
import numpy as np
from PIL import Image
from core.infrastructure.project_store import ProjectStore, IntegrityError, StaleRevision

class ProjectStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / 'ảnh 한글.png'
        Image.fromarray(np.full((4, 5, 4), 42, dtype=np.uint8)).save(self.source)
        self.store = ProjectStore.create(self.root / 'project', 'Thử')
        self.addCleanup(lambda: self.store.close())
        self.page = self.store.import_page(self.source)
        self.region = self.store.create_region(self.page)
        self.mask = np.zeros((4,5), dtype=np.uint8); self.mask[1,2] = 255

    def test_reopen_verify_and_invalidate_approval(self):
        revision = self.store.save_mask(self.region, self.mask)
        self.store.approve_mask(self.region, revision)
        self.assertTrue(self.store.load_mask(self.region, revision).approved)
        other = self.mask.copy(); other[2,3] = 255
        next_revision = self.store.save_mask(self.region, other)
        self.assertEqual(next_revision, revision + 1)
        with self.assertRaises(StaleRevision): self.store.approve_mask(self.region, revision)
        self.store.close()
        self.store = ProjectStore.open(self.root / 'project')
        loaded = self.store.load_mask(self.region, next_revision)
        self.assertFalse(loaded.approved)
        self.assertTrue(np.array_equal(loaded.pixels, other))
        self.store.verify_page(self.page)

    def test_detects_modified_mask_and_source(self):
        revision = self.store.save_mask(self.region, self.mask)
        path = self.store.mask_path(self.region, revision)
        path.write_bytes(b'corrupt')
        with self.assertRaises(IntegrityError): self.store.load_mask(self.region, revision)
        source_copy = self.store.page_source_path(self.page)
        source_copy.write_bytes(b'corrupt')
        with self.assertRaises(IntegrityError): self.store.verify_page(self.page)

    def test_second_writer_rejected(self):
        with self.assertRaises(RuntimeError): ProjectStore.open(self.root / 'project')

    def test_schema_records_provenance_with_candidate(self):
        revision = self.store.save_mask(self.region, self.mask)
        self.store.approve_mask(self.region, revision)
        self.store.begin_attempt(self.region, 'test-attempt')
        provenance = {'backend_id': 'lama', 'actual_device': 'cuda:0'}
        self.store.save_candidate(self.region, 'test-attempt', (0, 0, 5, 4),
                                  np.zeros((4, 5, 3), dtype=np.uint8), provenance=provenance)
        self.assertEqual(self.store.candidate_provenance(self.region), provenance)
        self.store.close()
        self.store = ProjectStore.open(self.root / 'project')
        self.assertEqual(self.store.candidate_provenance(self.region), provenance)

    def test_v2_migration_creates_readable_backup(self):
        self.store._db.execute('DROP TABLE m0_mark_groups')
        self.store._db.execute('DROP TABLE m0_mark_sets')
        self.store._db.execute('DROP TABLE m0_candidate_provenance')
        self.store._db.execute('DROP TABLE m0_request_snapshots')
        self.store._db.execute('DROP TABLE m0_page_compositions')
        self.store._db.execute("UPDATE meta SET value='2' WHERE key='m0_store_version'")
        self.store._db.commit(); self.store.close()
        self.store = ProjectStore.open(self.root / 'project')
        self.assertEqual(self.store._db.execute("SELECT value FROM meta WHERE key='m0_store_version'").fetchone(), ('6',))
        backups = list((self.root / 'project').glob('project-v2-backup-*.sqlite3'))
        self.assertEqual(len(backups), 1)
        with closing(sqlite3.connect(backups[0])) as db:
            self.assertEqual(db.execute("SELECT value FROM meta WHERE key='m0_store_version'").fetchone(), ('2',))

    def test_v3_migration_preserves_legacy_attempt_and_creates_backup(self):
        revision = self.store.save_mask(self.region, self.mask)
        self.store.approve_mask(self.region, revision)
        self.store.begin_attempt(self.region, 'old-attempt')
        self.store._db.execute('DROP TABLE m0_mark_groups')
        self.store._db.execute('DROP TABLE m0_mark_sets')
        self.store._db.execute('DROP TABLE m0_request_snapshots')
        self.store._db.execute('DROP TABLE m0_page_compositions')
        self.store._db.execute("UPDATE meta SET value='3' WHERE key='m0_store_version'")
        self.store._db.commit(); self.store.close()
        self.store = ProjectStore.open(self.root / 'project')
        self.assertEqual(self.store._db.execute("SELECT value FROM meta WHERE key='m0_store_version'").fetchone(), ('6',))
        self.assertIsNone(self.store.attempt_snapshot('old-attempt'))
        self.assertEqual(self.store._db.execute("SELECT state FROM m0_attempts WHERE id='old-attempt'").fetchone(), ('interrupted',))
        backups = list((self.root / 'project').glob('project-v3-backup-*.sqlite3'))
        self.assertEqual(len(backups), 1)
        with closing(sqlite3.connect(backups[0])) as db:
            self.assertEqual(db.execute("SELECT value FROM meta WHERE key='m0_store_version'").fetchone(), ('3',))

    def test_v3_migration_failure_rolls_back_and_preserves_backup(self):
        self.store._db.execute("UPDATE meta SET value='3' WHERE key='m0_store_version'")
        self.store._db.commit(); self.store.close()
        with self.assertRaises(sqlite3.OperationalError): ProjectStore.open(self.root / 'project')
        with closing(sqlite3.connect(self.root / 'project' / 'project.sqlite3')) as db:
            self.assertEqual(db.execute("SELECT value FROM meta WHERE key='m0_store_version'").fetchone(), ('3',))
        self.assertEqual(len(list((self.root / 'project').glob('project-v3-backup-*.sqlite3'))), 1)

    def test_v4_migration_creates_backup_without_inventing_approvals(self):
        self.store._db.execute('DROP TABLE m0_mark_groups')
        self.store._db.execute('DROP TABLE m0_mark_sets')
        self.store._db.execute('DROP TABLE m0_page_compositions')
        self.store._db.execute("UPDATE meta SET value='4' WHERE key='m0_store_version'")
        self.store._db.commit(); self.store.close()
        self.store = ProjectStore.open(self.root / 'project')
        self.assertEqual(self.store._db.execute("SELECT value FROM meta WHERE key='m0_store_version'").fetchone(), ('6',))
        self.assertEqual(self.store._db.execute('SELECT COUNT(*) FROM m0_page_compositions').fetchone(), (0,))
        backups = list((self.root / 'project').glob('project-v4-backup-*.sqlite3'))
        self.assertEqual(len(backups), 1)
        with closing(sqlite3.connect(backups[0])) as db:
            self.assertEqual(db.execute("SELECT value FROM meta WHERE key='m0_store_version'").fetchone(), ('4',))

    def test_v4_migration_failure_keeps_backup_and_original_version(self):
        self.store._db.execute("UPDATE meta SET value='4' WHERE key='m0_store_version'")
        self.store._db.commit(); self.store.close()
        with self.assertRaises(sqlite3.OperationalError): ProjectStore.open(self.root / 'project')
        with closing(sqlite3.connect(self.root / 'project' / 'project.sqlite3')) as db:
            self.assertEqual(db.execute("SELECT value FROM meta WHERE key='m0_store_version'").fetchone(), ('4',))
        self.assertEqual(len(list((self.root / 'project').glob('project-v4-backup-*.sqlite3'))), 1)

    def test_v4_migration_preserves_single_region_approval(self):
        revision = self.store.save_mask(self.region, self.mask)
        self.store.approve_mask(self.region, revision)
        self.store.begin_attempt(self.region, 'legacy')
        self.store.save_candidate(self.region, 'legacy', (0,0,5,4), np.zeros((4,5,3), np.uint8))
        self.store.approve_candidate(self.region)
        expected, _ = self.store.approved_composition(self.region)
        self.store._db.execute('DROP TABLE m0_mark_groups')
        self.store._db.execute('DROP TABLE m0_mark_sets')
        self.store._db.execute('DROP TABLE m0_page_compositions')
        self.store._db.execute("UPDATE meta SET value='4' WHERE key='m0_store_version'")
        self.store._db.commit(); self.store.close()
        self.store = ProjectStore.open(self.root / 'project')
        actual, _ = self.store.approved_composition(self.region)
        self.assertTrue(np.array_equal(actual, expected))

    def test_v2_migration_failure_keeps_backup_and_old_marker(self):
        self.store._db.execute("UPDATE meta SET value='2' WHERE key='m0_store_version'")
        self.store._db.commit(); self.store.close()
        with self.assertRaises(sqlite3.OperationalError):
            ProjectStore.open(self.root / 'project')
        with closing(sqlite3.connect(self.root / 'project' / 'project.sqlite3')) as db:
            self.assertEqual(db.execute("SELECT value FROM meta WHERE key='m0_store_version'").fetchone(), ('2',))
        self.assertEqual(len(list((self.root / 'project').glob('project-v2-backup-*.sqlite3'))), 1)

    def test_v2_migration_second_step_failure_rolls_back_first_step(self):
        self.store._db.execute('DROP TABLE m0_candidate_provenance')
        self.store._db.execute("UPDATE meta SET value='2' WHERE key='m0_store_version'")
        self.store._db.commit(); self.store.close()
        with self.assertRaises(sqlite3.OperationalError): ProjectStore.open(self.root / 'project')
        with closing(sqlite3.connect(self.root / 'project' / 'project.sqlite3')) as db:
            self.assertEqual(db.execute("SELECT value FROM meta WHERE key='m0_store_version'").fetchone(), ('2',))
            self.assertIsNone(db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='m0_candidate_provenance'").fetchone())

if __name__ == '__main__': unittest.main()
