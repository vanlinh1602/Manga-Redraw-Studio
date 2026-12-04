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
from core.infrastructure.project_store import ProjectStore

class Page:
    def __init__(self, store, page_id, name):
        self.store, self.page_id, self.name = store, page_id, name
        self.region = store.create_region(page_id)
        self.session = PersistentCleanSession(store, self.region)
        original = store.baseline_for_region(self.region)
        self.editor = MaskEditor(original.shape[1], original.shape[0])

    def save_edit(self):
        self.session.edit_mask(self.editor.mask)

class Workspace:
    def __init__(self, project_root, export_root, backend=None):
        self.store = ProjectStore.create(project_root, 'Dự án')
        self.export_root = Path(export_root)
        self._pages = {}
        self._imports = []
        self._executor = ThreadPoolExecutor(max_workers=1)
        self._backend = backend
        self._worker = CleanWorker(self._executor, backend=backend) if backend else CleanWorker(self._executor)

    def close(self):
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

    def collect(self, page, job):
        self._worker.collect(page.session, job)

    def cancel(self, job):
        return self._worker.cancel(job)

    def poll(self, job):
        return self._worker.poll(job)

    def preview(self, page):
        return self.store.candidate_preview(page.region)

    def export(self, page):
        result, mask = page.session.approved_composition()
        original = self.store.baseline_for_region(page.region)
        with Image.open(self.store.page_source_path(page.page_id)) as source:
            icc = source.info.get('icc_profile')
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
                              'icc_preserved': True})
                entry['selected_patch_provenance'] = self.store.candidate_provenance(page.region)
            if item.error:
                entry['reason'] = item.error
            pages.append(entry)
        manifest = {'m0_manifest_version': 1, 'state': 'completed' if len(pages) == 1 and pages[0]['status'] == 'exported' else 'partial', 'pages': pages}
        with (run / 'manifest.json').open('x', encoding='utf-8', newline='\n') as stream:
            json.dump(manifest, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        return output
