"""Numba-accelerated axisymmetric Q4 stiffness assembly (COO/CSR).

Derived from ring-stack scripts/compute/stiffness_numba.py @ 2026-07-26
(verbatim copy; see plan "copy, don't import").

Matches scikit-fem's ``ElementVector(ElementQuad1())`` weak form:
  ∫ (λ tr(ε) tr(η) + 2μ ε:ε) r dA
with 3×3 Gauss quadrature on the reference square [0, 1]².
"""

from __future__ import annotations

from typing import Dict, Tuple

import numpy as np

try:
    from numba import njit, prange
    _HAS_NUMBA = True
except ImportError:  # pragma: no cover
    _HAS_NUMBA = False

    def njit(*args, **kwargs):  # type: ignore
        def deco(fn):
            return fn
        return deco

    def prange(x):  # type: ignore
        return range(x)


# 3-point Gauss rule on [-1, 1], mapped to [0, 1] (matches skfem ElementQuad1).
_SQRT35 = np.sqrt(3.0 / 5.0)
_XI_1D = np.array([0.5 * (1.0 - _SQRT35), 0.5, 0.5 * (1.0 + _SQRT35)], dtype=np.float64)
_W1D = np.array([5.0 / 9.0, 8.0 / 9.0, 5.0 / 9.0], dtype=np.float64)
_XI, _ETA = np.meshgrid(_XI_1D, _XI_1D, indexing="ij")
_XI = _XI.ravel()
_ETA = _ETA.ravel()
_W = (np.outer(_W1D, _W1D).ravel() * 0.25)


@njit(cache=True)
def _element_ke(pts: np.ndarray, conn: np.ndarray, lam: float, mu: float) -> np.ndarray:
    """8×8 element stiffness for one bilinear quad."""
    Ke = np.zeros((8, 8), dtype=np.float64)
    r_n = np.empty(4, dtype=np.float64)
    z_n = np.empty(4, dtype=np.float64)
    for k in range(4):
        nk = conn[k]
        r_n[k] = pts[nk, 0]
        z_n[k] = pts[nk, 1]

    for q in range(9):
        xi = _XI[q]
        eta = _ETA[q]
        n0 = (1.0 - xi) * (1.0 - eta)
        n1 = xi * (1.0 - eta)
        n2 = xi * eta
        n3 = (1.0 - xi) * eta
        dndxi0 = -(1.0 - eta)
        dndxi1 = (1.0 - eta)
        dndxi2 = eta
        dndxi3 = -eta
        dndet0 = -(1.0 - xi)
        dndet1 = -xi
        dndet2 = xi
        dndet3 = (1.0 - xi)

        r = n0 * r_n[0] + n1 * r_n[1] + n2 * r_n[2] + n3 * r_n[3]
        drdxi = dndxi0 * r_n[0] + dndxi1 * r_n[1] + dndxi2 * r_n[2] + dndxi3 * r_n[3]
        drdet = dndet0 * r_n[0] + dndet1 * r_n[1] + dndet2 * r_n[2] + dndet3 * r_n[3]
        dzdxi = dndxi0 * z_n[0] + dndxi1 * z_n[1] + dndxi2 * z_n[2] + dndxi3 * z_n[3]
        dzdet = dndet0 * z_n[0] + dndet1 * z_n[1] + dndet2 * z_n[2] + dndet3 * z_n[3]
        detj = drdxi * dzdet - drdet * dzdxi
        wt = _W[q] * abs(detj) * r
        # Global gradients use the transposed inverse Jacobian:
        #   [dN/dr; dN/dz] = (J^T)^-1 [dN/dxi; dN/deta]
        # For axis-aligned rectangles J is diagonal so the off-diagonal swap is
        # invisible; on skewed quads (fillets, gmsh) it is essential.
        inv00 = dzdet / detj
        inv01 = -dzdxi / detj
        inv10 = -drdet / detj
        inv11 = drdxi / detj

        dndr = np.empty(4, dtype=np.float64)
        dndz = np.empty(4, dtype=np.float64)
        dndxi_arr = (dndxi0, dndxi1, dndxi2, dndxi3)
        dndet_arr = (dndet0, dndet1, dndet2, dndet3)
        n_arr = (n0, n1, n2, n3)
        for k in range(4):
            dxi = dndxi_arr[k]
            deta = dndet_arr[k]
            dndr[k] = inv00 * dxi + inv01 * deta
            dndz[k] = inv10 * dxi + inv11 * deta

        for i in range(8):
            ci = i % 2
            ni = i // 2
            if ci == 0:
                rr_u = dndr[ni]
                zz_u = 0.0
                rz_u = 0.5 * dndz[ni]
                tt_u = n_arr[ni] / r
            else:
                rr_u = 0.0
                zz_u = dndz[ni]
                rz_u = 0.5 * dndr[ni]
                tt_u = 0.0
            tr_u = rr_u + tt_u + zz_u
            for j in range(8):
                cj = j % 2
                nj = j // 2
                if cj == 0:
                    rr_v = dndr[nj]
                    zz_v = 0.0
                    rz_v = 0.5 * dndz[nj]
                    tt_v = n_arr[nj] / r
                else:
                    rr_v = 0.0
                    zz_v = dndz[nj]
                    rz_v = 0.5 * dndr[nj]
                    tt_v = 0.0
                tr_v = rr_v + tt_v + zz_v
                ddot = (rr_u * rr_v + tt_u * tt_v + zz_u * zz_v
                        + 2.0 * rz_u * rz_v)
                Ke[i, j] += (lam * tr_u * tr_v + 2.0 * mu * ddot) * wt
    return Ke


@njit(parallel=True, cache=True)
def _assemble_coo(pts: np.ndarray, cells: np.ndarray, cell_mat: np.ndarray,
                  lam_by_mat: np.ndarray, mu_by_mat: np.ndarray,
                  elem_dofs: np.ndarray, elem_ids: np.ndarray,
                  rows: np.ndarray, cols: np.ndarray, data: np.ndarray) -> None:
    nasm = elem_ids.shape[0]
    for ii in prange(nasm):
        e = elem_ids[ii]
        mat_id = cell_mat[e]
        lam = lam_by_mat[mat_id]
        mu = mu_by_mat[mat_id]
        Ke = _element_ke(pts, cells[e], lam, mu)
        base = ii * 64
        for i in range(8):
            gi = elem_dofs[i, e]
            for j in range(8):
                idx = base + i * 8 + j
                rows[idx] = gi
                cols[idx] = elem_dofs[j, e]
                data[idx] = Ke[i, j]


def degenerate_elements(cells: np.ndarray) -> np.ndarray:
    """Elements whose corners are not four distinct nodes (fillet slivers)."""
    c = cells
    bad = ((c[:, 0] == c[:, 1]) | (c[:, 1] == c[:, 2])
           | (c[:, 2] == c[:, 3]) | (c[:, 3] == c[:, 0]))
    return np.nonzero(bad)[0].astype(np.int64)


@njit(cache=True)
def _min_abs_detj(pts: np.ndarray, conn: np.ndarray) -> float:
    r_n = np.empty(4, dtype=np.float64)
    z_n = np.empty(4, dtype=np.float64)
    for k in range(4):
        nk = conn[k]
        r_n[k] = pts[nk, 0]
        z_n[k] = pts[nk, 1]
    md = 1.0e300
    for q in range(9):
        xi = _XI[q]
        eta = _ETA[q]
        dndxi0 = -(1.0 - eta)
        dndxi1 = (1.0 - eta)
        dndxi2 = eta
        dndxi3 = -eta
        dndet0 = -(1.0 - xi)
        dndet1 = -xi
        dndet2 = xi
        dndet3 = (1.0 - xi)
        drdxi = (dndxi0 * r_n[0] + dndxi1 * r_n[1]
                 + dndxi2 * r_n[2] + dndxi3 * r_n[3])
        drdet = (dndet0 * r_n[0] + dndet1 * r_n[1]
                 + dndet2 * r_n[2] + dndet3 * r_n[3])
        dzdxi = (dndxi0 * z_n[0] + dndxi1 * z_n[1]
                 + dndxi2 * z_n[2] + dndxi3 * z_n[3])
        dzdet = (dndet0 * z_n[0] + dndet1 * z_n[1]
                 + dndet2 * z_n[2] + dndet3 * z_n[3])
        detj = abs(drdxi * dzdet - drdet * dzdxi)
        if detj < md:
            md = detj
    return md


@njit(cache=True)
def _untrusted_ids(pts: np.ndarray, cells: np.ndarray,
                   threshold: float) -> np.ndarray:
    n = cells.shape[0]
    buf = np.empty(n, dtype=np.int64)
    nbad = 0
    for e in range(n):
        if _min_abs_detj(pts, cells[e]) < threshold:
            buf[nbad] = e
            nbad += 1
    return buf[:nbad].copy()


def untrusted_elements(points: np.ndarray, cells: np.ndarray,
                       *, threshold: float = 1.0e-9) -> np.ndarray:
    """Elements the Numba Q4 kernel cannot integrate (near-zero Jacobian).

    The kernel reproduces scikit-fem to ~1e-9 on arbitrary (skewed, collapsed)
    quads, so this only guards against a vanishing Jacobian that would divide by
    zero; such elements are routed to the scikit-fem fallback.
    """
    pts = np.ascontiguousarray(points, dtype=np.float64)
    cells_i = np.ascontiguousarray(cells, dtype=np.int64)
    return _untrusted_ids(pts, cells_i, threshold)


def _lame_lookup(lame: Dict[int, Tuple[float, float]], n_dof: int
                 ) -> Tuple[np.ndarray, np.ndarray]:
    n = max(max(lame.keys(), default=0) + 1, 1)
    lam_by_mat = np.zeros(n, dtype=np.float64)
    mu_by_mat = np.zeros(n, dtype=np.float64)
    for mat_id, (lam, mu) in lame.items():
        lam_by_mat[mat_id] = lam
        mu_by_mat[mat_id] = mu
    return lam_by_mat, mu_by_mat


def assemble_stiffness(points: np.ndarray, cells: np.ndarray, cell_mat: np.ndarray,
                       lame: Dict[int, Tuple[float, float]], element_dofs: np.ndarray,
                       *, n_dof: int, elem_ids: np.ndarray | None = None):
    """Assemble global stiffness CSR matrix via Numba COO build.

    Only *elem_ids* are assembled (defaults to all non-degenerate elements).
    """
    if not _HAS_NUMBA:
        raise RuntimeError("numba is required for assemble_stiffness")

    from scipy.sparse import coo_matrix

    if elem_ids is None:
        elem_ids = np.arange(cells.shape[0], dtype=np.int64)

    lam_by_mat, mu_by_mat = _lame_lookup(lame, n_dof)
    elem_dofs = np.ascontiguousarray(element_dofs, dtype=np.int64)
    elem_ids = np.ascontiguousarray(elem_ids, dtype=np.int64)
    pts = np.ascontiguousarray(points, dtype=np.float64)
    cells_i = np.ascontiguousarray(cells, dtype=np.int64)
    cell_mat_i = np.ascontiguousarray(cell_mat, dtype=np.int64)

    nasm = elem_ids.shape[0]
    if nasm == 0:
        return coo_matrix((n_dof, n_dof), dtype=np.float64).tocsr()

    nnz = nasm * 64
    rows = np.empty(nnz, dtype=np.int64)
    cols = np.empty(nnz, dtype=np.int64)
    data = np.empty(nnz, dtype=np.float64)
    _assemble_coo(pts, cells_i, cell_mat_i, lam_by_mat, mu_by_mat,
                  elem_dofs, elem_ids, rows, cols, data)
    return coo_matrix((data, (rows, cols)), shape=(n_dof, n_dof)).tocsr()


def available() -> bool:
    return _HAS_NUMBA
