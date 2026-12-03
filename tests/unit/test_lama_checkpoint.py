import tempfile
import unittest
from pathlib import Path
from core.infrastructure.lama_checkpoint import prepare_checkpoint


class CheckpointTest(unittest.TestCase):
    def test_rejects_unknown_checkpoint_without_creating_output(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'model.ckpt'
            target = Path(folder) / 'weights.zip'
            source.write_bytes(b'untrusted pickle')
            with self.assertRaisesRegex(ValueError, 'MODEL_HASH_MISMATCH'):
                prepare_checkpoint(source, target)
            self.assertFalse(target.exists())

    def test_missing_checkpoint_is_reported(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(ValueError, 'MODEL_MISSING'):
                prepare_checkpoint(Path(folder) / 'missing', Path(folder) / 'weights.zip')
