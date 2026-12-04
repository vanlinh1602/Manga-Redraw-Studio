import tempfile
import unittest
from pathlib import Path
from core.engines.lama_loader import verified_sources


class LoaderTests(unittest.TestCase):
    def test_missing_sources_are_unavailable(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, 'BACKEND_UNAVAILABLE'):
                verified_sources(Path(directory))

    def test_modified_source_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'ffc.py'
            path.write_text('print("untrusted")')
            with self.assertRaisesRegex(ValueError, 'BACKEND_UNAVAILABLE'):
                verified_sources(Path(directory))
