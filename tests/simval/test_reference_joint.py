"""M4 gate: boltcalc FEM vs Simcenter Nastran on the reference joint.

Runs BOTH solvers on the identical mesh (5/8-11 UNC, A286 into 304, no
washer) and gates the cross-tool agreement:

  * bolt-tension curve pointwise within 2% of preload scale
  * gapping load within 10%
  * secant load factor within 25% (definitions differ slightly; the curve
    agreement is the load-bearing check)

Marked `simval`: needs this machine's Simcenter Nastran + licenses.
First measured run (2026-07-26): tension deltas 0.2% / 0.05% at matched
loads; both solvers put full load transfer at ~13.0 kN.
"""

import dataclasses
from pathlib import Path

import numpy as np
import pytest

from boltcalc.fem.model import build_single_bolt
from boltcalc.fem.solve_joint import fem_solve
from boltcalc.simval.run import simval_solve
from tests.unit.conftest import make_spec

pytestmark = pytest.mark.simval

PRELOAD = 11120.0
EXTERNAL = 26000.0


@pytest.fixture(scope="module")
def spec():
    base = make_spec()
    geo = dataclasses.replace(base.geometry, washer=None)
    loads = dataclasses.replace(base.loads, axial_force_n=EXTERNAL)
    return dataclasses.replace(base, geometry=geo, loads=loads)


@pytest.fixture(scope="module")
def both(spec, tmp_path_factory):
    ours = fem_solve(spec, level=1, n_increments=8, preload_n=PRELOAD)
    _, jm = build_single_bolt(spec, level=1, contact=True, preload_cut=False)
    theirs = simval_solve(spec, jm, preload_n=PRELOAD, external_n=EXTERNAL,
                          workdir=tmp_path_factory.mktemp("simval"),
                          n_service=8)
    return ours, theirs


def test_both_solved(both):
    ours, theirs = both
    assert ours.converged
    assert np.isfinite(theirs.bolt_tension_n).all()


def test_preload_matches(both):
    ours, theirs = both
    assert theirs.bolt_tension_n[0] == pytest.approx(PRELOAD, rel=0.01)
    assert ours.kpis["bolt_tension_after_preload_n"] == pytest.approx(
        PRELOAD, rel=1e-6)


def test_bolt_tension_curve_agrees(both):
    ours, theirs = both
    fs = np.array([h["F_ext_n"] for h in ours.history])
    ns = np.array([h["N_bolt_n"] for h in ours.history])
    for f_ext, n_theirs in zip(theirs.external_n[1:],
                               theirs.bolt_tension_n[1:]):
        n_ours = float(np.interp(f_ext, fs, ns))
        assert n_theirs == pytest.approx(n_ours, abs=0.02 * PRELOAD), \
            f"at F={f_ext:.0f}: simcenter {n_theirs:.0f} vs ours {n_ours:.0f}"


def test_gapping_agrees(both):
    ours, theirs = both
    assert theirs.gapping_load_n == pytest.approx(
        ours.kpis["gapping_load_n"], rel=0.10)


def test_phi_same_ballpark(both):
    """Secant load factors compared at the SAME evaluation point (half our
    gapping load) — raw phi_secant fields use different first-step spans."""
    ours, theirs = both
    f_half = 0.5 * ours.kpis["gapping_load_n"]
    n_half = float(np.interp(f_half, theirs.external_n,
                             theirs.bolt_tension_n))
    phi_theirs = (n_half - theirs.bolt_tension_n[0]) / f_half
    assert phi_theirs == pytest.approx(ours.kpis["phi_fem"], rel=0.25)
