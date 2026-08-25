"""surrogate_solve: JointSpec -> Margins via the trained bj-mlp.

STDLIB-ONLY (runs inside NX): boltcalc.analytical.* and the catalogs are
pure stdlib by design; the only numpy in boltcalc lives in fem/, sampling/
and surrogate/ which are never imported here.

Mirrors boltcalc.analytical.oracle.analytical_solve but takes the joint
mechanics (load factor, gapping, stress concentration) from the surrogate;
material strengths, preload uncertainty, thread stripping and factors stay
analytical — exactly the split used in training (the FEM never saw
strengths).

Works with any object exposing predict(x: dict) -> dict (the torch-free
bj_nx.infer.Surrogate or a torch wrapper).
"""

from __future__ import annotations

import math

from boltcalc import DATA_DIR
from boltcalc.analytical import flange, margins, threads
from boltcalc.analytical.oracle import _fsu, _fsy, _grip_mm, _preload_range
from boltcalc_contracts.catalogs import CsvCatalogs
from boltcalc_contracts.jointspec import JointSpec
from boltcalc_contracts.solve import Margins

# Training-space reference modulus.  MUST equal
# boltcalc.sampling.space.E_BOLT_MPA (pinned by tests/unit/test_predict.py);
# duplicated because sampling/ imports numpy which NX does not have.
E_BOLT_MPA = 200000.0

_CATS: CsvCatalogs | None = None


def _cats() -> CsvCatalogs:
    global _CATS
    if _CATS is None:
        _CATS = CsvCatalogs(DATA_DIR)
    return _CATS


def x_from_spec(spec: JointSpec, preload_n: float) -> dict[str, float]:
    """JointSpec -> bj-space-1 input vector.

    E-ratio uses the softer member (conservative); eps_p is the actual bolt
    preload strain, so specs with E_bolt != the training reference still
    map onto the dimensionless space correctly.
    """
    td = threads.thread_data(spec.thread.designation, _cats())
    g = spec.geometry
    grip = g.flange1_thk_mm + g.flange2_thk_mm
    e_member = min(spec.flange1_material.E_mpa, spec.flange2_material.E_mpa)
    e_ratio = e_member / spec.bolt_material.E_mpa
    eps_p = preload_n / (spec.bolt_material.E_mpa * td.At_mm2)
    return {
        "log_d": math.log10(td.d_mm),
        "pitch_ratio": td.pitch_mm / td.d_mm,
        "shank_ratio": math.sqrt(td.At_mm2 / math.pi) / td.d_mm,
        "clamp_ratio": grip / td.d_mm,
        "thk_split": g.flange1_thk_mm / grip,
        "hole_ratio": g.hole_dia_mm / td.d_mm,
        "od_ratio": g.flange_od_mm / td.d_mm,
        "log_E_ratio": math.log10(max(e_ratio, 1e-6)),
        "log_eps_p": math.log10(max(eps_p, 1e-8)),
    }


def surrogate_solve(spec: JointSpec, surrogate) -> Margins:
    errs = spec.validate()
    if errs:
        raise ValueError("; ".join(errs))
    td = threads.thread_data(spec.thread.designation, _cats())
    f = spec.factors
    loads = flange.per_bolt_loads(spec)
    p_ext = loads.axial_force_n
    if spec.geometry.joint_type == "single_bolt":
        p_ext += flange.pressure_end_load(spec)

    p_min, p_max = _preload_range(spec, td)
    mu_min, _ = _cats().friction(spec.preload.friction_class)

    # surrogate at min preload governs separation; at max governs strength
    y_lo = surrogate.predict(x_from_spec(spec, p_min))
    y_hi = surrogate.predict(x_from_spec(spec, p_max))

    phi = 0.5 * (y_lo["phi"] + y_hi["phi"])
    gap_load = y_lo["f_gap_over_fp"] * p_min

    at = td.At_mm2
    # bolt stress at factored load: preload stress * NN concentration + share
    sig_pre_hi = (p_max / at) * y_hi["sig_ax_pre"]
    bolt_load_y = sig_pre_hi * at + f.fs_yield * f.fitting_factor * phi * p_ext
    bolt_load_u = sig_pre_hi * at + f.fs_ult * f.fitting_factor * phi * p_ext
    if f.fs_yield * p_ext > gap_load:
        bolt_load_y = f.fs_yield * f.fitting_factor * p_ext
    if f.fs_ult * p_ext > gap_load:
        bolt_load_u = f.fs_ult * f.fitting_factor * p_ext
    # conical-flexure (prying) adder from the NN gradient KPI
    bend = y_hi["sig_gr_end"] * (max(p_ext, p_max) / at)

    stress_y = bolt_load_y / at + bend
    stress_u = bolt_load_u / at + bend
    ms_yield = margins.margin(spec.bolt_material.Fty_mpa, stress_y)
    ms_ult = margins.margin(spec.bolt_material.Ftu_mpa, stress_u)

    ms_sep = margins.margin(gap_load, f.fs_sep * f.fitting_factor * p_ext) \
        if p_ext > 0 else float("inf")
    if loads.shear_force_n > 0:
        residual = p_min - (1.0 - phi) * p_ext
        ms_slip = margins.margin(mu_min * max(residual, 0.0),
                                 f.fs_yield * f.fitting_factor
                                 * loads.shear_force_n)
    else:
        ms_slip = float("inf")

    # thread stripping: engaged length as in the oracle
    internal = (spec.flange2_material if spec.geometry.tapped
                else spec.nut_material)
    eng = spec.geometry.engagement_length_mm
    if eng is None:
        eng = max(
            threads.min_engagement_tension_before_strip(
                td, spec.bolt_material.Fty_mpa, _fsy(spec.bolt_material)),
            threads.engagement_for_shear_load(
                p_max, _fsu(internal), threads.shear_area_int_per_mm(td)),
            0.8 * td.d_mm,
        )
    cap_e = _fsu(spec.bolt_material) * threads.shear_area_ext_per_mm(td) * eng
    cap_i = _fsu(internal) * threads.shear_area_int_per_mm(td) * eng
    ms_se = margins.margin(cap_e, f.fs_ult * f.fitting_factor * bolt_load_u)
    ms_si = margins.margin(cap_i, f.fs_ult * f.fitting_factor * bolt_load_u)

    grip = _grip_mm(spec)
    kb = at * spec.bolt_material.E_mpa / grip
    km = kb * (1.0 / phi - 1.0) if 0.0 < phi < 1.0 else float("inf")

    d = td.d_mm
    rot = y_hi["rot_norm"] * p_max / (E_BOLT_MPA * d * d)
    return Margins(
        ms_ultimate=ms_ult, ms_yield=ms_yield, ms_separation=ms_sep,
        ms_slip=ms_slip, ms_thread_strip_ext=ms_se, ms_thread_strip_int=ms_si,
        gapping_load_n=gap_load, flange_rotation_deg=math.degrees(rot),
        bolt_stress_mpa=stress_y, bolt_bending_mpa=bend,
        load_factor_phi=phi, k_bolt_n_per_mm=kb, k_member_n_per_mm=km,
        preload_min_n=p_min, preload_max_n=p_max,
    )
