"""fem_solve: two-step (preload -> service ramp) bolted-joint solution.

Load path of the modeled test configuration:
  * FLANGE2_BOTTOM held (u_z = 0)  — reaction support
  * preload applied through the shank cut (conjugate force on the g DOF)
  * external tension pulled +z on FLANGE1_TOP, ramped in increments

Forces inside the kernel/contact are PER RADIAN; all KPIs reported here are
physical (multiplied by 2*pi).  Units mm/MPa/N.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass

import numpy as np

from boltcalc import DATA_DIR
from boltcalc.fem import contact as ct
from boltcalc.fem import kernel, mesh_blocks
from boltcalc.fem.kernel import FemContext
from boltcalc.fem.model import build_single_bolt
from boltcalc.fem.newton import NonlinearProblem, ramp, solve_equilibrium
from boltcalc.fem.preload_fem import build_reduction
from boltcalc_contracts.catalogs import CsvCatalogs
from boltcalc_contracts.jointspec import JointSpec

TWO_PI = 2.0 * math.pi

_CATS: CsvCatalogs | None = None


def _cats() -> CsvCatalogs:
    global _CATS
    if _CATS is None:
        _CATS = CsvCatalogs(DATA_DIR)
    return _CATS


@dataclass
class JointFemResult:
    kpis: dict[str, float]
    history: list[dict[str, float]]      # per increment
    wall_s: float
    converged: bool


def _bolt_tension_fn(prob):
    def N_of(x_red) -> float:
        f_c, _, _ = prob.contact_eval(x_red)
        val = (prob.K_red @ x_red - prob.red.reduce_vector(f_c))[prob.red.g_index]
        return TWO_PI * float(val)
    return N_of


def fem_solve(spec: JointSpec, *, level: int = 1, n_increments: int = 8,
              preload_n: float | None = None,
              external_n: float | None = None,
              mu_override: float | None = None) -> JointFemResult:
    """Solve preload + external-tension ramp; return KPI dict + history."""
    t0 = time.perf_counter()

    model, jm = build_single_bolt(spec, level=level, contact=True,
                                  preload_cut=True)
    ctx = FemContext(model)
    red = build_reduction(ctx, jm)
    K = kernel.assemble_stiffness(ctx)
    K_red = red.reduce_matrix(K)

    # contact states — FRICTIONLESS by default: slip margins are analytical,
    # and radial microslip friction barely moves the axial KPIs (Phi,
    # gapping) while inviting stick/slip cycling in the Newton loop.
    # mu_override enables Coulomb friction for studies that need it.
    mu = mu_override if mu_override is not None else 0.0
    E_ref = min(spec.flange1_material.E_mpa, spec.flange2_material.E_mpa)
    h_ref = jm.params.d_nom_mm / (8.0 * level)
    eps_n, eps_t = ct.default_penalties(E_ref, h_ref)
    states = [ct.ContactState(surface=s, eps_n=eps_n, eps_t=eps_t, mu=mu)
              for s in jm.contact.values()]

    # Dirichlet: axis u_r, support u_z (reduced indices)
    D_full = np.concatenate([
        ctx.dofs_on(mesh_blocks.AXIS, 0),
        ctx.dofs_on(mesh_blocks.FLANGE2_BOTTOM, 1),
    ])
    prob = NonlinearProblem.create(ctx, K_red, red, states,
                                   red.reduce_dofs(D_full))

    # loads
    if preload_n is None:
        p = spec.preload
        if p.direct_force_n is not None:
            preload_n = p.direct_force_n
        else:
            raise ValueError("fem_solve needs an explicit preload force "
                             "(direct method or preload_n=)")
    if external_n is None:
        external_n = spec.loads.axial_force_n
    if external_n <= 0:
        raise ValueError("external axial load must be positive for the ramp")

    # step 1: preload via g-conjugate force (per radian)
    f_pre_red = np.zeros(red.n_red)
    f_pre_red[red.g_index] = preload_n / TWO_PI
    x0 = np.zeros(red.n_red)
    res1 = solve_equilibrium(prob, x0, f_pre_red)
    N_of = _bolt_tension_fn(prob)
    n_after_preload = N_of(res1.x_red)

    if_joint = next(st for st in states
                    if st.surface.name == mesh_blocks.IF_JOINT)
    clamp_after_preload = ct.surface_force_n(if_joint)

    # step 2: lock g, ramp external pull on flange1 top
    f_ext_full = kernel.pressure_vector(
        ctx, mesh_blocks.FLANGE1_TOP, -1.0)          # unit pressure, +z pull
    # scale so that total pulled force equals external_n (physical)
    unit_force = TWO_PI * float(f_ext_full.sum())
    f_ext_full *= external_n / unit_force
    f_ramp_red = red.reduce_vector(f_ext_full)
    # keep g's step-1 value locked; drop the preload force (the constraint
    # carries it now)
    g_fix = [red.g_index]


    history = []
    converged = True
    try:
        steps = ramp(prob, res1.x_red, _base_with_g(res1, red), f_ramp_red,
                     fixed_extra=g_fix, n_increments=n_increments)
    except Exception:
        steps = []
        converged = False

    joint_area = if_joint.surface.area
    for s in steps:
        p_joint = s.pressures.get(mesh_blocks.IF_JOINT)
        if p_joint is None:
            p_joint = np.zeros_like(joint_area)
        history.append({
            "t": s.load_factor,
            "F_ext_n": s.load_factor * external_n,
            "N_bolt_n": N_of(s.x_red),
            # per-increment clamp from the converged contact pressures (the
            # state object holds only the FINAL multipliers)
            "clamp_n": TWO_PI * float(np.sum(p_joint * joint_area)),
            "p_inner_edge": float(np.mean(p_joint[:2])),
            "p_outer_edge": float(np.mean(p_joint[-2:])),
            "n_newton": s.n_newton,
        })

    kpis = _extract_kpis(spec, jm, preload_n, external_n,
                         n_after_preload, clamp_after_preload, history)

    # field KPIs: interface pressure profile at preload, shank stresses,
    # plate rotation at full load
    from boltcalc.fem import kpis as kp
    p_joint_pre = res1.pressures.get(mesh_blocks.IF_JOINT)
    if p_joint_pre is not None:
        stations = kp.pressure_stations(if_joint.surface, p_joint_pre)
        for i, v in enumerate(stations):
            kpis[f"p_station_{i}"] = float(v)
    x_pre_full = red.expand(res1.x_red)
    a, ggrad = kp.worst_shank_stress(ctx, x_pre_full, jm)
    kpis["sigma_axial_preload_mpa"] = a
    kpis["sigma_gradient_preload_mpa"] = ggrad
    if steps:
        x_end_full = red.expand(steps[-1].x_red)
        a, gr = kp.worst_shank_stress(ctx, x_end_full, jm)
        kpis["sigma_axial_final_mpa"] = a
        kpis["sigma_gradient_final_mpa"] = gr
        kpis["flange1_rotation_rad"] = kp.flange1_rotation_rad(
            ctx, x_end_full, jm)

    return JointFemResult(kpis=kpis, history=history,
                          wall_s=time.perf_counter() - t0,
                          converged=converged and bool(history))


def _base_with_g(res1, red) -> np.ndarray:
    """Zero external force in step 2 (constraint carries the preload)."""
    return np.zeros(red.n_red)


def _extract_kpis(spec, jm, preload_n, external_n, n_pre, clamp_pre,
                  history) -> dict[str, float]:
    kpis = {
        "preload_in_n": preload_n,
        "bolt_tension_after_preload_n": n_pre,
        "clamp_force_after_preload_n": clamp_pre,
    }
    if len(history) >= 2:
        # ramp finite difference over the first increments — diagnostic only
        dN = history[1]["N_bolt_n"] - history[0]["N_bolt_n"]
        dF = history[1]["F_ext_n"] - history[0]["F_ext_n"]
        kpis["phi_fem_fd"] = dN / dF if dF else float("nan")
    if history:
        # gapping = external load at which the total interface clamp force
        # reaches zero (matches the analytical separation-load definition;
        # in the linear regime clamp = P0 - (1-Phi)*F).  Edge pressures are
        # diagnostics only — an edge that starts open (plate bending under
        # preload) never counts as "gapping".
        clamp_series = [(0.0, clamp_pre)] \
            + [(h["F_ext_n"], h["clamp_n"]) for h in history]
        kpis["gapping_load_n"] = _zero_crossing(clamp_series)

        # working-range secant load factor: (N(F/2) - P0)/(F/2) at half the
        # gapping load.  The infinitesimal tangent at F=0+ can be NEGATIVE
        # (outer-face load introduction bends the plates and momentarily
        # unloads the bolt — VDI's load-introduction factor n); the secant is
        # the margin-relevant and mesh-stable quantity.
        f_gap = kpis["gapping_load_n"]
        f_half = 0.5 * min(f_gap, external_n) if np.isfinite(f_gap) \
            else 0.5 * external_n
        fs = np.array([0.0] + [h["F_ext_n"] for h in history])
        ns = np.array([preload_n] + [h["N_bolt_n"] for h in history])
        n_half = float(np.interp(f_half, fs, ns))
        kpis["phi_fem"] = (n_half - preload_n) / f_half if f_half > 0 else float("nan")
        for key in ("p_inner_edge", "p_outer_edge"):
            series = [(h["F_ext_n"], h[key]) for h in history]
            kpis[f"gap_load_{key}_n"] = _zero_crossing(series)
        kpis["clamp_at_end_n"] = history[-1]["clamp_n"]
        kpis["bolt_tension_at_end_n"] = history[-1]["N_bolt_n"]
    return kpis


def _zero_crossing(series: list[tuple[float, float]]) -> float:
    prev_f, prev_p = series[0]
    if prev_p <= 0.0:
        return float("inf")   # started open: never "gaps"
    # values below 0.1% of the initial magnitude count as "reached zero"
    # (the AL contact leaves O(eps*pen_tol) residue on the last increment
    # before full separation), but interpolation still targets p = 0.
    thresh = 1.0e-3 * prev_p
    for f, p in series[1:]:
        if p <= thresh:
            frac = prev_p / (prev_p - p) if prev_p != p else 1.0
            return prev_f + frac * (f - prev_f)
        prev_f, prev_p = f, p
    return float("inf")
