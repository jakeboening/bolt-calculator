"""Browser thread-shear areas: same thread table and formulas as the analytical core.

The browser solver (js/calculator.js) looks the thread up in BoltCalcData.THREADS
(js/data.js, generated from src/boltcalc/data/threads_v1.csv) and applies the
Machinery's Handbook per-length shear areas of boltcalc.analytical.threads.
A bolt carries the external thread; a B-nut is the internally threaded member.
"""

import csv
import json
import math
from pathlib import Path
import shutil
import subprocess

import pytest

from boltcalc import DATA_DIR
from boltcalc.analytical import threads
from boltcalc_contracts.catalogs import CsvCatalogs

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = json.loads((ROOT / "tests/fixtures/worked_example_5811_unc.json").read_text(encoding="utf-8"))

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="Browser solver needs Node")

NODE = """
globalThis.window = globalThis;
await import("./js/data.js");
await import("./js/materials.js");
await import("./js/calculator.js");
let text = "";
for await (const chunk of process.stdin) text += chunk;
const cases = JSON.parse(text);
console.log(JSON.stringify({
  threads: BoltCalcData.THREADS,
  results: cases.map((c) => BoltCalc.calculate({...BoltCalcData.DEFAULT_INPUTS, ...c}).threadShear),
}));
"""


def browser(cases):
    out = subprocess.run(["node", "--input-type=module", "-e", NODE], cwd=ROOT,
                         input=json.dumps(cases), text=True, encoding="utf-8",
                         capture_output=True, check=True)
    return json.loads(out.stdout)


def test_browser_thread_table_matches_the_catalog():
    rows = [r for r in csv.DictReader(open(DATA_DIR / "threads_v1.csv", encoding="utf-8"))
            if r["data_quality"] == "ok"]
    table = browser([])["threads"]
    assert [(t["designation"], t["fit"]) for t in table] == [(r["designation"], r["fit"]) for r in rows]
    for t, r in zip(table, rows, strict=True):
        for key, col in (("d", "d_nom_mm"), ("pitch", "pitch_mm"), ("Dsmin", "Dsmin_mm"),
                         ("Esmin", "Esmin_mm"), ("Knmax", "Knmax_mm"), ("Enmax", "Enmax_mm")):
            assert t[key] == float(r[col]), (r["designation"], key)


@pytest.mark.parametrize("designation", ["M16x1.5", "M18x1.5", "M15x1", "M1.6x0.35", "5/8-11 UNC"])
def test_areas_follow_the_thread_and_the_member(designation):
    td = threads.thread_data(designation, CsvCatalogs(DATA_DIR))
    ext, internal = threads.shear_area_ext_per_mm(td), threads.shear_area_int_per_mm(td)
    geometry = {"dThd": td.d_mm, "pThd": td.pitch_mm, "lHousingThread": 10}
    bolt, bnut = browser([{**geometry, "boltType": "bolt"},
                          {**geometry, "boltType": "bnut", "bnutOd": 2 * td.d_mm}])["results"]
    assert bolt["threadSource"] == f"{designation} {td.fit}"
    assert (bolt["boltThread"], bolt["housingThread"]) == ("external", "internal")
    assert math.isclose(bolt["aplBoltThread"], ext, rel_tol=1e-12)
    assert math.isclose(bolt["aplHousingThread"], internal, rel_tol=1e-12)
    assert (bnut["boltThread"], bnut["housingThread"]) == ("internal", "external")
    assert math.isclose(bnut["aplBoltThread"], internal, rel_tol=1e-12)
    assert math.isclose(bnut["aplHousingThread"], ext, rel_tol=1e-12)
    assert math.isclose(bolt["shearAreaBolt"], 10 * ext, rel_tol=1e-12)


def test_worked_example_5811_shear_areas():
    expected = FIXTURE["expected"]
    td = threads.thread_data("5/8-11 UNC", CsvCatalogs(DATA_DIR))
    (bolt,) = browser([{"dThd": td.d_mm, "pThd": td.pitch_mm, "boltType": "bolt"}])["results"]
    assert math.isclose(bolt["aplBoltThread"] / 25.4, expected["shear_area_ext_in2_per_in"], rel_tol=1e-6)
    assert math.isclose(bolt["aplHousingThread"] / 25.4, expected["shear_area_int_in2_per_in"], rel_tol=1e-6)


def test_unknown_thread_uses_its_basic_profile():
    (result,) = browser([{"dThd": 17, "pThd": 1.25, "boltType": "bolt"}])["results"]
    assert result["threadSource"] == "basic profile (thread not in table)"
    d, p = 17, 1.25
    D1, d2 = d - 1.082532 * p, d - 0.649519 * p
    assert math.isclose(result["aplBoltThread"], math.pi / p * D1 * (p / 2 + 0.57735 * (d2 - D1)), rel_tol=1e-12)
    assert math.isclose(result["aplHousingThread"], math.pi / p * d * (p / 2 + 0.57735 * (d - d2)), rel_tol=1e-12)
