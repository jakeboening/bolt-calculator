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
