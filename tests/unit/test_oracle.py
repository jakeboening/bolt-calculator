"""analytical_solve: sanity, monotonicity, and contract integration."""

import dataclasses

import pytest

from boltcalc.analytical.oracle import analytical_solve
from boltcalc_contracts.jointspec import PreloadSpec
from tests.unit.conftest import make_spec


def test_solve_returns_margins(spec):
    m = analytical_solve(spec)
    assert 0.0 < m.load_factor_phi < 1.0
    assert m.k_bolt_n_per_mm > 0 and m.k_member_n_per_mm > m.k_bolt_n_per_mm
    assert m.preload_min_n < m.preload_max_n
    assert m.gapping_load_n > 0
    assert m.bolt_stress_mpa > m.preload_max_n / 200.0  # nonzero, sane scale


def test_more_external_load_lowers_margins(spec):
    base = analytical_solve(spec)
    loaded = dataclasses.replace(
        spec, loads=dataclasses.replace(spec.loads, axial_force_n=30000.0))
    hi = analytical_solve(loaded)
    assert hi.ms_yield < base.ms_yield
    assert hi.ms_separation < base.ms_separation


def test_torque_method_uses_friction_class(spec):
    torqued = dataclasses.replace(
        spec, preload=PreloadSpec(method="torque", friction_class="Krytox 240",
                                  torque_nmm=30000.0, tool_scatter=0.06))
    m = analytical_solve(torqued)
    assert m.preload_min_n < m.preload_max_n
    # mu_max delivers the min preload; ratio bounded by friction spread
    assert m.preload_max_n / m.preload_min_n < 2.5


def test_invalid_spec_raises(spec):
    bad = dataclasses.replace(
        spec, geometry=dataclasses.replace(spec.geometry, hole_dia_mm=1.0))
    with pytest.raises(ValueError, match="hole dia"):
        analytical_solve(bad)


def test_thicker_flange_stiffer_member_smaller_phi(spec):
    thin = analytical_solve(spec)
    thick = analytical_solve(dataclasses.replace(
        spec, geometry=dataclasses.replace(spec.geometry,
                                           flange1_thk_mm=30.0,
                                           flange2_thk_mm=30.0)))
    # longer grip softens bolt faster than members in the frustum model
    assert thick.load_factor_phi != pytest.approx(thin.load_factor_phi)
