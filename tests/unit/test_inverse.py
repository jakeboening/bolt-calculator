"""Inverse solvers exercised against the analytical oracle (NN-free)."""

import pytest

from boltcalc.analytical.oracle import analytical_solve
from boltcalc.surrogate import inverse
from boltcalc_contracts.solve import SolveRequest
from tests.unit.conftest import make_spec


def test_set_path_immutable(spec):
    s2 = inverse.set_path(spec, "geometry.flange1_thk_mm", 20.0)
    assert s2.geometry.flange1_thk_mm == 20.0
    assert spec.geometry.flange1_thk_mm == 12.0
    s3 = inverse.set_path(spec, "preload.direct_force_n", 9000.0)
    assert s3.preload.direct_force_n == 9000.0


def test_solve_one_free_preload(spec):
    """Free preload: too little separates, too much yields — the oracle
    must find a feasible band inside generous bounds."""
    res = inverse.solve_one_free(
        spec, "preload.direct_force_n", (2000.0, 60000.0), analytical_solve)
    assert res["value"] is not None
    lo, hi = res["feasible_range"]
    assert 2000.0 <= lo < hi <= 60000.0
    m = analytical_solve(inverse.set_path(spec, "preload.direct_force_n",
                                          res["value"]))
    assert m.worst()[1] >= 0.0
    # just outside the band must be infeasible (when interior)
    if lo > 2100.0:
        m_bad = analytical_solve(inverse.set_path(
            spec, "preload.direct_force_n", lo * 0.9))
        assert m_bad.worst()[1] < 0.0


def test_solve_one_free_reports_infeasible(spec):
    import dataclasses

    heavy = dataclasses.replace(
        spec, loads=dataclasses.replace(spec.loads, axial_force_n=500000.0))
    res = inverse.solve_one_free(
        heavy, "preload.direct_force_n", (2000.0, 60000.0), analytical_solve)
    assert res["value"] is None
    assert "least_infeasible" in res


def test_suggest_multi_free(spec):
    req = SolveRequest(
        spec=spec,
        free_params=("preload.direct_force_n", "geometry.flange1_thk_mm"),
        bounds={"preload.direct_force_n": (5000.0, 40000.0),
                "geometry.flange1_thk_mm": (6.0, 30.0)},
        n_suggestions=4)
    out = inverse.suggest_multi_free(req, analytical_solve, n_lhs=128)
    assert len(out) >= 3
    assert all(o["feasible"] for o in out)
    # diversity: suggestions are not clustered at one point
    vals = [o["params"]["geometry.flange1_thk_mm"] for o in out]
    assert max(vals) - min(vals) > 1.0
