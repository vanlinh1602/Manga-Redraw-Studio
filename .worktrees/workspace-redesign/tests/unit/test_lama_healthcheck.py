import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.engines.lama_backend import LamaBackend


class LamaHealthcheckTests(unittest.TestCase):
    def test_capabilities_are_explicit_and_do_not_claim_cancellation(self):
        with tempfile.TemporaryDirectory() as root:
            capabilities = LamaBackend(root).capabilities()
        self.assertEqual(capabilities.id, 'lama.big_places2')
        self.assertEqual(capabilities.device_types, ('cuda',))
        self.assertEqual(capabilities.max_input_wh, (1024, 1024))
        self.assertEqual(capabilities.cancel_scope, 'none')
        self.assertFalse(capabilities.seed_supported)

    def test_license_is_checked_before_loading_runtime(self):
        with tempfile.TemporaryDirectory() as root:
            backend = LamaBackend(root)
            with patch.object(backend, '_torch_runtime', side_effect=AssertionError('must not load runtime')):
                report = backend.healthcheck()
        self.assertEqual(report.status, 'unavailable')
        self.assertEqual(report.code, 'LICENSE_BLOCKED')

    def test_missing_and_corrupt_models_are_reported_separately(self):
        with tempfile.TemporaryDirectory() as root:
            backend = LamaBackend(root, 'approved_for_declared_use')
            report = backend.healthcheck()
            self.assertEqual(report.code, 'MODEL_MISSING')
            from core.engines.lama_loader import _CHECKPOINT
            target = Path(root) / 'models' / _CHECKPOINT
            target.parent.mkdir(parents=True)
            target.write_bytes(b'corrupt')
            self.assertEqual(backend.healthcheck().code, 'MODEL_HASH_MISMATCH')

    def test_gpu_unavailable_is_reported_without_fallback(self):
        with tempfile.TemporaryDirectory() as root:
            backend = LamaBackend(root, 'approved_for_declared_use')
            with patch('core.engines.lama_backend.validate_model'), patch('core.engines.lama_backend.verified_sources'), patch.object(backend, '_torch_runtime') as runtime:
                runtime.return_value.cuda.is_available.return_value = False
                report = backend.healthcheck()
            self.assertEqual(report.code, 'BACKEND_UNAVAILABLE')
            self.assertEqual(report.status, 'unavailable')
