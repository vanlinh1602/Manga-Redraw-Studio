import unittest
import numpy as np
from core.application.clean_session import CleanSession, StaleResult

class CleanSessionTests(unittest.TestCase):
    def setUp(self):
        self.image = np.full((8, 8, 4), 100, dtype=np.uint8)
        self.mask = np.zeros((8, 8), dtype=np.uint8)
        self.mask[3:5, 3:5] = 255
        self.session = CleanSession(self.image)
        self.session.edit_mask(self.mask)
        self.session.approve_mask()

    def test_late_result_is_rejected_after_edit(self):
        request = self.session.start_clean()
        patch = np.full((8, 8, 3), 222, dtype=np.uint8)
        self.session.edit_mask(self.mask)
        with self.assertRaises(StaleResult):
            self.session.accept_clean(request, (0, 0, 8, 8), patch)
        self.assertIsNone(self.session.candidate)

    def test_only_approved_current_result_can_be_composed(self):
        request = self.session.start_clean()
        patch = np.full((8, 8, 3), 222, dtype=np.uint8)
        self.session.accept_clean(request, (0, 0, 8, 8), patch)
        with self.assertRaises(ValueError): self.session.approved_composition()
        self.session.approve_result()
        result, union = self.session.approved_composition()
        self.assertTrue((result[3:5, 3:5, :3] == 222).all())
        self.assertTrue(np.array_equal(result[..., 3], self.image[..., 3]))
        self.assertTrue(np.array_equal(result[0, 0], self.image[0, 0]))
        self.assertTrue(np.array_equal(union, self.mask))

    def test_old_attempt_cannot_replace_new_attempt(self):
        first = self.session.start_clean()
        second = self.session.start_clean()
        patch = np.zeros((8, 8, 3), dtype=np.uint8)
        with self.assertRaises(StaleResult): self.session.accept_clean(first, (0,0,8,8), patch)
        self.session.accept_clean(second, (0,0,8,8), patch)

    def test_request_and_candidate_are_copies(self):
        request = self.session.start_clean()
        request.image[0,0,0] = 7
        patch = np.zeros((8,8,3), dtype=np.uint8)
        self.session.accept_clean(request, (0,0,8,8), patch)
        patch[:] = 99
        self.session.approve_result()
        result, _ = self.session.approved_composition()
        self.assertEqual(result[3,3,0], 0)
        self.assertEqual(result[0,0,0], 100)

if __name__ == '__main__': unittest.main()
