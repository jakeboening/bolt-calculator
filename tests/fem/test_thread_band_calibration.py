"""Thread-band calibration gate: FEM bolt compliance vs VDI 2230 delta_S.

With quasi-rigid members, the preload cut opening per unit force IS the
bolt-assembly compliance (head + shank + engaged thread + nut).  The
reduced-modulus thread band (model.THREAD_BAND_E_FACTOR) was calibrated so
this matches the VDI delta_S estimate; the gate pins the agreement to 10%
so mesh or model drift is caught.
"""

import dataclasses
import math

import numpy as np
import pytest

from boltcalc.fem import contact as ct
from boltcalc.fem import kernel, mesh_blocks
from boltcalc.fem.kernel import FemContext
from boltcalc.fem.model import build_single_bolt
from boltcalc.fem.newton import NonlinearProblem, solve_equilibrium
from boltcalc.fem.preload_fem import build_reduction
from tests.unit.conftest import make_spec

pytestmark = pytest.mark.slow


def test_bolt_compliance_matches_vdi():
    base = make_spec()
    geo = dataclasses.replace(base.geometry, washer=None)
    rigid = dataclasses.replace(base.flange1_material, E_mpa=2.0e8)
    spec = dataclasses.replace(base, geometry=geo, flange1_material=rigid,
                               flange2_material=rigid)

    F = 11120.0
    model, jm = build_single_bolt(spec, level=2, contact=True,
                                  preload_cut=True)
    ctx = FemContext(model)
    red = build_reduction(ctx, jm)
    K_red = red.reduce_matrix(kernel.assemble_stiffness(ctx))
    eps_n, eps_t = ct.default_penalties(2.0e5, jm.params.d_nom_mm / 16)
    states = [ct.ContactState(surface=s, eps_n=eps_n, eps_t=eps_t, mu=0.0)
              for s in jm.contact.values()]
    D_full = np.concatenate([ctx.dofs_on(mesh_blocks.AXIS, 0),
                             ctx.dofs_on(mesh_blocks.FLANGE2_BOTTOM, 1)])
    prob = NonlinearProblem.create(ctx, K_red, red, states,
                                   red.reduce_dofs(D_full))
    f = np.zeros(red.n_red)
    f[red.g_index] = F / (2.0 * np.pi)
    res = solve_equilibrium(prob, np.zeros(red.n_red), f)
    delta_fem = res.x_red[red.g_index] / F

    d = spec.thread.d_nom_mm
    E_b = spec.bolt_material.E_mpa
    At = 145.8
    A_nom = math.pi / 4.0 * d * d
    A_d3 = math.pi / 4.0 * 13.0 ** 2         # 5/8-11 ext minor dia ~13.0 mm
    grip = spec.geometry.flange1_thk_mm + spec.geometry.flange2_thk_mm
    delta_vdi = (0.4 * d / (E_b * A_nom) + grip / (E_b * At)
                 + 0.5 * d / (E_b * A_d3) + 0.4 * d / (E_b * A_nom))

    assert delta_fem == pytest.approx(delta_vdi, rel=0.10)
