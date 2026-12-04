import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

import numpy as np
from PIL import Image

from core.image_core.mask_partition import partition_mask
from core.application.mark_selection import MarkSelection
from core.infrastructure.project_store import ProjectStore, StaleRevision


class MarkStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name); Image.new('RGB', (80, 80), 'white').save(self.root / 'page.png')
        self.store = ProjectStore.create(self.root / 'project', 'test'); self.addCleanup(lambda: self.store.close())
        self.page = self.store.import_page(self.root / 'page.png')
        self.parent = self.store.create_region(self.page)

    def sync(self, mask):
        rev = self.store.save_mask(self.parent, mask); self.store.approve_mask(self.parent, rev)
        return self.store.sync_mark_groups(self.page, self.parent, rev, partition_mask(mask))

    def test_sync_keeps_unchanged_group_candidate_and_excludes_pending(self):
        mask = np.zeros((80, 80), np.uint8); mask[2:5, 2:5] = 255
        first = self.sync(mask); child = first[0][1]
        rev = self.store.current_revision(child); self.store.approve_mask(child, rev)
        self.store.begin_attempt(child, 'attempt'); self.store.save_candidate(child, 'attempt', (0, 0, 80, 80), np.zeros((80, 80, 3), np.uint8))
        mask[60:63, 60:63] = 255
        second = self.sync(mask)
        self.assertEqual(first[0], second[0]); self.assertEqual(len(second), 2)
        groups = self.store.list_mark_groups(self.page)
        self.assertEqual([g['has_candidate'] for g in groups], [True, False])
        self.assertEqual([g['fingerprint'] for g in groups], [mark.id for mark in MarkSelection(mask).marks])
        result, union, selected = self.store.mark_composition(self.page)
        self.assertEqual(len(selected), 1)
        self.assertEqual(union[3, 3], 255); self.assertEqual(union[61, 61], 0)
        self.assertTrue(np.all(result[3, 3] == 0)); self.assertTrue(np.all(result[61, 61] == 255))

    def test_parent_edit_and_retired_mark_quarantine_old_result(self):
        mask = np.zeros((80, 80), np.uint8); mask[2:5, 2:5] = 255
        first = self.sync(mask); child = first[0][1]
        rev = self.store.current_revision(child); self.store.approve_mask(child, rev)
        self.store.begin_attempt(child, 'attempt')
        mask[2, 2] = 0
        next_rev = self.store.save_mask(self.parent, mask)
        with self.assertRaises(StaleRevision): self.store.mark_composition(self.page)
        self.store.approve_mask(self.parent, next_rev)
        self.store.sync_mark_groups(self.page, self.parent, next_rev, partition_mask(mask))
        with self.assertRaises(StaleRevision):
            self.store.save_candidate(child, 'attempt', (0, 0, 80, 80), np.zeros((80, 80, 3), np.uint8))
        with self.assertRaisesRegex(ValueError, 'No current candidate'): self.store.mark_composition(self.page)

    def test_parent_revision_change_quarantines_attempt_for_unchanged_mark(self):
        mask = np.zeros((80, 80), np.uint8); mask[2:5, 2:5] = 255
        child = self.sync(mask)[0][1]
        rev = self.store.current_revision(child); self.store.approve_mask(child, rev)
        self.store.begin_attempt(child, 'attempt')
        mask[60:63, 60:63] = 255
        self.assertEqual(self.sync(mask)[0][1], child)
        with self.assertRaises(StaleRevision):
            self.store.save_candidate(child, 'attempt', (0, 0, 80, 80), np.zeros((80, 80, 3), np.uint8))

    def test_v5_migration_preserves_legacy_data_and_creates_backup(self):
        self.store.close()
        path = self.root / 'project' / 'project.sqlite3'
        with closing(sqlite3.connect(path)) as db:
            db.execute('DROP TABLE m0_mark_groups'); db.execute('DROP TABLE m0_mark_sets')
            db.execute("UPDATE meta SET value='5' WHERE key='m0_store_version'")
            db.commit()
        self.store = ProjectStore.open(self.root / 'project')
        self.assertEqual(self.store._db.execute("SELECT value FROM meta WHERE key='m0_store_version'").fetchone(), ('6',))
        self.assertEqual(self.store.page_regions(self.page), [self.parent])
        self.assertEqual(len(list((self.root / 'project').glob('project-v5-backup-*.sqlite3'))), 1)

    def test_v5_migration_failure_rolls_back_marker_and_keeps_backup(self):
        self.store.close()
        path = self.root / 'project' / 'project.sqlite3'
        with closing(sqlite3.connect(path)) as db:
            db.execute('DROP TABLE m0_mark_groups')
            db.execute("UPDATE meta SET value='5' WHERE key='m0_store_version'")
            db.commit()
        with self.assertRaises(sqlite3.OperationalError):
            ProjectStore.open(self.root / 'project')
        with closing(sqlite3.connect(path)) as db:
            self.assertEqual(db.execute("SELECT value FROM meta WHERE key='m0_store_version'").fetchone(), ('5',))
            self.assertIsNone(db.execute("SELECT name FROM sqlite_master WHERE name='m0_mark_groups'").fetchone())
        self.assertEqual(len(list((self.root / 'project').glob('project-v5-backup-*.sqlite3'))), 1)

    def test_sync_rejects_missing_or_extra_mask_without_db_changes(self):
        mask = np.zeros((80, 80), np.uint8); mask[2:5, 2:5] = 255
        revision = self.store.save_mask(self.parent, mask); self.store.approve_mask(self.parent, revision)
        with self.assertRaises(ValueError): self.store.sync_mark_groups(self.page, self.parent, revision, ())
        self.assertEqual(self.store.page_regions(self.page), [self.parent])
        self.assertEqual(self.store.list_mark_groups(self.page), [])

    def test_legacy_multi_region_page_cannot_be_silently_replaced(self):
        extra = self.store.create_region(self.page)
        mask = np.zeros((80, 80), np.uint8); mask[2:5, 2:5] = 255
        revision = self.store.save_mask(self.parent, mask); self.store.approve_mask(self.parent, revision)
        with self.assertRaisesRegex(ValueError, 'LEGACY_MULTI_REGION'):
            self.store.sync_mark_groups(self.page, self.parent, revision, partition_mask(mask))
        self.assertFalse(self.store.has_mark_groups(self.page))
        self.assertEqual(self.store.page_regions(self.page), [self.parent, extra])

    def test_legacy_single_region_candidate_is_not_silently_discarded(self):
        mask = np.zeros((80, 80), np.uint8); mask[2:5, 2:5] = 255
        revision = self.store.save_mask(self.parent, mask); self.store.approve_mask(self.parent, revision)
        self.store.begin_attempt(self.parent, 'legacy')
        self.store.save_candidate(self.parent, 'legacy', (0, 0, 80, 80), np.zeros((80, 80, 3), np.uint8))
        with self.assertRaisesRegex(ValueError, 'LEGACY_RESULT'):
            self.store.sync_mark_groups(self.page, self.parent, revision, partition_mask(mask))
        self.assertFalse(self.store.has_mark_groups(self.page))
        self.assertTrue((self.store.candidate_preview(self.parent)[3, 3] == 0).all())

    def test_sync_database_failure_preserves_previous_active_mapping(self):
        mask = np.zeros((80, 80), np.uint8); mask[2:5, 2:5] = 255
        before = self.sync(mask)
        files = set((self.store.root / 'masks').iterdir())
        mask[60:63, 60:63] = 255
        revision = self.store.save_mask(self.parent, mask); self.store.approve_mask(self.parent, revision)
        files = set((self.store.root / 'masks').iterdir())
        self.store._db.execute("CREATE TRIGGER reject_group BEFORE INSERT ON m0_mark_groups BEGIN SELECT RAISE(ABORT, 'injected'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.sync_mark_groups(self.page, self.parent, revision, partition_mask(mask))
        self.assertEqual(set((self.store.root / 'masks').iterdir()), files)
        self.assertEqual(self.store._db.execute('SELECT mark_id FROM m0_mark_groups WHERE active=1').fetchone()[0], before[0][0])
        with self.assertRaises(StaleRevision): self.store.list_mark_groups(self.page)
        with self.assertRaises(StaleRevision): self.store.mark_composition(self.page)

    def test_child_cannot_be_directly_edited_or_exceed_approved_parent(self):
        mask = np.zeros((80, 80), np.uint8); mask[2:5, 2:5] = 255
        child = self.sync(mask)[0][1]
        with self.assertRaisesRegex(ValueError, 'immutable'):
            self.store.save_mask(child, mask)
        rev = self.store.current_revision(child); self.store.approve_mask(child, rev)
        self.store.begin_attempt(child, 'attempt'); self.store.save_candidate(child, 'attempt', (0, 0, 80, 80), np.zeros((80, 80, 3), np.uint8))
        changed = mask.copy(); changed[2, 2] = 0
        revision = self.store.save_mask(self.parent, changed); self.store.approve_mask(self.parent, revision)
        self.store._db.execute('UPDATE m0_mark_sets SET parent_revision=? WHERE page_id=?', (revision, self.page))
        self.store._db.commit()
        with self.assertRaisesRegex(ValueError, 'exceeds approved parent'):
            self.store.mark_composition(self.page)
