"""The nx/ layer must stay importable inside NX's embedded Python:
stdlib + NXOpen + boltcalc_contracts + the stdlib-only boltcalc modules.

Walks every .py under nx/ with the AST module and rejects anything else.
Also pins the E_BOLT_MPA constant duplication (predict.py vs space.py).
"""

import ast
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent.parent
NX = REPO / "nx"

ALLOWED_THIRD_PARTY = {"NXOpen"}
ALLOWED_LOCAL_PREFIXES = ("bj_nx", "boltcalc_journal", "boltcalc_contracts")
# stdlib-only boltcalc modules the NX side may use (fem/sampling/surrogate
# pull numpy and are forbidden)
ALLOWED_BOLTCALC = {
    "boltcalc", "boltcalc.analytical", "boltcalc.analytical.threads",
    "boltcalc.analytical.preload", "boltcalc.analytical.stiffness",
    "boltcalc.analytical.margins", "boltcalc.analytical.flange",
    "boltcalc.analytical.oracle", "boltcalc.units",
    "boltcalc_contracts.catalogs",
}


def _stdlib(name: str) -> bool:
    return name.split(".")[0] in sys.stdlib_module_names


def _check_module(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    bad = []
    for node in ast.walk(tree):
        names = []
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            names = [node.module or ""]
        for name in names:
            root = name.split(".")[0]
            if (_stdlib(name) or root in ALLOWED_THIRD_PARTY
                    or root in ("bj_nx", "boltcalc_journal")
                    or root == "boltcalc_contracts"
                    or name in ALLOWED_BOLTCALC):
                continue
            bad.append(f"{path.relative_to(REPO)}: {name}")
    return bad


def test_nx_layer_is_stdlib_only():
    offenders = []
    for py in NX.rglob("*.py"):
        offenders += _check_module(py)
    assert not offenders, "forbidden imports in nx/: " + "; ".join(offenders)


def test_stdlib_boltcalc_modules_really_are():
    """The whitelisted boltcalc modules must not import numpy/scipy."""
    for mod in sorted(ALLOWED_BOLTCALC):
        rel = Path(*mod.split(".")).with_suffix(".py")
        path = REPO / "src" / rel
        if not path.exists():
            path = REPO / "src" / Path(*mod.split(".")) / "__init__.py"
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                names = [node.module or ""]
            for name in names:
                root = name.split(".")[0]
                assert root not in ("numpy", "scipy", "skfem", "numba",
                                    "torch", "pandas"), f"{mod} -> {name}"


def test_e_ref_constant_pinned():
    sys.path.insert(0, str(NX))
    from bj_nx.predict import E_BOLT_MPA as nx_e

    from boltcalc.sampling.space import E_BOLT_MPA as train_e

    assert nx_e == train_e


def test_predict_x_matches_training_space():
    """x_from_spec must produce exactly the training input vector for the
    same geometry (spot check against sampling.space.realize)."""
    sys.path.insert(0, str(NX))
    import numpy as np

    from bj_nx.predict import x_from_spec
    from boltcalc.sampling import space as sp
    from boltcalc.sampling.campaign import spec_for

    d = sp.realize(np.full(len(sp.SAMPLED), 0.37))
    spec = spec_for(d)
    x = x_from_spec(spec, d.preload_n)
    for k in sp.X_NAMES:
        assert x[k] == pytest.approx(d.x[k], rel=1e-9), k
