"""Use the persistent project store to coordinate one region's Clean workflow."""
from hashlib import sha256
from uuid import uuid4
from core.application.clean_session import CleanRequest, StaleResult
from core.infrastructure.project_store import StaleRevision

class PersistentCleanSession:
    def __init__(self, store, region):
        self._store = store
        self._region = region
        self._attempt = None

    def edit_mask(self, mask):
        self._store.save_mask(self._region, mask)
        self._attempt = None

    def approve_mask(self):
        self._store.approve_mask(self._region, self._store.current_revision(self._region))
        self._attempt = None

    def start_clean(self):
        attempt_id = str(uuid4())
        revision = self._store.begin_attempt(self._region, attempt_id)
        image = self._store.baseline_for_region(self._region)
        mask = self._store.load_mask(self._region, revision).pixels
        request = CleanRequest(attempt_id, revision, sha256(mask.tobytes()).hexdigest(), image, mask)
        self._attempt = request
        return request

    def accept_clean(self, request, bbox, rgb):
        if self._attempt is not request:
            raise StaleResult('STALE_REVISION')
        try:
            self._store.save_candidate(self._region, request.attempt_id, bbox, rgb)
        except StaleRevision as exc:
            raise StaleResult('STALE_REVISION') from exc
        self._attempt = None

    def cancel_clean(self, request):
        self._store.cancel_attempt(self._region, request.attempt_id)
        if self._attempt is request:
            self._attempt = None

    def approve_result(self):
        self._store.approve_candidate(self._region)

    def approved_composition(self):
        return self._store.approved_composition(self._region)
