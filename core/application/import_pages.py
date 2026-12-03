"""Import ordered files without allowing one bad page to abort the rest."""
from dataclasses import dataclass
from pathlib import Path
import os
import re

@dataclass(frozen=True)
class ImportResult:
    name: str
    page_id: str | None
    error: str | None
    relative_path: str | None = None


def _sort_key(path):
    parts = re.split(r'(\d+)', path.as_posix().casefold())
    return tuple((1, int(x), len(x)) if x.isdigit() else (0, x) for x in parts), path.as_posix()


def import_paths(store, paths):
    inputs = []
    errors = []
    extensions = {'.png', '.jpg', '.jpeg', '.webp'}
    for value in paths:
        path = Path(value)
        if path.is_symlink():
            errors.append(ImportResult(path.name, None, 'INPUT_INVALID: không hỗ trợ liên kết'))
        elif path.is_dir():
            found = []
            for root, dirs, files in os.walk(path, followlinks=False):
                dirs[:] = [d for d in dirs if not (Path(root) / d).is_symlink()]
                for name in files:
                    candidate = Path(root) / name
                    if candidate.suffix.lower() in extensions:
                        found.append(candidate.relative_to(path))
            inputs.extend((path / item, item.as_posix()) for item in sorted(found, key=_sort_key))
        else:
            inputs.append((path, path.name))
    results = []
    for path, relative in inputs:
        try:
            if path.is_symlink():
                raise ValueError('INPUT_INVALID: không hỗ trợ liên kết')
            page_id = store.import_page(path, relative)
            results.append(ImportResult(path.name, page_id, None, relative))
        except (OSError, ValueError) as exc:
            results.append(ImportResult(path.name, None, str(exc) if isinstance(exc, ValueError) else 'INPUT_INVALID: không đọc được file'))
    return results + errors
