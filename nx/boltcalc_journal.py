"""BoltCalc NX journal entry point (GUI ribbon buttons and batch).

GUI:    ribbon buttons run wrappers that set BJ_COMMAND and exec this file;
        results appear in the NX listing window.
Batch:  "%UGII_BASE_DIR%\\NXBIN\\run_journal.exe" boltcalc_journal.py
             -args <part.prt> <check|solve|clear>

sys.path bootstrap: BOLTCALC_HOME env var wins; falls back to this file's
repo layout.  Never assumes numpy or any third-party package.
"""

import os
import sys


def _bootstrap() -> str:
    home = os.environ.get("BOLTCALC_HOME")
    if not home:
        here = os.path.dirname(os.path.abspath(__file__))
        home = os.path.dirname(here)
    for sub in ("src", "nx"):
        p = os.path.join(home, sub)
        if p not in sys.path:
            sys.path.insert(0, p)
    return home


def main() -> None:
    home = _bootstrap()
    import NXOpen

    from bj_nx import ops
    from pathlib import Path

    session = NXOpen.Session.GetSession()

    args = sys.argv[1:]
    command = os.environ.get("BJ_COMMAND", "solve")
    part = None
    if session.IsBatch and args:
        part_path, command = args[0], (args[1] if len(args) > 1 else "solve")
        part, _ = session.Parts.OpenActiveDisplay(
            part_path, NXOpen.DisplayPartOption.AllowAdditional)
    else:
        if args:
            command = args[0]
        part = session.Parts.Work

    if part is None:
        _emit(session, "BoltCalc: no work part. Open the joint assembly "
                       "first.")
        return

    try:
        text = ops.run_command(NXOpen, session, part, Path(home), command)
    except Exception as exc:  # noqa: BLE001 - the user gets the reason
        text = (f"BoltCalc {command} failed:\n  {type(exc).__name__}: {exc}\n"
                "\nNo attributes were changed (rolled back).")
    _emit(session, text)

    if session.IsBatch and args:
        part.Save(NXOpen.BasePart.SaveComponents.TrueValue,
                  NXOpen.BasePart.CloseAfterSave.FalseValue)


def _emit(session, text: str) -> None:
    lw = session.ListingWindow
    lw.Open()
    lw.WriteFullline(text)
    try:
        session.LogFile.WriteLine("[boltcalc] " + text.replace("\n", " | "))
    except Exception:
        pass


if __name__ == "__main__":
    main()
