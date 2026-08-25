"""KPI extraction from a solved joint state.

All stresses MPa, forces N (physical), angles rad.  The "bending" measure in
an axisymmetric model is conical flexure: the radial gradient of sigma_zz
across the shank section (a true 3D bolt-bending mode does not exist here;
the gradient is the axisymmetric analogue driven by plate rotation).
"""

from __future__ import annotations

import numpy as np

from boltcalc.fem import kernel
from boltcalc.fem.kernel import FemContext
from boltcalc.fem.mesh_blocks import ContactSurface, JointMesh


def shank_section_stress(ctx: FemContext, x_full: np.ndarray,
                         jm: JointMesh, z_frac: float
                         ) -> tuple[float, float]:
    """(sigma_axial, sigma_gradient) on the shank section nearest z_frac of
    the grip span (z_frac 0 = joint plane, +/-1 = plate outer faces).

    sigma_axial = N / A from r-weighted integration of element sigma_zz;
    sigma_gradient = max deviation of sigma_zz from the mean across the
    section (the conical-flexure / prying signature).
    """
    model = ctx.model
    p = jm.params
    z_target = z_frac * (p.t1_mm if z_frac >= 0 else p.t2_mm)

    es = kernel.element_stress(ctx, x_full)
    mid = model.points[model.cells].mean(axis=1)
    shank = (model.cell_mat == kernel.MAT_BOLT) & (mid[:, 0] < p.r_shank_mm)
    if not shank.any():
        return float("nan"), float("nan")
    # elements in the axial layer nearest the target plane
    dz = np.abs(mid[:, 1] - z_target)
    layer_dz = np.sort(np.unique(np.round(dz[shank], 9)))[0]
    sel = shank & (np.abs(dz - layer_dz) < 1e-9)

    s_zz = es["s_zz"][sel]
    r = mid[sel, 0]
    # element radial extents for r-weighted section integrals
    r_lo = model.points[model.cells[sel], 0].min(axis=1)
    r_hi = model.points[model.cells[sel], 0].max(axis=1)
    w = 0.5 * (r_hi ** 2 - r_lo ** 2)           # integral of r dr per element
    sigma_axial = float(np.sum(s_zz * w) / np.sum(w))
    sigma_gradient = float(np.max(np.abs(s_zz - sigma_axial)))
    return sigma_axial, sigma_gradient


def worst_shank_stress(ctx: FemContext, x_full: np.ndarray, jm: JointMesh
                       ) -> tuple[float, float]:
    """Worst (axial, gradient) over three sections through the grip."""
    worst_a = worst_g = 0.0
    for zf in (-0.5, 0.0, 0.5):
        a, g = shank_section_stress(ctx, x_full, jm, zf)
        if np.isfinite(a):
            worst_a = max(worst_a, abs(a))
            worst_g = max(worst_g, g)
    return worst_a, worst_g


def pressure_stations(surface: ContactSurface, p_n: np.ndarray,
                      n_stations: int = 8) -> np.ndarray:
    """Interface pressure interpolated at n even radial stations (NN targets)."""
    r_st = np.linspace(surface.r[0], surface.r[-1], n_stations)
    return np.interp(r_st, surface.r, p_n)


def flange1_rotation_rad(ctx: FemContext, x_full: np.ndarray,
                         jm: JointMesh) -> float:
    """Rotation of plate 1: slope of u_z vs r along its top surface."""
    model = ctx.model
    p = jm.params
    pts = model.points
    # r > r_head: outside the bearing annulus, so neither head-side originals
    # nor contact duplicates pollute the fit
    on_top = (np.abs(pts[:, 1] - p.t1_mm) < 1e-9) & (pts[:, 0] > p.r_head_mm + 1e-9)
    idx = np.nonzero(on_top)[0]
    if len(idx) < 2:
        return float("nan")
    nodal = ctx.basis.nodal_dofs
    uz = x_full[nodal[1][idx]]
    r = pts[idx, 0]
    slope = np.polyfit(r, uz, 1)[0]
    return float(slope)
