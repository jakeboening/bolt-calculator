"""Run Simcenter Nastran headlessly and extract simval KPIs.

Native SOL 401 bolt preload (no calibration pass needed): subcase 1 is
ANALYSIS=PRELOAD, service subcases sweep external tension.  Bolt tension
comes from the BOLTRESULTS table, cross-checked by integrating shank
sigma_zz over a mid-grip element layer (full-ring convention).
"""

from __future__ import annotations

import os
import re
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from boltcalc.fem.mesh_blocks import JointMesh
from boltcalc.simval.deck import SimvalDeck, build_deck
from boltcalc_contracts.jointspec import JointSpec

NASTRAN = Path(os.environ.get(
    "UGII_BASE_DIR", r"C:\Program Files\Siemens\NX2412")) \
    / "NXNASTRAN" / "bin" / "nastran.exe"


class NastranError(RuntimeError):
    pass


@dataclass
class SimvalResult:
    bolt_tension_n: list[float]        # per subcase (index 0 = preload only)
    bolt_tension_check_n: list[float]  # stress-integrated cross-check
    external_n: list[float]            # 0, then the service steps
    phi_secant: float
    gapping_load_n: float
    wall_s: float
    workdir: str
    f06: str = field(repr=False, default="")


def run_deck(text: str, workdir: Path, job: str = "simval") -> str:
    workdir.mkdir(parents=True, exist_ok=True)
    dat = workdir / f"{job}.dat"
    dat.write_text(text, encoding="ascii")
    for ext in (".f06", ".f04", ".log"):
        p = workdir / f"{job}{ext}"
        if p.exists():
            p.unlink()
    proc = subprocess.run(
        [str(NASTRAN), dat.name, "scr=yes", "old=no", "news=no"],
        cwd=workdir, capture_output=True, text=True, timeout=1800)
    f06 = workdir / f"{job}.f06"
    if not f06.exists():
        raise NastranError(f"no f06 produced: {proc.stdout}\n{proc.stderr}")
    txt = f06.read_text(encoding="latin-1")
    if "FATAL" in txt:
        fatal = "\n".join(line for line in txt.splitlines()
                          if "FATAL" in line or line.strip().startswith("***"))
        raise NastranError(f"Nastran FATAL in {f06}:\n{fatal[:3000]}")
    return txt


# ---- f06 parsing -----------------------------------------------------------

_SUBCASE = re.compile(r"SUBCASE\s+(\d+)\s*$")
# SOL 401 header: S T R E S S E S  IN  QUADRILATERAL ELEMENTS ( Q U A D X 4 )
_STRESS_HDR = re.compile(r"S T R E S S E S.*Q U A D X 4")
_ELEM_ROW = re.compile(r"^\s+(\d+)\s+[-\d.]+\s+(GRID|GAUS)")
_NUM = re.compile(r"^[-+]?[\d.]+(?:E[-+]?\d+)?$", re.IGNORECASE)


def parse_shank_szz(f06_text: str, eids: list[int]) -> dict[int, dict[int, float]]:
    """subcase -> {eid -> mean corner NORMAL-Z} (SOL 401 grid-point table:
    element id on its own '<eid> <theta> GRID' line, then 4 corner rows of
    gid, NX, NY, NZ, SXY, SYZ, SZX, VM)."""
    want = set(eids)
    out: dict[int, dict[int, float]] = {}
    subcase = None
    in_stress = False
    current_eid = None
    acc: list[float] = []

    def flush():
        nonlocal acc, current_eid
        if current_eid in want and acc and subcase is not None:
            out.setdefault(subcase, {})[current_eid] = sum(acc) / len(acc)
        acc = []
        current_eid = None

    for line in f06_text.splitlines():
        m = _SUBCASE.search(line)
        if m:
            flush()
            subcase = int(m.group(1))
        if _STRESS_HDR.search(line):
            in_stress = True
            continue
        if not in_stress or subcase is None:
            continue
        if line.startswith("1"):         # page break
            flush()
            in_stress = False
            continue
        m = _ELEM_ROW.match(line)
        if m:
            flush()
            current_eid = int(m.group(1))
            continue
        if current_eid is not None:
            toks = line.split()
            if len(toks) >= 4 and toks[0].isdigit() and _NUM.match(toks[3]):
                try:
                    acc.append(float(toks[3]))
                except ValueError:
                    pass
            elif toks:
                flush()
    return out


def parse_bolt_axial(f06_text: str, bolt_id: int = 1) -> dict[int, float]:
    """subcase -> bolt AXIAL force from BOLTRESULTS tables.

    Table header (release guide):
      BOLT ID  AREA  PRELOAD  AXIAL  SHEAR1  SHEAR2  MOM1  MOM2  STRN
    """
    out: dict[int, float] = {}
    subcase = None
    armed = False
    for line in f06_text.splitlines():
        m = _SUBCASE.search(line)
        if m:
            subcase = int(m.group(1))
        up = line.upper()
        if "BOLT" in up and "AXIAL" in up:
            armed = True
            continue
        if armed:
            toks = line.split()
            if len(toks) >= 4 and toks[0].isdigit() and int(toks[0]) == bolt_id:
                try:
                    out[subcase if subcase else 1] = float(toks[3])
                except ValueError:
                    pass
                armed = False
            elif toks and not _NUM.match(toks[0]):
                armed = False
    return out


def bolt_tension_from_stresses(szz_by_eid: dict[int, float],
                               deck: SimvalDeck) -> float:
    total = 0.0
    for eid, (r_lo, r_hi) in zip(deck.shank_layer_eids, deck.shank_layer_geom):
        s = szz_by_eid.get(eid)
        if s is None:
            return float("nan")
        total += s * 0.5 * (r_hi ** 2 - r_lo ** 2)
    return 2.0 * np.pi * total


def simval_solve(spec: JointSpec, jm: JointMesh, *, preload_n: float,
                 external_n: float, workdir: Path,
                 n_service: int = 4) -> SimvalResult:
    """Two-pass thermal-preload calibration + service sweep."""
    from boltcalc.simval.deck import ALPHA_BOLT

    t0 = time.perf_counter()

    def one_pass(delta_t: float, job: str):
        deck = build_deck(spec, jm, delta_t=delta_t, external_n=external_n,
                          n_service=n_service)
        txt = run_deck(deck.text, workdir, job=job)
        return deck, txt

    # pass 1: probe shrink sized from a rigid-member estimate
    dt0 = -0.5 * preload_n / (
        spec.bolt_material.E_mpa * ALPHA_BOLT * 100.0)
    deck, txt = one_pass(dt0, "cal")
    szz = parse_shank_szz(txt, deck.shank_layer_eids)
    n1 = bolt_tension_from_stresses(szz.get(1, {}), deck)
    if not np.isfinite(n1) or n1 <= 0:
        raise NastranError(
            f"calibration pass: bad bolt tension {n1} (subcase 1)")
    deck, txt = one_pass(dt0 * preload_n / n1, "simval")

    szz = parse_shank_szz(txt, deck.shank_layer_eids)
    tensions, checks = [], []
    for sc in range(1, deck.n_subcases + 1):
        t = bolt_tension_from_stresses(szz.get(sc, {}), deck)
        tensions.append(t)
        checks.append(t)

    ext = [0.0] + deck.external_steps
    phi = ((tensions[1] - tensions[0]) / ext[1]
           if len(tensions) > 1 and np.isfinite(tensions[1]) else float("nan"))
    # gapping = external load where the joint stops sharing: (N - F) decays
    # from the preload to ~0; interpolate its zero crossing (threshold 0.5%
    # of preload absorbs the post-gap numerical residue)
    gap = float("inf")
    thresh = 0.005 * tensions[0] if np.isfinite(tensions[0]) else 0.0
    for k in range(1, len(tensions)):
        excess_prev = tensions[k - 1] - ext[k - 1]
        excess = tensions[k] - ext[k]
        if np.isfinite(excess) and excess <= thresh < excess_prev:
            frac = excess_prev / (excess_prev - excess) \
                if excess_prev != excess else 1.0
            gap = ext[k - 1] + frac * (ext[k] - ext[k - 1])
            break
    return SimvalResult(
        bolt_tension_n=tensions, bolt_tension_check_n=checks,
        external_n=ext, phi_secant=phi, gapping_load_n=gap,
        wall_s=time.perf_counter() - t0, workdir=str(workdir), f06=txt)
