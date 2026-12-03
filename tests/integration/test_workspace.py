import tempfile
import json
import unittest
from pathlib import Path
import numpy as np
from PIL import Image
from core.application.workspace import Workspace

class WorkspaceTests(unittest.TestCase):
    def test_clean_review_and_export_rechecks_source_and_mask(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            pixels = np.full((12,12,4), 100, np.uint8); pixels[...,3] = 23
            pixels[4:6,4:6,:3] = 0
            source = root / 'Ảnh.png'; Image.fromarray(pixels).save(source)
            workspace = Workspace(root / 'project', root / 'exports')
            try:
                report = workspace.import_files([source])
                self.assertIsNotNone(report[0].page_id)
                page = workspace.page(report[0].page_id)
                page.editor.rectangle((4,4),(6,6)); page.save_edit()
                page.session.approve_mask()
                job = workspace.clean(page)
                job.future.result(timeout=10); workspace.collect(page, job)
                page.session.approve_result()
                output = workspace.export(page)
                self.assertTrue(output.is_file())
                with Image.open(output) as im: result = np.array(im)
                self.assertTrue(np.array_equal(result[...,3], pixels[...,3]))
                self.assertTrue(np.array_equal(result[0,0], pixels[0,0]))
                self.assertTrue((result[4:6,4:6,:3] != 0).any())
                self.assertEqual(source.read_bytes(), page.store.page_source_path(page.page_id).read_bytes())
            finally:
                workspace.close()

    def test_export_requires_result_approval(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); source = root / 'a.png'
            Image.new('RGB',(4,4),'red').save(source)
            workspace = Workspace(root / 'project', root / 'exports')
            try:
                page = workspace.page(workspace.import_files([source])[0].page_id)
                with self.assertRaises(ValueError): workspace.export(page)
            finally: workspace.close()

    def test_folder_export_keeps_relative_subdirectory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); folder = root / 'input'; (folder / 'chapter').mkdir(parents=True)
            pixels = np.full((6,6,3), 100, np.uint8); pixels[2,2] = 0
            Image.fromarray(pixels).save(folder / 'chapter' / 'p.png')
            workspace = Workspace(root/'project', root/'exports')
            try:
                page = workspace.page(workspace.import_files([folder])[0].page_id)
                page.editor.rectangle((2,2),(3,3)); page.save_edit(); page.session.approve_mask()
                job = workspace.clean(page); job.future.result(timeout=10); workspace.collect(page,job)
                page.session.approve_result()
                output = workspace.export(page)
                self.assertEqual(output.parent.name, 'chapter')
                self.assertTrue(output.name.startswith('p-'))
            finally: workspace.close()

    def test_export_run_reports_pages_not_exported(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); folder = root / 'input'; folder.mkdir()
            Image.new('RGB', (8,8), 'white').save(folder / 'a.png')
            Image.new('RGB', (8,8), 'blue').save(folder / 'b.png')
            workspace = Workspace(root/'project', root/'exports')
            try:
                report = workspace.import_files([folder]); page = workspace.page(report[0].page_id)
                page.editor.rectangle((2,2),(4,4)); page.save_edit(); page.session.approve_mask()
                job = workspace.clean(page); job.future.result(timeout=10); workspace.collect(page,job)
                page.session.approve_result(); output = workspace.export(page)
                manifest = json.loads((output.parent / 'manifest.json').read_text(encoding='utf-8'))
                self.assertEqual(manifest['state'], 'partial')
                self.assertEqual([item['status'] for item in manifest['pages']], ['exported', 'not_exported'])
                self.assertNotIn(str(root), json.dumps(manifest))
            finally: workspace.close()

if __name__ == '__main__': unittest.main()
