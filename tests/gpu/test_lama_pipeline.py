"""Explicit GPU smoke: real checkpoint, synthetic image, no download."""
import json
import os
import tempfile
import unittest
from pathlib import Path
import numpy as np
from PIL import Image
from core.application.workspace import Workspace
from core.engines.lama_backend import LamaBackend
from core.infrastructure.lama_checkpoint import CHECKPOINT_SHA256
from core.application.clean_session import CleanRequest
from uuid import uuid4
from hashlib import sha256


@unittest.skipUnless(os.environ.get('MRS_GPU_TEST') == '1', 'requires prepared CUDA runtime and model')
class LamaPipelineTests(unittest.TestCase):
    def test_two_real_gpu_regions_review_and_export(self):
        tool = Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory(dir=tool / 'temp') as folder:
            root = Path(folder); source = root / 'page.png'
            pixels = np.full((128,128,4), 180, np.uint8); pixels[...,3] = 83
            pixels[30:90,30:90,:3] = 0
            Image.fromarray(pixels).save(source); original_bytes = source.read_bytes()
            workspace = Workspace(root / 'project', root / 'exports', LamaBackend(tool, 'approved_for_declared_use'))
            try:
                page = workspace.page(workspace.import_files([source])[0].page_id)
                page.editor.rectangle((30,30),(70,70)); page.save_edit(); page.session.approve_mask()
                mask1 = page.editor.mask.copy()
                job = workspace.clean(page); job.future.result(timeout=120); workspace.collect(page, job)
                page.add_region()
                page.editor.rectangle((60,60),(90,90)); page.save_edit(); page.session.approve_mask()
                mask2 = page.editor.mask.copy()
                job = workspace.clean(page); job.future.result(timeout=120); workspace.collect(page, job)
                page.session.approve_result(); output = workspace.export(page)
                with Image.open(output) as image: result = np.array(image)
                union = (mask1 != 0) | (mask2 != 0)
                self.assertTrue(np.array_equal(result[~union], pixels[~union]))
                self.assertTrue(np.array_equal(result[...,3], pixels[...,3]))
                self.assertEqual(source.read_bytes(), original_bytes)
                manifest = json.loads((output.parent / 'manifest.json').read_text(encoding='utf-8'))
                selected = manifest['pages'][0]['selected_patches']
                self.assertEqual(len(selected), 2)
                self.assertTrue(all(x['provenance']['actual_device'] == 'cuda:0' for x in selected))
            finally:
                workspace.close()

    def test_real_gpu_tiled_mask_preserves_rgba_and_source(self):
        tool = Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory(dir=tool / 'temp') as folder:
            root = Path(folder); source = root / 'ảnh dài.png'
            pixels = np.full((96, 1120, 4), 160, np.uint8); pixels[..., 3] = 85
            pixels[35:60, 20:1100, :3] = 0
            Image.fromarray(pixels).save(source); original = source.read_bytes()
            workspace = Workspace(root / 'project', root / 'exports', LamaBackend(tool, 'approved_for_declared_use'))
            try:
                page = workspace.page(workspace.import_files([source])[0].page_id)
                page.editor.rectangle((20,35), (1100,60)); page.save_edit()
                mask = page.editor.mask.copy(); page.session.approve_mask()
                job = workspace.clean(page); job.future.result(timeout=180); workspace.collect(page, job)
                page.session.approve_result(); output = workspace.export(page)
                with Image.open(output) as image: result = np.array(image)
                self.assertTrue(np.array_equal(result[mask == 0], pixels[mask == 0]))
                self.assertTrue(np.array_equal(result[..., 3], pixels[..., 3]))
                self.assertEqual(source.read_bytes(), original)
                provenance = workspace.store.candidate_provenance(page.region)
                self.assertGreater(len(provenance['tiles']), 1)
                self.assertEqual(provenance['actual_device'], 'cuda:0')
                self.assertIn('TILE_SEAM_REVIEW', provenance['warnings'])
            finally:
                workspace.close()

    def test_local_healthcheck_without_loading_weights(self):
        tool = Path(__file__).resolve().parents[2]
        backend = LamaBackend(tool, 'approved_for_declared_use')
        report = backend.healthcheck()
        self.assertEqual(report.status, 'available')
        self.assertIsNone(report.code)
        self.assertIsNone(backend._runner)

    def test_ui_actions_run_real_gpu_and_export(self):
        from PySide6.QtWidgets import QApplication
        from core.ui.main_window import MainWindow
        app = QApplication.instance() or QApplication([])
        tool = Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory(dir=tool / 'temp') as folder:
            root = Path(folder)
            source = root / 'page.png'
            Image.new('RGB', (128, 128), 'white').save(source)
            workspace = Workspace(root / 'project', root / 'exports', LamaBackend(tool, 'approved_for_declared_use'))
            window = MainWindow(workspace)
            try:
                window.open_paths([source])
                page = window.current_page
                page.editor.rectangle((48, 48), (80, 80)); page.save_edit()
                window.approve_mask(); window.start_clean()
                self.assertIsNotNone(window.active_job)
                window.active_job.future.result(timeout=120)
                window._poll()
                self.assertIsNone(window.active_job)
                window.approve_result()
                self.assertTrue(window.export_current().is_file())
                app.processEvents()
            finally:
                window.close(); workspace.close()

    def test_five_existing_corpus_crops(self):
        tool = Path(__file__).resolve().parents[2]
        manifest = json.loads((tool / 'docs/benchmarks/2026-12-03-g0-initial/corpus-manifest.json').read_text(encoding='utf-8'))
        corpus = (tool / manifest['corpus_root']).resolve()
        backend = LamaBackend(tool, 'approved_for_declared_use')
        self.addCleanup(backend.close)
        seen = set()
        for entry in manifest['images']:
            chapter = entry['path'].split('/')[0]
            if chapter not in ('1', '2', '3', '4', '5') or chapter in seen:
                continue
            source = (corpus / entry['path']).resolve()
            self.assertTrue(source.is_relative_to(corpus))
            import hashlib
            self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), entry['sha256'])
            with Image.open(source) as image:
                x, y = (image.width - 512) // 2, (image.height - 512) // 2
                crop = np.array(image.crop((x, y, x + 512, y + 512)).convert('RGB'))
            mask = np.zeros((512, 512), np.uint8); mask[192:320, 192:320] = 255
            request = CleanRequest(str(uuid4()), 1, sha256(mask.tobytes()).hexdigest(), crop, mask)
            context = {'project_id':'gpu-smoke', 'page_id':entry['sha256'], 'region_id':chapter,
                       'approved_mask_sha256':sha256(mask.tobytes()).hexdigest()}
            contract = backend.prepare_request(request, context)
            handle = backend.submit(contract)
            handle.future.result(timeout=120)
            result = backend.fetch_result(handle)
            self.assertEqual(result.patch_wh, tuple(contract.snapshot()['crop_plan']['source_crop_wh']))
            self.assertEqual(result.provenance['request_fingerprint'], contract.fingerprint)
            self.assertEqual(result.provenance['actual_device'], 'cuda:0')
            seen.add(chapter)
        self.assertEqual(len(seen), 5)

    def test_real_gpu_review_export_raw_lock(self):
        tool = Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory(dir=tool / 'temp') as folder:
            root = Path(folder)
            pixels = np.full((128, 128, 4), 180, np.uint8)
            pixels[..., 3] = 77
            pixels[48:80, 48:80, :3] = 0
            source = root / 'ảnh 한글.png'
            Image.fromarray(pixels).save(source)
            original_bytes = source.read_bytes()
            old_output = root / 'exports' / 'trước' / 'page.png'
            old_output.parent.mkdir(parents=True)
            old_output.write_bytes(b'previous output sentinel')
            workspace = Workspace(root / 'project', root / 'exports',
                                  backend=LamaBackend(tool, 'approved_for_declared_use'))
            try:
                page = workspace.page(workspace.import_files([source])[0].page_id)
                page.editor.rectangle((48, 48), (80, 80)); page.save_edit()
                mask = page.editor.mask.copy()
                page.session.approve_mask()
                job = workspace.clean(page)
                job.future.result(timeout=120)
                workspace.collect(page, job)
                page.session.approve_result()
                output = workspace.export(page)
                with Image.open(output) as img:
                    actual = np.array(img)
                self.assertTrue(np.array_equal(actual[mask == 0], pixels[mask == 0]))
                self.assertTrue(np.array_equal(actual[..., 3], pixels[..., 3]))
                self.assertEqual(source.read_bytes(), original_bytes)
                self.assertEqual(old_output.read_bytes(), b'previous output sentinel')
                manifest = json.loads((output.parent / 'manifest.json').read_text(encoding='utf-8'))
                provenance = manifest['pages'][0]['selected_patch_provenance']
                self.assertEqual(provenance['actual_device'], 'cuda:0')
                self.assertEqual(provenance['backend_id'], 'lama.big_places2')
                self.assertEqual(provenance['request_fingerprint'], job.request_fingerprint)
                self.assertEqual(provenance['request_snapshot']['contract_version'], 1)
                self.assertEqual(provenance['model_sha256'], CHECKPOINT_SHA256)
            finally:
                workspace.close()
