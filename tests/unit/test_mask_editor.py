import unittest
import numpy as np
from core.image_core.mask_editor import MaskEditor

class MaskEditorTests(unittest.TestCase):
    def test_rectangle_uses_half_open_source_coordinates(self):
        editor = MaskEditor(6, 5)
        editor.rectangle((1,1), (4,3))
        expected = np.zeros((5,6), dtype=np.uint8); expected[1:3,1:4] = 255
        np.testing.assert_array_equal(editor.mask, expected)

    def test_brush_eraser_and_undo_redo(self):
        editor = MaskEditor(7, 7)
        editor.stroke([(1,3),(5,3)], size=1)
        np.testing.assert_array_equal(editor.mask[3,1:6], np.full(5,255,np.uint8))
        painted = editor.mask.copy()
        editor.stroke([(3,3)], size=1, erase=True)
        self.assertEqual(editor.mask[3,3], 0)
        editor.undo(); np.testing.assert_array_equal(editor.mask, painted)
        editor.redo(); self.assertEqual(editor.mask[3,3], 0)

    def test_polygon_and_grow_stay_binary_and_within_canvas(self):
        editor = MaskEditor(5,5)
        editor.polygon([(0,0),(2,0),(0,2)])
        old = editor.mask.copy()
        editor.grow(1)
        self.assertTrue(np.all(editor.mask[old == 255] == 255))
        self.assertTrue(set(np.unique(editor.mask)).issubset({0,255}))
        self.assertEqual(editor.mask[0,3],255)

if __name__ == '__main__': unittest.main()
