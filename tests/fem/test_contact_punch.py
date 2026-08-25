"""Contact verification: two stacked annular cylinders in uniform compression.

Exact solution: uniform sigma_zz = -p through both blocks, contact pressure
equal to the applied pressure at every pair, zero shear, free lateral
contraction.  Exercises ContactSurface/evaluate/al_update/Newton without the
preload cut (identity reduction).
"""

import numpy as np
import pytest

from boltcalc.fem import contact as ct
from boltcalc.fem import kernel
from boltcalc.fem.kernel import AxisymModel, FemContext, lame_from_e_nu
from boltcalc.fem.mesh_blocks import ContactSurface
from boltcalc.fem.newton import NonlinearProblem, solve_equilibrium
from boltcalc.fem.preload_fem import identity_reduction
from tests.fem.meshes import annulus_grid

E, NU, P = 200000.0, 0.3, 30.0
R0, R1 = 5.0, 15.0


def _stacked_model():
    """Two annulus grids sharing an interface plane at z=4 (distinct nodes)."""
    lower = annulus_grid(R0, R1, 0.0, 4.0, nr=8, nz=3, E=E, nu=NU)
    upper = annulus_grid(R0, R1, 4.0, 8.0, nr=8, nz=3, E=E, nu=NU)
    off = lower.points.shape[0]

    points = np.vstack([lower.points, upper.points])
    cells = np.vstack([lower.cells, upper.cells + off])
    cell_mat = np.concatenate([np.ones(len(lower.cells), dtype=np.int64),
                               2 * np.ones(len(upper.cells), dtype=np.int64)])
    model = AxisymModel(
        points=points, cells=cells, cell_mat=cell_mat,
        lame={1: lame_from_e_nu(E, NU), 2: lame_from_e_nu(E, NU)},
        boundaries={
            "BOTTOM": lower.boundaries["BOTTOM"],
            "TOP": upper.boundaries["TOP"] + off,
        },
    )

    # contact pairs: matched r stations along z=4
    lo_nodes = np.unique(lower.boundaries["TOP"].ravel())
    up_nodes = np.unique(upper.boundaries["BOTTOM"].ravel()) + off
    lo_nodes = lo_nodes[np.argsort(points[lo_nodes, 0])]
    up_nodes = up_nodes[np.argsort(points[up_nodes, 0])]
    r = points[lo_nodes, 0]
    assert np.allclose(r, points[up_nodes, 0])
    from boltcalc.fem.mesh_blocks import tributary_areas
    surf = ContactSurface(name="IF", upper=up_nodes, lower=lo_nodes,
                          r=r, area=tributary_areas(r), z_plane=4.0)
    return model, surf


@pytest.fixture(scope="module")
def solved():
    model, surf = _stacked_model()
    ctx = FemContext(model)
    red = identity_reduction(ctx.n_dof)
    K = kernel.assemble_stiffness(ctx)
    eps_n, eps_t = ct.default_penalties(E, 1.0)
    states = [ct.ContactState(surface=surf, eps_n=eps_n, eps_t=eps_t, mu=0.0)]
    D = red.reduce_dofs(ctx.dofs_on("BOTTOM", 1))
    prob = NonlinearProblem.create(ctx, red.reduce_matrix(K), red, states, D)
    f = red.reduce_vector(kernel.pressure_vector(ctx, "TOP", P))
    res = solve_equilibrium(prob, np.zeros(red.n_red), f)
    return ctx, prob, states, res


def test_uniform_contact_pressure(solved):
    ctx, prob, states, res = solved
    p_n = res.pressures["IF"]
    assert p_n == pytest.approx(np.full_like(p_n, P), rel=1e-6)


def test_no_meaningful_penetration(solved):
    ctx, prob, states, res = solved
    x_full = prob.red.expand(res.x_red)
    gap = x_full[prob.uz_up[0]] - x_full[prob.uz_lo[0]]
    assert np.abs(np.minimum(gap, 0.0)).max() < 1e-6


def test_total_force_balance(solved):
    ctx, prob, states, res = solved
    total = 2.0 * np.pi * float(np.sum(res.pressures["IF"] * states[0].surface.area))
    exact = P * np.pi * (R1 ** 2 - R0 ** 2)
    assert total == pytest.approx(exact, rel=1e-9)


def test_uniform_axial_stress_both_blocks(solved):
    ctx, prob, states, res = solved
    x_full = prob.red.expand(res.x_red)
    es = kernel.element_stress(ctx, x_full)
    assert es["s_zz"] == pytest.approx(np.full_like(es["s_zz"], -P), rel=1e-6)
    assert np.abs(es["s_rr"]).max() < P * 1e-6
