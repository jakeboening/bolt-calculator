"""analytical_solve(JointSpec) -> Margins — the one-call analytical solution.

Roles:
  * validation oracle for the FEM solver (M2/M3 gates),
  * fallback solve path when no trained surrogate is available,
  * sanity band for surrogate predictions.

Conservative single-estimate choices: Shigley 8-20 member stiffness, worst
installed preload for strength margins, minimum installed preload for
separation/slip margins.
"""

from __future__ import annotations

import math

from boltcalc import DATA_DIR
from boltcalc.analytical import flange, margins, preload, stiffness, threads
from boltcalc_contracts.catalogs import CsvCatalogs
from boltcalc_contracts.jointspec import JointSpec, MaterialRef
from boltcalc_contracts.solve import Margins

_CATS: CsvCatalogs | None = None


def _cats() -> CsvCatalogs:
    global _CATS
    if _CATS is None:
        _CATS = CsvCatalogs(DATA_DIR)
    return _CATS


def _fsu(m: MaterialRef) -> float:
    return m.Fsu_mpa if m.Fsu_mpa is not None else 0.57 * m.Ftu_mpa


def _fsy(m: MaterialRef) -> float:
    return m.Fsy_mpa if m.Fsy_mpa is not None else 0.577 * m.Fty_mpa


def _grip_mm(spec: JointSpec) -> float:
    g = spec.geometry
    grip = g.flange1_thk_mm + g.flange2_thk_mm
    if g.washer is not None:
        grip += g.washer.thk_mm
    if g.gasket is not None:
        grip += g.gasket.thk_mm
    return grip


def _preload_range(spec: JointSpec, td: threads.ThreadData) -> tuple[float, float]:
    p = spec.preload
    mu_min, mu_max = _cats().friction(p.friction_class)
    if p.method == "direct":
        f = p.direct_force_n
        return f * (1.0 - p.tool_scatter), f * (1.0 + p.tool_scatter)
    if p.method == "percent_yield":
        f = p.percent_yield * spec.bolt_material.Fty_mpa * td.At_mm2
        return f * (1.0 - p.tool_scatter), f * (1.0 + p.tool_scatter)
    if p.method == "torque":
        lo = preload.preload_from_torque(p.torque_nmm, td, mu_max)
        hi = preload.preload_from_torque(
            preload.torque_with_uncertainty(p.torque_nmm, p.tool_scatter),
            td, mu_min)
        return lo, hi
    if p.method == "turn_of_nut":
        grip = _grip_mm(spec)
        f = (p.turn_deg / 360.0) * td.pitch_mm * td.At_mm2 \
            * spec.bolt_material.E_mpa / grip
        return f * (1.0 - p.tool_scatter), f * (1.0 + p.tool_scatter)
    raise ValueError(f"unknown preload method {p.method!r}")


def _member_stiffness(spec: JointSpec, grip: float) -> float:
    g = spec.geometry
    d_w = 1.5 * spec.thread.d_nom_mm  # bearing face dia heuristic (VDI dw)
    e_m = min(spec.flange1_material.E_mpa, spec.flange2_material.E_mpa)
    km = stiffness.member_stiffness_shigley(g.hole_dia_mm, d_w, grip, e_m)
    if g.gasket is not None:
        a_g = math.pi / 4.0 * (g.gasket.od_mm ** 2 - g.gasket.id_mm ** 2)
        k_g = a_g * g.gasket.E_mpa / g.gasket.thk_mm
        km = 1.0 / (1.0 / km + 1.0 / k_g)
    return km


def analytical_solve(spec: JointSpec) -> Margins:
    errs = spec.validate()
    if errs:
        raise ValueError("; ".join(errs))
    td = threads.thread_data(spec.thread.designation, _cats())
    f = spec.factors
    loads = flange.per_bolt_loads(spec)
    p_ext = loads.axial_force_n
    if spec.geometry.joint_type == "single_bolt":
        p_ext += flange.pressure_end_load(spec)

    grip = _grip_mm(spec)
    kb = stiffness.bolt_stiffness(td.At_mm2, spec.bolt_material.E_mpa, grip)
    km = _member_stiffness(spec, grip)
    phi = stiffness.joint_factor(kb, km, loads.load_plane_factor)

    p_min, p_max = _preload_range(spec, td)
    mu_min, _ = _cats().friction(spec.preload.friction_class)

    # thermal preload shift (positive delta_t with members outgrowing bolt
    # raises clamp; conservative signs applied to both bounds)
    if loads.delta_t_k and spec.bolt_material.alpha_per_k:
        a_b = spec.bolt_material.alpha_per_k
        a_m = (spec.flange1_material.alpha_per_k or a_b)
        d_f = (a_m - a_b) * loads.delta_t_k * grip * kb * km / (kb + km)
        p_min += min(d_f, 0.0)
        p_max += max(d_f, 0.0)

    # strength: worst (max) preload plus factored share of external load
    bolt_load_y = p_max + f.fs_yield * f.fitting_factor * phi * p_ext
    bolt_load_u = p_max + f.fs_ult * f.fitting_factor * phi * p_ext
    sep = margins.separation_load(p_min, phi)
    if f.fs_yield * p_ext > sep:
        bolt_load_y = f.fs_yield * f.fitting_factor * p_ext
    if f.fs_ult * p_ext > sep:
        bolt_load_u = f.fs_ult * f.fitting_factor * p_ext

    stress_y = bolt_load_y / td.At_mm2
    stress_u = bolt_load_u / td.At_mm2
    ms_yield = margins.margin(spec.bolt_material.Fty_mpa, stress_y)
    ms_ult = margins.margin(spec.bolt_material.Ftu_mpa, stress_u)

    # separation & slip on minimum preload
    ms_sep = margins.margin(sep, f.fs_sep * f.fitting_factor * p_ext) \
        if p_ext > 0 else float("inf")
    if loads.shear_force_n > 0:
        residual_clamp = p_min - (1.0 - phi) * p_ext
        slip_cap = mu_min * max(residual_clamp, 0.0)
        ms_slip = margins.margin(slip_cap,
                                 f.fs_yield * f.fitting_factor * loads.shear_force_n)
    else:
        ms_slip = float("inf")

    # thread stripping over the actual engaged length
    eng = spec.geometry.engagement_length_mm
    if eng is None:
        internal = (spec.flange2_material if spec.geometry.tapped
                    else spec.nut_material)
        eng = max(
            threads.min_engagement_tension_before_strip(
                td, spec.bolt_material.Fty_mpa, _fsy(spec.bolt_material)),
            threads.engagement_for_shear_load(
                p_max, _fsu(internal), threads.shear_area_int_per_mm(td)),
            0.8 * td.d_mm,
        )
    internal_mat = (spec.flange2_material if spec.geometry.tapped
                    else spec.nut_material)
    cap_ext = _fsu(spec.bolt_material) * threads.shear_area_ext_per_mm(td) * eng
    cap_int = _fsu(internal_mat) * threads.shear_area_int_per_mm(td) * eng
    ms_strip_e = margins.margin(cap_ext, f.fs_ult * f.fitting_factor * bolt_load_u)
    ms_strip_i = margins.margin(cap_int, f.fs_ult * f.fitting_factor * bolt_load_u)

    gap_load = sep
    return Margins(
        ms_ultimate=ms_ult,
        ms_yield=ms_yield,
        ms_separation=ms_sep,
        ms_slip=ms_slip,
        ms_thread_strip_ext=ms_strip_e,
        ms_thread_strip_int=ms_strip_i,
        gapping_load_n=gap_load,
        flange_rotation_deg=0.0,          # analytical layer has no rotation model
        bolt_stress_mpa=stress_y,
        bolt_bending_mpa=0.0,             # FEM-only KPI
        load_factor_phi=phi,
        k_bolt_n_per_mm=kb,
        k_member_n_per_mm=km,
        preload_min_n=p_min,
        preload_max_n=p_max,
    )
