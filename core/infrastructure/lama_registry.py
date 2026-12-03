"""Validate locally prepared model artifacts before loading any weights."""
from dataclasses import dataclass
from hashlib import file_digest
from pathlib import Path, PurePosixPath


@dataclass(frozen=True)
class ModelFile:
    relative_path: str
    sha256: str


def validate_model(root, files, usage_status):
    if usage_status != 'approved_for_declared_use':
        raise ValueError('LICENSE_BLOCKED')
    root = Path(root).resolve()
    checked = []
    for entry in files:
        relative = PurePosixPath(entry.relative_path)
        if (relative.is_absolute() or '..' in relative.parts or '\\' in entry.relative_path
                or ':' in entry.relative_path or not relative.parts):
            raise ValueError('INPUT_INVALID')
        path = root.joinpath(*relative.parts).resolve()
        if not path.is_relative_to(root):
            raise ValueError('INPUT_INVALID')
        if not path.is_file():
            raise ValueError('MODEL_MISSING')
        with path.open('rb') as stream:
            digest = file_digest(stream, 'sha256').hexdigest()
        if digest != entry.sha256:
            raise ValueError('MODEL_HASH_MISMATCH')
        checked.append(path)
    return tuple(checked)
