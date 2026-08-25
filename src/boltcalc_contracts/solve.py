"""SolveRequest / SolveResult / Margins — the solver-facing contract."""

from __future__ import annotations

from dataclasses import dataclass, field

from boltcalc_contracts.jointspec import JointSpec

FORMAT_VERSION = 1

# Margin names in fixed report order; SolveResult.worst references one of these.
MARGIN_NAMES = (
    "ms_ultimate", "ms_yield", "ms_separation", "ms_slip",
    "ms_thread_strip_ext", "ms_thread_strip_int",
)


@dataclass(frozen=True)
class Margins:
    """NASA-STD-5020-style margins: MS = capacity / (SF * load) - 1."""

    ms_ultimate: float
    ms_yield: float
    ms_separation: float
    ms_slip: float
    ms_thread_strip_ext: float
    ms_thread_strip_int: float
    gapping_load_n: float
    flange_rotation_deg: float
    bolt_stress_mpa: float
    bolt_bending_mpa: float
    load_factor_phi: float
    k_bolt_n_per_mm: float
    k_member_n_per_mm: float
    preload_min_n: float
    preload_max_n: float

    def as_dict(self) -> dict[str, float]:
        return {n: getattr(self, n) for n in MARGIN_NAMES}

    def worst(self) -> tuple[str, float]:
        name = min(MARGIN_NAMES, key=lambda n: getattr(self, n))
        return name, getattr(self, name)


@dataclass(frozen=True)
class SolveRequest:
    spec: JointSpec
    # dotted paths into JointSpec, e.g. "preload.direct_force_n",
    # "geometry.flange1_thk_mm"; the spec carries placeholder values for these.
    free_params: tuple[str, ...] = ()
    bounds: dict[str, tuple[float, float]] = field(default_factory=dict)
    n_suggestions: int = 5
    format_version: int = FORMAT_VERSION


@dataclass(frozen=True)
class SolveResult:
    feasible: bool
    margins: Margins
    worst_margin_name: str
    worst_margin: float
    model_version: str            # "bj-mlp-1.0.0" or "analytical"
    source: str                   # "surrogate" | "analytical"
    input_hash: str               # sha256[:16] of canonical SolveRequest JSON
    timestamp: str                # ISO 8601
    free_solutions: tuple[dict[str, float], ...] = ()
    timing_ms: dict[str, float] = field(default_factory=dict)
    warnings: tuple[str, ...] = ()
    format_version: int = FORMAT_VERSION
