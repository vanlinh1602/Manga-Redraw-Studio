import tempfile
import unittest
from pathlib import Path
from core.app import create_workspace

class AppStartupTests(unittest.TestCase):
    def test_workspace_defaults_stay_under_tool_root(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            workspace = create_workspace(root)
            try:
                self.assertTrue(workspace.store.root.is_relative_to(root / 'projects'))
                self.assertTrue(workspace.export_root.is_relative_to(root / 'exports'))
            finally: workspace.close()

if __name__ == '__main__': unittest.main()
