"""Call the browser's bolt calculator with JSON-compatible Python dictionaries."""

import hashlib
import json
from collections.abc import Mapping, Sequence
from functools import cache
from importlib.metadata import version
from importlib.resources import files
from typing import Any

import quickjs

__all__ = ["calculate"]


@cache
def _engine() -> tuple[tuple[str, ...], str]:
    """Read the shipped solver in browser order, normalizing line endings for its digest."""
    sources = []
    digest = hashlib.sha256()
    for name in ("data.js", "materials.js", "calculator.js"):
        source = files(__package__).joinpath(name).read_text(encoding="utf-8")
        sources.append(source)
        digest.update(name.encode() + b"\0" + source.encode() + b"\0")
    return tuple(sources), digest.hexdigest()


_RUN = """(payload) => {
    const {inputs, materials} = JSON.parse(payload);
    const {DEFAULT_INPUTS, MATERIALS} = BoltCalcData;
    for (const key of Object.keys(inputs)) {
        if (!Object.hasOwn(DEFAULT_INPUTS, key)) {
            throw new Error("Unknown calculator input: " + key);
        }
    }
    const names = new Set();
    for (const material of materials) {
        const {name} = material;
        if (typeof name !== "string" || !name.trim() || names.has(name)) {
            throw new Error("Each custom material must have a unique, nonempty name");
        }
        names.add(name);
        for (const key of Object.keys(material)) {
            if (!Object.hasOwn(MATERIALS[0], key)) {
                throw new Error("Unknown material property: " + key);
            }
        }
        const index = MATERIALS.findIndex(row => row.name === name);
        if (index < 0) MATERIALS.push(material);
        else MATERIALS[index] = {...MATERIALS[index], ...material};
    }
    const effective = {...DEFAULT_INPUTS, ...inputs};
    for (const key of ["materialBolt", "materialFlange", "materialWasher"]) {
        if (!MATERIALS.some(row => row.name === effective[key])) {
            throw new Error("Unknown material for " + key + ": " + effective[key]);
        }
    }
    return JSON.stringify(BoltCalc.calculate(effective));
}"""


def _json(value: Any) -> str:
    return json.dumps(value, allow_nan=False, sort_keys=True, separators=(",", ":"))


def calculate(inputs: Mapping[str, Any] | None = None, *,
              materials: Sequence[Mapping[str, Any]] = ()) -> dict[str, Any]:
    """Run one case using browser input names and units, filling omitted inputs from its defaults.

    Pass the inputs object from a browser case export or a dictionary of input overrides.
    Material rows add or override named browser material properties for this call only.
    The result has the browser's JSON fields, plus replay information in `provenance`.
    """
    if inputs is not None and not isinstance(inputs, Mapping):
        raise TypeError("inputs must be a mapping of browser input names to values")
    custom = [dict(row) for row in materials]
    payload = _json({"inputs": dict(inputs or {}), "materials": custom})
    sources, solver_hash = _engine()
    context = quickjs.Context()
    context.eval("globalThis.window = globalThis")
    for source in sources:
        context.eval(source)
    try:
        result = json.loads(context.eval(_RUN)(payload))
    except quickjs.JSException as error:
        raise ValueError(str(error).splitlines()[0]) from error
    case = _json({"inputs": result["inputs"], "materials": custom})
    result["provenance"] = {
        "version": version("boltcalc-notebook"),
        "solver_sha256": solver_hash,
        "case_sha256": hashlib.sha256(case.encode()).hexdigest(),
        "runtime": "quickjs-ng",
        "runtime_version": version("quickjs-ng"),
        "materials": custom,
    }
    return result
