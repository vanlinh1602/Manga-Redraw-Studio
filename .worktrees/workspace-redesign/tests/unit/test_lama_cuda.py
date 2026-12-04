import unittest
from types import SimpleNamespace
import numpy as np
from core.engines.lama_cuda import CudaRunner


class CudaRunnerTests(unittest.TestCase):
    def test_unavailable_cuda_never_invokes_generator(self):
        torch = SimpleNamespace(cuda=SimpleNamespace(is_available=lambda: False))
        runner = CudaRunner(torch, lambda _: self.fail('generator called'))
        image = np.zeros((8, 8, 3), dtype=np.uint8)
        mask = np.zeros((8, 8), dtype=np.uint8)
        with self.assertRaisesRegex(RuntimeError, 'BACKEND_UNAVAILABLE'):
            runner(image, mask)

    def test_invalid_input_rejected_before_cuda(self):
        torch = SimpleNamespace(cuda=SimpleNamespace(is_available=lambda: self.fail('cuda checked')))
        runner = CudaRunner(torch, None)
        with self.assertRaisesRegex(ValueError, 'INPUT_INVALID'):
            runner(np.zeros((8, 8, 4), dtype=np.uint8), np.zeros((8, 8), dtype=np.uint8))
