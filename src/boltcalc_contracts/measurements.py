"""MeasurementSet + MEASUREMENT_CATALOG — what CAD must supply, in one place.

The catalog is the single source of truth consumed by:
  * the NX scanner (which expressions/attributes to look for),
  * the guided-measurement UX (what to tell the user to create),
  * jointspec_from_measurements (how to assemble a JointSpec).

Numeric measurements are NX expressions named ``bj_<key>`` (values arrive
here already converted to the catalog unit).  Non-numeric selections are NX
part string attributes named ``BJ_<KEY>``.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from boltcalc_contracts.jointspec import (
    GasketSpec, JointGeometry, JointSpec, LoadSet, MaterialRef, PreloadSpec,
    SafetyFactors, ThreadRef, WasherSpec,
)

FORMAT_VERSION = 1

# requirement tags evaluated by is_required()
ALWAYS = "always"
OPTIONAL = "optional"
FLANGE_ONLY = "flange_only"
GROUP_LOAD = "group:load"            # at least one of the group required
PRELOAD_METHOD = "preload_method"    # required iff BJ_PRELOAD_METHOD matches


@dataclass(frozen=True)
class MeasurementDef:
    key: str                  # JointSpec-side name, e.g. "flange_od"
    unit: str                 # "mm" | "N" | "MPa" | "N*mm" | "K" | "deg" | "-"
    required: str             # one of the tags above
    method: str | None = None  # for PRELOAD_METHOD entries
    doc: str = ""

    @property
    def expression(self) -> str:
        return f"bj_{self.key}"


MEASUREMENT_CATALOG: tuple[MeasurementDef, ...] = (
    MeasurementDef("flange_od", "mm", ALWAYS, doc="clamped-stack outer diameter"),
    MeasurementDef("flange_id", "mm", OPTIONAL, doc="stack inner diameter (0/absent = solid)"),
    MeasurementDef("flange1_thk", "mm", ALWAYS, doc="plate 1 (head side) thickness"),
    MeasurementDef("flange2_thk", "mm", ALWAYS, doc="plate 2 (nut/tapped side) thickness"),
    MeasurementDef("hole_dia", "mm", ALWAYS, doc="clearance hole diameter"),
    MeasurementDef("n_bolts", "-", FLANGE_ONLY, doc="number of bolts on the circle"),
    MeasurementDef("bolt_circle_dia", "mm", FLANGE_ONLY, doc="bolt circle diameter"),
    MeasurementDef("engagement_length", "mm", OPTIONAL, doc="tapped engagement; absent = H28 minimum"),
    MeasurementDef("washer_od", "mm", OPTIONAL),
    MeasurementDef("washer_id", "mm", OPTIONAL),
    MeasurementDef("washer_thk", "mm", OPTIONAL),
    MeasurementDef("gasket_od", "mm", OPTIONAL),
    MeasurementDef("gasket_id", "mm", OPTIONAL),
    MeasurementDef("gasket_thk", "mm", OPTIONAL),
    MeasurementDef("load_axial", "N", GROUP_LOAD, doc="external axial force per joint"),
    MeasurementDef("load_pressure", "MPa", GROUP_LOAD, doc="internal pressure"),
    MeasurementDef("load_moment", "N*mm", GROUP_LOAD, doc="overturning moment (flange)"),
    MeasurementDef("load_shear", "N", GROUP_LOAD, doc="transverse shear per joint"),
    MeasurementDef("load_radius", "mm", OPTIONAL, doc="load-introduction radius (prying)"),
    MeasurementDef("load_plane_factor", "-", OPTIONAL, doc="VDI load-introduction factor n (default 0.5)"),
    MeasurementDef("delta_t", "K", OPTIONAL, doc="joint temperature change"),
    MeasurementDef("preload_torque", "N*mm", PRELOAD_METHOD, method="torque"),
    MeasurementDef("preload_percent_yield", "-", PRELOAD_METHOD, method="percent_yield"),
    MeasurementDef("preload_force", "N", PRELOAD_METHOD, method="direct"),
    MeasurementDef("preload_turn", "deg", PRELOAD_METHOD, method="turn_of_nut"),
    MeasurementDef("tool_scatter", "-", OPTIONAL, doc="+/- preload uncertainty (default 0.25)"),
)

# Non-numeric inputs: NX part string attributes.
ATTR_KEYS: tuple[str, ...] = (
    "BJ_JOINT_TYPE",         # "single_bolt" | "circular_flange"
    "BJ_THREAD",             # designation into threads_v1.csv
    "BJ_BOLT_MATERIAL",
    "BJ_FLANGE1_MATERIAL",
    "BJ_FLANGE2_MATERIAL",
    "BJ_NUT_MATERIAL",       # required when BJ_TAPPED is "0"/"false"
    "BJ_WASHER_MATERIAL",    # required when washer_* expressions present
    "BJ_GASKET_MATERIAL",    # required when gasket_* expressions present
    "BJ_FRICTION_CLASS",
    "BJ_PRELOAD_METHOD",
    "BJ_TAPPED",             # "1"/"true" or "0"/"false"
)

_TRUE = ("1", "true", "yes", "y")


@dataclass(frozen=True)
class MeasurementSet:
    """Numeric measurements harvested from CAD (or supplied headlessly)."""

    values: dict[str, float] = field(default_factory=dict)  # key -> value in catalog unit
    source: str = "nx"       # "nx" | "headless"
    format_version: int = FORMAT_VERSION

    def get(self, key: str) -> float | None:
        return self.values.get(key)


class MissingInputs(Exception):
    def __init__(self, missing_expressions: list[str], missing_attrs: list[str]):
        self.missing_expressions = missing_expressions
        self.missing_attrs = missing_attrs
        super().__init__(
            f"missing expressions: {missing_expressions}; "
            f"missing attributes: {missing_attrs}")


def missing_items(ms: MeasurementSet, attrs: dict[str, str]) -> tuple[list[str], list[str]]:
    """Return (missing expression names, missing attribute names)."""
    missing_attrs = [k for k in ("BJ_JOINT_TYPE", "BJ_THREAD", "BJ_BOLT_MATERIAL",
                                 "BJ_FLANGE1_MATERIAL", "BJ_FLANGE2_MATERIAL",
                                 "BJ_FRICTION_CLASS", "BJ_PRELOAD_METHOD", "BJ_TAPPED")
                     if not attrs.get(k)]
    tapped = attrs.get("BJ_TAPPED", "").strip().lower() in _TRUE
    if not tapped and "BJ_TAPPED" not in missing_attrs and not attrs.get("BJ_NUT_MATERIAL"):
        missing_attrs.append("BJ_NUT_MATERIAL")
    if any(ms.get(k) is not None for k in ("washer_od", "washer_id", "washer_thk")) \
            and not attrs.get("BJ_WASHER_MATERIAL"):
        missing_attrs.append("BJ_WASHER_MATERIAL")
    if any(ms.get(k) is not None for k in ("gasket_od", "gasket_id", "gasket_thk")) \
            and not attrs.get("BJ_GASKET_MATERIAL"):
        missing_attrs.append("BJ_GASKET_MATERIAL")

    flange = attrs.get("BJ_JOINT_TYPE", "").strip() == "circular_flange"
    method = attrs.get("BJ_PRELOAD_METHOD", "").strip()
    missing_exprs: list[str] = []
    any_load = any(ms.get(d.key) is not None
                   for d in MEASUREMENT_CATALOG if d.required == GROUP_LOAD)
    for d in MEASUREMENT_CATALOG:
        have = ms.get(d.key) is not None
        if have:
            continue
        if d.required == ALWAYS:
            missing_exprs.append(d.expression)
        elif d.required == FLANGE_ONLY and flange:
            missing_exprs.append(d.expression)
        elif d.required == PRELOAD_METHOD and d.method == method:
            missing_exprs.append(d.expression)
    if not any_load:
        missing_exprs.append("bj_load_axial (or any bj_load_* expression)")
    return missing_exprs, missing_attrs


def jointspec_from_measurements(ms: MeasurementSet, attrs: dict[str, str],
                                catalogs: "CatalogView") -> JointSpec:
    """Assemble a JointSpec; raises MissingInputs if CAD data is incomplete."""
    missing_e, missing_a = missing_items(ms, attrs)
    if missing_e or missing_a:
        raise MissingInputs(missing_e, missing_a)

    tapped = attrs["BJ_TAPPED"].strip().lower() in _TRUE
    v = ms.get

    def _opt_part(prefix: str, cls, material_attr: str):
        od, idm, thk = v(f"{prefix}_od"), v(f"{prefix}_id"), v(f"{prefix}_thk")
        if od is None and thk is None:
            return None
        mat = catalogs.material(attrs[material_attr])
        return cls(od_mm=od, id_mm=idm if idm is not None else v("hole_dia"),
                   thk_mm=thk, E_mpa=mat.E_mpa, nu=mat.nu)

    geometry = JointGeometry(
        joint_type=attrs["BJ_JOINT_TYPE"].strip(),
        flange_od_mm=v("flange_od"),
        flange_id_mm=v("flange_id") or 0.0,
        flange1_thk_mm=v("flange1_thk"),
        flange2_thk_mm=v("flange2_thk"),
        hole_dia_mm=v("hole_dia"),
        tapped=tapped,
        n_bolts=int(v("n_bolts") or 1),
        bolt_circle_dia_mm=v("bolt_circle_dia"),
        engagement_length_mm=v("engagement_length"),
        washer=_opt_part("washer", WasherSpec, "BJ_WASHER_MATERIAL"),
        gasket=_opt_part("gasket", GasketSpec, "BJ_GASKET_MATERIAL"),
    )
    preload = PreloadSpec(
        method=attrs["BJ_PRELOAD_METHOD"].strip(),
        friction_class=attrs["BJ_FRICTION_CLASS"].strip(),
        torque_nmm=v("preload_torque"),
        percent_yield=v("preload_percent_yield"),
        direct_force_n=v("preload_force"),
        turn_deg=v("preload_turn"),
        tool_scatter=v("tool_scatter") if v("tool_scatter") is not None else 0.25,
    )
    loads = LoadSet(
        axial_force_n=v("load_axial") or 0.0,
        pressure_mpa=v("load_pressure") or 0.0,
        moment_nmm=v("load_moment") or 0.0,
        shear_force_n=v("load_shear") or 0.0,
        delta_t_k=v("delta_t") or 0.0,
        load_plane_factor=v("load_plane_factor") if v("load_plane_factor") is not None else 0.5,
        load_radius_mm=v("load_radius"),
    )
    return JointSpec(
        thread=catalogs.thread(attrs["BJ_THREAD"].strip()),
        geometry=geometry,
        bolt_material=catalogs.material(attrs["BJ_BOLT_MATERIAL"]),
        flange1_material=catalogs.material(attrs["BJ_FLANGE1_MATERIAL"]),
        flange2_material=catalogs.material(attrs["BJ_FLANGE2_MATERIAL"]),
        nut_material=(catalogs.material(attrs["BJ_NUT_MATERIAL"])
                      if not tapped else None),
        preload=preload,
        loads=loads,
        factors=SafetyFactors(),
    )


class CatalogView:
    """Lookup interface implemented over data/*.csv (see catalogs.py)."""

    def thread(self, designation: str) -> ThreadRef:  # pragma: no cover - interface
        raise NotImplementedError

    def material(self, name: str) -> MaterialRef:  # pragma: no cover - interface
        raise NotImplementedError

    def friction(self, friction_class: str) -> tuple[float, float]:
        """(mu_min, mu_max)"""  # pragma: no cover - interface
        raise NotImplementedError
