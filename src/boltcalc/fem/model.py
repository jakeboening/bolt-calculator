"""JointSpec -> meshed AxisymModel (single-bolt, through-bolt + nut).

Bonded build (M2): all interfaces share nodes.  Contact surgery and preload
cut arrive with M3 (contact.py / preload_fem.py).
"""

from __future__ import annotations

from boltcalc import DATA_DIR
from boltcalc.analytical.threads import thread_data
from boltcalc.fem.kernel import (
    MAT_BOLT, MAT_FLANGE1, MAT_FLANGE2, MAT_NUT, MAT_THREAD_BAND,
    AxisymModel, lame_from_e_nu,
)
from boltcalc.fem.mesh_blocks import (
    JointMesh, params_from_geometry,
)
from boltcalc_contracts.catalogs import CsvCatalogs
from boltcalc_contracts.jointspec import JointSpec

# Thread-band softening: the reduced-modulus layer standing in for thread
# bending/shear compliance (VDI deltaG/deltaM).  Calibrated 2026-07-26
# against the VDI 2230 delta_S model on the 5/8-11 reference joint with
# quasi-rigid members (level 2): factor 0.20 -> delta_FEM/delta_VDI = 0.977.
# Pinned by tests/fem/test_thread_band_calibration.py.
THREAD_BAND_E_FACTOR = 0.20

_CATS: CsvCatalogs | None = None


def _cats() -> CsvCatalogs:
    global _CATS
    if _CATS is None:
        _CATS = CsvCatalogs(DATA_DIR)
    return _CATS


def build_single_bolt(spec: JointSpec, *, level: int = 1,
                      contact: bool = False, preload_cut: bool = False
                      ) -> tuple[AxisymModel, JointMesh]:
    errs = spec.validate()
    if errs:
        raise ValueError("; ".join(errs))
    g = spec.geometry
    if g.joint_type != "single_bolt":
        raise NotImplementedError("flange model arrives with M8")
    if g.tapped:
        raise NotImplementedError("tapped joints arrive after the nut model")
    if g.washer is not None or g.gasket is not None:
        raise NotImplementedError("washer/gasket blocks arrive with M3+")

    td = thread_data(spec.thread.designation, _cats())
    mp = params_from_geometry(
        d_nom_mm=td.d_mm, At_mm2=td.At_mm2, hole_dia_mm=g.hole_dia_mm,
        flange_od_mm=g.flange_od_mm, t1_mm=g.flange1_thk_mm,
        t2_mm=g.flange2_thk_mm, level=level)
    from boltcalc.fem.mesh_blocks import build_single_bolt_mesh
    jm = build_single_bolt_mesh(mp, contact=contact, preload_cut=preload_cut)

    nut = spec.nut_material
    lame = {
        MAT_BOLT: lame_from_e_nu(spec.bolt_material.E_mpa, spec.bolt_material.nu),
        MAT_FLANGE1: lame_from_e_nu(spec.flange1_material.E_mpa,
                                    spec.flange1_material.nu),
        MAT_FLANGE2: lame_from_e_nu(spec.flange2_material.E_mpa,
                                    spec.flange2_material.nu),
        MAT_NUT: lame_from_e_nu(nut.E_mpa, nut.nu),
        MAT_THREAD_BAND: lame_from_e_nu(THREAD_BAND_E_FACTOR * nut.E_mpa,
                                        nut.nu),
    }
    model = AxisymModel(points=jm.points, cells=jm.cells, cell_mat=jm.cell_mat,
                        lame=lame, boundaries=jm.boundaries)
    return model, jm
