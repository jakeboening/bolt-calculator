"""Dev-side re-export of the NX-side predictor (single source of truth).

The margin-assembly logic lives in nx/bj_nx/predict.py (stdlib-only so it
runs inside NX); import it from here for training/eval tooling.
"""

import sys
from pathlib import Path

_NX = str(Path(__file__).resolve().parent.parent.parent.parent / "nx")
if _NX not in sys.path:
    sys.path.insert(0, _NX)

from bj_nx.predict import E_BOLT_MPA, surrogate_solve, x_from_spec  # noqa: F401,E402
