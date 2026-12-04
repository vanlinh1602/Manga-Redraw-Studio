import hashlib
import tempfile
import unittest
from pathlib import Path

from core.infrastructure.lama_registry import ModelFile, validate_model


class LamaRegistryTest(unittest.TestCase):
    def test_registry_does_not_claim_unverified_license_or_redistribution(self):
        from core.infrastructure.lama_registry import big_lama_registry_entry
        entry = big_lama_registry_entry()
        self.assertEqual(entry.model_id, 'big-lama')
        self.assertEqual(entry.redistribution_status, 'unreviewed')
        self.assertIsNone(entry.license_name)
        self.assertIsNone(entry.upstream_revision)
        self.assertEqual(entry.code_revision, '786f5936b27fb3dacd2b1ad799e4de968ea697e7')
        self.assertEqual(len(entry.files), 2)
    def test_checks_license_missing_and_hash(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            model = ModelFile('model.bin', hashlib.sha256(b'model').hexdigest())
            with self.assertRaisesRegex(ValueError, 'LICENSE_BLOCKED'):
                validate_model(root, [model], 'unreviewed')
            with self.assertRaisesRegex(ValueError, 'MODEL_MISSING'):
                validate_model(root, [model], 'approved_for_declared_use')
            (root / 'model.bin').write_bytes(b'bad')
            with self.assertRaisesRegex(ValueError, 'MODEL_HASH_MISMATCH'):
                validate_model(root, [model], 'approved_for_declared_use')
            (root / 'model.bin').write_bytes(b'model')
            self.assertEqual(validate_model(root, [model], 'approved_for_declared_use'), (root / 'model.bin',))

    def test_rejects_path_outside_root(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, 'INPUT_INVALID'):
                validate_model(Path(directory), [ModelFile('../model', '0' * 64)], 'approved_for_declared_use')
