"""Decode a supported still image into a lossless canonical baseline."""
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from uuid import uuid4
import numpy as np
from PIL import Image

@dataclass(frozen=True)
class ImportedImage:
    source: Path
    baseline: Path
    source_sha256: str
    pixel_sha256: str
    width: int
    height: int
    icc: bytes | None


def import_image(path, project):
    path, project = Path(path), Path(project)
    if path.suffix.lower() not in ('.png', '.jpg', '.jpeg', '.webp'):
        raise ValueError('UNSUPPORTED_FORMAT')
    data = path.read_bytes()
    if data.startswith(b'\x89PNG\r\n\x1a\n') and (len(data) < 29 or data[24] == 16):
        raise ValueError('UNSUPPORTED_FORMAT: bit depth')
    try:
        with Image.open(BytesIO(data)) as image:
            if image.format not in ('PNG', 'JPEG', 'WEBP') or getattr(image, 'n_frames', 1) != 1:
                raise ValueError('UNSUPPORTED_FORMAT: animation or format')
            width, height = image.size
            if width < 1 or height < 1 or max(width, height) > 100_000 or width * height > 100_000_000:
                raise ValueError('INPUT_INVALID: dimensions')
            if image.mode not in ('RGB', 'RGBA', 'P', '1', 'L', 'LA') or image.getexif().get(274, 1) != 1:
                raise ValueError('UNSUPPORTED_FORMAT: mode or orientation')
            icc = image.info.get('icc_profile')
            alpha = image.mode in ('RGBA', 'LA') or 'transparency' in image.info
            canonical = image.convert('RGBA' if alpha else 'RGB')
            canonical.load()
    except Image.DecompressionBombError as exc:
        raise ValueError('INPUT_INVALID: dimensions') from exc
    except (OSError, SyntaxError) as exc:
        raise ValueError('INPUT_INVALID: invalid image') from exc
    pixels = np.asarray(canonical, dtype=np.uint8)
    if project.is_symlink() or getattr(project, 'is_junction', lambda: False)():
        raise ValueError('INPUT_INVALID: project link')
    project.mkdir(parents=True, exist_ok=True)
    pages = project / 'pages'
    if pages.is_symlink() or getattr(pages, 'is_junction', lambda: False)():
        raise ValueError('INPUT_INVALID: pages link')
    pages.mkdir(exist_ok=True)
    if pages.resolve().parent != project.resolve():
        raise ValueError('INPUT_INVALID: pages outside project')
    page_dir = pages / str(uuid4())
    page_dir.mkdir(exist_ok=False)
    source = page_dir / ('source' + path.suffix.lower())
    baseline = page_dir / 'baseline.png'
    with source.open('xb') as stream:
        stream.write(data)
    with baseline.open('xb') as stream:
        canonical.save(stream, format='PNG', icc_profile=icc)
    return ImportedImage(source, baseline, sha256(data).hexdigest(), sha256(pixels.tobytes()).hexdigest(), width, height, icc)
