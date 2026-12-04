import os
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout

from core.application.workspace import Workspace
from core.ui.canvas import MaskCanvas
from core.ui.compare_view import CompareView


class CompareViewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def make_comparison(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name); source = root / 'page.png'
        image = np.full((1000, 800, 3), 220, np.uint8)
        image[200:210, 200:210] = 0
        Image.fromarray(image).save(source)
        workspace = Workspace(root / 'project', root / 'exports'); self.addCleanup(workspace.close)
        page = workspace.page(workspace.import_files([source])[0].page_id)
        page.editor.rectangle((200, 200), (210, 210)); page.save_edit()
        page.session.approve_mask()
        job = workspace.clean(page); job.future.result(timeout=10); workspace.collect(page, job)
        pixels = workspace.preview(page)
        host = QWidget(); layout = QVBoxLayout(host)
        primary = MaskCanvas(page); layout.addWidget(primary)
        comparison = CompareView(primary, page, pixels)
        layout.addWidget(comparison); host.resize(800, 500); host.show()
        self.addCleanup(host.close); self.app.processEvents()
        return page, host, layout, primary, comparison

    def test_zoom_and_scroll_are_linked_both_directions(self):
        page, host, layout, primary, compare = self.make_comparison()
        primary.set_zoom(2.0)
        self.assertAlmostEqual(compare.raw.transform().m11(), 2.0)
        compare.raw.set_zoom(1.5)
        self.assertAlmostEqual(primary.transform().m11(), 1.5)
        primary.verticalScrollBar().setValue(250)
        self.assertEqual(compare.raw.verticalScrollBar().value(), primary.verticalScrollBar().value())
        compare.raw.horizontalScrollBar().setValue(120)
        self.assertEqual(compare.raw.horizontalScrollBar().value(), primary.horizontalScrollBar().value())
        primary.verticalScrollBar().setValue(500)
        primary.horizontalScrollBar().setValue(300)
        primary.set_zoom(2.0)
        self.assertEqual(compare.raw.verticalScrollBar().value(), primary.verticalScrollBar().value())
        self.assertEqual(compare.raw.horizontalScrollBar().value(), primary.horizontalScrollBar().value())

    def test_raw_cannot_edit_and_primary_survives_detaching(self):
        page, host, layout, primary, compare = self.make_comparison()
        before = page.editor.mask.copy()
        revision = page.store.current_revision(page.region)
        QTest.mouseClick(compare.raw.viewport(), Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.NoModifier, QPoint(100, 100))
        QTest.mouseClick(primary.viewport(), Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.NoModifier, QPoint(100, 100))
        primary.undo(); primary.grow(1)
        np.testing.assert_array_equal(page.editor.mask, before)
        self.assertEqual(page.store.current_revision(page.region), revision)
        returned = compare.take_primary()
        self.assertIs(returned, primary)
        layout.addWidget(returned)
        compare.deleteLater(); self.app.processEvents()
        primary.show_edit(); primary.set_zoom(0.5)
        self.assertAlmostEqual(primary.transform().m11(), 0.5)
        np.testing.assert_array_equal(page.editor.mask, before)
        primary.undo()
        self.assertFalse(page.editor.mask.any())


if __name__ == '__main__': unittest.main()
