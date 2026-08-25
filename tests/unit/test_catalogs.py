"""CSV catalogs: schema pinning, lookups, and data-quality handling."""

import pytest

from boltcalc import DATA_DIR
from boltcalc_contracts.catalogs import CsvCatalogs


@pytest.fixture(scope="module")
def cats() -> CsvCatalogs:
    return CsvCatalogs(DATA_DIR)


def test_thread_lookup_inch(cats):
    t = cats.thread("5/8-11 UNC")
    assert t.series == "UNC"
    assert t.d_nom_mm == pytest.approx(0.625 * 25.4)
    assert t.pitch_mm == pytest.approx(25.4 / 11, rel=1e-6)


def test_thread_lookup_metric(cats):
    t = cats.thread("M12x1.75")
    assert t.series == "M"
    assert t.d_nom_mm == pytest.approx(12.0, rel=1e-6)
    assert t.pitch_mm == pytest.approx(1.75, rel=1e-3)


def test_thread_row_full_geometry(cats):
    row = cats.thread_row("5/8-11 UNC")
    # At = 0.226 in^2 (Machinery's Handbook)
    assert float(row["At_mm2"]) == pytest.approx(0.226 * 645.16, rel=0.01)
    for col in ("Dsmin_mm", "Esmin_mm", "Knmax_mm", "Enmax_mm"):
        assert float(row[col]) > 0


def test_suspect_row_excluded_by_default(cats):
    names = cats.thread_names()
    assert "#3-48 UNC" not in names
    assert "#3-48 UNC" in cats.thread_names(good_only=False)
    assert len(names) == 104  # 105 - 1 suspect


def test_material_lookup(cats):
    m = cats.material("Stainless Steel, A286")  # exact name per materials_v1.csv
    assert m.E_mpa > 150000
    assert 0.2 < m.nu < 0.4
    assert m.Fty_mpa > 0 and m.Ftu_mpa > m.Fty_mpa * 0.9


def test_material_lookup_case_insensitive(cats):
    a = cats.material("stainless steel, a286")
    b = cats.material("Stainless Steel, A286")
    assert a == b


def test_friction_lookup(cats):
    lo, hi = cats.friction("Krytox 240")
    assert (lo, hi) == (0.08, 0.12)


def test_friction_titanium_typo_corrected(cats):
    lo, hi = cats.friction("Titanium, Moly. Grease")
    assert lo < hi
    assert lo == pytest.approx(0.08)


def test_all_friction_rows_ordered(cats):
    for name in cats._friction:
        lo, hi = cats.friction(name)
        assert lo < hi, name


def test_unknown_keys_raise(cats):
    with pytest.raises(KeyError):
        cats.thread("M99x9")
    with pytest.raises(KeyError):
        cats.material("unobtainium")
    with pytest.raises(KeyError):
        cats.friction("butter")
