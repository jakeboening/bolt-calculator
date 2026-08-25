"""Full journal lifecycle against the adversarial NXOpen stub (subprocess,
real boltcalc_journal.py, real bootstrap) — no NX license needed."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.nx

REPO = Path(__file__).resolve().parent.parent.parent
STUBS = Path(__file__).resolve().parent / "stubs"
JOURNAL = REPO / "nx" / "boltcalc_journal.py"

GOOD_PART = {
    # mm part: base length mm, base force MILLI-newton (measured on NX 2412)
    "part_units": "mm",
    "expressions": [
        {"name": "bj_flange_od", "base_value": 60.0},
        {"name": "bj_flange1_thk", "base_value": 12.0},
        {"name": "bj_flange2_thk", "base_value": 10.0},
        {"name": "bj_hole_dia", "base_value": 17.0},
        {"name": "bj_load_axial", "base_value": 11071.0e3},      # mN!
        {"name": "bj_preload_force", "base_value": 11120.0e3},   # mN!
        # unknown bj_* expression: must warn, not fail
        {"name": "bj_totally_unknown", "base_value": 1.0},
    ],
    "attributes": {
        "BJ_JOINT_TYPE": "single_bolt",
        "BJ_THREAD": "5/8-11 UNC",
        "BJ_BOLT_MATERIAL": "Stainless Steel, A286",
        "BJ_FLANGE1_MATERIAL": "Stainless Steel, 304",
        "BJ_FLANGE2_MATERIAL": "Stainless Steel, 304",
        "BJ_NUT_MATERIAL": "Stainless Steel, 304",
        "BJ_FRICTION_CLASS": "Krytox 240",
        "BJ_PRELOAD_METHOD": "direct",
        "BJ_TAPPED": "0",
    },
}


def run_journal(tmp: Path, part_spec: dict, command: str
                ) -> tuple[str, dict | None]:
    part_json = tmp / "part.json"
    state_out = tmp / "state.json"
    part_json.write_text(json.dumps(part_spec))
    env = dict(os.environ)
    env["PYTHONPATH"] = str(STUBS)
    env["BOLTCALC_HOME"] = str(REPO)
    env["STUB_PART_JSON"] = str(part_json)
    env["STUB_STATE_OUT"] = str(state_out)
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(
        [sys.executable, str(JOURNAL), "fake_part.prt", command],
        capture_output=True, text=True, env=env, timeout=120,
        encoding="utf-8")
    assert proc.returncode == 0, proc.stderr
    state = (json.loads(state_out.read_text())
             if state_out.exists() else None)
    return proc.stdout, state


def test_solve_happy_path(tmp_path):
    out, state = run_journal(tmp_path, GOOD_PART, "solve")
    assert "BOLTED JOINT - RESULT" in out
    assert "FEASIBLE" in out
    assert "bj_totally_unknown" in out          # warned, not fatal
    attrs = state["attributes"]
    if (REPO / "models" / "current" / "weights.json").exists():
        assert attrs["BJ_MODEL_VERSION"].startswith("bj-mlp")  # surrogate path
    else:
        assert attrs["BJ_MODEL_VERSION"] == "analytical"       # fallback path
    assert attrs["BJ_SCHEMA_VERSION"] == 1
    result = json.loads(attrs["BJ_RESULT_JSON"])
    assert result["format_version"] == 1
    assert result["margins"]["load_factor_phi"] > 0
    inp = json.loads(attrs["BJ_INPUT_JSON"])
    assert abs(inp["spec"]["geometry"]["flange_od_mm"] - 60.0) < 1e-3
    # the mN base values must have converted to real newtons
    assert abs(inp["spec"]["preload"]["direct_force_n"] - 11120.0) < 1e-3


def test_inch_part_converts(tmp_path):
    spec = json.loads(json.dumps(GOOD_PART))
    spec["part_units"] = "inch"
    conv = {"bj_flange_od": 60.0 / 25.4, "bj_flange1_thk": 12.0 / 25.4,
            "bj_flange2_thk": 10.0 / 25.4, "bj_hole_dia": 17.0 / 25.4,
            "bj_load_axial": 11071.0 / 4.4482216152605,
            "bj_preload_force": 11120.0 / 4.4482216152605,
            "bj_totally_unknown": 1.0}
    for e in spec["expressions"]:
        e["base_value"] = conv[e["name"]]
    out, state = run_journal(tmp_path, spec, "solve")
    assert "FEASIBLE" in out
    inp = json.loads(state["attributes"]["BJ_INPUT_JSON"])
    assert abs(inp["spec"]["geometry"]["flange_od_mm"] - 60.0) < 1e-3
    assert abs(inp["spec"]["preload"]["direct_force_n"] - 11120.0) < 1e-2


def test_check_reports_missing(tmp_path):
    spec = json.loads(json.dumps(GOOD_PART))
    spec["expressions"] = [e for e in spec["expressions"]
                           if e["name"] != "bj_hole_dia"]
    del spec["attributes"]["BJ_THREAD"]
    out, state = run_journal(tmp_path, spec, "check")
    assert "MEASUREMENT CHECK" in out
    assert "bj_hole_dia" in out
    assert "BJ_THREAD" in out
    assert "Tools" in out and "Expression" in out   # actionable guidance
    # check writes nothing
    assert not state or "BJ_RESULT_JSON" not in state["attributes"]


def test_solve_blocked_when_not_ready(tmp_path):
    spec = json.loads(json.dumps(GOOD_PART))
    spec["expressions"] = spec["expressions"][:2]
    out, state = run_journal(tmp_path, spec, "solve")
    assert "MEASUREMENT CHECK" in out          # got guidance, not a solve
    assert "BJ_RESULT_JSON" not in (state or {"attributes": {}})["attributes"]


def test_clear(tmp_path):
    spec = json.loads(json.dumps(GOOD_PART))
    spec["attributes"]["BJ_RESULT_JSON"] = '{"old": true}'
    spec["attributes"]["BJ_FEASIBLE"] = "true"
    out, state = run_journal(tmp_path, spec, "clear")
    assert "cleared" in out.lower()
    assert state["attributes"]["BJ_RESULT_JSON"] == ""


def test_invalid_inputs_roll_back(tmp_path):
    spec = json.loads(json.dumps(GOOD_PART))
    for e in spec["expressions"]:
        if e["name"] == "bj_hole_dia":
            e["base_value"] = 5.0   # smaller than the bolt: validate() fails
    out, state = run_journal(tmp_path, spec, "solve")
    assert "failed" in out.lower() or "problems" in out.lower()
    assert "BJ_RESULT_JSON" not in (state or {"attributes": {}})["attributes"]


def test_solve_for_free_preload(tmp_path):
    spec = json.loads(json.dumps(GOOD_PART))
    spec["attributes"]["BJ_SOLVE_FOR"] = "preload.direct_force_n"
    spec["attributes"]["BJ_SOLVE_FOR_MIN"] = "2000"
    spec["attributes"]["BJ_SOLVE_FOR_MAX"] = "60000"
    out, _ = run_journal(tmp_path, spec, "solve_for")
    assert "SOLVE FOR PRELOAD.DIRECT_FORCE_N" in out
    assert ("FEASIBLE for" in out) or ("NO FEASIBLE VALUE" in out)
