"""bj-space-1: dimensionless design space for the single-bolt joint.

Core through-bolt space (washer/gasket/load-radius arrive with bj-space-2).

Key nondimensionalization decisions:
  * preload enters as BOLT STRAIN eps_p = F_p/(E_b*At): the linear-elastic
    contact solve never sees material strengths, so strengths live only in
    the analytical margins layer.  Realistic range 0.05%..0.4%.
  * the service ramp always ends at 2.2*F_p, past gapping for any joint
    with Phi < 0.55, so the N(F) curve and gapping load are always captured.
  * threads snap to the nearest catalog row (good rows only); x records the
    REALIZED ratios, so the NN never sees the snapping.

Inputs (x, fixed order = X_NAMES):
  log_d          log10 of nominal dia (2..36 mm)     [size effect]
  pitch_ratio    p/d (realized from catalog)
  shank_ratio    r_shank/d = sqrt(At/pi)/d (realized)
  clamp_ratio    (t1+t2)/d in [1, 8]
  thk_split      t1/(t1+t2) in [0.25, 0.75]
  hole_ratio     D_hole/d in [1.05, 1.25]
  od_ratio       D_outer/d in [1.8, 6]
  log_E_ratio    log10(E_member/E_bolt) in [log10 0.2, log10 3]
  log_eps_p      log10 preload strain in [log10 5e-4, log10 4e-3]

Outputs (y, fixed order = Y_NAMES): see solve_x.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from boltcalc import DATA_DIR
from boltcalc.analytical.threads import ThreadData, thread_data
from boltcalc_contracts.catalogs import CsvCatalogs

SPACE_VERSION = "bj-space-1"
E_BOLT_MPA = 200000.0          # fixed reference modulus
NU = 0.29
RAMP_OVER_PRELOAD = 2.2

X_NAMES = ("log_d", "pitch_ratio", "shank_ratio", "clamp_ratio",
           "thk_split", "hole_ratio", "od_ratio", "log_E_ratio", "log_eps_p")

Y_NAMES = ("phi", "f_gap_over_fp", "sig_ax_pre", "sig_gr_pre",
           "sig_ax_end", "sig_gr_end", "rot_norm",
           "p0", "p1", "p2", "p3", "p4", "p5", "p6", "p7")

# sampled bounds (before catalog snapping); order matters for Sobol dims
BOUNDS = {
    "log_d": (math.log10(2.0), math.log10(36.0)),
    "clamp_ratio": (1.0, 8.0),
    "thk_split": (0.25, 0.75),
    "hole_ratio": (1.05, 1.25),
    "od_ratio": (1.8, 6.0),
    "log_E_ratio": (math.log10(0.2), math.log10(3.0)),
    "log_eps_p": (math.log10(5.0e-4), math.log10(4.0e-3)),
}
SAMPLED = tuple(BOUNDS)          # 7 Sobol dimensions

_CATS: CsvCatalogs | None = None
_THREADS: list[ThreadData] | None = None


def _threads() -> list[ThreadData]:
    global _CATS, _THREADS
    if _THREADS is None:
        _CATS = CsvCatalogs(DATA_DIR)
        _THREADS = [thread_data(n, _CATS) for n in _CATS.thread_names()]
        _THREADS.sort(key=lambda t: t.d_mm)
    return _THREADS


def snap_thread(d_mm: float) -> ThreadData:
    """Nearest catalog thread by nominal diameter (log distance)."""
    ts = _threads()
    return min(ts, key=lambda t: abs(math.log(t.d_mm) - math.log(d_mm)))


@dataclass(frozen=True)
class Design:
    """A fully realized sample: catalog thread + dimensional geometry."""

    thread: ThreadData
    x: dict[str, float]           # NN inputs, X_NAMES order
    grip_mm: float
    t1_mm: float
    t2_mm: float
    hole_dia_mm: float
    flange_od_mm: float
    E_member_mpa: float
    preload_n: float
    external_n: float


def realize(u: np.ndarray) -> Design:
    """Map one Sobol point u in [0,1)^7 to a realized Design."""
    raw = {}
    for k, (lo, hi) in BOUNDS.items():
        raw[k] = lo + (hi - lo) * float(u[SAMPLED.index(k)])
    td = snap_thread(10.0 ** raw["log_d"])
    d = td.d_mm
    r_shank = math.sqrt(td.At_mm2 / math.pi)

    grip = raw["clamp_ratio"] * d
    t1 = raw["thk_split"] * grip
    t2 = grip - t1
    hole = raw["hole_ratio"] * d
    od = raw["od_ratio"] * d
    e_member = 10.0 ** raw["log_E_ratio"] * E_BOLT_MPA
    eps_p = 10.0 ** raw["log_eps_p"]
    preload = eps_p * E_BOLT_MPA * td.At_mm2

    x = {
        "log_d": math.log10(d),
        "pitch_ratio": td.pitch_mm / d,
        "shank_ratio": r_shank / d,
        "clamp_ratio": grip / d,
        "thk_split": t1 / grip,
        "hole_ratio": hole / d,
        "od_ratio": od / d,
        "log_E_ratio": raw["log_E_ratio"],
        "log_eps_p": raw["log_eps_p"],
    }
    return Design(thread=td, x=x, grip_mm=grip, t1_mm=t1, t2_mm=t2,
                  hole_dia_mm=hole, flange_od_mm=od,
                  E_member_mpa=e_member, preload_n=preload,
                  external_n=RAMP_OVER_PRELOAD * preload)


def feasible(design: Design) -> bool:
    """Analytical pre-screen: reject before meshing (ring-stack pattern)."""
    td = design.thread
    d = td.d_mm
    r_shank = math.sqrt(td.At_mm2 / math.pi)
    band = min(0.5 * (design.hole_dia_mm / 2 - r_shank), 0.1 * d)
    checks = (
        design.hole_dia_mm / 2.0 > r_shank + 1e-6,     # hole clears shank
        band > 0.01 * d,                               # room for thread band
        design.flange_od_mm / 2.0 > 0.78 * d,          # OD beyond head/nut
        design.t1_mm > 0.15 * d,                       # plates not paper-thin
        design.t2_mm > 0.15 * d,
    )
    return all(checks)


def normalize_y(design: Design, kpis: dict[str, float]) -> dict[str, float]:
    """FEM KPIs -> dimensionless outputs (Y_NAMES order guaranteed)."""
    fp = design.preload_n
    at = design.thread.At_mm2
    sig_p = fp / at                       # preload nominal stress
    sig_e = design.external_n / at        # ramp-end nominal stress
    d = design.thread.d_mm

    stations = [kpis.get(f"p_station_{i}", float("nan")) for i in range(8)]
    p_mean = float(np.nanmean(stations)) if np.isfinite(stations).any() else float("nan")
    p_norm = [s / p_mean if p_mean and np.isfinite(p_mean) and p_mean > 0
              else float("nan") for s in stations]

    gap = kpis.get("gapping_load_n", float("nan"))
    y = {
        "phi": kpis.get("phi_fem", float("nan")),
        "f_gap_over_fp": (gap / fp if np.isfinite(gap)
                          else RAMP_OVER_PRELOAD * 1.5),  # capped code for "never"
        "sig_ax_pre": kpis.get("sigma_axial_preload_mpa", float("nan")) / sig_p,
        "sig_gr_pre": kpis.get("sigma_gradient_preload_mpa", float("nan")) / sig_p,
        "sig_ax_end": kpis.get("sigma_axial_final_mpa", float("nan")) / sig_e,
        "sig_gr_end": kpis.get("sigma_gradient_final_mpa", float("nan")) / sig_e,
        "rot_norm": kpis.get("flange1_rotation_rad", float("nan"))
        * E_BOLT_MPA * d ** 2 / fp,
    }
    for i in range(8):
        y[f"p{i}"] = p_norm[i]
    return y
