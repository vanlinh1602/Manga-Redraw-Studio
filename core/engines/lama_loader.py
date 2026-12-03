"""Load the pinned trial generator from hash-verified local source bytes."""
import hashlib
import sys
import tempfile
import types
from pathlib import Path
from core.infrastructure.lama_checkpoint import prepare_checkpoint
from core.infrastructure.lama_registry import ModelFile, validate_model

_HASHES = {
    'ffc.py': '1647ce037032e533c777fd1d486c61d3ecc0eee7603b8cb96b23d0deffcaf308',
    'base.py': '526016ea45cd40b17b1bfa812c3be1ae227b735de684cd77382a5788eb5ac4aa',
    'depthwise_sep_conv.py': '9aa49550f3d34f1682cabbcc92f89d5f131ff0e89ebeefbfde396a85153c5b22',
    'multidilated_conv.py': '26929410919ebe0e024bd65d318978d14bdefcfeef94d079ae9c4d20189f2780',
    'squeeze_excitation.py': '933c53adb2477b99c58ab325b26b124507a06b8c097ed2dd213c28f5841839fe',
}
_CHECKPOINT = 'lama-05cb2be7/big-lama/models/best.ckpt'
_CONFIG = 'lama-05cb2be7/big-lama/config.yaml'


def verified_sources(directory):
    sources = {}
    for name, expected in _HASHES.items():
        try:
            data = (Path(directory) / name).read_bytes()
        except OSError as exc:
            raise ValueError('BACKEND_UNAVAILABLE') from exc
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError('BACKEND_UNAVAILABLE')
        sources[name] = data
    return sources


def load_generator(root, torch, usage_status, device='cuda:0'):
    root = Path(root)
    files = [ModelFile(_CHECKPOINT, 'fccb7adffd53ec0974ee5503c3731c2c2f1e7e07856fd9228cdcc0b46fd5d423'),
             ModelFile(_CONFIG, '4fdeed49926e13b101c4dd9e193acec9e58677dfdb4ba49dd6a3a8927964e2a7')]
    checkpoint, _ = validate_model(root / 'models', files, usage_status)
    sources = verified_sources(root / 'runtime/lama-upstream/saicinpainting/training/modules')
    if not torch.cuda.is_available():
        raise RuntimeError('BACKEND_UNAVAILABLE')
    temp_root = root / 'temp'
    temp_root.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='lama-load-', dir=temp_root) as folder:
        weights = prepare_checkpoint(checkpoint, Path(folder) / 'weights.zip')
        state = torch.load(weights, map_location='cpu', weights_only=True)['state_dict']
        state = {key.removeprefix('generator.'): value for key, value in state.items() if key.startswith('generator.')}
        if not state or any(not isinstance(value, torch.Tensor) for value in state.values()):
            raise ValueError('OUTPUT_INVALID')
        prefix = 'saicinpainting.training.modules.'
        names = ['saicinpainting', 'saicinpainting.training', 'saicinpainting.training.modules',
                 'saicinpainting.utils', prefix + 'spatial_transform'] + [prefix + x[:-3] for x in _HASHES]
        if any(name in sys.modules for name in names):
            raise RuntimeError('BACKEND_UNAVAILABLE')
        try:
            for name in names:
                module = types.ModuleType(name)
                module.__path__ = []
                sys.modules[name] = module
            def unavailable(*args, **kwargs):
                raise RuntimeError('BACKEND_UNAVAILABLE')
            sys.modules['saicinpainting.utils'].get_shape = unavailable
            sys.modules[prefix + 'spatial_transform'].LearnableSpatialTransformWrapper = unavailable
            for filename in ('depthwise_sep_conv.py', 'multidilated_conv.py', 'base.py', 'squeeze_excitation.py', 'ffc.py'):
                module = sys.modules[prefix + filename[:-3]]
                exec(compile(sources[filename], '<verified-lama-' + filename + '>', 'exec'), module.__dict__)
            cls = sys.modules[prefix + 'ffc'].FFCResNetGenerator
            generator = cls(input_nc=4, output_nc=3, ngf=64, n_downsampling=3, n_blocks=18,
                            add_out_act='sigmoid',
                            init_conv_kwargs={'ratio_gin': 0, 'ratio_gout': 0, 'enable_lfu': False},
                            downsample_conv_kwargs={'ratio_gin': 0, 'ratio_gout': 0, 'enable_lfu': False},
                            resnet_conv_kwargs={'ratio_gin': .75, 'ratio_gout': .75, 'enable_lfu': False})
            generator.load_state_dict(state, strict=True)
            return generator.eval().to(device)
        finally:
            for name in names:
                sys.modules.pop(name, None)
