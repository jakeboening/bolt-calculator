"""Professional report rendering for the NX UI (listing window / info).

Plain text, carefully formatted - this is what the user reads.  Actionable:
every missing input names the exact expression/attribute to create and how.
"""

from __future__ import annotations

from boltcalc_contracts.measurements import MEASUREMENT_CATALOG
from boltcalc_contracts.solve import MARGIN_NAMES, SolveResult

_RULE = "=" * 62

_MARGIN_LABELS = {
    "ms_ultimate": "Bolt ultimate",
    "ms_yield": "Bolt yield",
    "ms_separation": "Joint separation",
    "ms_slip": "Joint slip",
    "ms_thread_strip_ext": "Thread strip (bolt)",
    "ms_thread_strip_int": "Thread strip (internal)",
}

_ATTR_HINTS = {
    "BJ_JOINT_TYPE": "single_bolt | circular_flange",
    "BJ_THREAD": 'catalog designation, e.g. "5/8-11 UNC" or "M12x1.75"',
    "BJ_BOLT_MATERIAL": 'materials_v1.csv name, e.g. "Stainless Steel, A286"',
    "BJ_FLANGE1_MATERIAL": "clamped plate 1 material",
    "BJ_FLANGE2_MATERIAL": "clamped plate 2 material",
    "BJ_NUT_MATERIAL": "nut material (through-bolt joints)",
    "BJ_FRICTION_CLASS": 'friction_v1.csv name, e.g. "Krytox 240"',
    "BJ_PRELOAD_METHOD": "torque | percent_yield | direct | turn_of_nut",
    "BJ_TAPPED": "0 = through-bolt + nut, 1 = blind tapped",
}


def render_check(chk: dict) -> str:
    lines = ["BOLTED JOINT - MEASUREMENT CHECK", _RULE]
    if chk.get("found_values"):
        lines.append(f"Found {len(chk['found_values'])} measurement(s), "
                     f"{len(chk.get('found_attrs', {}))} setting(s).")
    if chk["ready"]:
        lines += ["", "READY - all required inputs present.",
                  "Run Solve to evaluate the joint."]
    else:
        by_key = {d.expression: d for d in MEASUREMENT_CATALOG}
        if chk["missing_expressions"]:
            lines += ["", "Missing measurement expressions:"]
            for name in chk["missing_expressions"]:
                d = by_key.get(name.split(" ")[0])
                unit = f" [{d.unit}]" if d else ""
                doc = f"  - {d.doc}" if d and d.doc else ""
                lines.append(f"  -  {name}{unit}{doc}")
            lines += [
                "",
                "To add one:  Tools -> Expression -> New; name it exactly as",
                "shown (units matter).  Tip: Analysis -> Measure with",
                "'Associative' checked creates a measurement expression you",
                "can rename.",
            ]
        if chk["missing_attrs"]:
            lines += ["", "Missing joint settings (part attributes):"]
            for name in chk["missing_attrs"]:
                hint = _ATTR_HINTS.get(name, "")
                lines.append(f"  -  {name}    {hint}")
            lines += ["",
                      "To add one:  File -> Properties -> Attributes -> New;",
                      "string type, exact title as shown."]
        if chk.get("spec_errors"):
            lines += ["", "Input problems:"]
            lines += [f"  -  {e}" for e in chk["spec_errors"]]
    if chk.get("warnings"):
        lines += ["", "Warnings:"]
        lines += [f"  -  {w}" for w in chk["warnings"]]
    return "\n".join(lines)


def render_result(res: SolveResult) -> str:
    m = res.margins
    verdict = "FEASIBLE" if res.feasible else "NOT FEASIBLE"
    lines = [
        "BOLTED JOINT - RESULT",
        _RULE,
        f"  {verdict}   (governing: {_MARGIN_LABELS.get(res.worst_margin_name, res.worst_margin_name)}"
        f" margin {res.worst_margin:+.2f})",
        "",
        "  Margins of safety (capacity/(factor*load) - 1):",
    ]
    for name in MARGIN_NAMES:
        v = getattr(m, name)
        flag = "  ok" if v >= 0 else "  ** NEGATIVE **"
        vs = f"{v:+.2f}" if v < 99 else "  high"
        lines.append(f"    {_MARGIN_LABELS[name]:<26}{vs}{flag}")
    lines += [
        "",
        f"  Preload (min/max):        {m.preload_min_n:,.0f} / "
        f"{m.preload_max_n:,.0f} N",
        f"  Separation at:            {m.gapping_load_n:,.0f} N external",
        f"  Load factor Phi:            {m.load_factor_phi:.3f}",
        f"  Bolt stress at load:      {m.bolt_stress_mpa:,.0f} MPa "
        f"(+{m.bolt_bending_mpa:,.0f} bending)",
        "",
        f"  Model {res.model_version} ({res.source}); "
        f"solved in {res.timing_ms.get('total_ms', 0):.0f} ms; "
        f"inputs {res.input_hash}",
        "  Full inputs/results stored on the part "
        "(BJ_INPUT_JSON / BJ_RESULT_JSON).",
    ]
    if res.warnings:
        lines += ["", "  Warnings:"]
        lines += [f"    -  {w}" for w in res.warnings]
    return "\n".join(lines)


def render_solve_for(param: str, bounds: tuple, res: dict) -> str:
    lines = ["BOLTED JOINT - SOLVE FOR " + param.upper(), _RULE,
             f"  Search range: {bounds[0]:,.4g} .. {bounds[1]:,.4g}"]
    if res.get("value") is None:
        lines += ["", "  NO FEASIBLE VALUE in the range.",
                  f"  Least-infeasible: {param} = "
                  f"{res.get('least_infeasible'):,.4g} "
                  f"(worst margin {res.get('worst_margin'):+.2f})"]
    else:
        lo, hi = res["feasible_range"]
        lines += ["",
                  f"  FEASIBLE for {param} in [{lo:,.5g} .. {hi:,.5g}]",
                  f"  Suggested value: {res['value']:,.5g} "
                  f"(worst margin {res['margins'].worst()[1]:+.2f})"]
    return "\n".join(lines)


def render_suggestions(params: list, out: list) -> str:
    lines = ["BOLTED JOINT - DESIGN SUGGESTIONS", _RULE,
             "  Free parameters: " + ", ".join(params), ""]
    if out and not out[0].get("feasible", False):
        lines.append("  NO FEASIBLE COMBINATION found; least-infeasible:")
    for i, o in enumerate(out, 1):
        vals = ", ".join(f"{k.split('.')[-1]}={v:,.5g}"
                         for k, v in o["params"].items())
        lines.append(f"  {i}. {vals}   (worst margin "
                     f"{o['worst_margin']:+.2f})")
    lines += ["", "  Set one combination via expressions/attributes and",
              "  run Solve to confirm and store the result."]
    return "\n".join(lines)
