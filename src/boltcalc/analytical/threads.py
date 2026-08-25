"""Thread geometry: stress/shear areas and length of engagement.

Basis: Machinery's Handbook 24th ed. pp. 1324-1325.  All lengths mm, areas mm^2.

The per-unit-length shear areas use the Machinery's Handbook forms:
  external:  As' = pi * n * Knmax * (1/(2n) + 0.57735*(Esmin - Knmax))
  internal:  An' = pi * n * Dsmin * (1/(2n) + 0.57735*(Dsmin - Enmax))
with n = threads per unit length = 1/pitch.  Both are scale-invariant, so
they hold in any consistent unit system.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from boltcalc_contracts.catalogs import CsvCatalogs


@dataclass(frozen=True)
class ThreadData:
    """Full geometry row for one designation (mm)."""

    designation: str
    series: str
    fit: str
    d_mm: float          # basic major diameter
    pitch_mm: float
    At_mm2: float        # tensile stress area
    D2_mm: float         # basic pitch diameter
    d3_mm: float         # external minor diameter
    D1_mm: float         # internal minor diameter
    Dsmin_mm: float      # min major dia, external thread
    Esmin_mm: float      # min pitch dia, external thread
    Knmax_mm: float      # max minor dia, internal thread
    Enmax_mm: float      # max pitch dia, internal thread
    close_fit_hole_mm: float | None
    free_fit_hole_mm: float | None
    angle_deg: float = 60.0

    @property
    def n_per_mm(self) -> float:
        return 1.0 / self.pitch_mm


def thread_data(designation: str, cats: CsvCatalogs) -> ThreadData:
    row = cats.thread_row(designation)

    def opt(col: str) -> float | None:
        s = row[col].strip()
        return float(s) if s else None

    return ThreadData(
        designation=designation,
        series=row["series"], fit=row["fit"],
        d_mm=float(row["d_nom_mm"]), pitch_mm=float(row["pitch_mm"]),
        At_mm2=float(row["At_mm2"]), D2_mm=float(row["D2_mm"]),
        d3_mm=float(row["d3_mm"]), D1_mm=float(row["D1_mm"]),
        Dsmin_mm=float(row["Dsmin_mm"]), Esmin_mm=float(row["Esmin_mm"]),
        Knmax_mm=float(row["Knmax_mm"]), Enmax_mm=float(row["Enmax_mm"]),
        close_fit_hole_mm=opt("close_fit_hole_mm"),
        free_fit_hole_mm=opt("free_fit_hole_mm"),
    )


def shear_area_ext_per_mm(t: ThreadData) -> float:
    """External-thread shear area per mm of engagement (mm^2/mm)."""
    n = t.n_per_mm
    return math.pi * n * t.Knmax_mm * (
        1.0 / (2.0 * n) + 0.57735 * (t.Esmin_mm - t.Knmax_mm))


def shear_area_int_per_mm(t: ThreadData) -> float:
    """Internal-thread shear area per mm of engagement (mm^2/mm)."""
    n = t.n_per_mm
    return math.pi * n * t.Dsmin_mm * (
        1.0 / (2.0 * n) + 0.57735 * (t.Dsmin_mm - t.Enmax_mm))


def min_engagement_tension_before_strip(t: ThreadData, Fty_bolt_mpa: float,
                                        Fsy_bolt_mpa: float) -> float:
    """Minimum engaged length (mm) so the bolt fails in tension before its
    external thread strips: (At/As')*(Fty/Fsy)."""
    return (t.At_mm2 / shear_area_ext_per_mm(t)) * (Fty_bolt_mpa / Fsy_bolt_mpa)


def engagement_for_shear_load(load_n: float, shear_allowable_mpa: float,
                              area_per_mm: float, fos: float = 1.0) -> float:
    """Engaged length (mm) to carry `load_n` at `fos` against a thread shear
    allowable: L = F/(As'*Fs)*FoS."""
    return load_n / (area_per_mm * shear_allowable_mpa) * fos


def hoop_load(total_fastener_load_n: float, t: ThreadData) -> float:
    """Radial bursting load on the internal thread."""
    return total_fastener_load_n * math.tan(math.radians(t.angle_deg / 2.0))


def positional_tolerance(clearance_hole_mm: float, hole_tol_mm: float,
                         d_basic_mm: float, *, floating: bool) -> float:
    """GD&T position tolerance (dia) for fastener holes."""
    slack = (clearance_hole_mm - hole_tol_mm) - d_basic_mm
    return slack if floating else slack / 2.0
