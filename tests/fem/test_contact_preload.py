"""M3 verification: preload equilibrium, load factor, gapping onset.

These run the full nonlinear pipeline (contact + cut-plane preload + Newton)
on the standard 5/8-11 test joint.  Physics gates:

  * bolt tension after preload == requested preload      (exact mechanism)
  * clamp force across the joint interface == preload    (equilibrium, ~1%)
  * FEM load factor Phi within a factor-band of the VDI/Shigley estimate
  * gapping load within 25% of the analytical separation load built from
    the FEM's own Phi (definitional consistency check; the tight cross-tool
    gate happens against Simcenter in M4)
"""

import dataclasses

import numpy as np
import pytest

from boltcalc.analytical import margins, stiffness
from boltcalc.fem.solve_joint import fem_solve
from tests.unit.conftest import make_spec

PRELOAD = 11120.0  # N
EXTERNAL = 26000.0  # N — far past expected gapping


@pytest.fixture(scope="module")
def spec():
    base = make_spec()
    geo = dataclasses.replace(base.geometry, washer=None)
    loads = dataclasses.replace(base.loads, axial_force_n=EXTERNAL)
    return dataclasses.replace(base, geometry=geo, loads=loads)


@pytest.fixture(scope="module")
def result(spec):
    return fem_solve(spec, level=1, n_increments=8, preload_n=PRELOAD)


def test_converged(result):
    assert result.converged
    assert result.history, "service ramp produced no increments"


def test_preload_mechanism_exact(result):
    k = result.kpis
    assert k["bolt_tension_after_preload_n"] == pytest.approx(PRELOAD, rel=1e-6)


def test_preload_equilibrium_through_interface(result):
    # clamp force across flange1/flange2 must carry the full preload
    k = result.kpis
    assert k["clamp_force_after_preload_n"] == pytest.approx(PRELOAD, rel=0.02)


def test_load_factor_band(result, spec):
    """FEM secant Phi vs the frustum estimate.

    The frustum Phi assumes load introduced in the head/nut bearing planes
    (VDI n = 1).  The FEM introduces load at the plate OUTER faces, so the
    effective Phi is n * Phi_frustum with n ~ 0.1-0.5 (VDI load-introduction
    factor; cone-method estimates give C down to 0.004 for this joint).
    Gate: positive, below the n=1 frustum value, above 5% of it.
    The quantitative cross-check happens against Simcenter in M4."""
    phi_fem = result.kpis["phi_fem"]
    assert 0.0 < phi_fem < 0.6

    grip = spec.geometry.flange1_thk_mm + spec.geometry.flange2_thk_mm
    kb = stiffness.bolt_stiffness(146.0, spec.bolt_material.E_mpa, grip)
    km = stiffness.member_stiffness_shigley(
        spec.geometry.hole_dia_mm, 1.5 * spec.thread.d_nom_mm, grip,
        spec.flange1_material.E_mpa)
    phi_a = stiffness.joint_factor(kb, km)
    assert 0.05 * phi_a < phi_fem < 1.2 * phi_a


def test_bolt_load_monotone_and_bounded(result):
    hist = result.history
    n = [h["N_bolt_n"] for h in hist]
    assert all(b >= a - 1.0 for a, b in zip(n, n[1:])), "bolt load not monotone"
    # before gapping the bolt sees only Phi-share; after full gapping it
    # carries the whole external load
    assert n[0] >= PRELOAD * 0.99
    assert n[-1] <= EXTERNAL * 1.05
    assert n[-1] >= 0.95 * hist[-1]["F_ext_n"] or hist[-1]["clamp_n"] > 0


def test_gapping_load_vs_analytical(result):
    """Separation load from the FEM's own load factor:
    F_sep = P0 / (1 - Phi).  Definitional consistency within 25%."""
    k = result.kpis
    phi = k["phi_fem"]
    f_sep_analytical = margins.separation_load(PRELOAD, phi)
    f_gap = k["gapping_load_n"]
    assert np.isfinite(f_gap), "joint never gapped inside the ramp"
    assert f_gap == pytest.approx(f_sep_analytical, rel=0.25)


def test_clamp_drops_to_zero_after_gapping(result):
    hist = result.history
    gapped = [h for h in hist if h["F_ext_n"] > result.kpis["gapping_load_n"]]
    if gapped:
        assert gapped[-1]["clamp_n"] < 0.05 * PRELOAD


def test_solve_time_budget(result):
    # sampling budget: p50 <= 1.5 s at level 1 (generous 4 s gate for CI noise)
    assert result.wall_s < 4.0, f"solve took {result.wall_s:.2f}s"
