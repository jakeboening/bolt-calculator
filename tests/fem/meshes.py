"""Hand-built structured meshes for kernel verification tests."""

from __future__ import annotations

import numpy as np

from boltcalc.fem.kernel import AxisymModel, lame_from_e_nu


def annulus_grid(r0: float, r1: float, z0: float, z1: float,
                 nr: int, nz: int, *, E: float = 200000.0, nu: float = 0.3,
                 distort: float = 0.0, seed: int = 0) -> AxisymModel:
    """Rectangular annular grid with tagged edges INNER/OUTER/BOTTOM/TOP.

    `distort` jitters interior nodes by that fraction of the local spacing
    (patch tests must pass on non-rectangular elements).
    """
    r = np.linspace(r0, r1, nr + 1)
    z = np.linspace(z0, z1, nz + 1)
    R, Z = np.meshgrid(r, z, indexing="ij")
    if distort > 0.0:
        rng = np.random.default_rng(seed)
        dr = (r1 - r0) / nr * distort
        dz = (z1 - z0) / nz * distort
        R[1:-1, 1:-1] += rng.uniform(-dr, dr, R[1:-1, 1:-1].shape)
        Z[1:-1, 1:-1] += rng.uniform(-dz, dz, Z[1:-1, 1:-1].shape)
    points = np.column_stack([R.ravel(), Z.ravel()])

    def nid(i, j):
        return i * (nz + 1) + j

    cells = []
    for i in range(nr):
        for j in range(nz):
            cells.append([nid(i, j), nid(i + 1, j),
                          nid(i + 1, j + 1), nid(i, j + 1)])
    cells = np.asarray(cells, dtype=np.int64)

    bounds = {
        "INNER": np.asarray([[nid(0, j), nid(0, j + 1)] for j in range(nz)]),
        "OUTER": np.asarray([[nid(nr, j), nid(nr, j + 1)] for j in range(nz)]),
        "BOTTOM": np.asarray([[nid(i, 0), nid(i + 1, 0)] for i in range(nr)]),
        "TOP": np.asarray([[nid(i, nz), nid(i + 1, nz)] for i in range(nr)]),
    }
    return AxisymModel(
        points=points, cells=cells,
        cell_mat=np.ones(len(cells), dtype=np.int64),
        lame={1: lame_from_e_nu(E, nu)},
        boundaries=bounds,
    )
