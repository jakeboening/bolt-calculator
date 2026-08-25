"""Structured mesh family for the axisymmetric single-bolt joint.

Approach (simplified from ring-stack structured_blocks.py): the whole model
lives on ONE global tensor grid of radial stations x axial stations.  Every
part (head, shank, flanges, nut, thread band) is a rectangular region of that
grid, so every part-to-part interface is node-matched by construction —
exactly what node-to-node contact (M3) requires.  Cells whose midpoint falls
in no part (the clearance-hole annulus, corners beyond the head/nut) are
simply not generated.

Two build modes:
  * bonded (contact=False): interfaces share nodes (M2 linear model).
  * contact (contact=True): nodes along the three bearing interfaces are
    duplicated (upper body keeps originals, lower body gets copies) and
    returned as ContactSurface pairs; optionally the bolt shank is cut at
    mid-grip for the preload mechanism (preload_cut=True).

Geometry convention (r-z plane, axis at r = 0, z = 0 at the joint interface):

        z_head_top  ___________
                   | head      |             r: 0 .. r_head
             t1    |___________|____________
                   ||   ||gap|  flange 1    | r: r_hole .. r_outer
              0    ||   ||   |______________|
                   ||   ||   |  flange 2    |
            -t2    ||sh || __|______________|
                   ||   ||tb| nut |           nut: r_shank .. r_nut
        z_nut_bot  ||___||__|_____|
                     shank (r: 0 .. r_shank), tb = thread band

Units mm.  Output feeds kernel.AxisymModel.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from boltcalc.fem.kernel import (
    MAT_BOLT, MAT_FLANGE1, MAT_FLANGE2, MAT_NUT, MAT_THREAD_BAND,
)

_EPS = 1e-9

# boundary group names
AXIS = "AXIS"
HEAD_TOP = "HEAD_TOP"
NUT_BOTTOM = "NUT_BOTTOM"
BOLT_END = "BOLT_END"
FLANGE_OD = "FLANGE_OD"
IF_HEAD = "IF_HEAD"      # head bearing face / flange1 top
IF_JOINT = "IF_JOINT"    # flange1 / flange2
IF_NUT = "IF_NUT"        # flange2 / nut bearing face
INTERFACES = (IF_HEAD, IF_JOINT, IF_NUT)
FLANGE1_TOP = "FLANGE1_TOP"        # exterior top of plate 1, r > r_head
FLANGE2_BOTTOM = "FLANGE2_BOTTOM"  # exterior bottom of plate 2, r > r_nut


@dataclass(frozen=True)
class JointMeshParams:
    """Geometry of the single-bolt axisymmetric joint (through-bolt + nut)."""

    d_nom_mm: float          # basic major diameter (drives target element size)
    r_shank_mm: float        # effective shank radius (sqrt(At/pi) recommended)
    r_hole_mm: float         # clearance hole radius
    r_head_mm: float         # head bearing-face outer radius
    r_nut_mm: float          # nut bearing-face outer radius
    r_outer_mm: float        # clamped-plate outer radius
    t1_mm: float             # flange 1 (head-side) thickness
    t2_mm: float             # flange 2 (nut-side) thickness
    h_head_mm: float
    h_nut_mm: float
    level: int = 1           # mesh refinement multiplier
    thread_band_mm: float = 0.0   # 0 -> auto: min(0.5*gap, 0.1*d)

    def band(self) -> float:
        if self.thread_band_mm > 0.0:
            return self.thread_band_mm
        gap = self.r_hole_mm - self.r_shank_mm
        return min(0.5 * gap, 0.1 * self.d_nom_mm)

    def validate(self) -> None:
        p = self
        checks = [
            (p.r_shank_mm > 0, "shank radius must be positive"),
            (p.r_hole_mm > p.r_shank_mm, "hole must clear shank"),
            (p.r_head_mm > p.r_hole_mm, "head must overlap flange bearing"),
            (p.r_nut_mm > p.r_hole_mm, "nut must overlap flange bearing"),
            (p.r_outer_mm > max(p.r_head_mm, p.r_nut_mm),
             "flange OD must exceed head/nut"),
            (min(p.t1_mm, p.t2_mm, p.h_head_mm, p.h_nut_mm) > 0,
             "thicknesses must be positive"),
        ]
        errs = [msg for ok, msg in checks if not ok]
        if errs:
            raise ValueError("; ".join(errs))


@dataclass
class ContactSurface:
    """Node-matched pair lists along one interface plane (normal = +z from
    lower to upper).  Areas are r-weighted tributary areas PER RADIAN."""

    name: str
    upper: np.ndarray        # node ids on the upper body
    lower: np.ndarray        # node ids on the lower body (same r order)
    r: np.ndarray            # radial coordinate per pair
    area: np.ndarray         # tributary area per pair (mm^2 / radian)
    z_plane: float


@dataclass
class JointMesh:
    points: np.ndarray                    # (N, 2)
    cells: np.ndarray                     # (M, 4) CCW
    cell_mat: np.ndarray                  # (M,)
    boundaries: dict[str, np.ndarray]     # name -> (K, 2) node pairs
    params: JointMeshParams
    contact: dict[str, ContactSurface] = field(default_factory=dict)
    cut_upper: np.ndarray | None = None   # preload-cut node ids (shank, z=0)
    cut_lower: np.ndarray | None = None
    r_stations: np.ndarray = field(default=None, repr=False)
    z_stations: np.ndarray = field(default=None, repr=False)


def tributary_areas(r: np.ndarray) -> np.ndarray:
    """Consistent r-weighted nodal areas per radian for a line of nodes.

    Must match the FE consistent load (integral of N_i * r dr per adjacent
    segment) — a midpoint-split lumping disagrees with the pressure vector at
    the span's end nodes by ~2% and shows up directly as edge contact
    pressure error (measured in the punch test).
    """
    area = np.zeros(len(r))
    for k in range(len(r) - 1):
        dr = r[k + 1] - r[k]
        area[k] += dr * (2.0 * r[k] + r[k + 1]) / 6.0
        area[k + 1] += dr * (r[k] + 2.0 * r[k + 1]) / 6.0
    return area


def _subdivide(breaks: list[float], h_target: float,
               forced_single: set[tuple[float, float]] = frozenset()) -> np.ndarray:
    """Stations from breakpoints; each interval split to ~h_target, min 2."""
    out = [breaks[0]]
    for a, b in zip(breaks, breaks[1:]):
        length = b - a
        n = 1 if (a, b) in forced_single else max(2, round(length / h_target))
        out.extend(a + length * (k + 1) / n for k in range(n - 1))
        out.append(b)  # exact breakpoint value (plane lookups rely on it)
    return np.asarray(out)


class _Builder:
    def __init__(self, p: JointMeshParams):
        p.validate()
        self.p = p
        band = p.band()
        self.r_s, self.r_b = p.r_shank_mm, p.r_shank_mm + band
        self.r_h, self.r_hd = p.r_hole_mm, p.r_head_mm
        self.r_nt, self.r_o = p.r_nut_mm, p.r_outer_mm
        self.z_nb = -p.t2_mm - p.h_nut_mm
        self.z_ht = p.t1_mm + p.h_head_mm

        h = p.d_nom_mm / (8.0 * p.level)
        r_breaks = sorted({0.0, self.r_s, self.r_b, self.r_h, self.r_hd,
                           self.r_nt, self.r_o})
        r_breaks = [r_breaks[0]] + [b for a, b in zip(r_breaks, r_breaks[1:])
                                    if b - a > _EPS]
        self.rs = _subdivide(r_breaks, h, forced_single={(self.r_s, self.r_b)})
        self.zs = _subdivide([self.z_nb, -p.t2_mm, 0.0, p.t1_mm, self.z_ht], h)
        self.nr, self.nz = len(self.rs) - 1, len(self.zs) - 1

    def material(self, rm: float, zm: float) -> int:
        p = self.p
        in_shank = rm < self.r_s
        if in_shank and self.z_nb < zm < self.z_ht:
            return MAT_BOLT
        if zm > p.t1_mm:                              # head layer
            return MAT_BOLT if rm < self.r_hd else 0
        if zm < -p.t2_mm:                             # nut layer
            if rm < self.r_nt and not in_shank:
                return MAT_THREAD_BAND if rm < self.r_b else MAT_NUT
            return 0
        if rm > self.r_h:                             # flange layers
            return MAT_FLANGE1 if zm > 0.0 else MAT_FLANGE2
        return 0                                      # clearance-hole annulus

    def build(self, *, contact: bool, preload_cut: bool) -> JointMesh:
        rs, zs, nr, nz = self.rs, self.zs, self.nr, self.nz

        cell_grid = np.full((nr, nz), -1, dtype=np.int64)
        mats = []
        for i in range(nr):
            rm = 0.5 * (rs[i] + rs[i + 1])
            for j in range(nz):
                m = self.material(rm, 0.5 * (zs[j] + zs[j + 1]))
                if m:
                    cell_grid[i, j] = len(mats)
                    mats.append(m)
        act = cell_grid >= 0

        node_used = np.zeros((nr + 1, nz + 1), dtype=bool)
        node_used[:-1, :-1] |= act
        node_used[1:, :-1] |= act
        node_used[1:, 1:] |= act
        node_used[:-1, 1:] |= act
        node_grid = np.full((nr + 1, nz + 1), -1, dtype=np.int64)
        ids = np.nonzero(node_used)
        node_grid[ids] = np.arange(len(ids[0]))
        R, Z = np.meshgrid(rs, zs, indexing="ij")
        points = list(np.column_stack([R[ids], Z[ids]]))

        cells = np.empty((len(mats), 4), dtype=np.int64)
        for i, j in zip(*np.nonzero(act)):
            cells[cell_grid[i, j]] = (node_grid[i, j], node_grid[i + 1, j],
                                      node_grid[i + 1, j + 1], node_grid[i, j + 1])
        cell_mat = np.asarray(mats, dtype=np.int64)

        # ---- node-splitting surgery ------------------------------------
        contact_surfaces: dict[str, ContactSurface] = {}
        cut_upper = cut_lower = None

        def split_plane(j_pl: int, node_is: list[int]) -> tuple[np.ndarray, np.ndarray]:
            """Duplicate nodes (i, j_pl); cells below keep the copies.
            Returns (upper ids, lower ids) in ascending r order."""
            upper, lower = [], []
            for i in node_is:
                orig = int(node_grid[i, j_pl])
                dup = len(points)
                points.append(points[orig].copy())
                # reassign in below-plane cells touching this node
                for ci, corner in (((i - 1, j_pl - 1), 2), ((i, j_pl - 1), 3)):
                    ii, jj = ci
                    if 0 <= ii < nr and jj >= 0 and cell_grid[ii, jj] >= 0:
                        c = cell_grid[ii, jj]
                        # corners: 2 = (i+1, j+1), 3 = (i, j+1)
                        if corner == 2 and cells[c, 2] == orig:
                            cells[c, 2] = dup
                        elif corner == 3 and cells[c, 3] == orig:
                            cells[c, 3] = dup
                upper.append(orig)
                lower.append(dup)
            return (np.asarray(upper, dtype=np.int64),
                    np.asarray(lower, dtype=np.int64))

        def plane_span(j_pl: int) -> list[int]:
            """Node columns on an interface: both sides active, materials differ."""
            cols = [i for i in range(nr)
                    if cell_grid[i, j_pl - 1] >= 0 and cell_grid[i, j_pl] >= 0
                    and cell_mat[cell_grid[i, j_pl - 1]]
                    != cell_mat[cell_grid[i, j_pl]]]
            nodes = sorted({i for c in cols for i in (c, c + 1)})
            return nodes

        j_nut, j_joint, j_head = (int(np.searchsorted(zs, v))
                                  for v in (-self.p.t2_mm, 0.0, self.p.t1_mm))

        if contact:
            for j_pl, name in ((j_head, IF_HEAD), (j_joint, IF_JOINT),
                               (j_nut, IF_NUT)):
                node_is = plane_span(j_pl)
                if not node_is:
                    continue
                up, lo = split_plane(j_pl, node_is)
                r_arr = rs[np.asarray(node_is)]
                area = tributary_areas(r_arr)
                contact_surfaces[name] = ContactSurface(
                    name=name, upper=up, lower=lo, r=r_arr, area=area,
                    z_plane=float(zs[j_pl]))

        if preload_cut:
            i_max = int(np.searchsorted(rs, self.r_s))
            node_is = list(range(0, i_max + 1))
            cut_upper, cut_lower = split_plane(j_joint, node_is)

        points = np.asarray(points)

        boundaries = self._tag_boundaries(points, cells, cell_mat)
        return JointMesh(points=points, cells=cells, cell_mat=cell_mat,
                         boundaries=boundaries, params=self.p,
                         contact=contact_surfaces,
                         cut_upper=cut_upper, cut_lower=cut_lower,
                         r_stations=rs, z_stations=zs)

    # ---- generic, split-safe boundary tagging ---------------------------
    def _tag_boundaries(self, points, cells, cell_mat) -> dict[str, np.ndarray]:
        p = self.p
        edge_count: dict[tuple[int, int], int] = {}
        edge_list: list[tuple[int, int]] = []
        for c in range(cells.shape[0]):
            quad = cells[c]
            for k in range(4):
                a, b = int(quad[k]), int(quad[(k + 1) % 4])
                key = (min(a, b), max(a, b))
                if key in edge_count:
                    edge_count[key] += 1
                else:
                    edge_count[key] = 1
                    edge_list.append(key)

        bounds: dict[str, list] = {k: [] for k in (
            AXIS, HEAD_TOP, NUT_BOTTOM, BOLT_END, FLANGE_OD,
            FLANGE1_TOP, FLANGE2_BOTTOM)}
        for (a, b), cnt in edge_count.items():
            if cnt != 1:
                continue
            ra, za = points[a]
            rb, zb = points[b]
            rm, zm = 0.5 * (ra + rb), 0.5 * (za + zb)
            horizontal = abs(za - zb) < _EPS
            if abs(ra) < _EPS and abs(rb) < _EPS:
                bounds[AXIS].append((a, b))
            elif abs(ra - p.r_outer_mm) < _EPS and abs(rb - p.r_outer_mm) < _EPS:
                bounds[FLANGE_OD].append((a, b))
            elif abs(za - self.z_ht) < _EPS and abs(zb - self.z_ht) < _EPS:
                bounds[HEAD_TOP].append((a, b))
            elif abs(za - self.z_nb) < _EPS and abs(zb - self.z_nb) < _EPS:
                bounds[BOLT_END if rm < self.r_s else NUT_BOTTOM].append((a, b))
            elif horizontal and abs(zm - p.t1_mm) < _EPS and rm > self.r_hd:
                bounds[FLANGE1_TOP].append((a, b))
            elif horizontal and abs(zm + p.t2_mm) < _EPS and rm > self.r_nt:
                bounds[FLANGE2_BOTTOM].append((a, b))
        # bonded mode: tag interfaces as (interior) facet groups for KPIs
        planes = ((p.t1_mm, IF_HEAD), (0.0, IF_JOINT), (-p.t2_mm, IF_NUT))
        for (a, b), cnt in edge_count.items():
            if cnt != 2:
                continue
            ra, za = points[a]
            rb, zb = points[b]
            if abs(za - zb) > _EPS:
                continue
            for z_pl, name in planes:
                if abs(za - z_pl) < _EPS and min(ra, rb) > self.r_h - _EPS:
                    bounds.setdefault(name, []).append((a, b))
        return {k: np.asarray(v, dtype=np.int64)
                for k, v in bounds.items() if v}


def build_single_bolt_mesh(p: JointMeshParams, *, contact: bool = False,
                           preload_cut: bool = False) -> JointMesh:
    return _Builder(p).build(contact=contact, preload_cut=preload_cut)


def params_from_geometry(*, d_nom_mm: float, At_mm2: float, hole_dia_mm: float,
                         flange_od_mm: float, t1_mm: float, t2_mm: float,
                         level: int = 1) -> JointMeshParams:
    """Standard proportions: bearing dia 1.5d (hex head/nut washer face),
    head height 0.63d, nut height 0.8d (ASME B18.2 ballpark)."""
    return JointMeshParams(
        d_nom_mm=d_nom_mm,
        r_shank_mm=math.sqrt(At_mm2 / math.pi),
        r_hole_mm=hole_dia_mm / 2.0,
        r_head_mm=0.75 * d_nom_mm,
        r_nut_mm=0.75 * d_nom_mm,
        r_outer_mm=flange_od_mm / 2.0,
        t1_mm=t1_mm, t2_mm=t2_mm,
        h_head_mm=0.63 * d_nom_mm,
        h_nut_mm=0.80 * d_nom_mm,
        level=level,
    )
