import hashlib
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image
from core.application.backend_request import InpaintRequest
from core.engines.lama_backend import LamaBackend
from core.infrastructure.lama_checkpoint import CHECKPOINT_SHA256


class LamaContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        folder = self.root / 'temp' / 'job'
        folder.mkdir(parents=True)
        Image.fromarray(np.zeros((8, 8, 3), np.uint8)).save(folder / 'crop.png')
        mask = np.zeros((8, 8), np.uint8); mask[:7, :5] = 255
        Image.fromarray(mask).save(folder / 'mask.png')
        h = lambda name: hashlib.sha256((folder / name).read_bytes()).hexdigest()
        self.values = dict(job_id='job', attempt_id='attempt', project_id='project',
            page_id='page', region_id='region', source_pixel_sha256='a'*64,
            approved_mask_revision=1, approved_mask_sha256='b'*64,
            crop_plan={'bbox_source':[0,0,5,7], 'context_px':32, 'pad_ltrb':[0,0,3,1],
                       'source_crop_wh':[5,7], 'model_input_wh':[8,8], 'scale_xy':[1,1], 'transform_version':1},
            crop_image_ref='temp/job/crop.png', inference_mask_ref='temp/job/mask.png',
            backend_id='lama.big_places2', model_id='big-lama', model_sha256=CHECKPOINT_SHA256,
            workflow_id=None, workflow_sha256=None, preset_id='lama-m0', preset_version=1,
            resolved_parameters={'device':'cuda:0', 'precision':'float32',
                'crop_sha256':h('crop.png'), 'inference_mask_sha256':h('mask.png')},
            seed=None, timeout_s=60, output_temp_dir='temp/job/result')
        self.backend = LamaBackend(self.root, 'approved_for_declared_use')
        self.addCleanup(self.backend.close)

    def test_submit_poll_and_fetch_patch_with_provenance(self):
        request = InpaintRequest.create(**self.values)
        with patch.object(self.backend, '_run_prepared', return_value=(np.full((8,8,3), 120, np.uint8), {'actual_device':'cuda:0', 'actual_precision':'float32'})):
            handle = self.backend.submit(request)
            handle.future.result(timeout=10)
            self.assertEqual(self.backend.poll(handle).state, 'succeeded')
            result = self.backend.fetch_result(handle)
        self.assertEqual(result.patch_wh, (5, 7))
        self.assertEqual(result.provenance['request_fingerprint'], request.fingerprint)
        self.assertEqual(result.provenance['actual_device'], 'cuda:0')
        self.assertTrue((self.root / result.patch_path).is_file())

    def test_cancel_running_quarantines_late_result(self):
        entered, release = threading.Event(), threading.Event()
        def runner(*args):
            entered.set(); release.wait(5)
            return np.zeros((8,8,3), np.uint8), {'actual_device':'cuda:0', 'actual_precision':'float32'}
        self.addCleanup(release.set)
        with patch.object(self.backend, '_run_prepared', side_effect=runner):
            handle = self.backend.submit(InpaintRequest.create(**self.values))
            self.assertTrue(entered.wait(5))
            self.assertFalse(self.backend.cancel(handle).confirmed)
            snapshot = self.backend.poll(handle)
            self.assertEqual(snapshot.state, 'running')
            self.assertIn('hủy', snapshot.progress_message)
            release.set()
            with self.assertRaisesRegex(ValueError, 'CANCELLED'): handle.future.result(timeout=10)
            with self.assertRaisesRegex(ValueError, 'CANCELLED'): self.backend.fetch_result(handle)

    def test_tampered_or_escaping_input_rejected(self):
        (self.root / 'temp/job/crop.png').write_bytes(b'tampered')
        handle = self.backend.submit(InpaintRequest.create(**self.values))
        with self.assertRaisesRegex(ValueError, 'INPUT_INVALID'): handle.future.result(timeout=10)
        self.assertEqual(self.backend.poll(handle).state, 'failed')

    def test_attempt_id_cannot_be_resubmitted(self):
        request = InpaintRequest.create(**self.values)
        with patch.object(self.backend, '_run_prepared', return_value=(np.zeros((8,8,3), np.uint8), {'actual_device':'cuda:0', 'actual_precision':'float32'})):
            handle = self.backend.submit(request); handle.future.result(timeout=10)
            with self.assertRaisesRegex(ValueError, 'INPUT_INVALID'):
                self.backend.submit(request)

    def test_output_must_stay_in_the_input_job_directory(self):
        request = InpaintRequest.create(**dict(self.values, output_temp_dir='temp/other/result'))
        with self.assertRaisesRegex(ValueError, 'INPUT_INVALID'):
            self.backend.submit(request)

    def test_large_request_requires_known_tile_plan_version(self):
        plan = dict(self.values['crop_plan'], bbox_source=[0,0,1032,8], source_crop_wh=[1032,8],
                    model_input_wh=[1032,8], pad_ltrb=[0,0,0,0], tile_size=1024,
                    tile_overlap=64, tile_plan_version=2)
        request = InpaintRequest.create(**dict(self.values, crop_plan=plan))
        with self.assertRaisesRegex(ValueError, 'INPUT_INVALID'):
            self.backend.submit(request)

    def test_mask_padding_must_not_expand_inference_area(self):
        path = self.root / 'temp/job/mask.png'
        Image.fromarray(np.full((8,8), 255, np.uint8)).save(path)
        parameters = dict(self.values['resolved_parameters'], inference_mask_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        request = InpaintRequest.create(**dict(self.values, resolved_parameters=parameters))
        handle = self.backend.submit(request)
        with self.assertRaisesRegex(ValueError, 'INPUT_INVALID'):
            handle.future.result(timeout=10)

    def test_timeout_quarantines_running_job_without_claiming_cancelled(self):
        entered, release = threading.Event(), threading.Event()
        def runner(*args):
            entered.set(); release.wait(5)
            return np.zeros((8,8,3), np.uint8), {'actual_device':'cuda:0', 'actual_precision':'float32'}
        self.addCleanup(release.set)
        with patch.object(self.backend, '_run_prepared', side_effect=runner):
            handle = self.backend.submit(InpaintRequest.create(**self.values))
            self.assertTrue(entered.wait(5))
            with patch('core.engines.lama_backend.time.monotonic', return_value=handle.submitted_at + 61):
                state = self.backend.poll(handle)
                self.assertEqual((state.state, state.error), ('interrupted', 'TIMEOUT'))
                self.assertFalse(handle.future.done())
                with self.assertRaisesRegex(ValueError, 'TIMEOUT'): self.backend.fetch_result(handle)
            release.set()
            with self.assertRaisesRegex(ValueError, 'TIMEOUT'): handle.future.result(timeout=10)
