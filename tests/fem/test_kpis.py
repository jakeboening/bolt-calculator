"""Field KPIs: shank stresses, pressure stations, plate rotation."""

import dataclasses

import numpy as np
import pytest

from boltcalc.fem.solve_joint import fem_solve
from tests.unit.conftest import make_spec

PRELOAD = 11120.0
AT_MM2 = 145.8  # 5/8-11 UNC tensile area (0.226 in^2)


@pytest.fixture(scope="module")
def result():
    base = make_spec()
    geo = dataclasses.replace(base.geometry, washer=None)
    loads = dataclasses.replace(base.loads, axial_force_n=26000.0)
    spec = dataclasses.replace(base, geometry=geo, loads=loads)
    return fem_solve(spec, level=1, n_increments=8, preload_n=PRELOAD)


def test_preload_axial_stress_matches_f_over_a(result):
    k = result.kpis
    # shank modeled with radius sqrt(At/pi) => sigma = F/At
    assert k["sigma_axial_preload_mpa"] == pytest.approx(PRELOAD / AT_MM2,
                                                         rel=0.05)


def test_pressure_stations_shape_and_decay(result):
    k = result.kpis
    st = [k[f"p_station_{i}"] for i in range(8)]
    assert all(np.isfinite(v) and v >= 0 for v in st)
    # clamp concentrates near the hole: inner station > outer station
    assert st[0] > st[-1]
    # total is order preload / annulus area
    assert max(st) > 1.0


def test_final_stress_reflects_full_external_load(result):
    k = result.kpis
    # fully gapped at end: bolt carries the entire 26 kN
    assert k["sigma_axial_final_mpa"] == pytest.approx(26000.0 / AT_MM2,
                                                       rel=0.05)
    # prying bends the plates -> nonzero gradient signature
    assert k["sigma_gradient_final_mpa"] > 0.0


def test_rotation_finite_and_small(result):
    rot = result.kpis["flange1_rotation_rad"]
    assert np.isfinite(rot)
    assert abs(rot) < 0.05  # < ~3 degrees for a steel joint
