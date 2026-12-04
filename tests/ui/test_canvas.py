import os
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from pathlib import Path
from PIL import Image
from PySide6.QtCore import Qt, QPoint, QPointF
from PySide6.QtGui import QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from core.application.workspace import Workspace
from core.ui.canvas import MaskCanvas

class CanvasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def make_canvas(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name); source = root / 'long.png'
        Image.new('RGB', (1000, 2000), 'white').save(source)
        workspace = Workspace(root / 'project', root / 'exports'); self.addCleanup(workspace.close)
        page = workspace.page(workspace.import_files([source])[0].page_id)
        canvas = MaskCanvas(page); canvas.resize(400, 400); canvas.show(); self.addCleanup(canvas.close)
        self.app.processEvents()
        return page, canvas

    def test_rectangle_preview_tracks_drag_without_modifying_mask(self):
        page, canvas = self.make_canvas(); canvas.tool = 'rectangle'
        start, end = QPoint(140, 140), QPoint(220, 210)
        QTest.mousePress(canvas.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start)
        QTest.mouseMove(canvas.viewport(), end)
        self.assertTrue(canvas._selection_preview.isVisible())
        self.assertFalse(page.editor.mask.any())
        QTest.mouseRelease(canvas.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, end)
        self.assertFalse(canvas._selection_preview.isVisible())
        self.assertTrue(page.editor.mask.any())

    def test_polygon_and_brush_show_preview_and_cancel_on_tool_change(self):
        page, canvas = self.make_canvas(); canvas.tool = 'polygon'
        QTest.mouseClick(canvas.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(140,140))
        QTest.mouseMove(canvas.viewport(), QPoint(180,180))
        self.assertTrue(canvas._path_preview.isVisible())
        self.assertFalse(page.editor.mask.any())
        canvas.tool = 'brush'
        self.assertFalse(canvas._path_preview.isVisible())
        QTest.mousePress(canvas.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(140,140))
        QTest.mouseMove(canvas.viewport(), QPoint(180,180))
        self.assertTrue(canvas._path_preview.isVisible())
        self.assertFalse(page.editor.mask.any())
        QTest.keyClick(canvas, Qt.Key.Key_Escape)
        self.assertFalse(canvas._path_preview.isVisible())
        self.assertFalse(page.editor.mask.any())

    def test_hiding_mark_only_changes_overlay_pixels(self):
        from core.application.mark_selection import MarkSelection
        page, canvas = self.make_canvas()
        page.editor.rectangle((10,10),(20,20)); page.editor.rectangle((100,100),(110,110))
        before = page.editor.mask.copy(); marks = MarkSelection(before).marks
        canvas.set_hidden_marks((marks[0],))
        image = canvas._overlay.pixmap().toImage()
        self.assertEqual(image.pixelColor(15,15).alpha(), 0)
        self.assertEqual(image.pixelColor(105,105).alpha(), 255)
        np.testing.assert_array_equal(page.editor.mask, before)
        canvas.set_hidden_marks(())
        self.assertEqual(canvas._overlay.pixmap().toImage().pixelColor(15,15).alpha(), 255)
        pixels = np.zeros((2000, 1000, 3), np.uint8)
        canvas.show_result(pixels); canvas.set_hidden_marks((marks[0],))
        result = canvas._base.pixmap().toImage()
        self.assertEqual(result.pixelColor(15,15).red(), 255)
        self.assertEqual(result.pixelColor(105,105).red(), 0)
        self.assertEqual(pixels[15,15,0], 0)
        canvas.show_edit()
        self.assertEqual(canvas._overlay.pixmap().toImage().pixelColor(15,15).alpha(), 0)
        canvas.show_result(pixels)
        canvas.set_hidden_marks(())
        self.assertEqual(canvas._base.pixmap().toImage().pixelColor(15,15).red(), 0)

    def test_raw_view_hides_mask_and_rejects_edits_until_edit_view(self):
        page, canvas = self.make_canvas()
        canvas.show_original()
        self.assertFalse(canvas._overlay.isVisible())
        point = QPoint(200, 200)
        QTest.mouseClick(canvas.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point)
        self.assertFalse(page.editor.mask.any())
        canvas.show_edit()
        QTest.mouseClick(canvas.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point)
        self.assertTrue(page.editor.mask.any())

    def test_mask_preview_controls_preserve_data_and_raw_hides_overlay(self):
        page, canvas = self.make_canvas()
        page.editor.rectangle((10, 10), (20, 20)); page.save_edit()
        before = page.editor.mask.copy()
        revision = page.store.current_revision(page.region)
        canvas.set_mask_opacity(0.45)
        self.assertAlmostEqual(canvas._overlay.opacity(), 0.45)
        canvas.set_mask_visible(False)
        self.assertFalse(canvas._overlay.isVisible())
        canvas.show_original()
        canvas.set_mask_visible(True)
        self.assertFalse(canvas._overlay.isVisible())
        canvas.show_edit()
        self.assertTrue(canvas._overlay.isVisible())
        self.assertAlmostEqual(canvas._overlay.opacity(), 0.45)
        canvas.set_mask_visible(False)
        canvas.show_original(); canvas.show_edit()
        self.assertFalse(canvas._overlay.isVisible())
        np.testing.assert_array_equal(page.editor.mask, before)
        self.assertEqual(page.store.current_revision(page.region), revision)

    def test_hand_tool_pans_without_editing_even_in_raw_mode(self):
        page, canvas = self.make_canvas()
        canvas.horizontalScrollBar().setValue(300)
        canvas.show_original(); canvas.tool = 'hand'
        before = canvas.horizontalScrollBar().value()
        QTest.mousePress(canvas.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(200, 200))
        QTest.mouseMove(canvas.viewport(), QPoint(230, 200))
        QTest.mouseRelease(canvas.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(230, 200))
        self.assertNotEqual(canvas.horizontalScrollBar().value(), before)
        self.assertFalse(page.editor.mask.any())

    def test_zoom_tool_click_changes_view_without_editing(self):
        page, canvas = self.make_canvas()
        canvas.tool = 'zoom'
        canvas.show_original()
        QTest.mouseClick(canvas.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(200, 200))
        self.assertGreater(canvas.transform().m11(), 1.0)
        QTest.mouseClick(canvas.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.AltModifier, QPoint(200, 200))
        self.assertAlmostEqual(canvas.transform().m11(), 1.0)
        self.assertFalse(page.editor.mask.any())

    def test_wheel_scrolls_and_control_wheel_zooms_incrementally(self):
        page, canvas = self.make_canvas()
        canvas.verticalScrollBar().setValue(500)
        before = canvas.verticalScrollBar().value()
        pos = QPointF(200, 200)
        def wheel(modifiers):
            event = QWheelEvent(pos, pos, QPoint(0, 0), QPoint(0, -120), Qt.MouseButton.NoButton,
                                modifiers, Qt.ScrollPhase.NoScrollPhase, False)
            QApplication.sendEvent(canvas.viewport(), event)
        wheel(Qt.KeyboardModifier.NoModifier)
        self.assertGreater(canvas.verticalScrollBar().value(), before)
        self.assertEqual(canvas.transform().m11(), 1.0)
        wheel(Qt.KeyboardModifier.ControlModifier)
        self.assertGreater(canvas.transform().m11(), 0.25)
        self.assertLess(canvas.transform().m11(), 1.0)

    def test_space_drag_pans_without_painting(self):
        page, canvas = self.make_canvas()
        canvas.horizontalScrollBar().setValue(300)
        before = canvas.horizontalScrollBar().value()
        QTest.keyPress(canvas, Qt.Key.Key_Space)
        QTest.mousePress(canvas.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(200, 200))
        QTest.mouseMove(canvas.viewport(), QPoint(230, 200))
        QTest.mouseRelease(canvas.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(230, 200))
        QTest.keyRelease(canvas, Qt.Key.Key_Space)
        self.assertNotEqual(canvas.horizontalScrollBar().value(), before)
        self.assertFalse(page.editor.mask.any())

    def test_fit_width_and_raw_shortcuts_preserve_mask(self):
        page, canvas = self.make_canvas()
        page.editor.rectangle((10, 10), (20, 20)); page.save_edit()
        before = page.editor.mask.copy()
        canvas.fit_width()
        self.assertAlmostEqual(canvas.transform().m11() * canvas.scene().width(), canvas.viewport().width(), delta=2)
        canvas.show_original()
        canvas.undo(); canvas.grow(1)
        np.testing.assert_array_equal(page.editor.mask, before)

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
