"""Ribbon action: Check Measurements."""
import os
import sys

os.environ["BJ_COMMAND"] = "check"
_home = os.environ.get("BOLTCALC_HOME", r"C:\src\bolt-calculator")
sys.path.insert(0, os.path.join(_home, "nx"))
import boltcalc_journal  # noqa: E402

boltcalc_journal.main()
