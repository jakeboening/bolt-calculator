"""Pure-stdlib surrogate inference for the NX journal layer.

NO third-party imports (NX 2412 embeds Python 3.11 without numpy — probed).
Loads models/<ver>/weights.json once and evaluates the bj-mlp forward pass
with list arithmetic.  ~50k MACs => well under the 25 ms budget.

Exactness contract: predictions must match the torch model bit-for-float —
tests/model/test_surrogate_gates.py verifies to 1e-6 relative.
"""

from __future__ import annotations

import json
import math
from pathlib import Path


class Surrogate:
    def __init__(self, weights_path: str | Path):
        blob = json.loads(Path(weights_path).read_text(encoding="utf-8"))
        self.card = blob["card"]
        self.layers = [(layer["w"], layer["b"]) for layer in blob["layers"]]
        self.input_names = self.card["input_names"]
        self.output_names = self.card["output_names"]
        self._x_mean = self.card["x_mean"]
        self._x_std = self.card["x_std"]
        self._y_mean = self.card["y_mean"]
        self._y_std = self.card["y_std"]
        self._asinh = set(self.card["y_asinh"])

    def predict(self, x: dict[str, float]) -> dict[str, float]:
        v = [(x[name] - m) / s for name, m, s in
             zip(self.input_names, self._x_mean, self._x_std)]
        last = len(self.layers) - 1
        for li, (w, b) in enumerate(self.layers):
            out = []
            for row, bias in zip(w, b):
                acc = bias
                for wij, vj in zip(row, v):
                    acc += wij * vj
                if li < last:
                    # SiLU: x * sigmoid(x)
                    acc = acc / (1.0 + math.exp(-acc)) if acc > -60.0 else 0.0
                out.append(acc)
            v = out
        y = {}
        for name, val, m, s in zip(self.output_names, v,
                                   self._y_mean, self._y_std):
            val = val * s + m
            if name in self._asinh:
                val = math.sinh(val)
            y[name] = val
        return y
