"""Verify PyTorch CUDA availability through the GPU launcher."""

import torch


if __name__ == "__main__":
    available = torch.cuda.is_available()
    print(available)
    raise SystemExit(0 if available else 1)
