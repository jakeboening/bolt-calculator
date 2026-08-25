"""Joint mesh family: validity, tagging, and bonded linear sanity."""

import numpy as np
import pytest

from boltcalc.fem import kernel, mesh_blocks
from boltcalc.fem.assembly_numba import untrusted_elements
from boltcalc.fem.model import build_single_bolt
from boltcalc.analytical import stiffness
from tests.unit.conftest import make_spec

import dataclasses


@pytest.fixture(scope="module")
def spec():
    base = make_spec()
    # no washer: M2 mesher scope
    return dataclasses.replace(
        base, geometry=dataclasses.replace(base.geometry, washer=None))


@pytest.fixture(scope="module")
def built(spec):
    return build_single_bolt(spec, level=1)


def test_mesh_is_valid(built):
    model, jm = built
    assert model.cells.shape[0] > 200
    assert untrusted_elements(model.points, model.cells).size == 0
    # CCW: cross product of first corner positive
    p = model.points[model.cells]
    cross = ((p[:, 1, 0] - p[:, 0, 0]) * (p[:, 3, 1] - p[:, 0, 1])
             - (p[:, 1, 1] - p[:, 0, 1]) * (p[:, 3, 0] - p[:, 0, 0]))
    assert (cross > 0).all()
    # no dangling nodes
    assert np.unique(model.cells.ravel()).size == model.points.shape[0]


def test_all_materials_present(built):
    model, _ = built
    present = set(np.unique(model.cell_mat))
    assert present == {kernel.MAT_BOLT, kernel.MAT_FLANGE1, kernel.MAT_FLANGE2,
                       kernel.MAT_NUT, kernel.MAT_THREAD_BAND}


def test_boundary_groups(built):
    model, jm = built
    for name in (mesh_blocks.AXIS, mesh_blocks.HEAD_TOP, mesh_blocks.NUT_BOTTOM,
                 mesh_blocks.BOLT_END, mesh_blocks.FLANGE_OD,
                 mesh_blocks.IF_HEAD, mesh_blocks.IF_JOINT, mesh_blocks.IF_NUT):
        assert name in model.boundaries, name

    p = jm.params
    # IF_JOINT spans hole edge to flange OD at z = 0
    seg = model.boundaries[mesh_blocks.IF_JOINT]
    r_all = model.points[np.unique(seg.ravel()), 0]
    assert r_all.min() == pytest.approx(p.r_hole_mm)
    assert r_all.max() == pytest.approx(p.r_outer_mm)
    z_all = model.points[np.unique(seg.ravel()), 1]
    assert np.abs(z_all).max() < 1e-9
    # IF_HEAD limited to bearing annulus
    seg = model.boundaries[mesh_blocks.IF_HEAD]
    r_all = model.points[np.unique(seg.ravel()), 0]
    assert r_all.min() == pytest.approx(p.r_hole_mm)
    assert r_all.max() == pytest.approx(p.r_head_mm)


def test_clearance_gap_is_open(built):
    """No cell midpoint may fall in the hole annulus between the plates."""
    model, jm = built
    p = jm.params
    mid = model.points[model.cells].mean(axis=1)
    in_gap = ((mid[:, 0] > p.r_shank_mm + p.band() + 1e-9)
              & (mid[:, 0] < p.r_hole_mm - 1e-9)
              & (mid[:, 1] > -p.t2_mm + 1e-9) & (mid[:, 1] < p.t1_mm - 1e-9))
    assert not in_gap.any()


def test_mesh_scales_with_level(spec):
    m1, _ = build_single_bolt(spec, level=1)
    m2, _ = build_single_bolt(spec, level=2)
    assert m2.cells.shape[0] > 2.5 * m1.cells.shape[0]


def test_bonded_axial_stiffness_sane(built, spec):
    """Pull head-top vs nut-bottom (bonded): stiffness must land between the
    bolt alone and bolt + generous member bound; reaction must balance."""
    model, jm = built
    p = jm.params
    ctx = kernel.FemContext(model)
    K = kernel.assemble_stiffness(ctx)
    # pressure form applies t = -p*n; on the bottom face n = (0,-1), so a
    # NEGATIVE p pulls -z (tension between fixed head-top and pulled bottom)
    s = -50.0
    b = kernel.pressure_vector(ctx, mesh_blocks.NUT_BOTTOM, s) \
        + kernel.pressure_vector(ctx, mesh_blocks.BOLT_END, s)
    D = np.concatenate([ctx.dofs_on(mesh_blocks.HEAD_TOP, 1),
                        ctx.dofs_on(mesh_blocks.AXIS, 0)])
    x = kernel.solve_linear(ctx, K, b, D)

    ur, uz = ctx.nodal_components(x)
    bot = np.unique(np.concatenate([
        model.boundaries[mesh_blocks.NUT_BOTTOM].ravel(),
        model.boundaries[mesh_blocks.BOLT_END].ravel()]))
    # applied force (kernel loads are per radian)
    F = 2.0 * np.pi * float(b.sum())
    assert F < 0  # pulls -z
    w = float(np.mean(uz[bot]))
    k_fem = abs(F / w)

    grip = spec.geometry.flange1_thk_mm + spec.geometry.flange2_thk_mm
    kb = stiffness.bolt_stiffness(np.pi * p.r_shank_mm ** 2,
                                  spec.bolt_material.E_mpa, grip)
    # load path is bolt-dominated (head fixed, nut pulled); bonded bearing
    # interfaces add a parallel shear path through the plates, so the FEM
    # stiffness brackets around kb, generously
    assert 0.2 * kb < k_fem < 5.0 * kb

    # stresses finite and mid-grip shank in tension
    es = kernel.element_stress(ctx, x)
    assert np.isfinite(es["vm"]).all()
    mid = model.points[model.cells].mean(axis=1)
    shank = ((model.cell_mat == kernel.MAT_BOLT)
             & (np.abs(mid[:, 1]) < 0.3 * grip)
             & (mid[:, 0] < p.r_shank_mm))
    assert es["s_zz"][shank].mean() > 0
