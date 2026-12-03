"""Assign chapters before SFX annotation; does not inspect or copy images."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parents[3]
source = root / 'docs/benchmarks/2026-12-03-g0-initial/corpus-manifest.json'
raw = source.read_bytes()
manifest = json.loads(raw)
chapters = {str(i): [] for i in range(1, 9)}
for entry in manifest['images']:
    chapter, separator, _ = entry['path'].partition('/')
    if not separator or chapter not in chapters:
        raise ValueError('Unexpected chapter path in source manifest')
    chapters[chapter].append({'path': entry['path'], 'sha256': entry['sha256']})
if any(not pages for pages in chapters.values()) or sum(map(len, chapters.values())) != manifest['count']:
    raise ValueError('Incomplete chapter inventory')
report = {'status': 'provisional_not_locked',
          'basis': 'Owner confirmed eight folders are independent chapters on 2026-12-03.',
          'method': 'Before SFX labeling: folders 1-6 tuning, 7-8 holdout; no image-content selection.',
          'limitations': 'At least 100 labeled SFX regions, including at least 30 holdout regions, reference masks, coverage and reviewer remain unverified. Revisit before locking if insufficient.',
          'manifest_sha256': hashlib.sha256(raw).hexdigest(),
          'tuning': {k: chapters[k] for k in ('1', '2', '3', '4', '5', '6')},
          'holdout': {k: chapters[k] for k in ('7', '8')}}
with (Path(__file__).parent / 'chapter-split.json').open('x', encoding='utf-8', newline='\n') as stream:
    json.dump(report, stream, indent=2)
    stream.write('\n')
print('Provisional chapter split: 6 tuning / 2 holdout; 39 pages.')
