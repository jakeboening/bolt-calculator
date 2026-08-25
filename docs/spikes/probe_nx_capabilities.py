"""M0 spike (a)+(c): NX embedded-Python capabilities + Simcenter licensing.

Run headless:
  "%UGII_BASE_DIR%\\NXBIN\\run_journal.exe" docs\\spikes\\probe_nx_capabilities.py

Answers, into docs/spikes/nx_probe_report.txt:
  a1. Python version / arch inside NX
  a2. stdlib availability: json, csv, hashlib, dataclasses, typing introspection
  a3. numpy present? (we won't rely on it either way)
  a4. sys.path + __file__ behavior for played journals
  a5. string part-attribute length limit (chunk-size decision)
  a6. expression create/read round-trip incl. units
  c1. LicenseManager.Reserve() of Simcenter/CAE features found in siemens_SSQ.dat
  c2. FemPart/SimPart creation in batch (the make-or-break for headless simval)
"""

import os
import sys
import traceback

REPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                      "nx_probe_report.txt")
# __file__ may be unreliable in played journals; fall back to a fixed path.
if "docs" not in REPORT:
    REPORT = r"C:\src\bolt-calculator\docs\spikes\nx_probe_report.txt"

lines = []


def log(msg):
    lines.append(str(msg))


def attempt(label, fn):
    try:
        result = fn()
        log(f"OK   {label} -> {result!r}"[:400])
        return result
    except Exception as exc:  # noqa: BLE001 - probe records everything
        log(f"FAIL {label} -> {type(exc).__name__}: {exc}"[:400])
        return None


def main():
    import NXOpen
    session = NXOpen.Session.GetSession()

    log("=" * 70)
    log("a1. PYTHON")
    log(f"  version: {sys.version}")
    log(f"  executable: {sys.executable}")
    log(f"  maxsize 64-bit: {sys.maxsize > 2**32}")
    log(f"  IsBatch: {session.IsBatch}")

    log("a2. STDLIB")
    for mod in ("json", "csv", "hashlib", "dataclasses", "typing", "pathlib",
                "sqlite3", "ctypes", "multiprocessing"):
        attempt(f"import {mod}", lambda m=mod: __import__(m).__name__)

    log("a3. THIRD-PARTY")
    for mod in ("numpy", "scipy"):
        attempt(f"import {mod}", lambda m=mod: __import__(m).__version__)

    log("a4. PATHS")
    log(f"  __file__: {globals().get('__file__', '<absent>')}")
    log(f"  cwd: {os.getcwd()}")
    log(f"  sys.path[:5]: {sys.path[:5]}")
    log(f"  BOLTCALC_HOME: {os.environ.get('BOLTCALC_HOME', '<unset>')}")

    # contracts import via BOLTCALC_HOME bootstrap (the production mechanism)
    home = os.environ.get("BOLTCALC_HOME", r"C:\src\bolt-calculator")
    sys.path.insert(0, os.path.join(home, "src"))
    attempt("import boltcalc_contracts",
            lambda: __import__("boltcalc_contracts").SCHEMA_VERSION)
    attempt("CsvCatalogs load + thread('5/8-11 UNC')", lambda: (
        __import__("boltcalc_contracts.catalogs", fromlist=["CsvCatalogs"])
        .CsvCatalogs(os.path.join(home, "src", "boltcalc", "data"))
        .thread("5/8-11 UNC").d_nom_mm))

    log("a5/a6. PART ATTRIBUTES + EXPRESSIONS (batch part)")
    part = attempt("NewDisplay part", lambda: session.Parts.NewDisplay(
        os.path.join(os.environ.get("TEMP", r"C:\Temp"), "bj_probe_part.prt"),
        NXOpen.Part.Units.Millimeters))
    if part is not None:
        def set_attr(size):
            part.SetUserAttribute("BJ_PROBE", -1, "x" * size,
                                  NXOpen.Update.Option.Now)
            got = part.GetStringUserAttribute("BJ_PROBE", -1)
            return len(got)
        for size in (256, 1024, 4000, 8000, 16000, 65000, 132000):
            attempt(f"string attr round-trip len={size}",
                    lambda s=size: set_attr(s))
        attempt("many attrs (40 chunks of 4000)", lambda: [
            part.SetUserAttribute(f"BJ_CHUNK_{i:02d}", -1, "y" * 4000,
                                  NXOpen.Update.Option.Now)
            for i in range(40)] and "ok")
        attempt("expression create bj_probe_len=12.5 mm", lambda: (
            part.Expressions.CreateNumberExpression("bj_probe_len=12.5",
                                                    part.UnitCollection.FindObject("MilliMeter"))))
        def read_expr():
            for exp in part.Expressions:
                if exp.Name == "bj_probe_len":
                    return (exp.Value, exp.Units.Name)
            return None
        attempt("expression read back", read_expr)

    log("c1. LICENSES (from siemens_SSQ.dat candidates)")
    lm = session.LicenseManager
    reserved = []
    for feat in ("nx_adv_sim_nu", "nx_design_sim", "nastran", "gfem_nastran",
                 "nx_nastran_export", "simcenter_token", "adv_sim", "advsim",
                 "sc3d"):
        got = attempt(f"Reserve({feat!r}, None)",
                      lambda f=feat: (lm.Reserve(f, None), lm.IsCheckedOut(f)))
        if got:
            reserved.append(feat)
    log(f"  reserved: {reserved}")

    log("c2. CAE PART CREATION (batch)")
    attempt("import NXOpen.CAE", lambda: __import__("NXOpen.CAE").__name__)
    fem_dir = os.environ.get("TEMP", r"C:\Temp")
    def make_fem():
        base_part = part or session.Parts.Work
        fem_path = os.path.join(fem_dir, "bj_probe_fem.fem")
        builder = session.Parts.FileNew()
        builder.NewFileName = fem_path
        builder.UseBlankTemplate = True
        builder.ApplicationName = "CaeFemTemplate"
        builder.Units = NXOpen.Part.Units.Millimeters
        result = builder.Commit()
        builder.Destroy()
        return result
    attempt("FileNew CaeFemTemplate (blank)", make_fem)

    def list_fem_templates():
        names = []
        builder = session.Parts.FileNew()
        try:
            for pres in builder.GetTemplatePresentations():
                names.append(pres.Name)
        finally:
            builder.Destroy()
        return names[:30]
    attempt("template presentations", list_fem_templates)

    for feat in reserved:
        attempt(f"Release({feat!r})", lambda f=feat: lm.Release(f, None))

    log("=" * 70)


try:
    main()
except Exception:
    lines.append("TOP-LEVEL FAILURE:\n" + traceback.format_exc())

with open(REPORT, "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines) + "\n")
print("\n".join(lines))
