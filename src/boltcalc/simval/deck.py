"""Simcenter Nastran deck generation for the single-bolt joint.

Independent validation of the boltcalc FEM (M4): the SAME geometry (our
structured mesh with split contact interfaces) solved by Simcenter Nastran
SOL 401 with

  * CQUADX4 axisymmetric elements (XZ plane: GRID x = r, z = z; output
    forces are FULL-RING, i.e. 2*pi integrated — verified by smoke run),
  * NATIVE bolt preload: BOLT ETYPE=3 (element list + grid at the cut,
    IDIR=3 for a z-axis bolt) + BOLTFOR + ANALYSIS=PRELOAD subcase,
  * BEDGE / one-pair BCTSETs / BCTADD 2D contact at the bearing interfaces,
  * PLOADX1 external tension on the flange-1 top annulus, swept over
    sequentially-dependent STATICS subcases for the gapping curve.

Card layouts verified against the shipped test problem library
(scnas/nast/tpl/n401cgb2d001/002.dat — "SOL 401 2D solid element with
preloaded bolt, contact, glue"), NOT guessed from memory:

  BOLT     BID  3  CSID  IDIR  GP          / continuation: EIDs (THRU ok)
  BOLTFOR  SID  F  BID1 ...
  BEDGE    ID  EID GA GB  <blank>  EID GA GB   / cont rows same triplets
  BCTSET   CSID SID TID FRIC MIND MAXD          (ONE pair per entry)
  BCTADD   CSID  C1 C2 ...
  PLOADX1  SID EID PA PB GA GB THETA   (negative P pulls outward — smoke)

Small-field (8-char) fixed format with explicit continuations.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from boltcalc.fem.kernel import (
    MAT_BOLT, MAT_FLANGE1, MAT_FLANGE2, MAT_NUT, MAT_THREAD_BAND,
)
from boltcalc.fem import mesh_blocks
from boltcalc.fem.mesh_blocks import JointMesh
from boltcalc_contracts.jointspec import JointSpec


def nfloat(x: float) -> str:
    """Format a float into <=8 chars.  A real field MUST contain a decimal
    point or signed exponent — bare '0' is read as an integer and IFP
    raises UFM 315 (measured on BCTSET)."""
    for fmt in ("%8.6G", "%8.5G", "%8.4G", "%8.3G"):
        s = (fmt % x).strip()
        if "E" in s:
            m, e = s.split("E")
            s = f"{m}{int(e):+d}"
        if "." not in s and "+" not in s[1:] and "-" not in s[1:]:
            s += "."
        if len(s) <= 8:
            return s
    m, e = f"{x:.3E}".split("E")
    return f"{float(m):.3f}{int(e):+d}"[:8]


def _fmt(v) -> str:
    if v is None:
        return ""
    return nfloat(v) if isinstance(v, float) else str(v)


class Deck:
    def __init__(self):
        self.exec_: list[str] = []
        self.case: list[str] = []
        self.bulk: list[str] = []
        self._cont = 0

    def card(self, name: str, *fields) -> None:
        """Small-field card, packing 8 data fields per row."""
        vals = list(fields)
        rows = [vals[i:i + 8] for i in range(0, len(vals), 8)] or [[]]
        self.rows(name, rows[0], rows[1:])

    def rows(self, name: str, first_row: list, cont_rows: list[list]) -> None:
        """Card with EXPLICIT row layout (BEDGE triplets etc.)."""
        line = f"{name:<8}" + "".join(f"{_fmt(v):<8}" for v in first_row)
        for row in cont_rows:
            self._cont += 1
            tag = f"+C{self._cont:05d}"
            self.bulk.append(f"{line:<72}"[:72] + tag)
            line = f"{tag:<8}" + "".join(f"{_fmt(v):<8}" for v in row)
        self.bulk.append(line.rstrip())

    def text(self) -> str:
        return "\n".join(self.exec_ + ["CEND"] + self.case
                         + ["BEGIN BULK"] + self.bulk + ["ENDDATA", ""])


@dataclass
class SimvalDeck:
    text: str
    n_subcases: int
    external_steps: list[float]     # external force per service subcase (N)
    shank_layer_eids: list[int]     # elements for bolt-tension cross-check
    shank_layer_geom: list[tuple[float, float]]  # (r_lo, r_hi) per element


ALPHA_BOLT = 1.0e-5   # fake CTE for the thermal preload mechanism


def build_deck(spec: JointSpec, jm: JointMesh, *, delta_t: float,
               external_n: float, n_service: int = 4) -> SimvalDeck:
    """Thermal-strain preload: CTE on the bolt material only; the runner
    calibrates delta_t to hit the target preload in two passes.

    (The native BOLT ETYPE=3 path dead-ends on axisymmetric models: the
    bolt auto-length calculation fails with UFM 22102 for an on-axis bolt
    regardless of cut-grid choice, and both shipped 2D tpl examples turn
    out to be plane-stress, not axisymmetric.  Thermal preload uses no
    bolt-specific machinery at all.)"""
    d = Deck()
    d.exec_.append("SOL 401")
    d.case += [
        "TITLE = boltcalc simval single bolt",
        "ECHO = NONE",
        "SPC = 1",
        "BCSET = 100",
        "NLCNTL = 1",
        "TEMPERATURE(INITIAL) = 800",
        "DISPLACEMENT(PLOT) = ALL",
        "STRESS(PRINT) = ALL",
        "SUBCASE 1",
        "  LABEL = PRELOAD ONLY",
        "  ANALYSIS = STATICS",
        "  TSTEP = 101",
        "  TEMPERATURE(LOAD) = 900",
    ]
    steps = [(k + 1) / n_service * external_n for k in range(n_service)]
    for k, f in enumerate(steps):
        d.case += [
            f"SUBCASE {k + 2}",
            f"  LABEL = PRELOAD + EXT {f:.0f} N",
            "  ANALYSIS = STATICS",
            f"  TSTEP = {k + 102}",
            "  TEMPERATURE(LOAD) = 900",
            f"  LOAD = {k + 1}",
        ]

    pts, cells, mats = jm.points, jm.cells, jm.cell_mat
    for nid in range(pts.shape[0]):
        d.card("GRID", nid + 1, None, float(pts[nid, 0]), 0.0,
               float(pts[nid, 1]))
    for eid in range(cells.shape[0]):
        g = cells[eid] + 1
        d.card("CQUADX4", eid + 1, int(mats[eid]),
               int(g[0]), int(g[1]), int(g[2]), int(g[3]))

    for mid, (E, nu) in _materials(spec).items():
        d.card("PSOLID", mid, mid)
        if mid == MAT_BOLT:
            # MAT1 MID E G NU RHO A TREF — CTE drives the preload
            d.card("MAT1", mid, float(E), None, float(nu), None,
                   ALPHA_BOLT, 0.0)
        else:
            d.card("MAT1", mid, float(E), None, float(nu))

    # SOL 401 solution control
    d.bulk.append("NLCNTL,1,MSGLVL,1")
    d.rows("TSTEP1", [101, 1.0, 1, 1], [])
    for k in range(n_service):
        d.rows("TSTEP1", [k + 102, float(k + 2), 1, 1], [])
    d.card("TEMPD", 800, 0.0)
    d.card("TEMPD", 900, float(delta_t))
    axis_nodes = np.nonzero(np.abs(pts[:, 0]) < 1e-9)[0]

    # SPCs: flange2 bottom axial (DOF 3), axis radial (DOF 1)
    bot = np.unique(jm.boundaries[mesh_blocks.FLANGE2_BOTTOM].ravel()) + 1
    d.card("SPC1", 1, 3, *[int(n) for n in bot])
    d.card("SPC1", 1, 1, *[int(n) + 1 for n in axis_nodes])

    # contact: BEDGE region per interface side; one BCTSET per pair; BCTADD
    edge_owner = _edge_owner_map(cells)
    rid = 101
    csids = []
    for name, surf in jm.contact.items():
        for nodes in (surf.lower, surf.upper):
            triplets = []
            for a, b in zip(nodes, nodes[1:]):
                eid = edge_owner.get((min(int(a), int(b)),
                                      max(int(a), int(b))))
                if eid is not None:
                    triplets.append([eid + 1, int(a) + 1, int(b) + 1])
            rows = [t0 + [None] + t1 for t0, t1 in
                    zip(triplets[0::2], triplets[1::2] + [[]])]
            # first row carries the region id; triplets sit in fields
            # 3-5 and 7-9 with field 6 blank (tpl layout)
            first = [rid] + rows[0] if rows else [rid]
            d.rows("BEDGE", first, [[None] + r for r in rows[1:]])
            rid += 1
        csid = 200 + len(csids)
        d.rows("BCTSET", [csid, rid - 2, rid - 1, 0.0, 0.0,
                          float(0.1 * jm.params.d_nom_mm)], [])
        csids.append(csid)
    d.card("BCTADD", 100, *csids)

    # external tension on flange1 top annulus, one PLOADX1 set per step
    top = jm.boundaries[mesh_blocks.FLANGE1_TOP]
    area = 0.0
    seg = []
    for a, b in top:
        ra, rb = pts[int(a), 0], pts[int(b), 0]
        area += abs(rb ** 2 - ra ** 2) / 2.0
        seg.append((int(a), int(b)))
    area *= 2.0 * np.pi
    for k, f in enumerate(steps):
        p = f / area
        for a, b in seg:
            eid = edge_owner[(min(a, b), max(a, b))]
            d.card("PLOADX1", k + 1, eid + 1, -float(p), -float(p),
                   a + 1, b + 1, 0.0)

    # shank layer at z ~ t1/4 for the stress-integration cross-check
    mid_pts = pts[cells].mean(axis=1)
    p_ = jm.params
    shank = np.nonzero((mats == MAT_BOLT)
                       & (mid_pts[:, 0] < p_.r_shank_mm)
                       & (mid_pts[:, 1] > 0)
                       & (mid_pts[:, 1] < p_.t1_mm))[0]
    if len(shank):
        z_layer = mid_pts[shank, 1]
        target = z_layer[np.argmin(np.abs(z_layer - 0.25 * p_.t1_mm))]
        shank = shank[np.abs(z_layer - target) < 1e-9]
    geom = [(float(pts[cells[e], 0].min()), float(pts[cells[e], 0].max()))
            for e in shank]

    return SimvalDeck(text=d.text(), n_subcases=1 + n_service,
                      external_steps=steps,
                      shank_layer_eids=[int(e) + 1 for e in shank],
                      shank_layer_geom=geom)


def _materials(spec: JointSpec) -> dict[int, tuple[float, float]]:
    from boltcalc.fem.model import THREAD_BAND_E_FACTOR

    nut = spec.nut_material
    return {
        MAT_BOLT: (spec.bolt_material.E_mpa, spec.bolt_material.nu),
        MAT_FLANGE1: (spec.flange1_material.E_mpa, spec.flange1_material.nu),
        MAT_FLANGE2: (spec.flange2_material.E_mpa, spec.flange2_material.nu),
        MAT_NUT: (nut.E_mpa, nut.nu),
        MAT_THREAD_BAND: (THREAD_BAND_E_FACTOR * nut.E_mpa, nut.nu),
    }


def _id_rows(ids: np.ndarray) -> list[list[int]]:
    """Continuation rows of explicit ids, 8 per row."""
    vals = [int(i) for i in ids]
    return [vals[i:i + 8] for i in range(0, len(vals), 8)]


def _edge_owner_map(cells: np.ndarray) -> dict[tuple[int, int], int]:
    """(lo_node, hi_node) -> owning element (exterior edges appear once)."""
    owner: dict[tuple[int, int], int] = {}
    seen_twice: set[tuple[int, int]] = set()
    for eid in range(cells.shape[0]):
        q = cells[eid]
        for k in range(4):
            a, b = int(q[k]), int(q[(k + 1) % 4])
            key = (min(a, b), max(a, b))
            if key in owner:
                seen_twice.add(key)
            else:
                owner[key] = eid
    for key in seen_twice:
        owner.pop(key, None)
    return owner
