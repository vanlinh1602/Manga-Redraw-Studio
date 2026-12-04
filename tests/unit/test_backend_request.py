import hashlib
import unittest

from core.application.backend_request import InpaintRequest


class BackendRequestTests(unittest.TestCase):
    def setUp(self):
        self.values = dict(
            job_id='job', attempt_id='attempt', project_id='project', page_id='page',
            region_id='region', source_pixel_sha256='a' * 64,
            approved_mask_revision=1, approved_mask_sha256='b' * 64,
            crop_plan={'bbox_source': [0, 0, 4, 4], 'context_px': 0,
                       'pad_ltrb': [0, 0, 0, 0], 'source_crop_wh': [4, 4],
                       'model_input_wh': [4, 4], 'scale_xy': [1, 1], 'transform_version': 1},
            crop_image_ref='temp/job/crop.png', inference_mask_ref='temp/job/mask.png',
            backend_id='lama.big_places2', model_id='big-lama', model_sha256='c' * 64,
            workflow_id=None, workflow_sha256=None, preset_id='lama-m0', preset_version=1,
            resolved_parameters={'device': 'cuda:0', 'precision': 'float32'}, seed=None,
            timeout_s=120, output_temp_dir='temp/job/result')

    def test_snapshot_detaches_nested_inputs_and_is_stable(self):
        request = InpaintRequest.create(**self.values)
        before = request.canonical_json
        self.values['crop_plan']['bbox_source'][0] = 3
        self.values['resolved_parameters']['device'] = 'cpu'
        self.assertEqual(request.canonical_json, before)
        self.assertEqual(request.fingerprint, hashlib.sha256(before.encode('utf-8')).hexdigest())
        self.assertEqual(request.snapshot()['resolved_parameters']['device'], 'cuda:0')
        request.snapshot()['crop_plan']['bbox_source'][0] = 2
        self.assertEqual(request.canonical_json, before)

    def test_rejects_invalid_hashes_paths_and_nonfinite_parameters(self):
        for field, value in [('model_sha256', 'bad'), ('crop_image_ref', '../outside'),
                             ('output_temp_dir', 'C:/outside'), ('timeout_s', 0),
                             ('resolved_parameters', {'x': float('nan')})]:
            with self.subTest(field=field):
                values = dict(self.values, **{field: value})
                with self.assertRaises(ValueError):
                    InpaintRequest.create(**values)

    def test_rejects_inconsistent_crop_and_workflow(self):
        for changes in [dict(crop_plan=dict(self.values['crop_plan'], bbox_source=[0, 0, 0, 4])),
                        dict(workflow_id='workflow', workflow_sha256=None),
                        dict(approved_mask_revision=0)]:
            with self.subTest(changes=changes):
                with self.assertRaises(ValueError):
                    InpaintRequest.create(**dict(self.values, **changes))
