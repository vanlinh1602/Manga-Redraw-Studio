import sqlite3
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

if __name__ == '__main__': unittest.main()
