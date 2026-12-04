"""Stage, decode and verify a PNG before a create-new publication."""
import os
import tempfile
from pathlib import Path
import numpy as np
from PIL import Image
from core.image_core.compositor import verify_raw_lock


def export_png(destination, original, result, approved_union, icc=None):
    destination = Path(destination)
    verify_raw_lock(original, result, approved_union)
    fd, name = tempfile.mkstemp(prefix='.png-', suffix='.tmp', dir=destination.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            Image.fromarray(result).save(stream, format='PNG', icc_profile=icc)
            stream.flush()
            os.fsync(stream.fileno())
        with Image.open(name) as image:
            image.load()
            decoded = np.array(image)
            if icc != image.info.get('icc_profile'):
                raise ValueError('OUTPUT_INVALID: ICC mismatch')
        verify_raw_lock(original, decoded, approved_union)
        if not np.array_equal(decoded, result):
            raise ValueError('OUTPUT_INVALID: PNG differs from composition')
        os.link(name, destination)
    finally:
        os.unlink(name)
