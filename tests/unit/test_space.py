"""bj-space-1: realization, snapping, feasibility, normalization."""

import numpy as np
import pytest

from boltcalc.sampling import space as sp


def test_snap_thread_hits_catalog():
    td = sp.snap_thread(12.0)
    assert td.d_mm == pytest.approx(12.0, rel=0.1)
    td = sp.snap_thread(15.9)
    assert td.designation == "5/8-11 UNC" or abs(td.d_mm - 15.875) < 0.6


def test_realize_roundtrip_ranges():
    rng = np.random.default_rng(0)
    for _ in range(50):
        d = sp.realize(rng.random(len(sp.SAMPLED)))
        x = d.x
        assert set(x) == set(sp.X_NAMES)
        assert 1.9 <= 10 ** x["log_d"] <= 40.0
        assert 0.02 < x["pitch_ratio"] < 0.3
        assert 0.3 < x["shank_ratio"] < 0.5
        assert d.t1_mm + d.t2_mm == pytest.approx(d.grip_mm)
        assert d.preload_n > 0 and d.external_n > d.preload_n


def test_feasibility_screen_mostly_passes():
    rng = np.random.default_rng(1)
    ok = sum(sp.feasible(sp.realize(rng.random(len(sp.SAMPLED))))
             for _ in range(200))
    assert ok > 150   # the box is chosen so most of it is buildable


def test_normalize_y_shapes():
    d = sp.realize(np.full(len(sp.SAMPLED), 0.5))
    kpis = {
        "phi_fem": 0.05, "gapping_load_n": 1.3 * d.preload_n,
        "sigma_axial_preload_mpa": d.preload_n / d.thread.At_mm2,
        "sigma_gradient_preload_mpa": 10.0,
        "sigma_axial_final_mpa": d.external_n / d.thread.At_mm2,
        "sigma_gradient_final_mpa": 30.0,
        "flange1_rotation_rad": 1e-4,
    }
    for i in range(8):
        kpis[f"p_station_{i}"] = 10.0 - i
    y = sp.normalize_y(d, kpis)
    assert set(y) == set(sp.Y_NAMES)
    assert y["sig_ax_pre"] == pytest.approx(1.0)
    assert y["sig_ax_end"] == pytest.approx(1.0)
    assert y["f_gap_over_fp"] == pytest.approx(1.3)
    assert np.isfinite([y[f"p{i}"] for i in range(8)]).all()
