"""Verify local trial wheel hashes and installed metadata; no network or installation."""
import hashlib
import importlib.metadata
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'runtime/g0-probe'))
wheels = list((root / 'runtime/g0-wheels').glob('*.whl'))
checks = []
for line in (root / 'requirements-m0-trial.lock').read_text(encoding='ascii').splitlines():
    if not line or line.startswith('#'):
        continue
    match = re.fullmatch(r'([^=]+)==([^ ]+) --hash=sha256:([0-9a-f]{64})', line)
    if match is None:
        raise ValueError('Invalid trial lock entry')
    name, version, expected = match.groups()
    prefix = name.replace('-', '_').lower() + '-' + version.lower() + '-'
    found = [path for path in wheels if path.name.lower().startswith(prefix)]
    if len(found) != 1 or hashlib.sha256(found[0].read_bytes()).hexdigest() != expected:
        raise ValueError('Missing or mismatched wheel: ' + name)
    actual = importlib.metadata.version(name)
    if actual != version:
        raise ValueError('Installed version differs: ' + name)
    checks.append(name + '==' + version)
print('Trial wheels and installed version metadata match:', ', '.join(checks))
print('Installed file hashes, redistribution rights and clean-machine portability: not verified')
