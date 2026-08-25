"""JointSpec — the full description of one bolted joint.

Units are SI-mechanical throughout: mm, MPa, N, N*mm, K.  Inch-world values
are converted at the edges (boltcalc.units on the host side; the NX layer
reads expressions already unit-tagged by NX).

All types are frozen dataclasses; wire format via boltcalc_contracts.serial.
"""

from __future__ import annotations

from dataclasses import dataclass, field

FORMAT_VERSION = 1

JOINT_TYPES = ("single_bolt", "circular_flange")
PRELOAD_METHODS = ("torque", "percent_yield", "direct", "turn_of_nut")


@dataclass(frozen=True)
class ThreadRef:
    """A thread designation resolvable in data/threads_v1.csv."""

    designation: str          # e.g. "0.625-11 UNC-2A" or "M12x1.75-6g"
    series: str               # "UNC" | "UNF" | "UNEF" | "UN" | "UNS" | "M"
    fit: str                  # "2A" | "2B" | "6g" | ...
    d_nom_mm: float           # basic major diameter
    pitch_mm: float           # thread pitch (25.4/tpi for inch series)


@dataclass(frozen=True)
class MaterialRef:
    name: str
    E_mpa: float
    nu: float
    Fty_mpa: float
    Ftu_mpa: float
    Fsy_mpa: float | None = None      # None -> 0.577*Fty convention downstream
    Fsu_mpa: float | None = None      # None -> 0.57*Ftu
    alpha_per_k: float | None = None  # CTE; None when thermal load unused


@dataclass(frozen=True)
class WasherSpec:
    od_mm: float
    id_mm: float
    thk_mm: float
    E_mpa: float
    nu: float


@dataclass(frozen=True)
class GasketSpec:
    od_mm: float
    id_mm: float
    thk_mm: float
    E_mpa: float
    nu: float


@dataclass(frozen=True)
class JointGeometry:
    joint_type: str                        # one of JOINT_TYPES
    flange_od_mm: float
    flange_id_mm: float                    # 0.0 for a solid single-bolt plate
    flange1_thk_mm: float
    flange2_thk_mm: float
    hole_dia_mm: float
    tapped: bool                           # False = through-bolt + nut, True = blind tapped
    n_bolts: int = 1                       # 1 for single_bolt
    bolt_circle_dia_mm: float | None = None  # circular_flange only
    engagement_length_mm: float | None = None  # None -> computed H28 minimum
    washer: WasherSpec | None = None
    gasket: GasketSpec | None = None


@dataclass(frozen=True)
class PreloadSpec:
    method: str                            # one of PRELOAD_METHODS
    friction_class: str                    # key into data/friction_v1.csv
    torque_nmm: float | None = None
    percent_yield: float | None = None     # 0..1 of proof/yield preload
    direct_force_n: float | None = None
    turn_deg: float | None = None
    tool_scatter: float = 0.25             # +/- installation uncertainty (NASA-5020 style)


@dataclass(frozen=True)
class LoadSet:
    """External loads per joint (per bolt for flange, AFTER distribution)."""

    axial_force_n: float = 0.0
    pressure_mpa: float = 0.0
    moment_nmm: float = 0.0
    shear_force_n: float = 0.0
    delta_t_k: float = 0.0
    load_plane_factor: float = 0.5         # VDI 'n' load-introduction factor
    load_radius_mm: float | None = None    # load-introduction radius; drives prying


@dataclass(frozen=True)
class SafetyFactors:
    fs_yield: float = 1.25
    fs_ult: float = 1.4
    fs_sep: float = 1.2
    fitting_factor: float = 1.15


@dataclass(frozen=True)
class JointSpec:
    thread: ThreadRef
    geometry: JointGeometry
    bolt_material: MaterialRef
    flange1_material: MaterialRef
    flange2_material: MaterialRef
    preload: PreloadSpec
    loads: LoadSet
    nut_material: MaterialRef | None = None  # required when geometry.tapped is False
    factors: SafetyFactors = field(default_factory=SafetyFactors)
    format_version: int = FORMAT_VERSION

    def validate(self) -> list[str]:
        """Cheap structural validation; returns a list of problems (empty = ok)."""
        g, p = self.geometry, self.preload
        errs: list[str] = []
        if g.joint_type not in JOINT_TYPES:
            errs.append(f"joint_type {g.joint_type!r} not in {JOINT_TYPES}")
        if p.method not in PRELOAD_METHODS:
            errs.append(f"preload.method {p.method!r} not in {PRELOAD_METHODS}")
        if g.hole_dia_mm <= self.thread.d_nom_mm:
            errs.append(
                f"hole dia {g.hole_dia_mm} mm must exceed bolt dia "
                f"{self.thread.d_nom_mm} mm")
        if g.flange_od_mm <= g.hole_dia_mm:
            errs.append("flange OD must exceed hole dia")
        if g.flange_id_mm and not g.flange_id_mm < g.flange_od_mm:
            errs.append("flange ID must be < flange OD")
        if min(g.flange1_thk_mm, g.flange2_thk_mm) <= 0:
            errs.append("flange thicknesses must be positive")
        if g.joint_type == "circular_flange":
            if g.n_bolts < 2:
                errs.append("circular_flange needs n_bolts >= 2")
            if not g.bolt_circle_dia_mm:
                errs.append("circular_flange needs bolt_circle_dia_mm")
        if not g.tapped and self.nut_material is None:
            errs.append("through-bolt joint (tapped=False) needs nut_material")
        supplied = {
            "torque": p.torque_nmm,
            "percent_yield": p.percent_yield,
            "direct": p.direct_force_n,
            "turn_of_nut": p.turn_deg,
        }.get(p.method)
        if p.method in PRELOAD_METHODS and supplied is None:
            errs.append(f"preload.method={p.method!r} but its value field is None")
        return errs
