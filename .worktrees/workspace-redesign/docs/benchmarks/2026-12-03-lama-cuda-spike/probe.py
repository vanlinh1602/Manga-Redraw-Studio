"""Isolated, experimental Big LaMa CUDA smoke; not a product adapter."""
import hashlib
import json
import os
import pickletools
import shutil
import subprocess
import sys
import time
import types
import uuid
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / 'runtime/lama-cuda-probe'), str(ROOT / 'runtime/g0-probe'),
                str(ROOT / 'runtime/lama-upstream')]
os.environ['TORCH_HOME'] = str(ROOT / 'temp/torch')
os.environ['HF_HUB_OFFLINE'] = os.environ['TRANSFORMERS_OFFLINE'] = '1'
import numpy as np
import torch
if not torch.cuda.is_available():
    raise RuntimeError('CUDA unavailable; no CPU fallback')

CHECKPOINT = ROOT / 'models/lama-05cb2be7/big-lama/models/best.ckpt'
CONFIG = CHECKPOINT.parents[1] / 'config.yaml'
SOURCE_SHA = 'fccb7adffd53ec0974ee5503c3731c2c2f1e7e07856fd9228cdcc0b46fd5d423'
CONFIG_SHA = '4fdeed49926e13b101c4dd9e193acec9e58677dfdb4ba49dd6a3a8927964e2a7'
UPSTREAM = '786f5936b27fb3dacd2b1ad799e4de968ea697e7'


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


if digest(CHECKPOINT) != SOURCE_SHA or digest(CONFIG) != CONFIG_SHA:
    raise ValueError('Checkpoint or config hash differs from pinned trial')
upstream = ROOT / 'runtime/lama-upstream'
revision = subprocess.check_output(['git', '-C', str(upstream), 'rev-parse', 'HEAD'], text=True).strip()
dirty = subprocess.check_output(['git', '-C', str(upstream), 'status', '--porcelain'], text=True)
if revision != UPSTREAM or dirty:
    raise ValueError('Upstream source revision differs or has local changes')

# For this exact pinned checkpoint, state_dict ends immediately before callbacks.
# Retain the complete top-level prefix through state_dict, close its dictionary,
# and omit all Lightning/OmegaConf training objects. No pickle is executed here.
temp_archive = ROOT / 'temp' / ('lama-weights-' + uuid.uuid4().hex + '.zip')
with zipfile.ZipFile(CHECKPOINT) as src, zipfile.ZipFile(temp_archive, 'x', compression=zipfile.ZIP_STORED) as dst:
    names = src.namelist()
    if len(names) != len(set(names)) or 'archive/data.pkl' not in names:
        raise ValueError('Unexpected checkpoint archive')
    raw = src.read('archive/data.pkl')
    ops = list(pickletools.genops(raw))
    cut = 451384
    if not any(op.name == 'BINUNICODE' and value == 'callbacks' and pos == cut for op, value, pos in ops):
        raise ValueError('Unexpected pickle structure')
    globals_seen = {value for op, value, pos in ops if op.name == 'GLOBAL' and pos < cut}
    allowed = {'collections OrderedDict', 'torch FloatStorage', 'torch LongStorage',
               'torch._utils _rebuild_tensor_v2'}
    if globals_seen != allowed:
        raise ValueError('Unexpected pickle globals')
    dst.writestr('archive/data.pkl', raw[:cut] + b'u.')
    for info in src.infolist():
        if info.filename == 'archive/data.pkl':
            continue
        with src.open(info) as reader, dst.open(info.filename, 'w') as writer:
            shutil.copyfileobj(reader, writer, length=1024 * 1024)

start = time.perf_counter()
checkpoint = torch.load(temp_archive, map_location='cpu', weights_only=True)
state = {k.removeprefix('generator.'): v for k, v in checkpoint['state_dict'].items()
         if k.startswith('generator.')}
if not state or any(not isinstance(v, torch.Tensor) for v in state.values()):
    raise ValueError('Invalid generator state')

# These upstream imports concern optional spatial transforms and utility code;
# the selected generator config uses neither. Raise rather than silently emulate.
disabled = types.ModuleType('saicinpainting.training.modules.spatial_transform')
class DisabledSpatialTransform:
    def __init__(self, *args, **kwargs):
        raise RuntimeError('Spatial transforms are not enabled in this spike')
disabled.LearnableSpatialTransformWrapper = DisabledSpatialTransform
sys.modules[disabled.__name__] = disabled
utils = types.ModuleType('saicinpainting.utils')
def unavailable(*args, **kwargs):
    raise RuntimeError('Optional upstream utility is not enabled in this spike')
utils.get_shape = unavailable
sys.modules[utils.__name__] = utils
from saicinpainting.training.modules.ffc import FFCResNetGenerator

torch.set_num_threads(4)
generator = FFCResNetGenerator(input_nc=4, output_nc=3, ngf=64, n_downsampling=3,
    n_blocks=18, add_out_act='sigmoid',
    init_conv_kwargs={'ratio_gin': 0, 'ratio_gout': 0, 'enable_lfu': False},
    downsample_conv_kwargs={'ratio_gin': 0, 'ratio_gout': 0, 'enable_lfu': False},
    resnet_conv_kwargs={'ratio_gin': .75, 'ratio_gout': .75, 'enable_lfu': False})
generator.load_state_dict(state, strict=True)
generator.eval().to('cuda')
torch.cuda.synchronize()
load_ms = (time.perf_counter() - start) * 1000
image = torch.linspace(0, 1, 128, device='cuda').view(1, 1, 1, 128).expand(1, 3, 128, 128).contiguous()
mask = torch.zeros((1, 1, 128, 128), device='cuda')
mask[:, :, 48:80, 48:80] = 1
torch.cuda.synchronize()
start = time.perf_counter()
with torch.inference_mode():
    result = generator(torch.cat((image * (1 - mask), mask), dim=1))
torch.cuda.synchronize()
elapsed_ms = (time.perf_counter() - start) * 1000
if result.shape != (1, 3, 128, 128) or not torch.isfinite(result).all():
    raise ValueError('Invalid model output')
output = (result.clamp(0, 1) * 255).byte().cpu().numpy().tobytes()
report = {'status': 'smoke_only', 'checkpoint_sha256': SOURCE_SHA, 'config_sha256': CONFIG_SHA,
          'upstream_commit': UPSTREAM, 'torch': torch.__version__, 'device': torch.cuda.get_device_name(),
          'precision': 'float32', 'input_shape': [1, 3, 128, 128],
          'mask': 'synthetic 32x32 rectangle', 'threads': 4, 'load_ms': round(load_ms, 3),
          'one_cold_inference_ms': round(elapsed_ms, 3), 'generator_state_keys': len(state),
          'output_sha256': hashlib.sha256(output).hexdigest(), 'finite': True,
          'sanitized_checkpoint_sha256': digest(temp_archive),
          'quality': 'not_run', 'peak_torch_allocated_bytes': torch.cuda.max_memory_allocated(),
          'peak_torch_reserved_bytes': torch.cuda.max_memory_reserved(), 'portable': 'not_run'}
with (Path(__file__).parent / 'metrics.json').open('x', encoding='utf-8', newline='\n') as stream:
    json.dump(report, stream, indent=2)
    stream.write('\n')
print('CUDA LaMa synthetic smoke passed:', report['one_cold_inference_ms'], 'ms')
