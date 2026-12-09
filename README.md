# Bolt Calculator

A browser-based bolted-joint calculator for preload, gapping, and bolt stress.
An optional Siemens NX add-in and Python analytical/FEM stack live in the same
repo; the web tool is the primary interface.

## Web calculator

Open `index.html` in a modern browser. No server is required.

- Inputs: pressure, flange geometry, materials, friction, torque, washers
- Outputs: preload, load factor, gapping, bolt stress, and thermal effects
- Cases can be saved in the browser, exported, and re-imported as JSON

After editing sources under `js/`, `css/`, or `index.body.html`, rebuild the
bundled page:

```bash
python3 build.py
```

Smoke-check the solver:

```bash
node verify.mjs
```

### Example case

Import `examples/pressure-test-housing.json` with **Import case…**. It is a
gapping and bolt-stress analysis of a pressure-test housing (Ti-6Al-4V bolt,
molybdenum flange, 140 MPa, 260 °C).

## NX add-in

`nx/addin` is a Siemens NX 2412 ribbon (Check / Solve / Clear) that runs the
Python analytical solver — and a trained surrogate, when present — against the
work part. On Windows, run `nx/addin/enable.ps1`, then restart NX.

The journal entry point is `nx/boltcalc_journal.py`. It honors `BOLTCALC_HOME`
(set by the installer) and uses only the Python standard library plus
`boltcalc_contracts`; NX's embedded Python does not ship numpy.

## Python package

### Calling the browser calculator from a notebook

`boltcalc-notebook` runs the browser's analytical `calculate` function in an embedded
JavaScript runtime. It accepts dictionaries and works in ordinary Python as well as
Marimo. Install the versioned wheel from the GitHub release.

```bash
python -m pip install "https://github.com/jakeboening/bolt-calculator/releases/download/v0.2.0/boltcalc_notebook-0.2.0-py3-none-any.whl#sha256=9422280ef6840d232f9bccbe312f275cfa99d5b3cc38bf7b50e4ebc6cd9e97c5"
```

```python
from boltcalc_notebook import calculate

result = calculate({"q": 100})  # Pressure in MPa, with the other browser defaults.
preload_n = result["loads"]["preloadInd"]
bolt_load_n = result["loads"]["boltLoadInd"]
```

To replay a single browser case export, pass `exported["case"]["inputs"]`. To supply
material data for one calculation, pass `materials=[...]` with the names and
properties used by the [browser material table](js/data.js). A material row with
an existing name overrides its supplied properties for that call.

The result includes the effective inputs, the native calculator fields, and a
`provenance` dictionary with the package and runtime versions, solver and case
SHA-256 hashes, and custom material rows. Save the result as JSON with the design
record. Fields the browser serializes as JSON `null` are Python `None`. The
[v0.1.0 archive](https://github.com/jakeboening/bolt-calculator/releases/tag/v0.1.0)
identifies the exact browser solver and material tables used by this notebook release.

The [Marimo example](examples/bolt_notebook.py) pins the release wheel and its
digest. Change the pressure slider to recalculate the bolt and clamp loads.

```bash
uvx --from marimo==0.26.1 marimo edit --sandbox examples/bolt_notebook.py
```

### Scientific Python package

`src/boltcalc` is the scientific stack (analytical formulas, axisymmetric FEM,
optional PyTorch surrogate). `src/boltcalc_contracts` is the stdlib-only schema
layer shared with NX.

```bash
pip install -e ".[dev]"
pytest
```

## Layout

```
index.html                 Bundled web app (open this)
js/ css/ index.body.html   Web app sources
build.py                   Bundles sources into index.html
examples/                  Importable case JSON
nx/                        NX 2412 add-in
src/boltcalc/              Analytical + FEM + surrogate
src/boltcalc_contracts/    Stdlib schemas shared with NX
models/                    Trained surrogate weights (optional)
tests/
```
