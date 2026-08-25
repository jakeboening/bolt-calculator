"""Torque <-> preload, installation stresses, turn-of-nut.

Basis: MIL-HDBK-60 (1990) Eq. 100.5.1 and section 5.5.1.  The torque
factor uses the same friction coefficient for thread and bearing:

    T = P * ( p/(2*pi) + D * (0.92*mu/(2*cos(alpha/2)) + 0.625*mu) )

All torques N*mm, forces N, stresses MPa.
"""

from __future__ import annotations

import math

from boltcalc.analytical.threads import ThreadData


def torque_factor_mm(t: ThreadData, mu: float) -> float:
    """T/P (mm): effective moment arm per unit preload."""
    half_angle = math.radians(t.angle_deg / 2.0)
    return (t.pitch_mm / (2.0 * math.pi)
            + t.d_mm * (0.92 * mu / (2.0 * math.cos(half_angle)) + 0.625 * mu))


def torque_from_preload(preload_n: float, t: ThreadData, mu: float) -> float:
    return preload_n * torque_factor_mm(t, mu)


def preload_from_torque(torque_nmm: float, t: ThreadData, mu: float) -> float:
    return torque_nmm / torque_factor_mm(t, mu)


def torque_with_uncertainty(torque_nmm: float, wrench_unc: float) -> float:
    """Upper wrench setting so the *lower* bound still delivers the target:
    T*(1+u)/(1-u)."""
    return torque_nmm * (1.0 + wrench_unc) / (1.0 - wrench_unc)


def installed_preload_range(preload_target_n: float, t: ThreadData,
                            mu_min: float, mu_max: float,
                            wrench_unc: float) -> tuple[float, float]:
    """(min, max) preload actually installed.

    Torque is specified at mu_max so a sticky joint still reaches target;
    max preload occurs at the high wrench setting on a slippery (mu_min)
    joint.
    """
    t_nom = torque_from_preload(preload_target_n, t, mu_max)
    t_hi = torque_with_uncertainty(t_nom, wrench_unc)
    p_min = preload_from_torque(t_nom, t, mu_max)   # == preload_target_n
    p_max = preload_from_torque(t_hi, t, mu_min)
    return p_min, p_max


def torque_callout(preload_target_n: float, t: ThreadData, mu_max: float,
                   wrench_unc: float) -> tuple[float, float]:
    """(nominal, plus_minus) torque in N*mm (midpoint of nominal and high)."""
    t_nom = torque_from_preload(preload_target_n, t, mu_max)
    t_hi = torque_with_uncertainty(t_nom, wrench_unc)
    mid = (t_hi + t_nom) / 2.0
    return mid, wrench_unc * mid


def install_von_mises_un(preload_n: float, t: ThreadData, mu: float) -> float:
    """Installation von Mises stress, UN thread form (MIL-HDBK-60 5.5.1)."""
    sigma = preload_n / t.At_mm2
    ratio = t.pitch_mm / t.D2_mm
    tau_term = (1.96 + 2.31 * mu) / (1.0 - 0.325 * ratio) - 1.96
    return sigma * math.sqrt(1.0 + 3.0 * tau_term ** 2)


def install_von_mises_unj(preload_n: float, t: ThreadData, mu: float) -> float:
    """Installation von Mises stress, UNJ thread form (MIL-HDBK-60 5.5.1)."""
    sigma = preload_n / t.At_mm2
    ratio = t.pitch_mm / t.D2_mm
    return sigma * math.sqrt(1.0 + 3.0 * (0.637 * ratio + 2.31 * mu) ** 2)


def turn_of_nut_deg(preload_n: float, t: ThreadData, grip_mm: float,
                    E_bolt_mpa: float) -> float:
    """Nut rotation from snug to reach preload."""
    return (360.0 * preload_n * grip_mm) / (t.pitch_mm * t.At_mm2 * E_bolt_mpa)


def elongation_mm(preload_n: float, t: ThreadData, grip_mm: float,
                  E_bolt_mpa: float) -> float:
    """Fastener stretch at preload."""
    return (preload_n / t.At_mm2) * (grip_mm / E_bolt_mpa)
