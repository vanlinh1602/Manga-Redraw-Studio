import unittest
import hashlib
import json
from unittest.mock import patch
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

    def test_request_fingerprint_is_captured_before_backend_runs(self):
        class Backend:
            def request_parameters(self):
                return {'backend_id': 'test', 'device': 'cuda:0', 'nested': {'context': 32}}
            def __call__(self, image, mask):
                raise AssertionError('deferred')
        worker = CleanWorker(self.executor, backend=Backend())
        job = worker.submit(self.session)
        snapshot = json.loads(job.request_snapshot_json)
        self.assertEqual(snapshot['attempt_id'], job.request.attempt_id)
        self.assertEqual(snapshot['source_pixel_sha256'], hashlib.sha256(job.request.image.tobytes()).hexdigest())
        self.assertEqual(snapshot['approved_mask_pixel_sha256'], job.request.mask_hash)
        job.request.image[:] = 255
        self.assertNotEqual(snapshot['source_pixel_sha256'], hashlib.sha256(job.request.image.tobytes()).hexdigest())
        self.assertEqual(job.request_fingerprint, hashlib.sha256(job.request_snapshot_json.encode('utf-8')).hexdigest())

    def test_executor_submit_failure_ends_persistent_attempt(self):
        class FailedExecutor:
            def submit(self, *args): raise RuntimeError('executor closed')
        class Session:
            def __init__(self, base): self.base, self.failed = base, None
            def start_clean(self): return self.base.start_clean()
            def fail_clean(self, request): self.failed = request
        session = Session(self.session)
        with self.assertRaisesRegex(RuntimeError, 'executor closed'):
            CleanWorker(FailedExecutor()).submit(session)
        self.assertIsNotNone(session.failed)

    def test_timeout_quarantines_late_result_without_claiming_worker_stopped(self):
        class Session:
            def __init__(self, base): self.base, self.interrupted = base, None
            def start_clean(self): return self.base.start_clean()
            def interrupt_clean(self, request): self.interrupted = request
            def accept_clean(self, *args, **kwargs): raise AssertionError('late result applied')
        session = Session(self.session)
        worker = CleanWorker(self.executor, timeout_s=5)
        with patch('core.application.clean_worker.time.monotonic', return_value=10):
            job = worker.submit(session)
        self.executor.future.set_running_or_notify_cancel()
        with patch('core.application.clean_worker.time.monotonic', return_value=16):
            self.assertEqual(worker.poll(job), 'timeout_waiting')
        self.assertIs(session.interrupted, job.request)
        self.assertFalse(job.future.done())
        self.executor.future.set_result(((0,0,4,4), np.ones((4,4,3), dtype=np.uint8)))
        self.assertEqual(worker.poll(job), 'timed_out')
        with self.assertRaisesRegex(StaleResult, 'TIMEOUT'):
            worker.collect(session, job)

    def test_late_completion_is_quarantined_even_if_not_polled_until_finished(self):
        worker = CleanWorker(self.executor, timeout_s=5)
        with patch('core.application.clean_worker.time.monotonic', return_value=10):
            job = worker.submit(self.session)
        with patch('core.application.clean_worker.time.monotonic', return_value=16):
            self.executor.future.set_result(((0,0,4,4), np.ones((4,4,3), dtype=np.uint8)))
            self.assertEqual(worker.poll(job), 'timed_out')
            with self.assertRaisesRegex(StaleResult, 'TIMEOUT'):
                worker.collect(self.session, job)

if __name__ == '__main__': unittest.main()
