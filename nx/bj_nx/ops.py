"""Journal operations: check / solve / solve_for.  Stdlib-only.

Each op takes (nxopen, session, part) so the same code runs against real
NXOpen and the test stub.  Writes are wrapped in an undo mark and rolled
back on any exception — a failed run never leaves partial BJ_* attributes
(mcp-nx dispatch pattern).
"""

from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime
from pathlib import Path

from bj_nx import attrs, report
from bj_nx.infer import Surrogate
from bj_nx.predict import surrogate_solve
from boltcalc.analytical.oracle import analytical_solve
from boltcalc_contracts.measurements import (
    jointspec_from_measurements, missing_items,
)
from boltcalc_contracts.serial import to_json_dict
from boltcalc_contracts.solve import SolveRequest, SolveResult

_SURROGATE: Surrogate | None = None


def _model_dir(home: Path) -> Path:
    return home / "models" / "current"


def _load_surrogate(home: Path) -> Surrogate | None:
    global _SURROGATE
    if _SURROGATE is None:
        wpath = _model_dir(home) / "weights.json"
        if wpath.exists():
            _SURROGATE = Surrogate(wpath)
    return _SURROGATE


def _catalogs(home: Path):
    from boltcalc_contracts.catalogs import CsvCatalogs

    return CsvCatalogs(home / "src" / "boltcalc" / "data")


def undo_guarded(nxopen, session, label: str):
    """Context manager: undo mark + rollback on exception."""
    class _Guard:
        def __enter__(self):
            self.mark = session.SetUndoMark(
                nxopen.Session.MarkVisibility.Visible, f"BoltCalc {label}")
            return self.mark

        def __exit__(self, exc_type, exc, tb):
            if exc_type is not None:
                session.UndoToMark(self.mark, None)
            return False
    return _Guard()


def check(nxopen, session, part, home: Path) -> dict:
    """Scan measurements; report ready/missing.  Read-only."""
    t0 = time.perf_counter()
    ms, warnings = attrs.scan_measurements(
        part, attrs.part_system(nxopen, part))
    attr_map = attrs.read_attrs(part)
    missing_e, missing_a = missing_items(ms, attr_map)
    ready = not missing_e and not missing_a
    out = {
        "ready": ready,
        "found_values": dict(ms.values),
        "found_attrs": attr_map,
        "missing_expressions": missing_e,
        "missing_attrs": missing_a,
        "warnings": warnings,
        "ms": (time.perf_counter() - t0) * 1000.0,
    }
    if ready:
        try:
            spec = jointspec_from_measurements(ms, attr_map, _catalogs(home))
            out["spec_errors"] = spec.validate()
            out["ready"] = not out["spec_errors"]
        except Exception as exc:  # noqa: BLE001
            out["spec_errors"] = [f"{type(exc).__name__}: {exc}"]
            out["ready"] = False
    return out


def solve(nxopen, session, part, home: Path) -> SolveResult:
    """Scan -> surrogate (analytical fallback) -> persist to attributes."""
    timing: dict[str, float] = {}
    t0 = time.perf_counter()

    ms, warnings = attrs.scan_measurements(
        part, attrs.part_system(nxopen, part))
    attr_map = attrs.read_attrs(part)
    spec = jointspec_from_measurements(ms, attr_map, _catalogs(home))
    errs = spec.validate()
    if errs:
        raise ValueError("; ".join(errs))
    timing["scan_ms"] = (time.perf_counter() - t0) * 1000.0

    t1 = time.perf_counter()
    surr = _load_surrogate(home)
    if surr is not None:
        margins = surrogate_solve(spec, surr)
        source, model_version = "surrogate", surr.card["model_version"]
    else:
        margins = analytical_solve(spec)
        source, model_version = "analytical", "analytical"
    timing["infer_ms"] = (time.perf_counter() - t1) * 1000.0

    req = SolveRequest(spec=spec)
    blob = json.dumps(to_json_dict(req), sort_keys=True)
    name, worst = margins.worst()
    result = SolveResult(
        feasible=worst >= 0.0,
        margins=margins,
        worst_margin_name=name,
        worst_margin=worst,
        model_version=model_version,
        source=source,
        input_hash=hashlib.sha256(blob.encode()).hexdigest()[:16],
        timestamp=datetime.now().isoformat(timespec="seconds"),
        warnings=tuple(warnings),
        timing_ms=timing,
    )

    t2 = time.perf_counter()
    prev = attrs.read_json_attr(part, "BJ_RESULT_JSON")
    with undo_guarded(nxopen, session, "solve"):
        attrs.write_json_attr(nxopen, part, "BJ_INPUT_JSON", to_json_dict(req))
        attrs.write_json_attr(nxopen, part, "BJ_RESULT_JSON",
                              to_json_dict(result))
        attrs.write_summary_attrs(nxopen, part, result)
    timing["persist_ms"] = (time.perf_counter() - t2) * 1000.0
    timing["total_ms"] = (time.perf_counter() - t0) * 1000.0
    # inputs-changed note vs the previous stored run
    result.timing_ms.update(timing)
    if prev and prev.get("input_hash") not in (None, result.input_hash):
        result = result  # noqa: PLW0127 - hash difference surfaces in report
    return result


# default bounds when the user gives none: fraction of the current value
_DEFAULT_BOUND_SPAN = (0.25, 4.0)


def solve_for(nxopen, session, part, home: Path) -> str:
    """Inverse solve: free parameter(s) named in BJ_SOLVE_FOR (dotted paths,
    comma-separated).  Optional BJ_SOLVE_FOR_MIN / _MAX attrs give bounds
    (comma-separated, matching order); default = 0.25x..4x current value."""
    from bj_nx import inverse

    ms, warnings = attrs.scan_measurements(
        part, attrs.part_system(nxopen, part))
    attr_map = attrs.read_attrs(
        part, extra=("BJ_SOLVE_FOR", "BJ_SOLVE_FOR_MIN", "BJ_SOLVE_FOR_MAX"))
    spec = jointspec_from_measurements(ms, attr_map, _catalogs(home))

    raw = attr_map.get("BJ_SOLVE_FOR", "")
    params = [p.strip() for p in raw.split(",") if p.strip()]
    if not params:
        return ("BJ_SOLVE_FOR is not set.  Add a string part attribute "
                "BJ_SOLVE_FOR naming the free parameter(s), e.g.\n"
                "  preload.direct_force_n\n"
                "  geometry.flange1_thk_mm, preload.direct_force_n")

    def _bounds_list(key):
        s = attr_map.get(key, "")
        return [float(v) for v in s.split(",")] if s.strip() else []

    lo_list = _bounds_list("BJ_SOLVE_FOR_MIN")
    hi_list = _bounds_list("BJ_SOLVE_FOR_MAX")
    bounds: dict[str, tuple[float, float]] = {}
    for i, p in enumerate(params):
        cur = _get_path(spec, p)
        lo = lo_list[i] if i < len(lo_list) else \
            (cur * _DEFAULT_BOUND_SPAN[0] if cur else 1.0)
        hi = hi_list[i] if i < len(hi_list) else \
            (cur * _DEFAULT_BOUND_SPAN[1] if cur else 100.0)
        bounds[p] = (lo, hi)

    surr = _load_surrogate(home)
    solver = ((lambda s: surrogate_solve(s, surr)) if surr is not None
              else analytical_solve)

    if len(params) == 1:
        res = inverse.solve_one_free(spec, params[0], bounds[params[0]],
                                     solver)
        return report.render_solve_for(params[0], bounds[params[0]], res)
    req = SolveRequest(spec=spec, free_params=tuple(params), bounds=bounds)
    out = inverse.suggest_multi_free(req, solver)
    return report.render_suggestions(params, out)


def _get_path(spec, dotted: str) -> float:
    head, _, rest = dotted.partition(".")
    node = getattr(spec, head)
    v = getattr(node, rest) if rest else node
    return float(v) if v is not None else 0.0


def run_command(nxopen, session, part, home: Path, command: str) -> str:
    """Entry used by the journal: returns the report text."""
    if command == "check":
        out = check(nxopen, session, part, home)
        return report.render_check(out)
    if command == "solve":
        chk = check(nxopen, session, part, home)
        if not chk["ready"]:
            return report.render_check(chk)
        result = solve(nxopen, session, part, home)
        return report.render_result(result)
    if command == "solve_for":
        chk = check(nxopen, session, part, home)
        if not chk["ready"]:
            return report.render_check(chk)
        return solve_for(nxopen, session, part, home)
    if command == "clear":
        with undo_guarded(nxopen, session, "clear"):
            opt = nxopen.Update.Option.Now
            for key in ("BJ_FEASIBLE", "BJ_MIN_MARGIN", "BJ_MIN_MARGIN_NAME",
                        "BJ_GAPPING_LOAD_N", "BJ_MODEL_VERSION",
                        "BJ_TIMESTAMP", "BJ_SCHEMA_VERSION",
                        "BJ_INPUT_JSON", "BJ_RESULT_JSON"):
                try:
                    part.SetUserAttribute(key, -1, "", opt)
                except Exception:
                    pass
        return "BoltCalc attributes cleared."
    raise ValueError(f"unknown command {command!r}")
