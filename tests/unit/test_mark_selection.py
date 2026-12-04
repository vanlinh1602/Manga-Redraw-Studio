import unittest
import numpy as np

from core.application.mark_selection import MarkSelection


class MarkSelectionTests(unittest.TestCase):
    def test_selecting_one_group_keeps_other_marks_out_of_inference_mask(self):
        mask = np.zeros((120, 120), np.uint8)
        mask[5:8, 5:8] = 255
        mask[90:93, 90:93] = 255
        selection = MarkSelection(mask)
        self.assertEqual(len(selection.marks), 2)
        chosen = selection.mask_for([selection.marks[0].id])
        self.assertTrue(np.all(chosen[5:8, 5:8] == 255))
        self.assertFalse(chosen[90:93, 90:93].any())
        self.assertEqual(np.count_nonzero(chosen), 9)

    def test_ids_are_stable_and_unknown_or_empty_selection_is_rejected(self):
        mask = np.zeros((50, 50), np.uint8); mask[2, 3] = 255
        first, second = MarkSelection(mask), MarkSelection(mask.copy())
        self.assertEqual(first.marks[0].id, second.marks[0].id)
        for ids in ([], ['not-a-mark']):
            with self.assertRaises(ValueError):
                first.mask_for(ids)

    def test_changing_a_mark_invalidates_its_identity(self):
        mask = np.zeros((100, 100), np.uint8); mask[1, 1] = mask[80, 80] = 255
        old = MarkSelection(mask)
        mask[2, 2] = 255
        new = MarkSelection(mask)
        self.assertNotEqual(old.marks[0].id, new.marks[0].id)
        self.assertEqual(old.marks[1].id, new.marks[1].id)
