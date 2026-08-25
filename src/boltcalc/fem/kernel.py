"""Axisymmetric (r-z) linear-elastic FE kernel on scikit-fem Q4 quads.

Derived from ring-stack scripts/compute/skfem_solver.py @ 2026-07-26,
generalized: no body-specific material slots, pressure groups, or KPIs —
those live in boltcalc.fem.model / kpis.  Units mm / MPa / N.

The kernel owns:
  * AxisymModel: points/cells/materials/boundary tags in one bundle
  * stiffness assembly (Numba COO fast path, scikit-fem subdomain fallback)
  * facet resolution from mesher node-pair tags
  * pressure load vectors, homogeneous Dirichlet solve
  * Gauss-point stress recovery averaged to elements / nodes
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Dict, Optional

import numpy as np

MAT_BOLT = 1
MAT_FLANGE1 = 2
MAT_FLANGE2 = 3
MAT_WASHER = 4
MAT_GASKET = 5
MAT_NUT = 6
MAT_THREAD_BAND = 7   # reduced-modulus thread-compliance layer


def lame_from_e_nu(E_mpa: float, nu: float) -> tuple[float, float]:
    lam = E_mpa * nu / ((1.0 + nu) * (1.0 - 2.0 * nu))
    mu = E_mpa / (2.0 * (1.0 + nu))
    return lam, mu


@dataclass
class AxisymModel:
    points: np.ndarray                    # (N, 2) [r, z]
    cells: np.ndarray                     # (M, 4) bilinear quads, CCW
    cell_mat: np.ndarray                  # (M,) material ids
    lame: Dict[int, tuple[float, float]]  # mat id -> (lambda, mu)
    boundaries: Dict[str, np.ndarray] = field(default_factory=dict)
    # name -> (K, 2) node pairs tagged by the mesher

    @property
    def n_nodes(self) -> int:
        return self.points.shape[0]


class FemContext:
    """skfem mesh/basis plus resolved facet groups for one AxisymModel."""

    def __init__(self, model: AxisymModel):
        from skfem import Basis, ElementQuad1, ElementVector, MeshQuad

        _patch_isoparametric_tol()
        self.model = model
        self.mesh = MeshQuad(model.points.T.copy(), model.cells.T.copy())
        self.element = ElementVector(ElementQuad1())
        self.basis = Basis(self.mesh, self.element)
        self.facet_groups = boundary_facets(self.mesh, model.boundaries)

    @property
    def n_dof(self) -> int:
        return self.basis.N

    def nodal_components(self, x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        nodal = self.basis.nodal_dofs      # (2, N)
        return x[nodal[0]], x[nodal[1]]

    def dofs_on(self, group: str, component: Optional[int] = None) -> np.ndarray:
        """DOF ids on a tagged boundary; component 0 = u_r, 1 = u_z."""
        fids = self.facet_groups.get(group)
        if fids is None:
            return np.array([], dtype=np.int64)
        dofs = self.basis.get_dofs(facets=fids)
        if component is None:
            return dofs.flatten()
        return dofs.nodal[f"u^{component + 1}"]


# ---- Boundary facet resolution (ring-stack gen_sweep_mesh.boundary_facets) --

def boundary_facets(mesh, boundaries: Dict[str, np.ndarray]) -> Dict[str, np.ndarray]:
    """Map mesher boundary node-pairs to scikit-fem facet indices
    (vectorized 64-bit-key searchsorted)."""
    facets = np.asarray(mesh.facets, dtype=np.int64)      # (2, F)
    lo = np.minimum(facets[0], facets[1])
    hi = np.maximum(facets[0], facets[1])
    fkey = (lo << 32) | hi
    order = np.argsort(fkey, kind="stable")
    fkey_sorted = fkey[order]

    out: Dict[str, np.ndarray] = {}
    for name, edges in boundaries.items():
        if edges is None or len(edges) == 0:
            continue
        e = np.asarray(edges, dtype=np.int64).reshape(-1, 2)
        ekey = (np.minimum(e[:, 0], e[:, 1]) << 32) | np.maximum(e[:, 0], e[:, 1])
        pos = np.searchsorted(fkey_sorted, ekey)
        pos = np.minimum(pos, fkey_sorted.size - 1)
        hit = fkey_sorted[pos] == ekey
        if hit.any():
            out[name] = np.unique(order[pos[hit]]).astype(np.int64)
    return out


# ---- Stiffness assembly ------------------------------------------------------

def _stiffness_form(lam: float, mu: float):
    from skfem import BilinearForm

    @BilinearForm
    def form(u, v, w):
        r = w.x[0]
        rr_u = u.grad[0, 0]
        zz_u = u.grad[1, 1]
        rz_u = 0.5 * (u.grad[0, 1] + u.grad[1, 0])
        tt_u = u.value[0] / r
        rr_v = v.grad[0, 0]
        zz_v = v.grad[1, 1]
        rz_v = 0.5 * (v.grad[0, 1] + v.grad[1, 0])
        tt_v = v.value[0] / r
        tr_u = rr_u + tt_u + zz_u
        tr_v = rr_v + tt_v + zz_v
        ddot = rr_u * rr_v + tt_u * tt_v + zz_u * zz_v + 2.0 * rz_u * rz_v
        return (lam * tr_u * tr_v + 2.0 * mu * ddot) * r

    return form


_FORM_CACHE: Dict[tuple[float, float], object] = {}


def _stiffness_form_cached(lam: float, mu: float):
    key = (lam, mu)
    form = _FORM_CACHE.get(key)
    if form is None:
        form = _stiffness_form(lam, mu)
        _FORM_CACHE[key] = form
    return form


def _assemble_skfem(ctx: FemContext, *, elem_ids: Optional[np.ndarray] = None):
    model = ctx.model
    if elem_ids is None:
        mask = np.ones(model.cell_mat.shape[0], dtype=bool)
    else:
        mask = np.zeros(model.cell_mat.shape[0], dtype=bool)
        mask[np.asarray(elem_ids, dtype=np.int64)] = True

    K = None
    for mat_id, (lam, mu) in model.lame.items():
        elems = np.where(mask & (model.cell_mat == mat_id))[0]
        if elems.size == 0:
            continue
        sub = ctx.basis.with_elements(elems)
        Km = _stiffness_form_cached(lam, mu).assemble(sub)
        K = Km if K is None else (K + Km)
    if K is None:
        raise RuntimeError("no elements to assemble")
    return K


def assemble_stiffness(ctx: FemContext):
    """Numba COO fast path with scikit-fem fallback for near-degenerate quads
    (matches ring-stack to ~1e-9)."""
    model = ctx.model
    try:
        from boltcalc.fem.assembly_numba import (
            assemble_stiffness as _numba_K, available, untrusted_elements)
        if available():
            bad = untrusted_elements(model.points, model.cells)
            good = None
            if bad.size:
                good = np.setdiff1d(
                    np.arange(model.cells.shape[0], dtype=np.int64), bad)
            K = _numba_K(model.points, model.cells, model.cell_mat, model.lame,
                         ctx.basis.element_dofs, n_dof=ctx.basis.N,
                         elem_ids=good)
            if bad.size:
                K = K + _assemble_skfem(ctx, elem_ids=bad)
            return K.tocsr()
    except Exception:
        pass
    return _assemble_skfem(ctx)


# ---- Loads -------------------------------------------------------------------

def _pressure_form(p: float):
    from skfem import LinearForm

    @LinearForm
    def form(v, w):
        r = w.x[0]
        n = w.n
        return -p * (v.value[0] * n[0] + v.value[1] * n[1]) * r

    return form


def pressure_vector(ctx: FemContext, group: str, pressure_mpa: float) -> np.ndarray:
    """Consistent nodal load for pressure on an exterior tagged boundary."""
    from skfem import FacetBasis

    b = np.zeros(ctx.n_dof, dtype=np.float64)
    fids = ctx.facet_groups.get(group)
    if fids is None or pressure_mpa == 0.0:
        return b
    fb = FacetBasis(ctx.mesh, ctx.element, facets=fids)
    return b + _pressure_form(pressure_mpa).assemble(fb)


# ---- Solve ---------------------------------------------------------------

def sparse_solve(Kc, bc, x, I):  # noqa: E741 - skfem condense naming
    """Solve the condensed SPD system; scatter into the full vector.

    BOLTCALC_SPARSE_SOLVER: superlu | mmd (default mmd; cholmod is not
    generally available on Windows so it is opt-in via 'cholmod')."""
    from scipy.sparse.linalg import splu, spsolve

    method = os.environ.get("BOLTCALC_SPARSE_SOLVER", "mmd").strip().lower()
    A = Kc.tocsc()
    bc = np.asarray(bc)
    if method == "cholmod":
        from scipy.sparse import csc_array
        from sksparse.cholmod import cho_solve
        y = cho_solve(csc_array(A), bc)
    elif method == "mmd":
        y = splu(A, permc_spec="MMD_AT_PLUS_A").solve(bc)
    else:
        y = spsolve(A, bc)
    x = np.asarray(x)
    x[I] = y
    return x


def solve_linear(ctx: FemContext, K, b: np.ndarray,
                 dirichlet_dofs: np.ndarray) -> np.ndarray:
    from skfem import condense

    D = np.unique(np.asarray(dirichlet_dofs, dtype=np.int64))
    return sparse_solve(*condense(K, b, D=D))


# ---- Stress recovery -----------------------------------------------------

def element_stress(ctx: FemContext, x: np.ndarray) -> Dict[str, np.ndarray]:
    """Per-element stresses/strains (Gauss-point average)."""
    model = ctx.model
    du = ctx.basis.interpolate(x)
    gc = ctx.basis.global_coordinates()
    r = np.asarray(gc.value)[0]
    grad = np.asarray(du.grad)
    val = np.asarray(du.value)

    eps_rr = grad[0, 0]
    eps_zz = grad[1, 1]
    eps_rz = 0.5 * (grad[0, 1] + grad[1, 0])
    eps_tt = val[0] / np.maximum(r, 1.0e-12)

    nelem = eps_rr.shape[0]
    lam_e = np.zeros((nelem, 1), dtype=np.float64)
    mu_e = np.zeros((nelem, 1), dtype=np.float64)
    for mat_id, (lam, mu) in model.lame.items():
        sel = model.cell_mat == mat_id
        lam_e[sel, 0] = lam
        mu_e[sel, 0] = mu

    tr = eps_rr + eps_tt + eps_zz
    s_rr = lam_e * tr + 2.0 * mu_e * eps_rr
    s_tt = lam_e * tr + 2.0 * mu_e * eps_tt
    s_zz = lam_e * tr + 2.0 * mu_e * eps_zz
    s_rz = 2.0 * mu_e * eps_rz
    vm = np.sqrt(0.5 * ((s_rr - s_tt) ** 2 + (s_tt - s_zz) ** 2
                        + (s_zz - s_rr) ** 2 + 6.0 * s_rz ** 2))

    avg = lambda a: a.mean(axis=1)  # noqa: E731
    return {
        "s_rr": avg(s_rr), "s_tt": avg(s_tt), "s_zz": avg(s_zz),
        "s_rz": avg(s_rz), "vm": avg(vm),
        "e_rr": avg(eps_rr), "e_tt": avg(eps_tt),
        "e_zz": avg(eps_zz), "e_rz": avg(eps_rz),
    }


def avg_to_nodes(elem_vals: np.ndarray, cells: np.ndarray,
                 n_nodes: int) -> np.ndarray:
    acc = np.zeros(n_nodes, dtype=np.float64)
    cnt = np.zeros(n_nodes, dtype=np.float64)
    flat = cells.ravel()
    np.add.at(acc, flat, np.repeat(elem_vals, cells.shape[1]))
    np.add.at(cnt, flat, 1.0)
    cnt[cnt == 0.0] = 1.0
    return acc / cnt


# ---- Isoparametric mapping tolerance --------------------------------------

def _patch_isoparametric_tol(*, tol: float = 1e-8, max_iters: int = 100) -> None:
    """Relax skfem's invF Newton tolerance (1e-12 default fails on fine quads
    near interfaces; measured in ring-stack)."""
    from skfem.mapping.mapping_isoparametric import MappingIsoparametric
    if getattr(MappingIsoparametric, "_boltcalc_tol_patched", False):
        return
    _orig = MappingIsoparametric.invF

    def _invF(self, x, tind=None, newton_max_iters=max_iters, newton_tol=tol):
        return _orig(self, x, tind=tind,
                     newton_max_iters=newton_max_iters, newton_tol=newton_tol)

    MappingIsoparametric.invF = _invF  # type: ignore[method-assign]
    MappingIsoparametric._boltcalc_tol_patched = True  # type: ignore[attr-defined]
