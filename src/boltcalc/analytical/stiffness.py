"""Bolt and member stiffness; joint (load) factor.

Four independent member-stiffness estimates, bracketing reality from stiff
(simple cylinder) to soft (cones with a soft washer).  The Shigley Eq. 8-20
frustum is the recommended single estimate and the value the FEM back-out
is validated against.

All stiffness N/mm, lengths mm, moduli MPa.
"""

from __future__ import annotations

import math


def bolt_stiffness(At_mm2: float, E_mpa: float, grip_mm: float) -> float:
    """kb = At*E/L (shank-threaded, single-area model)."""
    return At_mm2 * E_mpa / grip_mm


def member_stiffness_cylinder(d_bolt_mm: float, grip_mm: float,
                              E_mpa: float) -> float:
    """Method 1: 3D-diameter cylinder (Edwards & McKee 1991, p. 476)."""
    area = math.pi / 4.0 * ((3.0 * d_bolt_mm) ** 2 - d_bolt_mm ** 2)
    return area * E_mpa / grip_mm


def member_stiffness_cones(d_head_mm: float, d_hole_mm: float, grip_mm: float,
                           E_mpa: float) -> float:
    """Method 2: 45-deg truncated cones as an equivalent cylinder."""
    area = math.pi / 4.0 * ((d_head_mm + grip_mm / 2.0) ** 2 - d_hole_mm ** 2)
    return area * E_mpa / grip_mm


def member_stiffness_cones_washer(d_head_mm: float, d_hole_mm: float,
                                  grip_mm: float, washer_thk_mm: float,
                                  E_washer_mpa: float,
                                  E_flange_mpa: float) -> float:
    """Method 3: washer frustum in series with the flange frustum."""
    a_w = math.pi / 4.0 * ((d_head_mm + washer_thk_mm) ** 2 - d_hole_mm ** 2)
    k_w = a_w * E_washer_mpa / washer_thk_mm
    a_f = math.pi / 4.0 * (
        (d_head_mm + 2.0 * washer_thk_mm + (grip_mm - washer_thk_mm)) ** 2
        - d_hole_mm ** 2)
    k_f = a_f * E_flange_mpa / grip_mm
    return 1.0 / (1.0 / k_w + 1.0 / k_f)


def member_stiffness_shigley(d_mm: float, dw_mm: float, grip_mm: float,
                             E_mpa: float) -> float:
    """Method 4: Shigley Eq. 8-20, 30-deg frustum pair, dw = bearing face dia.

    The 5/8-11 UNC worked example passes the *hole* diameter as d; do the
    same when reproducing those numbers.
    """
    num = 0.5777 * math.pi * E_mpa * d_mm
    den = math.log(((1.155 * grip_mm + dw_mm - d_mm) * (dw_mm + d_mm))
                   / ((1.155 * grip_mm + dw_mm + d_mm) * (dw_mm - d_mm)))
    return num / den


def joint_factor(k_bolt: float, k_member: float,
                 load_plane_factor: float = 1.0) -> float:
    """Phi = n * kb/(kb+km): fraction of external load seen by the bolt."""
    return load_plane_factor * k_bolt / (k_bolt + k_member)
