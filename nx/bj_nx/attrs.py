"""NX part access: measurement scan, attribute persistence.  Stdlib-only.

Every function takes the NXOpen module and part as arguments so the whole
layer runs unmodified against the test stub (tests/nx/stubs/NXOpen).

Unit handling — the load-bearing subtlety, measured live on NX 2412:
``Expression.Value`` returns the value in the PART'S BASE UNITS, not the
expression's display units.  A millimeter part's base force unit is the
MILLI-newton (kg*mm/s^2), so a "11120 N" expression reads back as
11,120,000.  Conversion therefore keys off the part unit system alone;
``exp.Units.Name`` is ignored (it describes the display, not .Value).
"""

from __future__ import annotations

import json

from boltcalc_contracts.measurements import (
    ATTR_KEYS, MEASUREMENT_CATALOG, MeasurementSet,
)

# base-unit -> catalog-unit factors per part system
# mm part bases: mm, mN, mN/mm^2 (= kPa), mN*mm, degrees
# inch part bases: in, lbf, psi, in*lbf, degrees
_BASE_FACTORS = {
    "mm": {"mm": 1.0, "N": 1.0e-3, "MPa": 1.0e-3, "N*mm": 1.0e-3,
           "deg": 1.0, "K": 1.0, "-": 1.0},
    "inch": {"mm": 25.4, "N": 4.4482216152605, "MPa": 6.894757e-3,
             "N*mm": 112.98483, "deg": 1.0, "K": 1.0, "-": 1.0},
}


def part_system(nxopen, part) -> str:
    """'mm' or 'inch' — compare enum MEMBERS, never str(enum) (mcp-nx
    lesson: NX stringifies enums as ordinals)."""
    try:
        if part.PartUnits == nxopen.BasePart.Units.Inches:
            return "inch"
    except Exception:
        pass
    return "mm"


def scan_measurements(part, system: str = "mm"
                      ) -> tuple[MeasurementSet, list[str]]:
    """Harvest bj_* expressions (values converted from part-base units)."""
    by_key = {d.expression: d for d in MEASUREMENT_CATALOG}
    factors = _BASE_FACTORS[system]
    values: dict[str, float] = {}
    warnings: list[str] = []
    for exp in part.Expressions:
        name = exp.Name
        if not name.startswith("bj_"):
            continue
        d = by_key.get(name)
        if d is None:
            warnings.append(f"unknown measurement expression {name!r}")
            continue
        try:
            values[d.key] = float(exp.Value) * factors[d.unit]
        except Exception as exc:  # noqa: BLE001 - report, don't die
            warnings.append(f"{name}: {type(exc).__name__}: {exc}")
    return MeasurementSet(values=values), warnings


def read_attrs(part, extra: tuple[str, ...] = ()) -> dict[str, str]:
    out: dict[str, str] = {}
    for key in tuple(ATTR_KEYS) + tuple(extra):
        try:
            v = part.GetStringUserAttribute(key, -1)
        except Exception:
            continue
        if v:
            out[key] = str(v)
    return out


# ---- result persistence ----------------------------------------------------

_CHUNK = 60000       # probe measured >=132k fine; chunk defensively anyway


def write_json_attr(nxopen, part, title: str, payload: dict) -> None:
    blob = json.dumps(payload, separators=(",", ":"))
    opt = nxopen.Update.Option.Now
    if len(blob) <= _CHUNK:
        part.SetUserAttribute(title, -1, blob, opt)
        part.SetUserAttribute(f"{title}_N", -1, 0, opt)
        return
    chunks = [blob[i:i + _CHUNK] for i in range(0, len(blob), _CHUNK)]
    part.SetUserAttribute(f"{title}_N", -1, len(chunks), opt)
    for i, c in enumerate(chunks):
        part.SetUserAttribute(f"{title}_{i:02d}", -1, c, opt)
    part.SetUserAttribute(title, -1, "", opt)


def read_json_attr(part, title: str) -> dict | None:
    try:
        n = int(part.GetIntegerUserAttribute(f"{title}_N", -1))
    except Exception:
        n = 0
    try:
        if n == 0:
            blob = part.GetStringUserAttribute(title, -1)
        else:
            blob = "".join(part.GetStringUserAttribute(f"{title}_{i:02d}", -1)
                           for i in range(n))
    except Exception:
        return None
    if not blob:
        return None
    try:
        return json.loads(blob)
    except json.JSONDecodeError:
        return None


def write_summary_attrs(nxopen, part, result) -> None:
    """Human-visible scalars next to the JSON blob."""
    opt = nxopen.Update.Option.Now
    # bools have no SetUserAttribute overload on NX 2412 (measured live);
    # SetBooleanUserAttribute is the only accepted spelling
    part.SetBooleanUserAttribute("BJ_FEASIBLE", -1, bool(result.feasible), opt)
    part.SetUserAttribute("BJ_MIN_MARGIN", -1,
                          float(result.worst_margin), opt)
    part.SetUserAttribute("BJ_MIN_MARGIN_NAME", -1,
                          str(result.worst_margin_name), opt)
    part.SetUserAttribute("BJ_GAPPING_LOAD_N", -1,
                          float(result.margins.gapping_load_n), opt)
    part.SetUserAttribute("BJ_MODEL_VERSION", -1,
                          str(result.model_version), opt)
    part.SetUserAttribute("BJ_TIMESTAMP", -1, str(result.timestamp), opt)
    part.SetUserAttribute("BJ_SCHEMA_VERSION", -1, 1, opt)
