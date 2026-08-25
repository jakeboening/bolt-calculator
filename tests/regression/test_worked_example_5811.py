"""Regression: 5/8-11 UNC worked example (A286 into 304 SST, Krytox 240).

Fixture units are US customary (lbf/in/psi); boltcalc is mm/N/MPa, so
every comparison converts at the edge.  Tolerance is 1e-6 relative: pure
algebra plus CSV rounding noise.
"""

import json
import math
from pathlib import Path

import pytest

from boltcalc import DATA_DIR
from boltcalc.analytical import margins, preload, stiffness, threads
from boltcalc.units import (
    IN2_TO_MM2, IN_TO_MM, INLBF_TO_NMM, LBF_TO_N, MPA_TO_PSI, PSI_TO_MPA,
)
from boltcalc_contracts.catalogs import CsvCatalogs

FIXTURE = json.loads(
    (Path(__file__).resolve().parent.parent / "fixtures" / "worked_example_5811_unc.json")
    .read_text(encoding="utf-8"))
IN = FIXTURE["inputs"]
MAT = FIXTURE["materials"]
JNT = FIXTURE["joint"]
EXP = FIXTURE["expected"]

REL = 1e-6


@pytest.fixture(scope="module")
def td() -> threads.ThreadData:
    return threads.thread_data("5/8-11 UNC", CsvCatalogs(DATA_DIR))


# fixture-native (lbf/in/psi) quantities converted once
P0_N = IN["preload_lbf"] * LBF_TO_N
PEXT_N = IN["applied_tensile_load_lbf"] * LBF_TO_N
C = IN["joint_factor_c"]
PRY = IN["prying_factor"]
FOSY = IN["fos_yield"]
FOSU = IN["fos_ultimate"]
UNC = IN["wrench_uncertainty"]
MU_MIN, MU_MAX = EXP["mu_min"], EXP["mu_max"]

FTY_B = MAT["Fty_ext_psi"] * PSI_TO_MPA
FSY_B = MAT["Fsy_ext_psi"] * PSI_TO_MPA
FTU_B = MAT["Ftu_ext_psi"] * PSI_TO_MPA
FSU_B = MAT["Fsu_ext_psi"] * PSI_TO_MPA
FSY_I = MAT["Fsy_int_psi"] * PSI_TO_MPA
FSU_I = MAT["Fsu_int_psi"] * PSI_TO_MPA


def eq(value_si, expected_native, to_native, rel=REL):
    assert value_si * to_native == pytest.approx(expected_native, rel=rel)


# ---- thread geometry (col K) -------------------------------------------

def test_table_lookups(td):
    assert 1.0 / td.pitch_mm * IN_TO_MM == pytest.approx(EXP["n_tpi"], rel=REL)
    eq(td.Knmax_mm, EXP["Knmax_in"], 1 / IN_TO_MM)
    eq(td.Esmin_mm, EXP["Esmin_in"], 1 / IN_TO_MM)
    eq(td.At_mm2, EXP["At_in2"], 1 / IN2_TO_MM2)
    eq(td.d_mm, EXP["D_basic_in"], 1 / IN_TO_MM)
    eq(td.Dsmin_mm, EXP["Dsmin_in"], 1 / IN_TO_MM)
    eq(td.Enmax_mm, EXP["Enmax_in"], 1 / IN_TO_MM)
    eq(td.D2_mm, EXP["D2_basic_in"], 1 / IN_TO_MM)
    assert td.angle_deg == EXP["thread_angle_deg"]


def test_shear_areas_per_length(td):
    # mm^2/mm -> in^2/in is a straight length ratio
    eq(threads.shear_area_ext_per_mm(td), EXP["shear_area_ext_in2_per_in"],
       1 / IN_TO_MM)
    eq(threads.shear_area_int_per_mm(td), EXP["shear_area_int_in2_per_in"],
       1 / IN_TO_MM)


# ---- separation / fastener loads / margins (col E) ----------------------

def test_separation_load():
    eq(margins.separation_load(P0_N, C), EXP["separation_load_lbf"], 1 / LBF_TO_N)


def test_total_fastener_loads(td):
    fy = margins.total_fastener_load(P0_N, C, PEXT_N, FOSY, PRY)
    fu = margins.total_fastener_load(P0_N, C, PEXT_N, FOSU, PRY)
    eq(fy, EXP["total_load_yield_lbf"], 1 / LBF_TO_N)
    eq(fu, EXP["total_load_ult_lbf"], 1 / LBF_TO_N)
    eq(fy / td.At_mm2, EXP["stress_yield_psi"], MPA_TO_PSI)
    eq(fu / td.At_mm2, EXP["stress_ult_psi"], MPA_TO_PSI)
    assert margins.margin(FTY_B, fy / td.At_mm2) == pytest.approx(
        EXP["ms_tension_yield"], rel=REL)
    assert margins.margin(FTU_B, fu / td.At_mm2) == pytest.approx(
        EXP["ms_tension_ult"], rel=REL)


def test_min_engagement_lengths(td):
    eq(threads.min_engagement_tension_before_strip(td, FTY_B, FSY_B),
       EXP["min_length_tension_yield_in"], 1 / IN_TO_MM)
    L = threads.min_engagement_tension_before_strip(td, FTY_B, FSY_B)
    assert L / td.pitch_mm == pytest.approx(EXP["min_threads_tension_yield"], rel=REL)

    fy = margins.total_fastener_load(P0_N, C, PEXT_N, FOSY, PRY)
    fu = margins.total_fastener_load(P0_N, C, PEXT_N, FOSU, PRY)
    as_e = threads.shear_area_ext_per_mm(td)
    as_i = threads.shear_area_int_per_mm(td)
    eq(threads.engagement_for_shear_load(fy, FSY_B, as_e, FOSY),
       EXP["min_length_ext_yield_in"], 1 / IN_TO_MM)
    eq(threads.engagement_for_shear_load(fy, FSY_I, as_i, FOSY),
       EXP["min_length_int_yield_in"], 1 / IN_TO_MM)
    eq(threads.engagement_for_shear_load(fu, FSU_B, as_e, FOSU),
       EXP["min_length_ext_ult_in"], 1 / IN_TO_MM)


def test_min_engagement_int_ult_corrected(td):
    """The source example divided by Dsmin (a diameter) instead of internal
    shear area per length; see fixture known_bugs.  Assert our value matches
    the corrected formula and not the published example's engagement."""
    fu = margins.total_fastener_load(P0_N, C, PEXT_N, FOSU, PRY)
    as_i = threads.shear_area_int_per_mm(td)
    ours = threads.engagement_for_shear_load(fu, FSU_I, as_i, FOSU)
    corrected_in = (EXP["total_load_ult_lbf"]
                    / (EXP["shear_area_int_in2_per_in"] * MAT["Fsu_int_psi"])
                    * FOSU)
    assert ours / IN_TO_MM == pytest.approx(corrected_in, rel=REL)
    assert ours / IN_TO_MM != pytest.approx(EXP["min_length_int_ult_in"], rel=0.05)


# ---- torque <-> preload (col H) -----------------------------------------

def test_torque_from_preload(td):
    eq(preload.torque_from_preload(P0_N, td, MU_MAX), EXP["torque_mu_max"],
       1 / INLBF_TO_NMM)
    eq(preload.torque_from_preload(P0_N, td, MU_MIN), EXP["torque_mu_min"],
       1 / INLBF_TO_NMM)


def test_torque_uncertainty_and_callout(td):
    t_nom = preload.torque_from_preload(P0_N, td, MU_MAX)
    eq(preload.torque_with_uncertainty(t_nom, UNC),
       EXP["torque_with_uncertainty"], 1 / INLBF_TO_NMM)
    mid, pm = preload.torque_callout(P0_N, td, MU_MAX, UNC)
    assert round(mid / INLBF_TO_NMM) == EXP["torque_rounded"]
    nominal_s, pm_s = EXP["torque_callout"].split("+/-")
    assert round(mid / INLBF_TO_NMM) == int(nominal_s)
    assert math.floor(pm / INLBF_TO_NMM) == int(pm_s)


def test_installed_preload_range(td):
    p_min, p_max = preload.installed_preload_range(P0_N, td, MU_MIN, MU_MAX, UNC)
    eq(p_min, EXP["installed_preload_min_lbf"], 1 / LBF_TO_N)
    eq(p_max, EXP["installed_preload_max_lbf"], 1 / LBF_TO_N)


def test_install_von_mises(td):
    _, p_max = preload.installed_preload_range(P0_N, td, MU_MIN, MU_MAX, UNC)
    vm_un = preload.install_von_mises_un(p_max, td, MU_MIN)
    vm_unj = preload.install_von_mises_unj(p_max, td, MU_MIN)
    eq(vm_un, EXP["install_vm_un_psi"], MPA_TO_PSI)
    eq(vm_unj, EXP["install_vm_unj_psi"], MPA_TO_PSI)
    assert margins.margin(FTY_B, vm_un) == pytest.approx(EXP["ms_install_un_yield"], rel=REL)
    assert margins.margin(FTU_B, vm_un) == pytest.approx(EXP["ms_install_un_ult"], rel=REL)
    assert margins.margin(FTY_B, vm_unj) == pytest.approx(EXP["ms_install_unj_yield"], rel=REL)
    assert margins.margin(FTU_B, vm_unj) == pytest.approx(EXP["ms_install_unj_ult"], rel=REL)


def test_engagement_at_installed_preload(td):
    """Engaged length so the internal material does not strip at max
    installed preload, over each thread's shear area."""
    _, p_max = preload.installed_preload_range(P0_N, td, MU_MIN, MU_MAX, UNC)
    as_e = threads.shear_area_ext_per_mm(td)
    as_i = threads.shear_area_int_per_mm(td)
    eq(threads.engagement_for_shear_load(p_max, FSU_I, as_e),
       EXP["eng_length_ext_install_in"], 1 / IN_TO_MM)
    eq(threads.engagement_for_shear_load(p_max, FSU_I, as_i),
       EXP["eng_length_int_install_in"], 1 / IN_TO_MM)
    L_e = threads.engagement_for_shear_load(p_max, FSU_I, as_e)
    assert L_e / td.pitch_mm == pytest.approx(EXP["eng_threads_ext_install"], rel=REL)


def test_turn_of_nut_and_elongation(td):
    grip = JNT["L_joint_in"] * IN_TO_MM
    e_bolt = JNT["E_bolt_psi"] * PSI_TO_MPA
    assert preload.turn_of_nut_deg(P0_N, td, grip, e_bolt) == pytest.approx(
        EXP["turn_of_nut_deg"], rel=REL)
    eq(preload.elongation_mm(P0_N, td, grip, e_bolt), EXP["elongation_in"],
       1 / IN_TO_MM)


def test_hoop_load(td):
    fy = margins.total_fastener_load(P0_N, C, PEXT_N, FOSY, PRY)
    eq(threads.hoop_load(fy, td), EXP["hoop_load_lbf"], 1 / LBF_TO_N)


# ---- GD&T ---------------------------------------------------------------

def test_positional_tolerance(td):
    hole = EXP["clearance_hole_in"] * IN_TO_MM
    tol = IN["position_tol_in"] * IN_TO_MM
    eq(threads.positional_tolerance(hole, tol, td.d_mm, floating=False),
       EXP["postol_fixed_close_in"], 1 / IN_TO_MM)
    eq(threads.positional_tolerance(hole, tol, td.d_mm, floating=True),
       EXP["postol_floating_close_in"], 1 / IN_TO_MM)


# ---- Member stiffness / joint factor C ----------------------------------

def _kb():
    return stiffness.bolt_stiffness(EXP["At_in2"] * IN2_TO_MM2,
                                    JNT["E_bolt_psi"] * PSI_TO_MPA,
                                    JNT["L_joint_in"] * IN_TO_MM)


def test_c_simple_cylinder():
    km = stiffness.member_stiffness_cylinder(
        JNT["D_bolt_in"] * IN_TO_MM, JNT["L_joint_in"] * IN_TO_MM,
        JNT["E_member_psi"] * PSI_TO_MPA)
    assert stiffness.joint_factor(_kb(), km) == pytest.approx(
        JNT["c_simple_cylinder"], rel=REL)


def test_c_cones_no_washer():
    km = stiffness.member_stiffness_cones(
        JNT["d_head_in"] * IN_TO_MM, JNT["d_hole_in"] * IN_TO_MM,
        JNT["L_joint_in"] * IN_TO_MM, JNT["E_member_psi"] * PSI_TO_MPA)
    assert stiffness.joint_factor(_kb(), km) == pytest.approx(
        JNT["c_cones_no_washer"], rel=REL)


def test_c_cones_with_washer():
    km = stiffness.member_stiffness_cones_washer(
        JNT["d_head_in"] * IN_TO_MM, JNT["d_hole_in"] * IN_TO_MM,
        JNT["L_joint_in"] * IN_TO_MM, JNT["washer_thk_in"] * IN_TO_MM,
        JNT["E_washer_psi"] * PSI_TO_MPA, JNT["E_member_psi"] * PSI_TO_MPA)
    assert stiffness.joint_factor(_kb(), km) == pytest.approx(
        JNT["c_cones_washer"], rel=REL)


def test_c_shigley_820():
    km = stiffness.member_stiffness_shigley(
        JNT["d_hole_in"] * IN_TO_MM, JNT["d_head_in"] * IN_TO_MM,
        JNT["L_joint_in"] * IN_TO_MM, JNT["E_member_psi"] * PSI_TO_MPA)
    k_native = km / (LBF_TO_N / IN_TO_MM)
    assert k_native == pytest.approx(JNT["k_shigley_lbf_per_in"], rel=REL)
    assert stiffness.joint_factor(_kb(), km) == pytest.approx(
        JNT["c_shigley_820"], rel=REL)
