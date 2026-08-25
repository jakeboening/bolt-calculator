"""TrainingSample / ModelCard — dataset and model-artifact contracts."""

from __future__ import annotations

from dataclasses import dataclass, field

FORMAT_VERSION = 1


@dataclass(frozen=True)
class TrainingSample:
    space_version: str            # "bj-space-1"
    x: dict[str, float]           # dimensionless design vector
    y: dict[str, float]           # dimensionless KPI outputs
    converged: bool
    wall_s: float
    case_hash: str                # sha256[:16] from fem case hash
    solver_version: str           # code-hash of the FEM sources at solve time
    format_version: int = FORMAT_VERSION


@dataclass(frozen=True)
class ModelCard:
    model_version: str            # "bj-mlp-1.0.0"
    space_version: str
    arch: tuple[int, ...]         # layer widths incl. input/output
    activation: str               # "silu"
    input_names: tuple[str, ...]  # fixed order
    output_names: tuple[str, ...]
    x_mean: tuple[float, ...]
    x_std: tuple[float, ...]
    y_mean: tuple[float, ...]
    y_std: tuple[float, ...]
    y_asinh: tuple[str, ...]      # output names stored as asinh(y)
    classifier_outputs: tuple[str, ...]  # sigmoid heads, e.g. ("gapped", "converged")
    dataset_hash: str
    n_train: int
    n_holdout: int
    metrics: dict[str, float]     # e.g. {"p95_rel_err.phi": 0.011, ...}
    trained_on: str               # "zluda-gfx1030" | "directml" | "cpu"
    trained_date: str             # ISO 8601
    format_version: int = FORMAT_VERSION
