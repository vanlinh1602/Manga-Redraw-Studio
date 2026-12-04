"""CUDA tensor boundary for a preloaded, verified LaMa generator."""
import numpy as np


class CudaRunner:
    def __init__(self, torch, generator, device='cuda:0'):
        if not isinstance(device, str) or not device.startswith('cuda:') or not device[5:].isdigit():
            raise ValueError('INPUT_INVALID')
        self.torch, self.generator, self.device = torch, generator, device

    def __call__(self, image, mask):
        if (not isinstance(image, np.ndarray) or image.dtype != np.uint8 or image.ndim != 3
                or image.shape[2] != 3 or not isinstance(mask, np.ndarray)
                or mask.dtype != np.uint8 or mask.shape != image.shape[:2]
                or not np.all((mask == 0) | (mask == 255))):
            raise ValueError('INPUT_INVALID')
        torch = self.torch
        if not torch.cuda.is_available():
            raise RuntimeError('BACKEND_UNAVAILABLE')
        try:
            rgb = torch.from_numpy(np.ascontiguousarray(image)).permute(2, 0, 1).unsqueeze(0).to(self.device, dtype=torch.float32) / 255
            alpha = torch.from_numpy(np.ascontiguousarray(mask)).unsqueeze(0).unsqueeze(0).to(self.device, dtype=torch.float32) / 255
            with torch.inference_mode():
                result = self.generator(torch.cat((rgb * (1 - alpha), alpha), dim=1))
            if tuple(result.shape) != (1, 3, *image.shape[:2]) or not torch.isfinite(result).all().item():
                raise ValueError('OUTPUT_INVALID')
            return (result.clamp(0, 1) * 255).to(dtype=torch.uint8).squeeze(0).permute(1, 2, 0).cpu().numpy().copy()
        except torch.cuda.OutOfMemoryError as exc:
            raise RuntimeError('GPU_OOM') from exc
