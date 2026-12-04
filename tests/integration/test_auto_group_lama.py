import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image

from core.application.workspace import Workspace
from core.engines.lama_backend import LamaBackend


class AutoGroupLamaTests(unittest.TestCase):
    def test_distant_marks_use_separate_source_crops_and_keep_alpha(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            pixels = np.full((900, 120, 4), 180, np.uint8)
            pixels[..., 3] = 77
            Image.fromarray(pixels).save(root / 'page.png')
            backend = LamaBackend(root, 'approved_for_declared_use')
            workspace = Workspace(root / 'project', root / 'exports', backend)
            calls = []
            try:
                page = workspace.page(workspace.import_files([root / 'page.png'])[0].page_id)
                page.editor.rectangle((10, 10), (15, 15))
                page.editor.rectangle((80, 820), (85, 825))
                page.save_edit(); page.session.approve_mask()
                mask = page.editor.mask.copy()
                def runner(crop, inference_mask):
                    calls.append(crop.shape)
                    self.assertTrue(np.all(crop == 180))
                    return np.full_like(crop, 42), {'actual_device': 'cuda:0', 'actual_precision': 'float32'}
                with patch.object(backend, '_run_prepared', side_effect=runner):
                    job = workspace.clean(page); job.future.result(timeout=10); workspace.collect(page, job)
                self.assertEqual(len(calls), 2)
                self.assertTrue(all(shape[0] < 128 for shape in calls))
                result = workspace.preview(page)
                np.testing.assert_array_equal(result[mask == 0], pixels[mask == 0])
                np.testing.assert_array_equal(result[..., 3], pixels[..., 3])
                self.assertTrue(np.all(result[mask == 255, :3] == 42))
                provenance = workspace.store.candidate_provenance(page.region)
                self.assertEqual(provenance['request_snapshot']['preset_version'], 2)
                self.assertEqual(len(provenance['groups']), 2)
            finally:
                workspace.close()
