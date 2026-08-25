"""Measurement catalog: missing-input detection and JointSpec assembly."""

import pytest

from boltcalc import DATA_DIR
from boltcalc_contracts.catalogs import CsvCatalogs
from boltcalc_contracts.measurements import (
    MEASUREMENT_CATALOG, MeasurementSet, MissingInputs, jointspec_from_measurements,
    missing_items,
)


@pytest.fixture(scope="module")
def cats():
    return CsvCatalogs(DATA_DIR)


FULL_ATTRS = {
    "BJ_JOINT_TYPE": "single_bolt",
    "BJ_THREAD": "5/8-11 UNC",
    "BJ_BOLT_MATERIAL": "Stainless Steel, A286",
    "BJ_FLANGE1_MATERIAL": "Stainless Steel, 304",
    "BJ_FLANGE2_MATERIAL": "Stainless Steel, 304",
    "BJ_NUT_MATERIAL": "Stainless Steel, 304",
    "BJ_FRICTION_CLASS": "Krytox 240",
    "BJ_PRELOAD_METHOD": "direct",
    "BJ_TAPPED": "0",
}

FULL_VALUES = {
    "flange_od": 60.0,
    "flange1_thk": 12.0,
    "flange2_thk": 10.0,
    "hole_dia": 17.0,
    "load_axial": 11071.0,
    "preload_force": 11120.0,
}


def test_expression_names_unique():
    names = [d.expression for d in MEASUREMENT_CATALOG]
    assert len(names) == len(set(names))
    assert all(n.startswith("bj_") for n in names)


def test_complete_set_builds_spec(cats):
    ms = MeasurementSet(values=dict(FULL_VALUES))
    spec = jointspec_from_measurements(ms, dict(FULL_ATTRS), cats)
    assert spec.validate() == []
    assert spec.thread.designation == "5/8-11 UNC"
    assert spec.geometry.washer is None
    assert spec.preload.direct_force_n == 11120.0
    assert spec.loads.load_plane_factor == 0.5  # default applied


def test_missing_core_expressions_reported(cats):
    ms = MeasurementSet(values={"flange_od": 60.0})
    missing_e, missing_a = missing_items(ms, dict(FULL_ATTRS))
    assert "bj_flange1_thk" in missing_e
    assert "bj_hole_dia" in missing_e
    assert missing_a == []
    with pytest.raises(MissingInputs):
        jointspec_from_measurements(ms, dict(FULL_ATTRS), cats)


def test_missing_attrs_reported(cats):
    ms = MeasurementSet(values=dict(FULL_VALUES))
    attrs = {k: v for k, v in FULL_ATTRS.items() if k != "BJ_THREAD"}
    _, missing_a = missing_items(ms, attrs)
    assert "BJ_THREAD" in missing_a


def test_nut_material_required_only_when_not_tapped(cats):
    ms = MeasurementSet(values=dict(FULL_VALUES))
    attrs = dict(FULL_ATTRS)
    del attrs["BJ_NUT_MATERIAL"]
    _, missing_a = missing_items(ms, attrs)
    assert "BJ_NUT_MATERIAL" in missing_a
    attrs["BJ_TAPPED"] = "1"
    _, missing_a = missing_items(ms, attrs)
    assert "BJ_NUT_MATERIAL" not in missing_a


def test_load_group_needs_at_least_one(cats):
    vals = {k: v for k, v in FULL_VALUES.items() if not k.startswith("load_")}
    ms = MeasurementSet(values=vals)
    missing_e, _ = missing_items(ms, dict(FULL_ATTRS))
    assert any("bj_load" in m for m in missing_e)
    # pressure alone satisfies the group
    vals["load_pressure"] = 2.0
    missing_e, _ = missing_items(MeasurementSet(values=vals), dict(FULL_ATTRS))
    assert not any("bj_load" in m for m in missing_e)


def test_preload_method_gates_its_expression(cats):
    vals = {k: v for k, v in FULL_VALUES.items() if k != "preload_force"}
    ms = MeasurementSet(values=vals)
    missing_e, _ = missing_items(ms, dict(FULL_ATTRS))
    assert "bj_preload_force" in missing_e
    attrs = dict(FULL_ATTRS, BJ_PRELOAD_METHOD="torque")
    missing_e, _ = missing_items(ms, attrs)
    assert "bj_preload_torque" in missing_e
    assert "bj_preload_force" not in missing_e


def test_flange_requires_circle_params(cats):
    ms = MeasurementSet(values=dict(FULL_VALUES))
    attrs = dict(FULL_ATTRS, BJ_JOINT_TYPE="circular_flange")
    missing_e, _ = missing_items(ms, attrs)
    assert "bj_n_bolts" in missing_e
    assert "bj_bolt_circle_dia" in missing_e


def test_washer_triggers_material_requirement(cats):
    vals = dict(FULL_VALUES, washer_od=30.0, washer_id=17.0, washer_thk=3.0)
    ms = MeasurementSet(values=vals)
    _, missing_a = missing_items(ms, dict(FULL_ATTRS))
    assert "BJ_WASHER_MATERIAL" in missing_a
    attrs = dict(FULL_ATTRS, BJ_WASHER_MATERIAL="Stainless Steel, 304")
    spec = jointspec_from_measurements(ms, attrs, cats)
    assert spec.geometry.washer is not None
    assert spec.geometry.washer.thk_mm == 3.0
