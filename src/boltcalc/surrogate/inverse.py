"""Dev-side re-export of the NX-side inverse solvers (single source)."""

import sys
from pathlib import Path

_NX = str(Path(__file__).resolve().parent.parent.parent.parent / "nx")
if _NX not in sys.path:
    sys.path.insert(0, _NX)

from bj_nx.inverse import (  # noqa: F401,E402
    set_path, solve_one_free, suggest_multi_free, worst_margin,
)
