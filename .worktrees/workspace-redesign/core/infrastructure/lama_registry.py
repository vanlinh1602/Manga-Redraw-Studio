"""Validate locally prepared model artifacts before loading any weights."""
from dataclasses import dataclass
from hashlib import file_digest
from pathlib import Path, PurePosixPath


@dataclass(frozen=True)
class ModelFile:
    relative_path: str
    sha256: str


@dataclass(frozen=True)
class ModelEntry:
    model_id: str
    family: str
    task: str
    upstream_url: str
    upstream_revision: str | None
    code_revision: str
    files: tuple
    runtime_requirements: str
    precision: str
    license_name: str | None
    license_url: str | None
    usage_status: str
    redistribution_status: str
    benchmark_status: str


def big_lama_registry_entry():
    """Known trial artifacts; unknown weights terms remain explicitly unreviewed."""
    return ModelEntry('big-lama', 'lama', 'inpaint', 'https://github.com/advimman/lama',
        None, '786f5936b27fb3dacd2b1ad799e4de968ea697e7',
        (ModelFile('lama-05cb2be7/big-lama/models/best.ckpt',
                   'fccb7adffd53ec0974ee5503c3731c2c2f1e7e07856fd9228cdcc0b46fd5d423'),
         ModelFile('lama-05cb2be7/big-lama/config.yaml',
                   '4fdeed49926e13b101c4dd9e193acec9e58677dfdb4ba49dd6a3a8927964e2a7')),
        'torch 2.7.1+cu126; NVIDIA CUDA', 'float32', None, None,
        'unreviewed', 'unreviewed', 'tested')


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
