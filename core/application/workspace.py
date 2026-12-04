"""M0 workspace coordination independent of desktop widgets."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4
import re
import json
import os
from hashlib import sha256
from PIL import Image
from core.application.clean_worker import CleanWorker
from core.application.import_pages import import_paths
from core.application.persistent_clean_session import PersistentCleanSession
from core.image_core.export_png import export_png
from core.image_core.mask_editor import MaskEditor
from core.image_core.compositor import Patch, compose
from core.infrastructure.project_store import ProjectStore

class Page:
    def __init__(self, store, page_id, name):
        self.store, self.page_id, self.name = store, page_id, name
        self._regions = []
        self._active = 0
        self.add_region()

    @property
    def regions(self):
        return [item[0] for item in self._regions]

    @property
    def region(self):
        return self._regions[self._active][0]

    @property
    def session(self):
        return self._regions[self._active][1]

    @property
    def editor(self):
        return self._regions[self._active][2]

    def add_region(self):
        region = self.store.create_region(self.page_id)
        original = self.store.baseline_for_region(region)
        self._regions.append((region, PersistentCleanSession(self.store, region),
                              MaskEditor(original.shape[1], original.shape[0])))
        self._active = len(self._regions) - 1
        return region

    def select_region(self, index):
        if type(index) is not int or not 0 <= index < len(self._regions):
            raise ValueError('Invalid region')
        self._active = index

    def move_region(self, offset):
        target = self._active + offset
        if offset not in (-1, 1) or not 0 <= target < len(self._regions):
            return False
        reordered = self._regions.copy()
        reordered[self._active], reordered[target] = reordered[target], reordered[self._active]
        self.store.set_region_order(self.page_id, [item[0] for item in reordered])
        self._regions = reordered
        self._active = target
        return True

    def save_edit(self):
        self.session.edit_mask(self.editor.mask)

class Workspace:
    def __init__(self, project_root, export_root, backend=None):
        self.store = ProjectStore.create(project_root, 'Dự án')
        self.export_root = Path(export_root)
        self._pages = {}
        self._imports = []
        self._mark_jobs = {}
        self._executor = ThreadPoolExecutor(max_workers=1)
        self._sync_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix='mark-sync')
        self._backend = backend
        self._worker = CleanWorker(self._executor, backend=backend) if backend else CleanWorker(self._executor)

    def close(self):
        self._sync_executor.shutdown(wait=True, cancel_futures=True)
        self._executor.shutdown(wait=True, cancel_futures=True)
        if self._backend is not None and hasattr(self._backend, 'close'):
            self._backend.close()
        self.store.close()

    def import_files(self, paths):
        report = import_paths(self.store, paths)
        self._imports.extend(report)
        for item in report:
            if item.page_id:
                self._pages[item.page_id] = Page(self.store, item.page_id, item.relative_path or item.name)
        return report

    def page(self, page_id):
        return self._pages[page_id]

    def clean(self, page):
        return self._worker.submit(page.session)

    def sync_marks(self, page, selection):
        """Bind detected marks to the current approved page mask snapshot."""
        return self.store.sync_mark_groups(page.page_id, page.region,
                                           self.store.current_revision(page.region), selection.marks)

    def sync_marks_async(self, page, selection, revision):
        return self._sync_executor.submit(self.store.sync_mark_groups_in_worker, page.page_id,
                                          page.region, revision, selection.marks)

    def clean_mark(self, page, mark_id):
        """Submit a single explicitly selected mark using the existing worker."""
        region = self.store.mark_region_for_fingerprint(page.page_id, mark_id)
        session = PersistentCleanSession(self.store, region)
        session.approve_mask()
        job = self._worker.submit(session)
        self._mark_jobs.setdefault(page.page_id, []).append(job)
        return job

    def collect(self, page, job):
        self._worker.collect(job.session, job)

    def cancel(self, job):
        return self._worker.cancel(job)

    def poll(self, job):
        return self._worker.poll(job)

    def preview(self, page):
        if self.store.has_mark_groups(page.page_id):
            return self.store.mark_composition(page.page_id)[0]
        if len(page.regions) == 1:
            return self.store.candidate_preview(page.region)
        return self.store.page_composition(page.page_id)[0]

    def preview_visible(self, page, visible_regions):
        """Compose available visible candidates for comparison, without changing export state."""
        original = self.store.baseline_for_region(page.region)
        height, width = original.shape[:2]
        patches = []
        for order, region in enumerate(page.regions):
            if region not in visible_regions:
                continue
            try:
                result = self.store.candidate_preview(region)
                mask = self.store.load_mask(region, self.store.current_revision(region)).pixels
            except ValueError as exc:
                if str(exc) == 'No current candidate':
                    continue
                raise
            patches.append(Patch(region, order, (0, 0, width, height), result[:, :, :3], mask))
        return compose(original, patches)[0]

    def export(self, page):
        jobs = self._mark_jobs.get(page.page_id, [])
        pending = [job for job in jobs if not job.future.done()
                   or not (job.collected or job.cancelled or job.timed_out)]
        self._mark_jobs[page.page_id] = pending
        if pending:
            raise ValueError('JOB_RUNNING')
        if self.store.has_mark_groups(page.page_id):
            result, mask, selected = self.store.mark_composition(page.page_id)
        else:
            result, mask, selected = page.session.current_composition()
        original = self.store.baseline_for_region(page.region)
        with Image.open(self.store.page_source_path(page.page_id)) as source:
            icc = source.info.get('icc_profile')
        selected_with_provenance = []
        for item in selected:
            provenance = self.store.candidate_provenance(item['region_id'])
            if self.store._candidate(item['region_id'])[0] != item['candidate_id']:
                raise ValueError('STALE_REVISION')
            selected_with_provenance.append(dict(item, provenance=provenance))
        run = self.export_root / str(uuid4())
        run.mkdir(parents=True, exist_ok=False)
        relative = Path(page.name)
        def safe_component(value):
            value = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', value).rstrip('. ')[:120] or 'page'
            if value.upper().split('.')[0] in {'CON','PRN','AUX','NUL', *(f'COM{i}' for i in range(1,10)), *(f'LPT{i}' for i in range(1,10))}:
                value = '_' + value
            return value
        output_dir = run.joinpath(*(safe_component(part) for part in relative.parts[:-1]))
        output_dir.mkdir(parents=True, exist_ok=True)
        stem = safe_component(relative.stem)
        output = output_dir / f'{stem}-{page.page_id}.png'
        export_png(output, original, result, mask, icc)
        pages = []
        for item in self._imports:
            entry = {'original_relative_path': item.relative_path or item.name,
                     'page_id': item.page_id,
                     'status': 'failed_import' if item.page_id is None else ('exported' if item.page_id == page.page_id else 'not_exported')}
            if item.page_id is not None:
                entry.update(self.store.page_metadata(item.page_id))
            if item.page_id == page.page_id:
                entry.update({'output_relative_path': output.relative_to(run).as_posix(),
                              'output_sha256': sha256(output.read_bytes()).hexdigest(),
                              'composition_pixel_sha256': sha256(result.tobytes()).hexdigest(),
                              'mask_union_sha256': sha256(mask.tobytes()).hexdigest(),
                              'outside_changed_pixels': 0,
                              'icc_preserved': True,
                              'quality_review_status': 'not_checked',
                              'selected_patches': selected_with_provenance})
                if len(selected_with_provenance) == 1:
                    entry['selected_patch_provenance'] = selected_with_provenance[0]['provenance']
            if item.error:
                entry['reason'] = item.error
            pages.append(entry)
        manifest = {'m0_manifest_version': 3, 'state': 'completed' if len(pages) == 1 and pages[0]['status'] == 'exported' else 'partial', 'pages': pages}
        with (run / 'manifest.json').open('x', encoding='utf-8', newline='\n') as stream:
            json.dump(manifest, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        return output
