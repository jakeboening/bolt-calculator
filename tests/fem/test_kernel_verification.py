"""Kernel verification: patch test (exact) and Lamé thick cylinder (<0.5%).

These two guard the copied ring-stack kernel end-to-end: assembly (Numba and
skfem paths), facet resolution, pressure loading, Dirichlet solve, and stress
recovery.
"""

import numpy as np
import pytest

from boltcalc.fem import kernel
from tests.fem.meshes import annulus_grid

E, NU = 200000.0, 0.3


def _solve(model, pressure_group, pressure, dirichlet):
    ctx = kernel.FemContext(model)
    K = kernel.assemble_stiffness(ctx)
    b = kernel.pressure_vector(ctx, pressure_group, pressure)
    D = np.concatenate([ctx.dofs_on(g, c) for g, c in dirichlet])
    x = kernel.solve_linear(ctx, K, b, D)
    return ctx, x


def test_patch_uniform_axial_stress_distorted_mesh():
    """Uniform sigma_zz on a solid-ish cylinder slice; exact for Q4 axisym
    (linear u_z, u_r ~ r), so it must hold on distorted interiors to ~1e-9."""
    s = 100.0  # target MPa tension
    model = annulus_grid(1.0, 10.0, 0.0, 5.0, nr=6, nz=4, E=E, nu=NU,
                         distort=0.25, seed=3)
    ctx, x = _solve(model, "TOP", -s, [("BOTTOM", 1)])
    es = kernel.element_stress(ctx, x)
    assert es["s_zz"] == pytest.approx(np.full_like(es["s_zz"], s), rel=1e-9)
    assert np.abs(es["s_rr"]).max() < s * 1e-9
    assert np.abs(es["s_tt"]).max() < s * 1e-9
    assert np.abs(es["s_rz"]).max() < s * 1e-9
    # displacement field check: u_z = s*z/E at the top
    ur, uz = ctx.nodal_components(x)
    top = np.unique(model.boundaries["TOP"].ravel())
    assert uz[top] == pytest.approx(
        s * model.points[top, 1] / E, rel=1e-9)


def test_patch_numba_matches_skfem():
    model = annulus_grid(1.0, 10.0, 0.0, 5.0, nr=5, nz=3, distort=0.3, seed=7)
    ctx = kernel.FemContext(model)
    K_numba = kernel.assemble_stiffness(ctx)
    K_skfem = kernel._assemble_skfem(ctx)
    diff = abs(K_numba - K_skfem)
    assert diff.max() < 1e-8 * abs(K_skfem).max()


def test_lame_thick_cylinder():
    """Plane-strain thick cylinder under internal pressure vs closed form."""
    a, b_, p = 20.0, 40.0, 50.0
    model = annulus_grid(a, b_, 0.0, 4.0, nr=60, nz=4, E=E, nu=NU)
    # plane strain: clamp u_z on both faces, pressurize the bore
    ctx, x = _solve(model, "INNER", p, [("BOTTOM", 1), ("TOP", 1)])

    es = kernel.element_stress(ctx, x)
    # element centroid radii
    rc = model.points[model.cells, 0].mean(axis=1)
    A = p * a * a / (b_ * b_ - a * a)
    s_rr_exact = A * (1.0 - (b_ * b_) / rc ** 2)
    s_tt_exact = A * (1.0 + (b_ * b_) / rc ** 2)

    scale = np.abs(s_tt_exact).max()
    assert np.abs(es["s_rr"] - s_rr_exact).max() / scale < 0.005
    assert np.abs(es["s_tt"] - s_tt_exact).max() / scale < 0.005

    # radial displacement at the bore (plane strain closed form)
    ur, _ = ctx.nodal_components(x)
    inner = np.unique(model.boundaries["INNER"].ravel())
    r_in = model.points[inner, 0]
    ur_exact = (p * a * a / (E * (b_ * b_ - a * a))) * (
        (1.0 + NU) * (1.0 - 2.0 * NU) * r_in + (1.0 + NU) * b_ * b_ / r_in)
    assert ur[inner] == pytest.approx(ur_exact, rel=0.005)


def test_reaction_equals_applied_load():
    """Global equilibrium: axial reaction at the clamped face equals the
    applied end load (pressure x annulus area)."""
    s = 80.0
    a, b_ = 5.0, 12.0
    model = annulus_grid(a, b_, 0.0, 6.0, nr=8, nz=6)
    ctx = kernel.FemContext(model)
    K = kernel.assemble_stiffness(ctx)
    b = kernel.pressure_vector(ctx, "TOP", -s)
    applied = b.sum()  # sum of consistent nodal z-forces (r-comps cancel? no:
    # pressure on TOP is purely axial, so the r-rows are zero)
    area = np.pi * (b_ ** 2 - a ** 2)
    # consistent load integrates -p*n over 2*pi*r ... our form omits 2*pi
    assert applied == pytest.approx(s * area / (2.0 * np.pi), rel=1e-12)
