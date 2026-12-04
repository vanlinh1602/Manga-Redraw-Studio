import tempfile
import json
import unittest
from pathlib import Path
import numpy as np
from PIL import Image

from core.infrastructure.project_store import ProjectStore
from core.application.workspace import Workspace


class MultiRegionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name); source = self.root / 'page.png'
        self.original = np.full((8, 8, 4), 10, np.uint8); self.original[..., 3] = 77
        Image.fromarray(self.original).save(source)
        self.store = ProjectStore.create(self.root / 'project', 'test')
        self.addCleanup(lambda: self.store.close())
        self.page = self.store.import_page(source)
        self.first = self.store.create_region(self.page)
        self.second = self.store.create_region(self.page)
        self.masks = []
        for index, region in enumerate((self.first, self.second)):
            mask = np.zeros((8,8), np.uint8)
            mask[1+index:5+index, 1+index:5+index] = 255
            self.masks.append(mask)
            revision = self.store.save_mask(region, mask); self.store.approve_mask(region, revision)
            self.store.begin_attempt(region, 'attempt-' + str(index))
            self.store.save_candidate(region, 'attempt-' + str(index), (0,0,8,8),
                np.full((8,8,3), 80 + index * 80, np.uint8))

    def test_page_review_uses_ordered_union_and_invalidates_on_edit(self):
        result, union, selection = self.store.page_composition(self.page)
        self.assertTrue(self.store.page_has_overlap(self.page))
        self.assertEqual([x['region_id'] for x in selection], [self.first, self.second])
        self.assertTrue(np.array_equal(result[union == 0], self.original[union == 0]))
        self.assertTrue(np.array_equal(result[..., 3], self.original[..., 3]))
        self.assertTrue(np.all(result[2,2,:3] == 160))
        self.store.approve_page(self.page)
        approved, approved_union = self.store.approved_page_composition(self.page)
        self.assertTrue(np.array_equal(result, approved)); self.assertTrue(np.array_equal(union, approved_union))
        self.store.save_mask(self.first, self.masks[0])
        with self.assertRaises(ValueError): self.store.approved_page_composition(self.page)

    def test_reorder_invalidates_page_approval_and_changes_overlap(self):
        self.store.approve_page(self.page)
        self.store.set_region_order(self.page, [self.second, self.first])
        with self.assertRaises(ValueError): self.store.approved_page_composition(self.page)
        result, _, _ = self.store.page_composition(self.page)
        self.assertTrue(np.all(result[2,2,:3] == 80))

    def test_unready_region_blocks_review(self):
        self.store.create_region(self.page)
        with self.assertRaises(ValueError): self.store.approve_page(self.page)


class MultiRegionWorkspaceTests(unittest.TestCase):
    def test_two_regions_can_be_created_and_exported(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); source = root / 'page.png'
            Image.new('RGBA', (16,16), (10,10,10,77)).save(source)
            def backend(image, mask):
                self.assertTrue(np.all(image[:,:,:3] == 10))
                self.assertTrue(np.all(image[:,:,3] == 77))
                ys, xs = np.nonzero(mask)
                return (0,0,16,16), np.full((16,16,3), 80 if xs.min() < 5 else 160, np.uint8)
            workspace = Workspace(root / 'project', root / 'exports', backend)
            try:
                page = workspace.page(workspace.import_files([source])[0].page_id)
                page.editor.rectangle((1,1), (7,7)); page.save_edit(); page.session.approve_mask()
                job = workspace.clean(page); job.future.result(timeout=10); workspace.collect(page, job)
                first = page.region
                page.add_region()
                page.editor.rectangle((5,5), (12,12)); page.save_edit(); page.session.approve_mask()
                job = workspace.clean(page); job.future.result(timeout=10); workspace.collect(page, job)
                output = workspace.export(page)
                manifest = json.loads((output.parent / 'manifest.json').read_text(encoding='utf-8'))
                self.assertEqual(manifest['m0_manifest_version'], 3)
                self.assertEqual([entry['region_id'] for entry in manifest['pages'][0]['selected_patches']], page.regions)
                with Image.open(output) as image: pixels = np.array(image)
                self.assertTrue(np.all(pixels[5,5,:3] == 160))
                self.assertTrue(np.all(pixels[...,3] == 77))
                self.assertTrue(np.all(pixels[0,0,:3] == 10))
                page.move_region(-1)
                reordered = workspace.export(page)
                with Image.open(reordered) as image:
                    self.assertTrue(np.all(np.array(image)[5, 5, :3] == 80))
                self.assertEqual(page.region, page.regions[0])
                self.assertEqual(page.regions[1], first)
            finally:
                workspace.close()
