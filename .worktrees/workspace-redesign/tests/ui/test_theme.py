import os
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
import tempfile
import unittest
from pathlib import Path
import numpy as np
from PIL import Image

from PySide6.QtWidgets import QApplication
from core.application.workspace import Workspace
from core.ui.main_window import MainWindow


class ThemeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_theme_is_shared_and_restored_and_bad_config_defaults(self):
        if True:
            temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
            root = Path(temp.name)
            workspace = Workspace(root / 'project', root / 'exports')
            self.addCleanup(workspace.close)
            first = MainWindow(workspace, config_dir=root / 'config')
            first.theme_selector.setCurrentIndex(1)
            self.assertEqual(first.theme_name, 'light')
            first.close()
            second = MainWindow(workspace, config_dir=root / 'config')
            self.assertEqual(second.theme_name, 'light')
            second.close()
            (root / 'config' / 'ui.json').write_text('{invalid', encoding='utf-8')
            third = MainWindow(workspace, config_dir=root / 'config')
            self.assertEqual(third.theme_name, 'dark')
            third.close()

    def test_panels_collapse_and_restore_without_changing_zoom(self):
        if True:
            temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
            root = Path(temp.name)
            workspace = Workspace(root / 'project', root / 'exports')
            self.addCleanup(workspace.close)
            window = MainWindow(workspace, config_dir=root / 'config')
            source = root / 'page.png'
            Image.new('RGB', (20, 30), 'white').save(source)
            window.open_paths([source])
            window.current_page.editor.rectangle((2, 3), (8, 9))
            before = window.current_page.editor.mask.copy()
            window.canvas.set_zoom(4.0)
            window.show()
            self.app.processEvents()
            window.left_toggle.click()
            self.assertTrue(window.left_panel.isHidden())
            window.left_toggle.click()
            self.assertFalse(window.left_panel.isHidden())
            window.right_toggle.click()
            window.right_toggle.click()
            self.assertEqual(window.canvas.transform().m11(), 4.0)
            np.testing.assert_array_equal(window.current_page.editor.mask, before)
            window.close()

