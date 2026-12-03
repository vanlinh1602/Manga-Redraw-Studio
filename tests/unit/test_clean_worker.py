import unittest
from concurrent.futures import Future
import numpy as np
from core.application.clean_session import CleanSession, StaleResult
from core.application.clean_worker import CleanWorker

class DeferredExecutor:
    def __init__(self): self.future = Future()
    def submit(self, fn, *args):
        self.function = fn
        self.args = args
        return self.future

class CleanWorkerTests(unittest.TestCase):
    def setUp(self):
        self.session = CleanSession(np.zeros((4,4,3), dtype=np.uint8))
        mask = np.zeros((4,4), dtype=np.uint8); mask[1,1] = 255
        self.session.edit_mask(mask); self.session.approve_mask()
        self.executor = DeferredExecutor()
        self.worker = CleanWorker(self.executor)

    def test_late_result_after_mask_change_is_not_applied(self):
        job = self.worker.submit(self.session)
        self.session.edit_mask(np.full((4,4), 255, dtype=np.uint8))
        self.executor.future.set_result(((0,0,4,4), np.ones((4,4,3), dtype=np.uint8)))
        with self.assertRaises(StaleResult): self.worker.collect(self.session, job)
        self.assertIsNone(self.session.candidate)

    def test_cancelled_attempt_is_not_applied_even_if_worker_finished(self):
        job = self.worker.submit(self.session)
        self.executor.future.set_result(((0,0,4,4), np.ones((4,4,3), dtype=np.uint8)))
        self.worker.cancel(job)
        with self.assertRaises(StaleResult): self.worker.collect(self.session, job)
        self.assertIsNone(self.session.candidate)

    def test_worker_input_is_an_independent_request_snapshot(self):
        job = self.worker.submit(self.session)
        job.request.image[:] = 90
        job.request.mask[:] = 0
        image, mask = self.executor.args
        self.assertTrue((image == 0).all())
        self.assertEqual(mask[1,1], 255)

    def test_worker_accepts_explicit_backend(self):
        def backend(image, mask):
            return (0, 0, 4, 4), image
        worker = CleanWorker(self.executor, backend=backend)
        worker.submit(self.session)
        self.assertIs(self.executor.function, backend)

if __name__ == '__main__': unittest.main()
