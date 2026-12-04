"""Experimental single-writer project metadata and immutable mask artifacts."""
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
from pathlib import Path, PurePosixPath
import os
import json
import sqlite3
from uuid import uuid4

import numpy as np
from PIL import Image
from core.image_core.compositor import _mask, Patch, compose
from core.image_core.import_image import import_image

class IntegrityError(ValueError):
    pass

class StaleRevision(ValueError):
    pass

@dataclass(frozen=True)
class StoredMask:
    pixels: np.ndarray
    approved: bool


def _now():
    return datetime.now(timezone.utc).isoformat()


_PAGE_COMPOSITIONS = '''CREATE TABLE m0_page_compositions(
    id TEXT PRIMARY KEY, page_id TEXT NOT NULL REFERENCES pages(id), revision INTEGER NOT NULL,
    selection_json TEXT NOT NULL, pixel_sha256 TEXT NOT NULL, mask_sha256 TEXT NOT NULL,
    accepted_at TEXT NOT NULL, status TEXT NOT NULL, UNIQUE(page_id, revision))'''


def _lock(stream):
    try:
        if os.name == 'nt':
            import msvcrt
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as exc:
        raise RuntimeError('PROJECT_LOCKED') from exc


class ProjectStore:
    def __init__(self, root):
        self.root = Path(root).resolve(strict=True)
        lock_path = self.root / '.writer.lock'
        db_path = self.root / 'project.sqlite3'
        if lock_path.is_symlink() or db_path.is_symlink():
            raise IntegrityError('Project control path is a symlink')
        self._lock_file = lock_path.open('a+b')
        self._db = None
        try:
            _lock(self._lock_file)
            self._db = sqlite3.connect((self.root / 'project.sqlite3').as_uri() + '?mode=rw', uri=True)
            self._db.execute('PRAGMA foreign_keys=ON')
            row = self._db.execute("SELECT value FROM meta WHERE key='schema_version'").fetchone()
            marker = self._db.execute("SELECT value FROM meta WHERE key='m0_store_version'").fetchone()
            if row is None or row[0] != '1' or marker not in (('2',), ('3',), ('4',), ('5',)):
                raise ValueError('SCHEMA_TOO_NEW or unsupported schema')
            if marker == ('2',):
                self._migrate_v2()
            if marker == ('3',):
                self._migrate_v3()
            if marker == ('4',):
                self._migrate_v4()
            with self._db:
                self._db.execute("UPDATE m0_attempts SET state='interrupted' WHERE state IN ('running','cancel_requested')")
        except BaseException:
            self.close()
            raise

    @classmethod
    def create(cls, root, name):
        root = Path(root)
        root.mkdir(parents=True, exist_ok=False)
        db = sqlite3.connect(root / 'project.sqlite3')
        try:
            db.executescript('''
                PRAGMA foreign_keys=ON;
                CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
                CREATE TABLE projects(id TEXT PRIMARY KEY, name TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL, app_version TEXT NOT NULL, baseline_policy_version INTEGER NOT NULL, settings_json TEXT NOT NULL);
                CREATE TABLE pages(id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id), source_relpath TEXT NOT NULL, source_sha256 TEXT NOT NULL, baseline_relpath TEXT NOT NULL, pixel_sha256 TEXT NOT NULL, width INTEGER NOT NULL, height INTEGER NOT NULL, channels INTEGER NOT NULL, source_mode TEXT NOT NULL, icc_relpath TEXT, import_origin_json TEXT NOT NULL, order_index INTEGER NOT NULL, state TEXT NOT NULL);
                CREATE TABLE regions(id TEXT PRIMARY KEY, page_id TEXT NOT NULL REFERENCES pages(id), kind TEXT NOT NULL, language_hint TEXT, detector_id TEXT, detector_confidence REAL, bbox_json TEXT NOT NULL, order_index INTEGER NOT NULL, current_mask_revision INTEGER, state TEXT NOT NULL, skipped_reason TEXT);
                CREATE TABLE mask_revisions(region_id TEXT NOT NULL REFERENCES regions(id), revision INTEGER NOT NULL, mask_relpath TEXT NOT NULL, mask_sha256 TEXT NOT NULL, parent_revision INTEGER, approved_at TEXT, approval_actor TEXT, PRIMARY KEY(region_id, revision));
                CREATE TABLE m0_attempts(id TEXT PRIMARY KEY, region_id TEXT NOT NULL REFERENCES regions(id), mask_revision INTEGER NOT NULL, mask_sha256 TEXT NOT NULL, source_pixel_sha256 TEXT NOT NULL, state TEXT NOT NULL, created_at TEXT NOT NULL, FOREIGN KEY(region_id,mask_revision) REFERENCES mask_revisions(region_id,revision));
                CREATE TABLE m0_candidates(id TEXT PRIMARY KEY, attempt_id TEXT NOT NULL UNIQUE REFERENCES m0_attempts(id), region_id TEXT NOT NULL REFERENCES regions(id), mask_revision INTEGER NOT NULL, patch_relpath TEXT NOT NULL, patch_sha256 TEXT NOT NULL, bbox_json TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL, FOREIGN KEY(region_id,mask_revision) REFERENCES mask_revisions(region_id,revision));
                CREATE TABLE m0_compositions(id TEXT PRIMARY KEY, candidate_id TEXT NOT NULL REFERENCES m0_candidates(id), pixel_sha256 TEXT NOT NULL, mask_sha256 TEXT NOT NULL, accepted_at TEXT NOT NULL, technical_status TEXT NOT NULL);
                CREATE TABLE m0_candidate_provenance(candidate_id TEXT PRIMARY KEY REFERENCES m0_candidates(id), provenance_json TEXT NOT NULL);
                CREATE TABLE m0_request_snapshots(attempt_id TEXT PRIMARY KEY REFERENCES m0_attempts(id), snapshot_json TEXT NOT NULL, fingerprint TEXT NOT NULL);

            ''')
            db.execute(_PAGE_COMPOSITIONS)
            now = _now()
            db.execute('INSERT INTO meta VALUES (?,?)', ('schema_version', '1'))
            db.execute('INSERT INTO meta VALUES (?,?)', ('m0_store_version', '5'))
            db.execute('INSERT INTO projects VALUES (?,?,?,?,?,?,?)', (str(uuid4()), name, now, now, '0.0.0', 1, '{}'))
            db.commit()
        finally:
            db.close()
        return cls(root)

    @classmethod
    def open(cls, root):
        return cls(root)

    def close(self):
        if self._db is not None:
            self._db.close()
            self._db = None
        if self._lock_file is not None:
            self._lock_file.close()
            self._lock_file = None

    def _migrate_v2(self):
        if self._db.execute('PRAGMA integrity_check').fetchone() != ('ok',):
            raise IntegrityError('Project integrity check failed')
        backup = self.root / ('project-v2-backup-' + str(uuid4()) + '.sqlite3')
        with backup.open('xb'):
            pass
        backup_valid = False
        try:
            target = sqlite3.connect(backup)
            try:
                self._db.backup(target)
                if target.execute('PRAGMA integrity_check').fetchone() != ('ok',):
                    raise IntegrityError('Backup integrity check failed')
                backup_valid = True
            finally:
                target.close()
            with self._db:
                self._db.execute('BEGIN IMMEDIATE')
                self._db.execute('CREATE TABLE m0_candidate_provenance(candidate_id TEXT PRIMARY KEY REFERENCES m0_candidates(id), provenance_json TEXT NOT NULL)')
                self._db.execute('CREATE TABLE m0_request_snapshots(attempt_id TEXT PRIMARY KEY REFERENCES m0_attempts(id), snapshot_json TEXT NOT NULL, fingerprint TEXT NOT NULL)')
                self._db.execute(_PAGE_COMPOSITIONS)
                self._db.execute("UPDATE meta SET value='5' WHERE key='m0_store_version'")
        except BaseException:
            if not backup_valid:
                backup.unlink(missing_ok=True)
            raise

    def _migrate_v3(self):
        if self._db.execute('PRAGMA integrity_check').fetchone() != ('ok',):
            raise IntegrityError('Project integrity check failed')
        backup = self.root / ('project-v3-backup-' + str(uuid4()) + '.sqlite3')
        with backup.open('xb'):
            pass
        backup_valid = False
        try:
            target = sqlite3.connect(backup)
            try:
                self._db.backup(target)
                if target.execute('PRAGMA integrity_check').fetchone() != ('ok',):
                    raise IntegrityError('Backup integrity check failed')
                backup_valid = True
            finally:
                target.close()
            with self._db:
                self._db.execute('BEGIN IMMEDIATE')
                self._db.execute('CREATE TABLE m0_request_snapshots(attempt_id TEXT PRIMARY KEY REFERENCES m0_attempts(id), snapshot_json TEXT NOT NULL, fingerprint TEXT NOT NULL)')
                self._db.execute(_PAGE_COMPOSITIONS)
                self._db.execute("UPDATE meta SET value='5' WHERE key='m0_store_version'")
        except BaseException:
            if not backup_valid:
                backup.unlink(missing_ok=True)
            raise

    def _migrate_v4(self):
        if self._db.execute('PRAGMA integrity_check').fetchone() != ('ok',):
            raise IntegrityError('Project integrity check failed')
        backup = self.root / ('project-v4-backup-' + str(uuid4()) + '.sqlite3')
        with backup.open('xb'):
            pass
        backup_valid = False
        try:
            target = sqlite3.connect(backup)
            try:
                self._db.backup(target)
                if target.execute('PRAGMA integrity_check').fetchone() != ('ok',):
                    raise IntegrityError('Backup integrity check failed')
                backup_valid = True
            finally:
                target.close()
            with self._db:
                self._db.execute('BEGIN IMMEDIATE')
                self._db.execute(_PAGE_COMPOSITIONS)
                self._db.execute("UPDATE meta SET value='5' WHERE key='m0_store_version'")
        except BaseException:
            if not backup_valid: backup.unlink(missing_ok=True)
            raise

    def _path(self, relative):
        p = PurePosixPath(relative)
        if p.is_absolute() or '..' in p.parts or '\\' in relative or ':' in relative:
            raise IntegrityError('Invalid project path')
        resolved = self.root.joinpath(*p.parts).resolve()
        if not resolved.is_relative_to(self.root):
            raise IntegrityError('Project path escapes root')
        return resolved

    def import_page(self, source, relative_path=None):
        relative_path = relative_path or Path(source).name
        origin = PurePosixPath(relative_path)
        if origin.is_absolute() or '..' in origin.parts or '\\' in relative_path or ':' in relative_path:
            raise ValueError('Invalid import path')
        page = import_image(source, self.root)
        with Image.open(BytesIO(page.source.read_bytes())) as im:
            source_mode = im.mode
        with Image.open(page.baseline) as im:
            channels = len(im.getbands())
        page_id = str(uuid4())
        with self._db:
            project_id = self._db.execute('SELECT id FROM projects').fetchone()[0]
            order_index = self._db.execute('SELECT COUNT(*) FROM pages').fetchone()[0]
            self._db.execute('INSERT INTO pages VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                (page_id, project_id, page.source.relative_to(self.root).as_posix(), page.source_sha256,
                 page.baseline.relative_to(self.root).as_posix(), page.pixel_sha256,
                 page.width, page.height, channels, source_mode, None, json.dumps({'relative_path': origin.as_posix()}, ensure_ascii=False), order_index, 'imported'))
        return page_id

    def create_region(self, page_id):
        region = str(uuid4())
        with self._db:
            self._invalidate_page(page_id)
            order = self._db.execute('SELECT COUNT(*) FROM regions WHERE page_id=?', (page_id,)).fetchone()[0]
            self._db.execute('INSERT INTO regions VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                (region, page_id, 'unknown', None, None, None, '[]', order, None, 'draft', None))
        return region

    def _region(self, region):
        row = self._db.execute('SELECT p.width,p.height,r.current_mask_revision FROM regions r JOIN pages p ON p.id=r.page_id WHERE r.id=?', (region,)).fetchone()
        if row is None:
            raise KeyError(region)
        return row

    def save_mask(self, region, pixels):
        width, height, current = self._region(region)
        _mask(pixels, (height, width))
        revision = (current or 0) + 1
        buffer = BytesIO()
        Image.fromarray(pixels).save(buffer, format='PNG')
        data = buffer.getvalue()
        directory = self.root / 'masks'
        directory.mkdir(exist_ok=True)
        if directory.is_symlink() or not directory.resolve().is_relative_to(self.root):
            raise IntegrityError('Invalid artifact directory')
        path = directory / (str(uuid4()) + '.png')
        created = False
        try:
            with path.open('xb') as stream:
                created = True
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            if sha256(path.read_bytes()).digest() != sha256(data).digest():
                raise IntegrityError('Artifact write verification failed')
            with self._db:
                self._invalidate_page(self._page_for_region(region))
                self._db.execute('INSERT INTO mask_revisions VALUES (?,?,?,?,?,?,?)',
                    (region, revision, path.relative_to(self.root).as_posix(), sha256(data).hexdigest(), current, None, None))
                self._db.execute("UPDATE m0_attempts SET state='stale' WHERE region_id=? AND state='running'", (region,))
                self._db.execute("UPDATE m0_candidates SET status='stale' WHERE region_id=? AND status='available'", (region,))
                self._db.execute("UPDATE regions SET current_mask_revision=?,state='draft' WHERE id=?", (revision, region))
        except BaseException:
            if created: path.unlink(missing_ok=True)
            raise
        return revision

    def mask_path(self, region, revision):
        row = self._db.execute('SELECT mask_relpath FROM mask_revisions WHERE region_id=? AND revision=?', (region, revision)).fetchone()
        if row is None: raise KeyError((region, revision))
        return self._path(row[0])

    def load_mask(self, region, revision):
        width, height, current = self._region(region)
        row = self._db.execute('SELECT mask_relpath,mask_sha256,approved_at FROM mask_revisions WHERE region_id=? AND revision=?', (region, revision)).fetchone()
        if row is None: raise KeyError((region, revision))
        try:
            data = self._path(row[0]).read_bytes()
            if sha256(data).hexdigest() != row[1]: raise IntegrityError('MASK_HASH_MISMATCH')
            with Image.open(BytesIO(data)) as im:
                if im.format != 'PNG' or im.mode != 'L' or im.size != (width, height): raise IntegrityError('Invalid mask')
                pixels = np.array(im)
            _mask(pixels, (height, width))
        except (OSError, ValueError) as exc:
            raise IntegrityError('Mask missing or corrupt') from exc
        return StoredMask(pixels, bool(row[2] and current == revision))

    def approve_mask(self, region, revision):
        if self._region(region)[2] != revision: raise StaleRevision('STALE_REVISION')
        self.load_mask(region, revision)
        with self._db:
            self._db.execute('UPDATE mask_revisions SET approved_at=?,approval_actor=? WHERE region_id=? AND revision=?', (_now(), 'user', region, revision))
            self._db.execute("UPDATE regions SET state='mask_approved' WHERE id=?", (region,))

    def page_metadata(self, page_id):
        row = self._db.execute('SELECT source_sha256,pixel_sha256,width,height FROM pages WHERE id=?', (page_id,)).fetchone()
        if row is None: raise KeyError(page_id)
        return {'source_sha256': row[0], 'pixel_sha256': row[1], 'width': row[2], 'height': row[3]}

    def page_source_path(self, page_id):
        row = self._db.execute('SELECT source_relpath FROM pages WHERE id=?', (page_id,)).fetchone()
        if row is None: raise KeyError(page_id)
        return self._path(row[0])

    def verify_page(self, page_id):
        row = self._db.execute('SELECT source_relpath,source_sha256,baseline_relpath,pixel_sha256,width,height,channels FROM pages WHERE id=?', (page_id,)).fetchone()
        if row is None: raise KeyError(page_id)
        try:
            source_data = self._path(row[0]).read_bytes()
            if sha256(source_data).hexdigest() != row[1]: raise IntegrityError('SOURCE_CHANGED')
            with Image.open(BytesIO(source_data)) as source:
                icc = source.info.get('icc_profile')
            with Image.open(self._path(row[2])) as im:
                if im.format != 'PNG' or im.mode not in ('RGB','RGBA') or im.size != (row[4],row[5]) or len(im.getbands()) != row[6]: raise IntegrityError('Invalid baseline')
                if im.info.get('icc_profile') != icc: raise IntegrityError('ICC_CHANGED')
                pixels = np.array(im)
            if sha256(pixels.tobytes()).hexdigest() != row[3]: raise IntegrityError('BASELINE_CHANGED')
        except (OSError, ValueError) as exc:
            raise IntegrityError('Page artifact missing or corrupt') from exc

    def _page_for_region(self, region):
        row = self._db.execute('SELECT page_id FROM regions WHERE id=?', (region,)).fetchone()
        if row is None: raise KeyError(region)
        return row[0]

    def baseline_for_region(self, region):
        page = self._page_for_region(region)
        self.verify_page(page)
        row = self._db.execute('SELECT baseline_relpath,pixel_sha256 FROM pages WHERE id=?', (page,)).fetchone()
        try:
            with Image.open(self._path(row[0])) as image:
                pixels = np.array(image)
            if sha256(pixels.tobytes()).hexdigest() != row[1]:
                raise IntegrityError('BASELINE_CHANGED')
            return pixels
        except (OSError, ValueError) as exc:
            raise IntegrityError('Baseline missing or corrupt') from exc

    def current_revision(self, region):
        return self._region(region)[2]

    def begin_attempt(self, region, attempt_id):
        revision = self.current_revision(region)
        if revision is None or not self.load_mask(region, revision).approved:
            raise ValueError('MASK_NOT_APPROVED')
        self.baseline_for_region(region)
        mask_hash = self._db.execute('SELECT mask_sha256 FROM mask_revisions WHERE region_id=? AND revision=?', (region, revision)).fetchone()[0]
        page = self._page_for_region(region)
        pixel_hash = self._db.execute('SELECT pixel_sha256 FROM pages WHERE id=?', (page,)).fetchone()[0]
        with self._db:
            self._invalidate_page(page)
            self._db.execute("UPDATE m0_attempts SET state='stale' WHERE region_id=? AND state='running'", (region,))
            self._db.execute("UPDATE m0_candidates SET status='stale' WHERE region_id=? AND status='available'", (region,))
            self._db.execute('INSERT INTO m0_attempts VALUES (?,?,?,?,?,?,?)', (attempt_id, region, revision, mask_hash, pixel_hash, 'running', _now()))
        return revision

    def cancel_attempt(self, region, attempt_id):
        with self._db:
            self._db.execute("UPDATE m0_attempts SET state='cancel_requested' WHERE id=? AND region_id=? AND state='running'", (attempt_id, region))

    def interrupt_attempt(self, region, attempt_id):
        with self._db:
            self._db.execute("UPDATE m0_attempts SET state='interrupted' WHERE id=? AND region_id=? AND state='running'", (attempt_id, region))

    def attempt_context(self, region, attempt_id):
        row = self._db.execute('''SELECT p.project_id,p.id,r.id,a.mask_sha256,a.source_pixel_sha256
            FROM m0_attempts a JOIN regions r ON r.id=a.region_id
            JOIN pages p ON p.id=r.page_id
            WHERE a.id=? AND r.id=? AND a.state='running' ''', (attempt_id, region)).fetchone()
        if row is None:
            raise StaleRevision('STALE_REVISION')
        return dict(zip(('project_id', 'page_id', 'region_id', 'approved_mask_sha256',
                         'source_pixel_sha256'), row))

    def save_attempt_snapshot(self, region, attempt_id, snapshot_json, fingerprint):
        self._valid_attempt(region, attempt_id)
        try:
            snapshot = json.loads(snapshot_json)
            canonical = json.dumps(snapshot, sort_keys=True, separators=(',', ':'),
                                   ensure_ascii=False, allow_nan=False)
            context = self.attempt_context(region, attempt_id)
            if snapshot.get('contract_version') == 1:
                matches = all(snapshot.get(key) == value for key, value in context.items())
                matches = matches and snapshot.get('approved_mask_revision') == self._valid_attempt(region, attempt_id)[0]
            else:
                matches = snapshot.get('context') == context
            if (canonical != snapshot_json or sha256(canonical.encode('utf-8')).hexdigest() != fingerprint
                    or snapshot.get('attempt_id') != attempt_id or not matches):
                raise ValueError('INPUT_INVALID: request snapshot')
        except (TypeError, ValueError, AttributeError):
            raise ValueError('INPUT_INVALID: request snapshot') from None
        with self._db:
            self._valid_attempt(region, attempt_id)
            self._db.execute('INSERT INTO m0_request_snapshots VALUES (?,?,?)',
                             (attempt_id, snapshot_json, fingerprint))

    def attempt_snapshot(self, attempt_id):
        return self._db.execute('SELECT snapshot_json,fingerprint FROM m0_request_snapshots WHERE attempt_id=?', (attempt_id,)).fetchone()

    def fail_attempt(self, region, attempt_id):
        with self._db:
            self._db.execute("UPDATE m0_attempts SET state='failed' WHERE id=? AND region_id=? AND state='running'", (attempt_id, region))

    def _valid_attempt(self, region, attempt_id):
        row = self._db.execute('SELECT mask_revision,mask_sha256,source_pixel_sha256,state FROM m0_attempts WHERE id=? AND region_id=?', (attempt_id, region)).fetchone()
        if row is None or row[3] != 'running' or self.current_revision(region) != row[0]:
            raise StaleRevision('STALE_REVISION')
        mask = self.load_mask(region, row[0])
        saved_hash = self._db.execute('SELECT mask_sha256 FROM mask_revisions WHERE region_id=? AND revision=?', (region,row[0])).fetchone()[0]
        page = self._page_for_region(region)
        pixel_hash = self._db.execute('SELECT pixel_sha256 FROM pages WHERE id=?', (page,)).fetchone()[0]
        if not mask.approved or saved_hash != row[1] or pixel_hash != row[2]:
            raise StaleRevision('STALE_REVISION')
        return row[0], mask.pixels

    def save_candidate(self, region, attempt_id, bbox, rgb, provenance=None):
        revision, mask = self._valid_attempt(region, attempt_id)
        original = self.baseline_for_region(region)
        if not isinstance(rgb, np.ndarray): raise ValueError('OUTPUT_INVALID')
        patch = Patch(attempt_id, 0, tuple(bbox), rgb, mask)
        compose(original, [patch])
        buffer = BytesIO()
        Image.fromarray(rgb).save(buffer, format='PNG')
        data = buffer.getvalue()
        directory = self.root / 'candidates'
        directory.mkdir(exist_ok=True)
        if directory.is_symlink() or not directory.resolve().is_relative_to(self.root):
            raise IntegrityError('Invalid artifact directory')
        candidate_id = str(uuid4())
        path = directory / (candidate_id + '.png')
        created = False
        try:
            with path.open('xb') as stream:
                created = True
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            if sha256(path.read_bytes()).digest() != sha256(data).digest():
                raise IntegrityError('Artifact write verification failed')
            with self._db:
                self._valid_attempt(region, attempt_id)
                self._invalidate_page(self._page_for_region(region))
                self._db.execute('INSERT INTO m0_candidates VALUES (?,?,?,?,?,?,?,?,?)', (candidate_id, attempt_id, region, revision, path.relative_to(self.root).as_posix(), sha256(data).hexdigest(), json.dumps(list(bbox)), 'available', _now()))
                self._db.execute('INSERT INTO m0_candidate_provenance VALUES (?,?)', (candidate_id, json.dumps(provenance or {}, sort_keys=True, allow_nan=False)))
                self._db.execute("UPDATE m0_attempts SET state='succeeded' WHERE id=? AND state='running'", (attempt_id,))
                self._db.execute("UPDATE regions SET state='candidate_ready' WHERE id=?", (region,))
        except BaseException:
            if created: path.unlink(missing_ok=True)
            raise
        return candidate_id

    def _candidate(self, region):
        row = self._db.execute("SELECT c.id,c.mask_revision,c.patch_relpath,c.patch_sha256,c.bbox_json,a.mask_sha256,a.source_pixel_sha256 FROM m0_candidates c JOIN m0_attempts a ON a.id=c.attempt_id WHERE c.region_id=? AND c.status='available' ORDER BY c.created_at DESC LIMIT 1", (region,)).fetchone()
        if row is None: raise ValueError('No current candidate')
        if self.current_revision(region) != row[1]: raise StaleRevision('STALE_REVISION')
        mask = self.load_mask(region, row[1])
        mask_hash = self._db.execute('SELECT mask_sha256 FROM mask_revisions WHERE region_id=? AND revision=?', (region,row[1])).fetchone()[0]
        page = self._page_for_region(region)
        pixel_hash = self._db.execute('SELECT pixel_sha256 FROM pages WHERE id=?', (page,)).fetchone()[0]
        if not mask.approved or mask_hash != row[5] or pixel_hash != row[6]: raise StaleRevision('STALE_REVISION')
        try:
            data = self._path(row[2]).read_bytes()
            if sha256(data).hexdigest() != row[3]: raise IntegrityError('PATCH_HASH_MISMATCH')
            with Image.open(BytesIO(data)) as image:
                if image.format != 'PNG' or image.mode != 'RGB': raise IntegrityError('Invalid patch')
                rgb = np.array(image)
            bbox = json.loads(row[4])
            if not isinstance(bbox,list) or len(bbox) != 4 or any(type(x) is not int for x in bbox): raise IntegrityError('Invalid crop')
        except (OSError, ValueError, TypeError) as exc:
            raise IntegrityError('Candidate missing or corrupt') from exc
        original = self.baseline_for_region(region)
        patch = Patch(row[0], 0, tuple(bbox), rgb, mask.pixels)
        try:
            result, union = compose(original, [patch])
        except (ValueError, TypeError) as exc:
            raise IntegrityError('Invalid candidate') from exc
        return row[0], row[2], result, union

    def candidate_preview(self, region):
        return self._candidate(region)[2]

    def _invalidate_page(self, page_id):
        self._db.execute("UPDATE m0_page_compositions SET status='stale' WHERE page_id=? AND status='accepted'", (page_id,))

    def page_regions(self, page_id):
        return [row[0] for row in self._db.execute('SELECT id FROM regions WHERE page_id=? ORDER BY order_index,id', (page_id,))]

    def set_region_order(self, page_id, regions):
        current = self.page_regions(page_id)
        if len(regions) != len(current) or len(set(regions)) != len(current) or set(regions) != set(current):
            raise ValueError('Invalid region order')
        if regions == current:
            return
        with self._db:
            self._invalidate_page(page_id)
            self._db.executemany('UPDATE regions SET order_index=? WHERE id=? AND page_id=?',
                                 [(index, region, page_id) for index, region in enumerate(regions)])

    def page_composition(self, page_id):
        regions = self.page_regions(page_id)
        if not regions:
            raise ValueError('No regions')
        original = self.baseline_for_region(regions[0])
        height, width = original.shape[:2]
        patches, selection = [], []
        for order, region in enumerate(regions):
            candidate, _, result, mask = self._candidate(region)
            revision = self.current_revision(region)
            hashes = self._db.execute('''SELECT m.mask_sha256,c.patch_sha256 FROM mask_revisions m
                JOIN m0_candidates c ON c.region_id=m.region_id AND c.mask_revision=m.revision
                WHERE c.id=? AND m.region_id=? AND m.revision=?''', (candidate, region, revision)).fetchone()
            if hashes is None: raise IntegrityError('Candidate metadata missing')
            patches.append(Patch(region, order, (0, 0, width, height), result[:, :, :3], mask))
            selection.append({'region_id': region, 'candidate_id': candidate,
                              'mask_revision': revision, 'order_index': order,
                              'mask_sha256': hashes[0], 'patch_sha256': hashes[1]})
        result, union = compose(original, patches)
        return result, union, selection

    def page_has_overlap(self, page_id):
        seen = None
        for region in self.page_regions(page_id):
            _, _, _, mask = self._candidate(region)
            current = mask == 255
            if seen is None:
                seen = current
            else:
                if np.any(seen & current): return True
                seen |= current
        return False

    def approve_page(self, page_id):
        result, union, selection = self.page_composition(page_id)
        encoded = json.dumps(selection, sort_keys=True, separators=(',', ':'), allow_nan=False)
        with self._db:
            self._invalidate_page(page_id)
            revision = self._db.execute('SELECT COALESCE(MAX(revision),0)+1 FROM m0_page_compositions WHERE page_id=?', (page_id,)).fetchone()[0]
            self._db.execute('INSERT INTO m0_page_compositions VALUES (?,?,?,?,?,?,?,?)',
                             (str(uuid4()), page_id, revision, encoded, sha256(result.tobytes()).hexdigest(),
                              sha256(union.tobytes()).hexdigest(), _now(), 'accepted'))

    def approved_page_composition(self, page_id):
        row = self._db.execute("SELECT selection_json,pixel_sha256,mask_sha256 FROM m0_page_compositions WHERE page_id=? AND status='accepted' ORDER BY revision DESC LIMIT 1", (page_id,)).fetchone()
        if row is None:
            raise ValueError('Result not approved')
        result, union, selection = self.page_composition(page_id)
        encoded = json.dumps(selection, sort_keys=True, separators=(',', ':'), allow_nan=False)
        if row != (encoded, sha256(result.tobytes()).hexdigest(), sha256(union.tobytes()).hexdigest()):
            raise IntegrityError('Composition changed after approval')
        return result, union

    def candidate_provenance(self, region):
        candidate_id = self._candidate(region)[0]
        row = self._db.execute('SELECT provenance_json FROM m0_candidate_provenance WHERE candidate_id=?', (candidate_id,)).fetchone()
        return json.loads(row[0]) if row else None

    def current_candidate_path(self, region):
        return self._path(self._candidate(region)[1])

    def _require_single_region(self, region):
        page = self._page_for_region(region)
        count = self._db.execute('SELECT COUNT(*) FROM regions WHERE page_id=?', (page,)).fetchone()[0]
        if count != 1:
            raise ValueError('Multiple regions require page composition review')

    def approve_candidate(self, region):
        self._require_single_region(region)
        candidate_id, _, result, union = self._candidate(region)
        with self._db:
            self._db.execute('INSERT INTO m0_compositions VALUES (?,?,?,?,?,?)', (str(uuid4()), candidate_id, sha256(result.tobytes()).hexdigest(), sha256(union.tobytes()).hexdigest(), _now(), 'pass'))
            self._db.execute("UPDATE regions SET state='result_accepted' WHERE id=?", (region,))

    def approved_composition(self, region):
        self._require_single_region(region)
        candidate_id, _, result, union = self._candidate(region)
        row = self._db.execute("SELECT pixel_sha256,mask_sha256 FROM m0_compositions WHERE candidate_id=? AND technical_status='pass' ORDER BY accepted_at DESC LIMIT 1", (candidate_id,)).fetchone()
        if row is None: raise ValueError('Result not approved')
        if row[0] != sha256(result.tobytes()).hexdigest() or row[1] != sha256(union.tobytes()).hexdigest():
            raise IntegrityError('Composition changed after approval')
        return result, union

    def find_orphans(self):
        """List unreferenced mask/patch files; never delete project data."""
        referenced = set()
        for table, column in (('mask_revisions', 'mask_relpath'), ('m0_candidates', 'patch_relpath')):
            for (relative,) in self._db.execute(f'SELECT {column} FROM {table}'):
                referenced.add(self._path(relative))
        orphans = []
        for name in ('masks', 'candidates'):
            directory = self.root / name
            if not directory.exists():
                continue
            if directory.is_symlink() or not directory.resolve().is_relative_to(self.root):
                raise IntegrityError('Invalid artifact directory')
            for entry in directory.iterdir():
                if entry.is_symlink():
                    raise IntegrityError('Artifact is a symlink')
                if entry.is_file() and entry.resolve() not in referenced:
                    orphans.append(entry.relative_to(self.root).as_posix())
        return tuple(sorted(orphans))
