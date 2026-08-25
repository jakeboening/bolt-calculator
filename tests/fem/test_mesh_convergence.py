"""Mesh convergence: governing KPIs stable from level 1 to level 2.

Gapping and Phi are integral quantities and converge fast; edge pressures
are singular-ish and deliberately NOT gated (ring-stack lesson: corner KPIs
are not mesh-convergent).
"""

import dataclasses

import pytest

from boltcalc.fem.solve_joint import fem_solve
from tests.unit.conftest import make_spec

pytestmark = pytest.mark.slow

PRELOAD = 11120.0


@pytest.fixture(scope="module")
def results():
    base = make_spec()
    geo = dataclasses.replace(base.geometry, washer=None)
    loads = dataclasses.replace(base.loads, axial_force_n=26000.0)
    spec = dataclasses.replace(base, geometry=geo, loads=loads)
    return {lvl: fem_solve(spec, level=lvl, n_increments=16,
                           preload_n=PRELOAD) for lvl in (1, 2)}


def test_both_levels_converged(results):
    assert results[1].converged and results[2].converged


def test_phi_stable(results):
    p1 = results[1].kpis["phi_fem"]
    p2 = results[2].kpis["phi_fem"]
    assert p2 != 0
    assert abs(p1 - p2) / abs(p2) < 0.15


def test_gapping_stable(results):
    g1 = results[1].kpis["gapping_load_n"]
    g2 = results[2].kpis["gapping_load_n"]
    assert g1 == pytest.approx(g2, rel=0.10)


def test_axial_stress_stable(results):
    s1 = results[1].kpis["sigma_axial_final_mpa"]
    s2 = results[2].kpis["sigma_axial_final_mpa"]
    assert s1 == pytest.approx(s2, rel=0.05)
