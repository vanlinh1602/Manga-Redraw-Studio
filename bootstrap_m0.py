"""Start the experimental M0 build using the prepared local runtime."""
from pathlib import Path
import os
import sys

root = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(root), str(root / 'runtime' / 'g0-probe')]
for key, relative in {'TEMP': 'temp', 'TMP': 'temp', 'HF_HOME': 'cache/huggingface',
                      'TORCH_HOME': 'cache/torch', 'XDG_CACHE_HOME': 'cache'}.items():
    directory = root / relative
    directory.mkdir(parents=True, exist_ok=True)
    os.environ[key] = str(directory)
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'
os.environ['DO_NOT_TRACK'] = '1'
from core.app import main
raise SystemExit(main(root))
