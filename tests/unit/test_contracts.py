"""Contracts: round-trip serialization, validation, and version migration."""

import dataclasses
import json
from pathlib import Path

import pytest

from boltcalc_contracts import (
    JointSpec, Margins, SolveRequest, SolveResult, from_json_dict,
    to_json_dict,
)
from boltcalc_contracts.serial import register_migration, _MIGRATIONS
from tests.unit.conftest import make_spec

GOLDEN = Path(__file__).resolve().parent.parent / "fixtures" / "golden_schemas"


def _margins(**over) -> Margins:
    base = dict(
        ms_ultimate=0.42, ms_yield=0.18, ms_separation=0.05, ms_slip=1.2,
        ms_thread_strip_ext=0.9, ms_thread_strip_int=0.6,
        gapping_load_n=15000.0, flange_rotation_deg=0.02,
        bolt_stress_mpa=410.0, bolt_bending_mpa=35.0,
        load_factor_phi=0.18, k_bolt_n_per_mm=5.1e5, k_member_n_per_mm=2.3e6,
        preload_min_n=9000.0, preload_max_n=13000.0,
    )
    base.update(over)
    return Margins(**base)


def test_jointspec_roundtrip(spec):
    blob = json.dumps(to_json_dict(spec))
    back = from_json_dict(JointSpec, json.loads(blob))
    assert back == spec


def test_solverequest_roundtrip(spec):
    req = SolveRequest(spec=spec, free_params=("preload.direct_force_n",),
                       bounds={"preload.direct_force_n": (1000.0, 30000.0)})
    back = from_json_dict(SolveRequest, json.loads(json.dumps(to_json_dict(req))))
    assert back == req
    assert back.bounds["preload.direct_force_n"] == (1000.0, 30000.0)


def test_solveresult_roundtrip(spec):
    m = _margins()
    res = SolveResult(
        feasible=True, margins=m, worst_margin_name=m.worst()[0],
        worst_margin=m.worst()[1], model_version="bj-mlp-0.0.1",
        source="surrogate", input_hash="ab12cd34ef56ab78",
        timestamp="2026-07-26T12:00:00",
        free_solutions=({"preload.direct_force_n": 12000.0},),
        timing_ms={"scan": 80.0, "infer": 12.0},
    )
    back = from_json_dict(SolveResult, json.loads(json.dumps(to_json_dict(res))))
    assert back == res


def test_margins_worst():
    m = _margins(ms_separation=-0.12)
    assert m.worst() == ("ms_separation", -0.12)


def test_validate_ok(spec):
    assert spec.validate() == []


def test_validate_catches_problems(spec):
    bad_geo = dataclasses.replace(spec.geometry, hole_dia_mm=10.0)  # < bolt dia
    bad = dataclasses.replace(spec, geometry=bad_geo, nut_material=None)
    errs = bad.validate()
    assert any("hole dia" in e for e in errs)
    assert any("nut_material" in e for e in errs)


def test_migration_applied(spec):
    """A v0 blob with a renamed field migrates before construction."""
    key = ("JointSpec", 0)
    assert key not in _MIGRATIONS

    def v0_to_v1(d):
        d = dict(d)
        d["loads"] = d.pop("load_set")
        d["format_version"] = 1
        return d

    register_migration("JointSpec", 0, v0_to_v1)
    try:
        blob = to_json_dict(spec)
        blob["load_set"] = blob.pop("loads")
        blob["format_version"] = 0
        back = from_json_dict(JointSpec, blob)
        assert back == spec
    finally:
        del _MIGRATIONS[key]


def test_migration_missing_path_raises(spec):
    blob = to_json_dict(spec)
    blob["format_version"] = -5
    with pytest.raises(ValueError, match="no migration path"):
        from_json_dict(JointSpec, blob)


def test_unknown_keys_ignored(spec):
    """Forward compatibility: newer writers may add fields; readers skip them."""
    blob = to_json_dict(spec)
    blob["added_in_v99"] = 123
    assert from_json_dict(JointSpec, blob) == spec


def test_golden_jointspec(spec):
    """Wire format is pinned: changing it requires regenerating the golden
    file, which is a reviewable act."""
    path = GOLDEN / "jointspec_v1.json"
    current = json.dumps(to_json_dict(spec), indent=2, sort_keys=True)
    if not path.exists():  # first run generates; committed thereafter
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(current, encoding="utf-8")
    assert json.loads(path.read_text(encoding="utf-8")) == json.loads(current)
    assert from_json_dict(JointSpec, json.loads(path.read_text(encoding="utf-8"))) == spec
