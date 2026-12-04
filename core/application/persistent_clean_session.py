"""Use the persistent project store to coordinate one region's Clean workflow."""
from hashlib import sha256
import json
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

    def accept_clean(self, request, bbox, rgb, provenance=None):
        if self._attempt is not request:
            raise StaleResult('STALE_REVISION')
        try:
            if provenance is not None:
                provenance = dict(provenance)
                provenance.update({'attempt_id': request.attempt_id, 'region_id': self._region,
                                   'approved_mask_revision': request.revision,
                                   'approved_mask_pixel_sha256': request.mask_hash})
                snapshot = provenance.get('request_snapshot')
                if snapshot is not None:
                    encoded = json.dumps(snapshot, sort_keys=True, separators=(',', ':'),
                                         ensure_ascii=False, allow_nan=False)
                    if snapshot.get('contract_version') == 1:
                        context = self._store.attempt_context(self._region, request.attempt_id)
                        if (sha256(encoded.encode('utf-8')).hexdigest() != provenance.get('request_fingerprint')
                                or snapshot.get('attempt_id') != request.attempt_id
                                or snapshot.get('approved_mask_revision') != request.revision
                                or any(snapshot.get(key) != value for key, value in context.items())
                                or self._store.attempt_snapshot(request.attempt_id) != (encoded, provenance.get('request_fingerprint'))):
                            raise StaleResult('STALE_REVISION')
                    else:
                        self._check_m0_snapshot(snapshot, encoded, provenance, request)
            self._store.save_candidate(self._region, request.attempt_id, bbox, rgb, provenance=provenance)
        except StaleRevision as exc:
            raise StaleResult('STALE_REVISION') from exc
        self._attempt = None

    def _check_m0_snapshot(self, snapshot, encoded, provenance, request):
        if (sha256(encoded.encode('utf-8')).hexdigest() != provenance.get('request_fingerprint')
                or snapshot.get('attempt_id') != request.attempt_id
                or snapshot.get('approved_mask_revision') != request.revision
                or snapshot.get('approved_mask_pixel_sha256') != request.mask_hash
                or snapshot.get('source_pixel_sha256') != sha256(request.image.tobytes()).hexdigest()):
            raise StaleResult('STALE_REVISION')
        if snapshot.get('context') != self._store.attempt_context(self._region, request.attempt_id):
            raise StaleResult('STALE_REVISION')
        if self._store.attempt_snapshot(request.attempt_id) != (encoded, provenance.get('request_fingerprint')):
            raise StaleResult('STALE_REVISION')
        expected = dict(snapshot.get('backend_parameters', {}))
        expected.update({'source_pixel_sha256': snapshot['source_pixel_sha256'],
                         'mask_pixel_sha256': snapshot['approved_mask_pixel_sha256']})
        if any(key in provenance and provenance[key] != value for key, value in expected.items()):
            raise StaleResult('STALE_REVISION')

    def request_context(self, request):
        if self._attempt is not request:
            raise StaleResult('STALE_REVISION')
        return self._store.attempt_context(self._region, request.attempt_id)

    def save_request_snapshot(self, request, snapshot_json, fingerprint):
        if self._attempt is not request:
            raise StaleResult('STALE_REVISION')
        self._store.save_attempt_snapshot(self._region, request.attempt_id, snapshot_json, fingerprint)

    def cancel_clean(self, request):
        self._store.cancel_attempt(self._region, request.attempt_id)
        if self._attempt is request:
            self._attempt = None

    def interrupt_clean(self, request):
        self._store.interrupt_attempt(self._region, request.attempt_id)
        if self._attempt is request:
            self._attempt = None

    def fail_clean(self, request):
        self._store.fail_attempt(self._region, request.attempt_id)
        if self._attempt is request:
            self._attempt = None

    def approve_result(self):
        page = self._store._page_for_region(self._region)
        if len(self._store.page_regions(page)) == 1:
            self._store.approve_candidate(self._region)
        else:
            self._store.approve_page(page)

    def approved_composition(self):
        page = self._store._page_for_region(self._region)
        if len(self._store.page_regions(page)) == 1:
            return self._store.approved_composition(self._region)
        return self._store.approved_page_composition(page)

    def current_composition(self):
        """Build from current verified candidates without asserting human review.

        The store checks each mask approval and revision, the original and
        candidate hashes, and composes only within approved masks.  Return its
        selection snapshot for export provenance as well as pixels and mask.
        """
        page = self._store._page_for_region(self._region)
        return self._store.page_composition(page)
