"""Circular-flange bolt-load distribution (analytical layer on top of the
axisymmetric model).

The FEM (M2+) models the flange axisymmetrically with a smeared bolt ring;
per-bolt discreteness is handled here: the worst bolt sees its share of the
axial + pressure end load plus the moment resolved over the bolt circle.
"""

from __future__ import annotations

import math

from boltcalc_contracts.jointspec import JointSpec, LoadSet


def pressure_end_load(spec: JointSpec) -> float:
    """Axial end load from internal pressure over the sealed bore (N)."""
    p = spec.loads.pressure_mpa
    if p == 0.0:
        return 0.0
    bore = spec.geometry.flange_id_mm
    if spec.geometry.gasket is not None:
        bore = max(bore, (spec.geometry.gasket.od_mm + spec.geometry.gasket.id_mm) / 2.0)
    return p * math.pi / 4.0 * bore ** 2


def per_bolt_loads(spec: JointSpec) -> LoadSet:
    """Resolve joint-level loads to the worst single bolt.

    F = F_axial/n + P*A_bore/n + 4*M/(n*d_bc)   (classic bolt-circle formula)
    Shear splits evenly; pressure is consumed into the axial term.
    """
    g, L = spec.geometry, spec.loads
    if g.joint_type == "single_bolt":
        return L
    n = g.n_bolts
    d_bc = g.bolt_circle_dia_mm
    axial = (L.axial_force_n + pressure_end_load(spec)) / n
    if L.moment_nmm:
        axial += 4.0 * L.moment_nmm / (n * d_bc)
    return LoadSet(
        axial_force_n=axial,
        pressure_mpa=0.0,
        moment_nmm=0.0,
        shear_force_n=L.shear_force_n / n,
        delta_t_k=L.delta_t_k,
        load_plane_factor=L.load_plane_factor,
        load_radius_mm=L.load_radius_mm,
    )
