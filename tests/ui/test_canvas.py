import os
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from pathlib import Path
from PIL import Image
from PySide6.QtCore import Qt, QPoint, QPointF
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from core.application.workspace import Workspace
from core.ui.canvas import MaskCanvas

class CanvasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_brush_maps_to_original_pixel_at_two_zooms_and_undo(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name); source = root / 'test.png'
        Image.new('RGB', (100,100), 'white').save(source)
        workspace = Workspace(root / 'project', root / 'exports'); self.addCleanup(workspace.close)
        page = workspace.page(workspace.import_files([source])[0].page_id)
        canvas = MaskCanvas(page); canvas.resize(400,400); canvas.show(); self.addCleanup(canvas.close)
        self.app.processEvents()
        canvas.set_zoom(0.25)
        point = canvas.mapFromScene(QPointF(20,20))
        QTest.mouseClick(canvas.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point)
        self.assertEqual(page.editor.mask[20,20], 255)
        canvas.set_zoom(1.0)
        point = canvas.mapFromScene(QPointF(20,30))
        QTest.mouseClick(canvas.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point)
        self.assertEqual(page.editor.mask[30,20], 255)
        canvas.set_zoom(4.0)
        point = canvas.mapFromScene(QPointF(25,35))
        QTest.mouseClick(canvas.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point)
        self.assertEqual(page.editor.mask[35,25], 255)
        canvas.undo()
        self.assertEqual(page.editor.mask[35,25], 0)
        self.assertFalse(workspace.store.load_mask(page.region, workspace.store.current_revision(page.region)).approved)

    def test_undo_with_empty_history_does_not_revoke_approval(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name); source = root / 'test.png'
        Image.new('RGB', (10,10), 'white').save(source)
        workspace = Workspace(root/'project',root/'exports'); self.addCleanup(workspace.close)
        page = workspace.page(workspace.import_files([source])[0].page_id)
        page.session.edit_mask(np.zeros((10,10), dtype=np.uint8))
        page.session.approve_mask()
        revision = workspace.store.current_revision(page.region)
        canvas = MaskCanvas(page); self.addCleanup(canvas.close)
        canvas.undo()
        self.assertEqual(workspace.store.current_revision(page.region), revision)
        self.assertTrue(workspace.store.load_mask(page.region, revision).approved)

    def test_failed_undo_restores_visible_mask(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name); source = root / 'test.png'
        Image.new('RGB', (10,10), 'white').save(source)
        workspace = Workspace(root/'project',root/'exports'); self.addCleanup(workspace.close)
        page = workspace.page(workspace.import_files([source])[0].page_id)
        page.editor.rectangle((1,1),(3,3)); page.save_edit()
        page.editor.rectangle((5,5),(7,7)); page.save_edit()
        before = page.editor.mask.copy()
        canvas = MaskCanvas(page); self.addCleanup(canvas.close)
        with patch.object(page, 'save_edit', side_effect=OSError('disk')):
            canvas.undo()
        np.testing.assert_array_equal(page.editor.mask, before)

    def test_polygon_then_undo_redo_creates_new_revisions(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name); source = root / 'test.png'
        Image.new('RGB', (100,100), 'white').save(source)
        workspace = Workspace(root/'project',root/'exports'); self.addCleanup(workspace.close)
        page = workspace.page(workspace.import_files([source])[0].page_id)
        canvas = MaskCanvas(page); canvas.resize(400,400); canvas.show(); self.addCleanup(canvas.close)
        self.app.processEvents(); canvas.set_zoom(1.0); canvas.tool = 'polygon'
        for point in [(10,10),(30,10),(10,30)]:
            pos = canvas.mapFromScene(QPointF(*point))
            QTest.mouseClick(canvas.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, pos)
        QTest.mouseClick(canvas.viewport(), Qt.MouseButton.RightButton, Qt.KeyboardModifier.NoModifier, canvas.mapFromScene(QPointF(10,30)))
        self.assertEqual(page.editor.mask[15,15], 255)
        revision = workspace.store.current_revision(page.region)
        canvas.undo(); self.assertEqual(page.editor.mask[15,15], 0)
        canvas.redo(); self.assertEqual(page.editor.mask[15,15], 255)
        self.assertEqual(workspace.store.current_revision(page.region), revision + 2)

    def test_pan_keeps_brush_in_source_coordinates(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name); source = root / 'test.png'
        Image.new('RGB', (1000,1000), 'white').save(source)
        workspace = Workspace(root/'project',root/'exports'); self.addCleanup(workspace.close)
        page = workspace.page(workspace.import_files([source])[0].page_id)
        canvas = MaskCanvas(page); canvas.resize(400,400); canvas.show(); self.addCleanup(canvas.close)
        self.app.processEvents(); canvas.set_zoom(1.0)
        canvas.horizontalScrollBar().setValue(300)
        before = canvas.horizontalScrollBar().value()
        QTest.mousePress(canvas.viewport(), Qt.MouseButton.MiddleButton, Qt.KeyboardModifier.NoModifier, QPoint(200,200))
        QTest.mouseMove(canvas.viewport(), QPoint(230,200))
        QTest.mouseRelease(canvas.viewport(), Qt.MouseButton.MiddleButton, Qt.KeyboardModifier.NoModifier, QPoint(230,200))
        self.assertNotEqual(before, canvas.horizontalScrollBar().value())
        point = canvas.mapToScene(QPoint(200,200))
        QTest.mouseClick(canvas.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(200,200))
        self.assertEqual(page.editor.mask[int(point.y()) , int(point.x())], 255)

    def test_pointer_emits_original_pixel_coordinates(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name); source = root / 'test.png'
        Image.new('RGB', (100,100), 'white').save(source)
        workspace = Workspace(root/'project',root/'exports'); self.addCleanup(workspace.close)
        page = workspace.page(workspace.import_files([source])[0].page_id)
        canvas = MaskCanvas(page); canvas.resize(400,400); canvas.show(); self.addCleanup(canvas.close)
        self.app.processEvents(); canvas.set_zoom(4.0)
        received = []
        canvas.coordinateChanged.connect(lambda x,y: received.append((x,y)))
        pos = canvas.mapFromScene(QPointF(30,40))
        QTest.mouseMove(canvas.viewport(), pos); self.app.processEvents()
        self.assertEqual(received[-1], (30,40))

if __name__ == '__main__': unittest.main()
