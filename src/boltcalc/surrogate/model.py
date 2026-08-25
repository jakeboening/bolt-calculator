"""bj-mlp: small MLP sized for pure-stdlib inference inside NX.

9 inputs -> 3x128 SiLU -> 15 outputs.  ~50k parameters: a forward pass in
plain Python lists stays well under the 25 ms NX budget.

Heavy-tailed outputs (f_gap_over_fp, rot_norm, sig_gr_*) are trained in
asinh space; normalization statistics live in the ModelCard so inference
(torch here, stdlib in bj_nx) reproduces training exactly.
"""

from __future__ import annotations

import numpy as np

from boltcalc.sampling.space import X_NAMES, Y_NAMES

ASINH_OUTPUTS = ("f_gap_over_fp", "rot_norm", "sig_gr_pre", "sig_gr_end")
HIDDEN = (128, 128, 128)


def build_mlp():
    import torch.nn as nn

    layers: list = []
    widths = (len(X_NAMES),) + HIDDEN
    for a, b in zip(widths, widths[1:]):
        layers += [nn.Linear(a, b), nn.SiLU()]
    layers.append(nn.Linear(widths[-1], len(Y_NAMES)))
    return nn.Sequential(*layers)


class Normalizer:
    """z-score for X; asinh-then-z-score for the flagged Y columns."""

    def __init__(self, X: np.ndarray, Y: np.ndarray):
        self.asinh_mask = np.array([n in ASINH_OUTPUTS for n in Y_NAMES])
        Yt = self.transform_y_raw(Y)
        self.x_mean = X.mean(axis=0)
        self.x_std = X.std(axis=0) + 1e-12
        self.y_mean = Yt.mean(axis=0)
        self.y_std = Yt.std(axis=0) + 1e-12

    def transform_y_raw(self, Y: np.ndarray) -> np.ndarray:
        Yt = Y.copy()
        Yt[:, self.asinh_mask] = np.arcsinh(Yt[:, self.asinh_mask])
        return Yt

    def x(self, X: np.ndarray) -> np.ndarray:
        return (X - self.x_mean) / self.x_std

    def y(self, Y: np.ndarray) -> np.ndarray:
        return (self.transform_y_raw(Y) - self.y_mean) / self.y_std

    def y_inverse(self, Yn: np.ndarray) -> np.ndarray:
        Yt = Yn * self.y_std + self.y_mean
        Yt[:, self.asinh_mask] = np.sinh(Yt[:, self.asinh_mask])
        return Yt
