"""Check the installed notebook interface against the browser's own calculator."""
import json
import math
from pathlib import Path
import shutil
import subprocess

import pytest

calculate = pytest.importorskip("boltcalc_notebook").calculate
ROOT = Path(__file__).resolve().parents[2]

NODE_REFERENCE = """
globalThis.window = globalThis;
await import("./js/data.js");
await import("./js/materials.js");
await import("./js/calculator.js");
let text = "";
for await (const chunk of process.stdin) text += chunk;
console.log(JSON.stringify(BoltCalc.calculate({...BoltCalcData.DEFAULT_INPUTS, ...JSON.parse(text)})));
"""


def same_values(actual, expected):
    if isinstance(expected, dict):
        assert actual.keys() == expected.keys()
        for key, value in expected.items():
            same_values(actual[key], value)
    elif isinstance(expected, list):
        assert len(actual) == len(expected)
        for item, ref in zip(actual, expected, strict=True):
            same_values(item, ref)
    elif type(expected) in (int, float):
        assert math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-12)
    else:
        assert actual == expected


@pytest.mark.skipif(shutil.which("node") is None, reason="Browser reference needs Node")
@pytest.mark.parametrize("inputs", [
    {},
    json.loads((ROOT / "examples/pressure-test-housing.json").read_text(encoding="utf-8"))["case"]["inputs"],
    {"q": 0},
])
def test_browser_parity(inputs):
    expected = subprocess.run(
        ["node", "--input-type=module", "-e", NODE_REFERENCE], cwd=ROOT, input=json.dumps(inputs),
        text=True, encoding="utf-8", capture_output=True, check=True,
    )
    actual = calculate(inputs)
    del actual["provenance"]
    same_values(actual, json.loads(expected.stdout))


def test_custom_materials_are_replayable_and_scoped_to_one_calculation():
    default = calculate()
    material = {"name": default["inputs"]["materialBolt"], "elasticModulus260GPa": 90}
    first = calculate({"q": 25}, materials=[material])
    assert first["stiffness"] != calculate({"q": 25})["stiffness"]
    assert first["provenance"]["case_sha256"] != calculate({"q": 25})["provenance"]["case_sha256"]
    assert first == calculate(first["inputs"], materials=first["provenance"]["materials"])
    assert calculate() == default


def test_materials_can_be_added_by_name():
    row = {"name": "Example material", "elasticModulus20": 90, "yield20": 200,
           "ultimate20": 350, "ctePolyFit": 0.00001}
    result = calculate({"materialBolt": row["name"]}, materials=[row])
    assert result["inputs"]["materialBolt"] == row["name"]
    with pytest.raises(ValueError, match="Unknown material"):
        calculate({"materialBolt": row["name"]})


def test_unknown_fields_and_duplicate_materials_are_reported():
    with pytest.raises(ValueError, match="Unknown calculator input"):
        calculate({"pressure": 25})
    with pytest.raises(ValueError, match="Unknown material property"):
        calculate(materials=[{"name": "Example", "unknown": 1}])
    with pytest.raises(ValueError, match="unique"):
        calculate(materials=[{"name": "Example"}, {"name": "Example"}])
