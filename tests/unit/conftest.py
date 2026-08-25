import pytest

from boltcalc_contracts import (
    GasketSpec, JointGeometry, JointSpec, LoadSet, MaterialRef, PreloadSpec,
    ThreadRef, WasherSpec,
)


def make_spec(**over) -> JointSpec:
    """A valid through-bolt single-bolt spec; override any top-level field."""
    base = dict(
        thread=ThreadRef("5/8-11 UNC", "UNC", "2A/2B",
                         d_nom_mm=15.875, pitch_mm=2.309091),
        geometry=JointGeometry(
            joint_type="single_bolt",
            flange_od_mm=60.0, flange_id_mm=0.0,
            flange1_thk_mm=12.0, flange2_thk_mm=10.0,
            hole_dia_mm=17.0, tapped=False,
            washer=WasherSpec(od_mm=30.0, id_mm=17.0, thk_mm=3.0,
                              E_mpa=200000.0, nu=0.29),
            gasket=None,
        ),
        bolt_material=MaterialRef("A286", 199948.0, 0.29, 585.0, 895.0),
        flange1_material=MaterialRef("304 SST", 193053.0, 0.29, 215.0, 505.0),
        flange2_material=MaterialRef("304 SST", 193053.0, 0.29, 215.0, 505.0),
        nut_material=MaterialRef("304 SST", 193053.0, 0.29, 215.0, 505.0),
        preload=PreloadSpec(method="direct", friction_class="Krytox 240",
                            direct_force_n=11120.0),
        loads=LoadSet(axial_force_n=11071.0, load_radius_mm=20.0),
    )
    base.update(over)
    return JointSpec(**base)


@pytest.fixture
def spec() -> JointSpec:
    return make_spec()
