import tempfile
import unittest
from unittest.mock import patch
from uuid import UUID
from pathlib import Path
import sqlite3
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
from core.infrastructure.project_store import ProjectStore, IntegrityError, StaleRevision
from core.application.persistent_clean_session import PersistentCleanSession
from core.application.clean_worker import CleanWorker
from core.image_core.export_png import export_png

class PersistentPipelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        src = self.root / 'ảnh.png'
        pixels = np.full((12,12,4), 100, np.uint8)
        pixels[4:6,4:6,:3] = 0
        Image.fromarray(pixels).save(src)
        self.original = pixels
        self.store = ProjectStore.create(self.root / 'project', 'test')
        self.addCleanup(lambda: self.store.close())
        self.page = self.store.import_page(src)
        self.region = self.store.create_region(self.page)
        self.session = PersistentCleanSession(self.store, self.region)
        self.mask = np.zeros((12,12), np.uint8); self.mask[4:6,4:6] = 255

    def clean_and_approve(self):
        self.session.edit_mask(self.mask)
        self.session.approve_mask()
        with ThreadPoolExecutor(max_workers=1) as executor:
            worker = CleanWorker(executor)
            job = worker.submit(self.session)
            job.future.result(timeout=10)
            worker.collect(self.session, job)
        self.session.approve_result()

    def test_result_survives_reopen_and_edit_invalidates_it(self):
        self.clean_and_approve()
        before, _ = self.session.approved_composition()
        self.store.close()
        self.store = ProjectStore.open(self.root / 'project')
        self.session = PersistentCleanSession(self.store, self.region)
        after, mask = self.session.approved_composition()
        self.assertTrue(np.array_equal(before, after))
        self.assertTrue(np.array_equal(mask, self.mask))
        self.assertTrue(np.array_equal(after[self.mask == 0], self.original[self.mask == 0]))
        self.session.edit_mask(self.mask)
        with self.assertRaises(ValueError): self.session.approved_composition()

    def test_worker_persists_backend_provenance(self):
        self.session.edit_mask(self.mask); self.session.approve_mask()
        provenance = {'backend_id': 'lama', 'actual_device': 'cuda:0'}
        def backend(image, mask):
            return (0, 0, 12, 12), np.zeros((12, 12, 3), np.uint8), provenance
        with ThreadPoolExecutor(max_workers=1) as executor:
            worker = CleanWorker(executor, backend=backend)
            job = worker.submit(self.session)
            job.future.result(timeout=10)
            worker.collect(self.session, job)
        stored = self.store.candidate_provenance(self.region)
        self.assertEqual(stored['backend_id'], provenance['backend_id'])
        self.assertEqual(stored['actual_device'], provenance['actual_device'])
        self.assertEqual(stored['attempt_id'], job.request.attempt_id)
        self.assertEqual(len(stored['request_fingerprint']), 64)
        self.assertEqual(stored['request_snapshot']['context']['region_id'], self.region)
        self.assertEqual(stored['request_snapshot']['context']['page_id'], self.page)
        self.assertEqual(len(stored['request_snapshot']['context']['approved_mask_sha256']), 64)

    def test_backend_cannot_replace_the_submitted_snapshot(self):
        self.session.edit_mask(self.mask); self.session.approve_mask()
        class Backend:
            def request_parameters(self):
                return {'backend_id': 'lama.test', 'requested_device': 'cuda:0'}
            def __call__(self, image, mask):
                return (0, 0, 12, 12), np.zeros((12, 12, 3), np.uint8), {
                    'backend_id': 'lama.test', 'request_snapshot': {'forged': True},
                    'request_fingerprint': 'forged'}
        with ThreadPoolExecutor(max_workers=1) as executor:
            worker = CleanWorker(executor, backend=Backend())
            job = worker.submit(self.session)
            job.future.result(timeout=10)
            worker.collect(self.session, job)
        stored = self.store.candidate_provenance(self.region)
        self.assertEqual(stored['request_fingerprint'], job.request_fingerprint)
        self.assertEqual(stored['request_snapshot']['backend_parameters']['requested_device'], 'cuda:0')
        self.assertNotIn('forged', stored['request_snapshot'])

    def test_snapshot_is_persisted_before_executor_submission_and_is_immutable(self):
        self.session.edit_mask(self.mask); self.session.approve_mask()
        class InspectingExecutor:
            def __init__(self, store): self.store = store
            def submit(self, fn, image, mask):
                row = self.store._db.execute('SELECT attempt_id, snapshot_json, fingerprint FROM m0_request_snapshots').fetchone()
                self.saved = row
                from concurrent.futures import Future
                return Future()
        executor = InspectingExecutor(self.store)
        worker = CleanWorker(executor)
        job = worker.submit(self.session)
        self.assertEqual(executor.saved, (job.request.attempt_id, job.request_snapshot_json, job.request_fingerprint))
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.save_attempt_snapshot(self.region, job.request.attempt_id, job.request_snapshot_json, job.request_fingerprint)
        self.assertEqual(self.store.attempt_snapshot(job.request.attempt_id), (job.request_snapshot_json, job.request_fingerprint))

    def test_tampered_persisted_request_blocks_result(self):
        self.session.edit_mask(self.mask); self.session.approve_mask()
        def backend(image, mask):
            return (0, 0, 12, 12), np.zeros((12, 12, 3), np.uint8), {'backend_id': 'test'}
        with ThreadPoolExecutor(max_workers=1) as executor:
            worker = CleanWorker(executor, backend=backend)
            job = worker.submit(self.session)
            job.future.result(timeout=10)
            self.store._db.execute("UPDATE m0_request_snapshots SET fingerprint=? WHERE attempt_id=?", ('0' * 64, job.request.attempt_id))
            self.store._db.commit()
            with self.assertRaisesRegex(ValueError, 'STALE_REVISION|INPUT_INVALID'):
                worker.collect(self.session, job)
        self.assertEqual(self.store._db.execute('SELECT COUNT(*) FROM m0_candidates').fetchone()[0], 0)

    def test_timeout_persists_interrupted_attempt_before_late_result(self):
        from concurrent.futures import Future
        self.session.edit_mask(self.mask); self.session.approve_mask()
        class Deferred:
            def __init__(self): self.future = Future()
            def submit(self, *args): self.future.set_running_or_notify_cancel(); return self.future
        executor = Deferred()
        worker = CleanWorker(executor, timeout_s=5)
        with patch('core.application.clean_worker.time.monotonic', return_value=10):
            job = worker.submit(self.session)
        with patch('core.application.clean_worker.time.monotonic', return_value=16):
            self.assertEqual(worker.poll(job), 'timeout_waiting')
        self.assertEqual(self.store._db.execute('SELECT state FROM m0_attempts WHERE id=?', (job.request.attempt_id,)).fetchone(), ('interrupted',))
        executor.future.set_result(((0,0,12,12), np.zeros((12,12,3), np.uint8)))
        with self.assertRaisesRegex(ValueError, 'TIMEOUT'): worker.collect(self.session, job)

    def test_backend_report_must_match_submitted_model_and_source(self):
        self.session.edit_mask(self.mask); self.session.approve_mask()
        class Backend:
            def request_parameters(self):
                return {'backend_id': 'lama.test', 'model_sha256': 'a' * 64}
            def __call__(self, image, mask):
                return (0, 0, 12, 12), np.zeros((12, 12, 3), np.uint8), {
                    'backend_id': 'lama.test', 'model_sha256': 'b' * 64,
                    'source_pixel_sha256': 'c' * 64}
        with ThreadPoolExecutor(max_workers=1) as executor:
            worker = CleanWorker(executor, backend=Backend())
            job = worker.submit(self.session)
            job.future.result(timeout=10)
            with self.assertRaisesRegex(ValueError, 'STALE_REVISION'):
                worker.collect(self.session, job)
        self.assertEqual(self.store._db.execute('SELECT COUNT(*) FROM m0_candidates').fetchone()[0], 0)

    def test_failed_backend_ends_attempt(self):
        self.session.edit_mask(self.mask); self.session.approve_mask()
        def backend(image, mask):
            raise RuntimeError('GPU_OOM')
        with ThreadPoolExecutor(max_workers=1) as executor:
            worker = CleanWorker(executor, backend=backend)
            job = worker.submit(self.session)
            with self.assertRaisesRegex(RuntimeError, 'GPU_OOM'):
                job.future.result(timeout=10)
            with self.assertRaisesRegex(RuntimeError, 'GPU_OOM'):
                worker.collect(self.session, job)
        row = self.store._db.execute('SELECT state FROM m0_attempts WHERE id=?', (job.request.attempt_id,)).fetchone()
        self.assertEqual(row, ('failed',))

    def test_late_result_is_rejected_after_mask_edit(self):
        self.session.edit_mask(self.mask); self.session.approve_mask()
        request = self.session.start_clean()
        self.session.edit_mask(self.mask)
        with self.assertRaises((StaleRevision, ValueError)):
            self.session.accept_clean(request, (0,0,12,12), np.zeros((12,12,3),np.uint8))

    def test_patch_tampering_blocks_approved_composition(self):
        self.clean_and_approve()
        path = self.store.current_candidate_path(self.region)
        path.write_bytes(b'broken')
        with self.assertRaises(IntegrityError): self.session.approved_composition()

    def test_source_tampering_blocks_result(self):
        self.clean_and_approve()
        self.store.page_source_path(self.page).write_bytes(b'broken')
        with self.assertRaises(IntegrityError): self.session.approved_composition()

    def test_candidate_filename_collision_preserves_existing_file(self):
        self.clean_and_approve()
        old_path = self.store.current_candidate_path(self.region)
        old_bytes = old_path.read_bytes()
        request = self.session.start_clean()
        with patch('core.infrastructure.project_store.uuid4', return_value=UUID(old_path.stem)):
            with self.assertRaises(FileExistsError):
                self.session.accept_clean(request, (0,0,12,12), np.zeros((12,12,3), np.uint8))
        self.assertEqual(old_path.read_bytes(), old_bytes)

    def test_database_failure_does_not_reference_uncommitted_candidate(self):
        self.session.edit_mask(self.mask); self.session.approve_mask()
        request = self.session.start_clean()
        self.store._db.execute("CREATE TRIGGER reject_candidate BEFORE INSERT ON m0_candidates BEGIN SELECT RAISE(ABORT, 'injected'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            self.session.accept_clean(request, (0,0,12,12), np.zeros((12,12,3), np.uint8))
        self.assertEqual(self.store._db.execute('SELECT COUNT(*) FROM m0_candidates').fetchone()[0], 0)
        self.assertEqual(list((self.store.root / 'candidates').iterdir()), [])

    def test_running_attempt_is_interrupted_on_reopen(self):
        self.session.edit_mask(self.mask); self.session.approve_mask()
        request = self.session.start_clean()
        self.store.close()
        self.store = ProjectStore.open(self.root / 'project')
        state = self.store._db.execute('SELECT state FROM m0_attempts WHERE id=?', (request.attempt_id,)).fetchone()[0]
        self.assertEqual(state, 'interrupted')

    def test_modified_approved_composition_hash_blocks_output(self):
        self.clean_and_approve()
        self.store._db.execute("UPDATE m0_compositions SET pixel_sha256='changed'")
        self.store._db.commit()
        with self.assertRaises(IntegrityError): self.session.approved_composition()

    def test_page_with_another_region_is_not_treated_as_fully_approved(self):
        self.clean_and_approve()
        self.store.create_region(self.page)
        with self.assertRaises(ValueError): self.session.approved_composition()

    def test_cancel_persists_and_late_result_is_rejected(self):
        self.session.edit_mask(self.mask); self.session.approve_mask()
        with ThreadPoolExecutor(max_workers=1) as executor:
            worker = CleanWorker(executor)
            job = worker.submit(self.session)
            job.future.result(timeout=10)
            worker.cancel(job)
            with self.assertRaises(ValueError): worker.collect(self.session, job)
        state = self.store._db.execute('SELECT state FROM m0_attempts WHERE id=?', (job.request.attempt_id,)).fetchone()[0]
        self.assertEqual(state, 'cancel_requested')

    def test_reopened_approved_result_exports_verified_png(self):
        self.clean_and_approve()
        self.store.close()
        self.store = ProjectStore.open(self.root / 'project')
        self.session = PersistentCleanSession(self.store, self.region)
        result, union = self.session.approved_composition()
        target = self.root / 'result.png'
        export_png(target, self.original, result, union)
        with Image.open(target) as im:
            decoded = np.array(im)
        self.assertTrue(np.array_equal(decoded, result))
        self.assertTrue(np.array_equal(decoded[self.mask == 0], self.original[self.mask == 0]))

    def test_experimental_store_version_one_is_rejected_without_changes(self):
        self.store._db.execute("UPDATE meta SET value='1' WHERE key='m0_store_version'")
        self.store._db.commit()
        self.store.close()
        with self.assertRaises(ValueError): ProjectStore.open(self.root / 'project')
        connection = sqlite3.connect(self.root / 'project' / 'project.sqlite3')
        try:
            self.assertEqual(connection.execute("SELECT value FROM meta WHERE key='m0_store_version'").fetchone()[0], '1')
        finally:
            connection.close()

if __name__ == '__main__': unittest.main()
