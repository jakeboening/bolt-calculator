"""Node-to-node contact for the axisymmetric joint interfaces.

Normal: augmented Lagrangian —  p_n = max(0, lambda_n - eps_n * gap), with
gap = u_z(upper) - u_z(lower) (opening positive, surfaces initially just
touching).  lambda_n is updated to the converged p_n after each Newton
solve (outer AL loop), so penetration -> 0 without a stiffness-destroying
penalty.

Tangential: Coulomb with elastic predictor / radial return on the slip
increment since the last converged increment.  The slip-branch coupling
term (d t_t / d p_n) is deliberately dropped from the tangent — quasi-Newton,
costs iterations, never correctness.

All forces PER RADIAN (consistent with the kernel's r-weighted forms);
multiply by 2*pi for physical values.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.sparse import coo_matrix

from boltcalc.fem.mesh_blocks import ContactSurface


@dataclass
class ContactState:
    """Mutable AL / friction state for one surface (per node pair)."""

    surface: ContactSurface
    eps_n: float                       # normal penalty (MPa/mm)
    eps_t: float                       # tangential penalty
    mu: float                          # Coulomb coefficient
    lambda_n: np.ndarray = field(init=False)   # AL multiplier (pressure, MPa)
    t_t: np.ndarray = field(init=False)        # converged friction traction
    u_slip_ref: np.ndarray = field(init=False)  # slip at last converged inc.

    def __post_init__(self):
        n = len(self.surface.upper)
        self.lambda_n = np.zeros(n)
        self.t_t = np.zeros(n)
        self.u_slip_ref = np.zeros(n)


def default_penalties(E_ref: float, h_ref: float) -> tuple[float, float]:
    """eps_n ~ 50 E/h keeps penetration ~2% of elastic displacement scale
    even before AL correction; eps_t one decade softer."""
    return 50.0 * E_ref / h_ref, 5.0 * E_ref / h_ref


def evaluate(states: list[ContactState], uz_dof_up, uz_dof_lo,
             ur_dof_up, ur_dof_lo, x_full: np.ndarray, n_dof: int
             ) -> tuple[np.ndarray, coo_matrix, dict[str, np.ndarray]]:
    """Contact nodal force vector f_c, tangent contribution K_c (both full
    space), and per-surface pressures for KPIs.

    f_c enters the residual as R = K x - f_ext - f_c; K_c is the POSITIVE
    contribution to the tangent (K_t = K + K_c).
    """
    f_c = np.zeros(n_dof)
    rows, cols, data = [], [], []
    pressures: dict[str, np.ndarray] = {}

    for si, st in enumerate(states):
        s = st.surface
        A = s.area
        up_z = uz_dof_up[si]
        lo_z = uz_dof_lo[si]
        up_r = ur_dof_up[si]
        lo_r = ur_dof_lo[si]

        gap = x_full[up_z] - x_full[lo_z]
        aug = st.lambda_n - st.eps_n * gap
        p_n = np.maximum(0.0, aug)
        # CLOSED active set: pairs touching at zero pressure still contribute
        # tangent stiffness, otherwise the initial state (gap=0, lambda=0)
        # leaves the bolt's axial rigid mode unconstrained and Newton's first
        # tangent is singular.
        active = aug >= 0.0
        pressures[s.name] = p_n

        # normal forces: compression pushes upper +z, lower -z
        f_c[up_z] += p_n * A
        f_c[lo_z] -= p_n * A
        # tangent: dp/dgap = -eps_n on active pairs
        if active.any():
            ea = st.eps_n * A[active]
            uz, lz = up_z[active], lo_z[active]
            rows.extend([uz, lz, uz, lz])
            cols.extend([uz, lz, lz, uz])
            data.extend([ea, ea, -ea, -ea])

        # ---- Coulomb friction on active pairs ---------------------------
        if st.mu > 0.0:
            slip = x_full[up_r] - x_full[lo_r]
            t_trial = st.t_t + st.eps_t * (slip - st.u_slip_ref)
            t_lim = st.mu * p_n
            stick = np.abs(t_trial) <= t_lim
            t = np.where(stick, t_trial, np.sign(t_trial) * t_lim)
            t = np.where(active, t, 0.0)
            # friction opposes relative slip of upper: force -t on upper r
            f_c[up_r] -= t * A
            f_c[lo_r] += t * A
            sa = active & stick
            if sa.any():
                et = st.eps_t * A[sa]
                urr, lrr = up_r[sa], lo_r[sa]
                rows.extend([urr, lrr, urr, lrr])
                cols.extend([urr, lrr, lrr, urr])
                data.extend([et, et, -et, -et])

    if rows:
        rows = np.concatenate(rows)
        cols = np.concatenate(cols)
        data = np.concatenate(data)
    else:
        rows = cols = np.zeros(0, dtype=np.int64)
        data = np.zeros(0)
    K_c = coo_matrix((data, (rows, cols)), shape=(n_dof, n_dof))
    return f_c, K_c, pressures


def al_update(states: list[ContactState], uz_dof_up, uz_dof_lo,
              x_full: np.ndarray) -> float:
    """Normal augmented-Lagrangian multiplier update after a converged
    Newton (Uzawa outer loop).  Friction state is NOT touched here — it
    commits once per successful increment (commit_friction), otherwise the
    mid-increment reference updates feed stick/slip cycling.

    Returns max |penetration| over active pairs (mm)."""
    worst = 0.0
    for si, st in enumerate(states):
        gap = x_full[uz_dof_up[si]] - x_full[uz_dof_lo[si]]
        p_n = np.maximum(0.0, st.lambda_n - st.eps_n * gap)
        st.lambda_n = p_n
        pen = np.where(p_n > 0.0, np.maximum(0.0, -gap), 0.0)
        if pen.size:
            worst = max(worst, float(pen.max()))
    return worst


def commit_friction(states: list[ContactState], ur_dof_up, ur_dof_lo,
                    x_full: np.ndarray) -> None:
    """Commit friction tractions/slip references after a converged increment."""
    for si, st in enumerate(states):
        if st.mu <= 0.0:
            continue
        slip = x_full[ur_dof_up[si]] - x_full[ur_dof_lo[si]]
        t_trial = st.t_t + st.eps_t * (slip - st.u_slip_ref)
        t_lim = st.mu * st.lambda_n
        st.t_t = np.clip(t_trial, -t_lim, t_lim)
        st.u_slip_ref = slip.copy()


def snapshot(states: list[ContactState]) -> list[tuple]:
    return [(st.lambda_n.copy(), st.t_t.copy(), st.u_slip_ref.copy())
            for st in states]


def restore(states: list[ContactState], snap: list[tuple]) -> None:
    for st, (lam, tt, ref) in zip(states, snap):
        st.lambda_n = lam.copy()
        st.t_t = tt.copy()
        st.u_slip_ref = ref.copy()


def surface_force_n(state: ContactState) -> float:
    """Total normal clamp force on the surface (N, physical: x 2*pi)."""
    return float(2.0 * np.pi * np.sum(state.lambda_n * state.surface.area))
