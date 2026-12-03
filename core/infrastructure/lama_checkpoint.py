"""Convert only the pinned Big LaMa checkpoint without executing its pickle."""
import hashlib
import pickletools
import shutil
import tempfile
import zipfile
from pathlib import Path

CHECKPOINT_SHA256 = 'fccb7adffd53ec0974ee5503c3731c2c2f1e7e07856fd9228cdcc0b46fd5d423'
_CUT = 451384
_GLOBALS = {'collections OrderedDict', 'torch FloatStorage', 'torch LongStorage',
            'torch._utils _rebuild_tensor_v2'}


def prepare_checkpoint(source, destination):
    source, destination = Path(source), Path(destination)
    if not source.is_file():
        raise ValueError('MODEL_MISSING')
    # Hash the private snapshot that will actually be parsed, not a prior read.
    with tempfile.TemporaryDirectory(prefix='lama-', dir=destination.parent) as directory:
        snapshot = Path(directory) / 'source.ckpt'
        digest = hashlib.sha256()
        with source.open('rb') as reader, snapshot.open('xb') as writer:
            while block := reader.read(1024 * 1024):
                digest.update(block)
                writer.write(block)
        if digest.hexdigest() != CHECKPOINT_SHA256:
            raise ValueError('MODEL_HASH_MISMATCH')
        with zipfile.ZipFile(snapshot) as archive:
            names = archive.namelist()
            if len(names) != len(set(names)) or 'archive/data.pkl' not in names:
                raise ValueError('INPUT_INVALID')
            raw = archive.read('archive/data.pkl')
            ops = list(pickletools.genops(raw))
            if not any(op.name == 'BINUNICODE' and value == 'callbacks' and pos == _CUT
                       for op, value, pos in ops):
                raise ValueError('INPUT_INVALID')
            if {value for op, value, pos in ops if op.name == 'GLOBAL' and pos < _CUT} != _GLOBALS:
                raise ValueError('INPUT_INVALID')
            # Create-new avoids replacing a previously prepared artifact.
            with destination.open('xb') as output:
                try:
                    with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_STORED) as clean:
                        clean.writestr('archive/data.pkl', raw[:_CUT] + b'u.')
                        for item in archive.infolist():
                            if item.filename != 'archive/data.pkl':
                                with archive.open(item) as reader, clean.open(item.filename, 'w') as writer:
                                    shutil.copyfileobj(reader, writer, length=1024 * 1024)
                except Exception:
                    output.close()
                    destination.unlink(missing_ok=True)
                    raise
    return destination
