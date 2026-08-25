"""Preload via a cut-plane MPC with one extra generalized DOF.

The shank is split at mid-grip (mesh_blocks preload_cut=True).  Constraints
across the cut:

    u_r(lower_i) = u_r(upper_i)                (shear continuity)
    u_z(lower_i) = u_z(upper_i) + g            (shared overlap DOF g)

Eliminating the lower (slave) DOFs gives reduced coordinates
x_red = [kept full DOFs..., g].  Increasing g makes the cut faces OVERLAP —
the bolt grip shortens, exactly like turning the nut — pulling the head down
and the nut up so the bearing contacts compress and the plates clamp.  (The
opposite sign lengthens the bolt, lifts both bearing surfaces off, and the
tangent goes singular the moment every bearing pair opens — measured, not
theoretical.)  The external force conjugate to g IS the bolt preload (per
radian).  Step 1 solves with Q_g = F_pre/2pi and g free; step 2 locks g
(Dirichlet) and the reaction at g reports bolt tension directly.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.sparse import coo_matrix, csr_matrix

from boltcalc.fem.kernel import FemContext
from boltcalc.fem.mesh_blocks import JointMesh


@dataclass
class Reduction:
    T: csr_matrix                 # (n_full, n_red): x_full = T @ x_red
    n_full: int
    n_red: int
    g_index: int                  # column of the gap DOF
    red_of_full: np.ndarray       # full dof -> reduced index (-1 for slaves)
    master_of_slave: dict         # slave full dof -> master full dof (u_r ties)

    def reduce_matrix(self, K):
        return (self.T.T @ K @ self.T).tocsr()

    def reduce_vector(self, f: np.ndarray) -> np.ndarray:
        return self.T.T @ f

    def expand(self, x_red: np.ndarray) -> np.ndarray:
        return self.T @ x_red

    def reduce_dofs(self, dofs: np.ndarray) -> np.ndarray:
        """Map full-space Dirichlet DOFs to reduced indices.

        A slave DOF in the set is dropped IF its master is also in the set
        (the tie enforces the constraint); otherwise it is an error — a
        Dirichlet value on an eliminated DOF cannot be represented.
        """
        dofs = np.asarray(dofs, dtype=np.int64)
        dset = set(int(d) for d in dofs)
        keep = []
        for d in dofs:
            r = self.red_of_full[d]
            if r >= 0:
                keep.append(r)
                continue
            master = self.master_of_slave.get(int(d))
            if master is None or master not in dset:
                raise ValueError(
                    f"Dirichlet DOF {int(d)} is a cut slave whose master is "
                    f"not constrained")
        return np.asarray(keep, dtype=np.int64)


def identity_reduction(n_full: int) -> Reduction:
    """No-cut reduction (contact-only problems, e.g. verification tests)."""
    from scipy.sparse import identity

    return Reduction(T=identity(n_full, format="csr"), n_full=n_full,
                     n_red=n_full, g_index=-1,
                     red_of_full=np.arange(n_full, dtype=np.int64),
                     master_of_slave={})


def build_reduction(ctx: FemContext, jm: JointMesh) -> Reduction:
    if jm.cut_upper is None:
        raise ValueError("mesh was built without preload_cut=True")
    nodal = ctx.basis.nodal_dofs          # (2, N)
    n_full = ctx.n_dof

    up, lo = jm.cut_upper, jm.cut_lower
    slave_r = nodal[0][lo]
    slave_z = nodal[1][lo]
    master_r = nodal[0][up]
    master_z = nodal[1][up]

    is_slave = np.zeros(n_full, dtype=bool)
    is_slave[slave_r] = True
    is_slave[slave_z] = True

    kept = np.nonzero(~is_slave)[0]
    n_red = len(kept) + 1                 # + g
    g_index = n_red - 1
    red_of_full = np.full(n_full, -1, dtype=np.int64)
    red_of_full[kept] = np.arange(len(kept))

    rows = [kept]
    cols = [red_of_full[kept]]
    data = [np.ones(len(kept))]
    # u_r slave = u_r master
    rows.append(slave_r)
    cols.append(red_of_full[master_r])
    data.append(np.ones(len(slave_r)))
    # u_z slave = u_z master + g (overlap: positive g shortens the grip)
    rows.append(slave_z)
    cols.append(red_of_full[master_z])
    data.append(np.ones(len(slave_z)))
    rows.append(slave_z)
    cols.append(np.full(len(slave_z), g_index, dtype=np.int64))
    data.append(np.ones(len(slave_z)))

    T = coo_matrix((np.concatenate(data),
                    (np.concatenate(rows), np.concatenate(cols))),
                   shape=(n_full, n_red)).tocsr()
    if (red_of_full[master_r] < 0).any() or (red_of_full[master_z] < 0).any():
        raise AssertionError("cut master DOF was eliminated as a slave")
    master_of_slave = {int(s): int(m) for s, m in zip(slave_r, master_r)}
    master_of_slave.update({int(s): int(m) for s, m in zip(slave_z, master_z)})
    return Reduction(T=T, n_full=n_full, n_red=n_red, g_index=g_index,
                     red_of_full=red_of_full, master_of_slave=master_of_slave)
