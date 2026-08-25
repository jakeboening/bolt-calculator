"""Torch device selection: ZLUDA -> DirectML -> CPU, with correctness probe.

Single choke point for the GPU question (Radeon 6900XT / gfx1030 on
Windows).  Every candidate device must pass a 512x512 matmul agreement
probe against CPU before being trusted — a translation layer that loads but
computes garbage is worse than CPU.

CPU is a genuinely fine fallback: the bj-mlp trains in minutes on 24 cores.
"""

from __future__ import annotations

import os


def _probe(torch, device) -> bool:
    try:
        a = torch.randn(512, 512)
        b = torch.randn(512, 512)
        ref = (a @ b)
        got = (a.to(device) @ b.to(device)).cpu()
        return bool(torch.allclose(ref, got, rtol=1e-3, atol=1e-3))
    except Exception:
        return False


def get_device(prefer: str = "auto") -> tuple["object", str]:
    """Returns (torch.device, label). Labels: zluda-cuda | directml | cpu."""
    import torch

    if prefer in ("auto", "zluda", "cuda"):
        # ZLUDA presents as CUDA; honor ZLUDA_PATH for DLL resolution
        zluda = os.environ.get("ZLUDA_PATH")
        if zluda and os.path.isdir(zluda):
            try:
                os.add_dll_directory(zluda)
            except OSError:
                pass
        if torch.cuda.is_available():
            dev = torch.device("cuda")
            if _probe(torch, dev):
                return dev, "zluda-cuda"
    if prefer in ("auto", "directml"):
        try:
            import torch_directml  # type: ignore

            dev = torch_directml.device()
            if _probe(torch, dev):
                return dev, "directml"
        except ImportError:
            pass
    return __import__("torch").device("cpu"), "cpu"
