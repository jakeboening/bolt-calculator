# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "marimo==0.26.1",
#     "boltcalc-notebook @ https://github.com/jakeboening/bolt-calculator/releases/download/v0.2.2/boltcalc_notebook-0.2.2-py3-none-any.whl#sha256=cda477d308ccb2eb06671219f749d1679710002cd360d62ddb50de0dea40eae9",
# ]
# ///

import marimo

__generated_with = "0.26.1"
app = marimo.App()


@app.cell
def _():
    import marimo as mo
    from boltcalc_notebook import calculate

    return calculate, mo


@app.cell
def _(mo):
    pressure = mo.ui.slider(0, 200, step=5, value=100, label="Pressure (MPa)", show_value=True)
    mo.vstack([mo.md("# Bolted joint at pressure"), pressure])
    return (pressure,)


@app.cell
def _(calculate, pressure):
    result = calculate({"q": pressure.value})
    return (result,)


@app.cell
def _(mo, result):
    _loads = result["loads"]
    _record = result["provenance"]
    mo.md(
        f"""
        | Per-bolt quantity | Force (N) |
        |---|---:|
        | Assembly preload | {_loads["preloadInd"]:,.1f} |
        | Bolt load under pressure | {_loads["boltLoadInd"]:,.1f} |
        | Residual clamp load | {_loads["flangeLoadInd"]:,.1f} |

        Calculated with boltcalc-notebook **v{_record["version"]}**.

        Solver SHA-256 `{_record["solver_sha256"]}`

        Case SHA-256 `{_record["case_sha256"]}`
        """
    )
    return


if __name__ == "__main__":
    app.run()
