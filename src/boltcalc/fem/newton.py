"""Newton driver for the bolted-joint nonlinear solve.

Two-step history:
  step 1 (preload):  gap DOF g free, conjugate force = F_pre; contact active.
  step 2 (service):  g locked at its step-1 value; external loads ramped in
                     increments (the ramp doubles as the gapping sweep).

The bulk is linear elastic, so the residual is
  R(x) = K_red x - f_ext_red - T' f_c(T x)
and the tangent K_red + T' K_c T.  Each Newton solve reuses the SuperLU
factorization while the contact active set is unchanged.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.sparse.linalg import splu

from boltcalc.fem import contact as ct
from boltcalc.fem.kernel import FemContext
from boltcalc.fem.preload_fem import Reduction


@dataclass
class NonlinearProblem:
    ctx: FemContext
    K_red: object                     # csr, reduced linear stiffness
    red: Reduction
    states: list[ct.ContactState]
    dirichlet_red: np.ndarray         # reduced Dirichlet DOF indices (value 0)
    # per-surface dof arrays (full space), precomputed
    uz_up: list = field(default_factory=list)
    ur_up: list = field(default_factory=list)
    uz_lo: list = field(default_factory=list)
    ur_lo: list = field(default_factory=list)

    @classmethod
    def create(cls, ctx: FemContext, K_red, red: Reduction,
               states: list[ct.ContactState], dirichlet_red: np.ndarray):
        nodal = ctx.basis.nodal_dofs
        p = cls(ctx=ctx, K_red=K_red, red=red, states=states,
                dirichlet_red=np.unique(dirichlet_red))
        for st in states:
            s = st.surface
            p.uz_up.append(nodal[1][s.upper])
            p.uz_lo.append(nodal[1][s.lower])
            p.ur_up.append(nodal[0][s.upper])
            p.ur_lo.append(nodal[0][s.lower])
        return p

    # -- residual/tangent -------------------------------------------------
    def contact_eval(self, x_red: np.ndarray):
        x_full = self.red.expand(x_red)
        return ct.evaluate(self.states, self.uz_up, self.uz_lo,
                           self.ur_up, self.ur_lo, x_full, self.red.n_full)

    def residual(self, x_red: np.ndarray, f_ext_red: np.ndarray):
        f_c, K_c, pressures = self.contact_eval(x_red)
        R = self.K_red @ x_red - f_ext_red - self.red.reduce_vector(f_c)
        return R, K_c, pressures


@dataclass
class StepResult:
    x_red: np.ndarray
    load_factor: float
    pressures: dict[str, np.ndarray]
    n_newton: int


class ConvergenceError(RuntimeError):
    pass


def _newton(prob: NonlinearProblem, x_red: np.ndarray, f_ext_red: np.ndarray,
            *, fixed: np.ndarray, tol_rel: float, max_iter: int,
            ref_force: float) -> tuple[np.ndarray, dict, int]:
    """Newton to equilibrium at fixed external load; `fixed` DOFs immutable."""
    free = np.setdiff1d(np.arange(prob.red.n_red), fixed)
    # Semi-smooth Newton: the residual is piecewise linear in x (linear bulk
    # + max() contact law), so FULL steps with a fresh tangent each iteration
    # terminate once the active set settles.  A line search that accepts
    # non-descent steps only feeds active-set cycling — deliberately absent.
    for it in range(max_iter):
        R, K_c, pressures = prob.residual(x_red, f_ext_red)
        rnorm = float(np.linalg.norm(R[free]))
        if rnorm <= tol_rel * max(ref_force, 1e-12):
            return x_red, pressures, it
        Kt = (prob.K_red + prob.red.T.T @ K_c @ prob.red.T).tocsc()
        lu = splu(Kt[np.ix_(free, free)].tocsc(), permc_spec="MMD_AT_PLUS_A")
        dx = np.zeros(prob.red.n_red)
        dx[free] = lu.solve(-R[free])
        x_red = x_red + dx
    R, _, _ = prob.residual(x_red, f_ext_red)
    raise ConvergenceError(
        f"Newton stalled: |R|={np.linalg.norm(R[free]):.3e} "
        f"after {max_iter} iterations (ref {ref_force:.3e})")


def solve_equilibrium(prob: NonlinearProblem, x_red: np.ndarray,
                      f_ext_red: np.ndarray, *, fixed_extra=(),
                      tol_rel: float = 1e-8, max_iter: int = 25,
                      max_al_outer: int = 8, pen_tol_mm: float = 1e-6
                      ) -> StepResult:
    """Newton + outer augmented-Lagrangian loop at one load level."""
    fixed = np.unique(np.concatenate([prob.dirichlet_red,
                                      np.asarray(fixed_extra, dtype=np.int64)])
                      ) if len(fixed_extra) else prob.dirichlet_red
    ref = float(np.linalg.norm(f_ext_red)) or 1.0
    n_total = 0
    pressures: dict = {}
    for outer in range(max_al_outer):
        x_red, pressures, n_it = _newton(
            prob, x_red, f_ext_red, fixed=fixed,
            tol_rel=tol_rel, max_iter=max_iter, ref_force=ref)
        n_total += n_it
        x_full = prob.red.expand(x_red)
        pen = ct.al_update(prob.states, prob.uz_up, prob.uz_lo, x_full)
        if pen < pen_tol_mm:
            break
    ct.commit_friction(prob.states, prob.ur_up, prob.ur_lo,
                       prob.red.expand(x_red))
    return StepResult(x_red=x_red, load_factor=1.0, pressures=pressures,
                      n_newton=n_total)


def ramp(prob: NonlinearProblem, x_red: np.ndarray,
         f_base_red: np.ndarray, f_ramp_red: np.ndarray, *,
         fixed_extra=(), n_increments: int = 8, tol_rel: float = 1e-8
         ) -> list[StepResult]:
    """Ramp f_base + t*f_ramp for t in (1/n .. 1); adaptive halving on
    divergence (min dt 1/32)."""
    results: list[StepResult] = []
    t, dt = 0.0, 1.0 / n_increments
    while t < 1.0 - 1e-12:
        t_try = min(1.0, t + dt)
        f = f_base_red + t_try * f_ramp_red
        snap = ct.snapshot(prob.states)   # retries must not inherit state
        try:
            res = solve_equilibrium(prob, x_red.copy(), f,
                                    fixed_extra=fixed_extra, tol_rel=tol_rel)
        except ConvergenceError:
            ct.restore(prob.states, snap)
            if dt <= 1.0 / 32.0 + 1e-12:
                raise
            dt *= 0.5
            continue
        res.load_factor = t_try
        results.append(res)
        x_red = res.x_red
        t = t_try
    return results
