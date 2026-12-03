import unittest
import numpy as np
from core.image_core.mask_state import MaskState

class MaskStateTests(unittest.TestCase):
    def test_edit_revokes_approvals_and_candidate_and_undo_is_new_revision(self):
        state = MaskState(3, 2)
        first = np.zeros((2,3), dtype=np.uint8); first[0,0] = 255
        state.edit(first); state.approve_mask(); state.set_candidate('candidate'); state.approve_result()
        second = first.copy(); second[1,2] = 255
        state.edit(second)
        self.assertIsNone(state.approved_hash)
        self.assertIsNone(state.candidate)
        self.assertFalse(state.result_approved)
        revision = state.revision
        state.undo()
        self.assertGreater(state.revision, revision)
        self.assertTrue(np.array_equal(state.mask, first))
        self.assertIsNone(state.approved_hash)

    def test_snapshot_cannot_be_mutated_from_outside(self):
        state = MaskState(2, 2)
        copy = state.mask
        copy[0,0] = 255
        self.assertEqual(state.mask[0,0], 0)
        with self.assertRaises(ValueError): state.edit(np.ones((2,2), dtype=np.uint8))

if __name__ == '__main__': unittest.main()
