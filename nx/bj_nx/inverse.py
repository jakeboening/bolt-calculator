"""Inverse solving on the surrogate: fixed params, solve for free ones.

1 free parameter: 16-point scan of the worst margin over the bounds, then
bisection on the sign change adjacent to the feasible side (margins are
piecewise-monotone; the scan catches prying non-monotonicity).

N free parameters: LHS in the free box, keep feasible designs, coordinate
descent polish of the best few, return n_suggestions by greedy max-min
distance (diverse coverage of the feasible manifold).

Everything here is dependency-light (math/random only) so the logic can be
mirrored verbatim into the stdlib NX layer.
"""

from __future__ import annotations

import dataclasses
import random
from typing import Callable

from boltcalc_contracts.jointspec import JointSpec
from boltcalc_contracts.solve import Margins, SolveRequest


def set_path(spec: JointSpec, dotted: str, value: float) -> JointSpec:
    """Immutable update of a dotted path, e.g. 'geometry.flange1_thk_mm'."""
    head, _, rest = dotted.partition(".")
    node = getattr(spec, head)
    if not rest:
        return dataclasses.replace(spec, **{head: value})
    if "." in rest:
        raise ValueError(f"paths deeper than 2 unsupported: {dotted}")
    return dataclasses.replace(
        spec, **{head: dataclasses.replace(node, **{rest: value})})


def worst_margin(m: Margins) -> float:
    return m.worst()[1]


def solve_one_free(spec: JointSpec, param: str,
                   bounds: tuple[float, float],
                   solve: Callable[[JointSpec], Margins],
                   *, n_scan: int = 16, tol: float = 1e-3,
                   target: float = 0.0) -> dict:
    """Find the feasibility boundary for one free parameter.

    Returns {"value", "margins", "feasible_range"} where value is the point
    nearest the boundary on the feasible side.
    """
    lo, hi = bounds
    xs = [lo + (hi - lo) * k / (n_scan - 1) for k in range(n_scan)]
    ws = []
    for x in xs:
        try:
            ws.append(worst_margin(solve(set_path(spec, param, x))))
        except Exception:
            ws.append(float("-inf"))

    feasible = [(x, w) for x, w in zip(xs, ws) if w >= target]
    if not feasible:
        k = max(range(len(xs)), key=lambda i: ws[i])
        return {"value": None, "least_infeasible": xs[k],
                "worst_margin": ws[k], "feasible_range": None}

    # bisect the boundary adjacent to the feasible region
    def refine(x_ok: float, x_bad: float) -> float:
        for _ in range(40):
            mid = 0.5 * (x_ok + x_bad)
            if abs(x_ok - x_bad) < tol * (hi - lo):
                break
            try:
                w = worst_margin(solve(set_path(spec, param, mid)))
            except Exception:
                w = float("-inf")
            if w >= target:
                x_ok = mid
            else:
                x_bad = mid
        return x_ok

    x_lo_ok = feasible[0][0]
    x_hi_ok = feasible[-1][0]
    i_lo = xs.index(x_lo_ok)
    i_hi = xs.index(x_hi_ok)
    left = refine(x_lo_ok, xs[i_lo - 1]) if i_lo > 0 else lo
    right = refine(x_hi_ok, xs[i_hi + 1]) if i_hi < len(xs) - 1 else hi

    best = min(feasible, key=lambda t: abs(t[1] - target))
    m = solve(set_path(spec, param, best[0]))
    return {"value": best[0], "margins": m,
            "feasible_range": (left, right)}


def suggest_multi_free(req: SolveRequest,
                       solve: Callable[[JointSpec], Margins],
                       *, n_lhs: int = 512, seed: int = 11,
                       target: float = 0.0) -> list[dict]:
    """Diverse feasible suggestions for several free parameters."""
    params = list(req.free_params)
    bounds = [req.bounds[p] for p in params]
    rng = random.Random(seed)

    # stratified LHS
    pts = []
    strata = [list(range(n_lhs)) for _ in params]
    for s in strata:
        rng.shuffle(s)
    for i in range(n_lhs):
        u = [(strata[d][i] + rng.random()) / n_lhs for d in range(len(params))]
        pts.append([lo + (hi - lo) * ui
                    for (lo, hi), ui in zip(bounds, u)])

    evaluated = []
    for p in pts:
        s = req.spec
        try:
            for name, v in zip(params, p):
                s = set_path(s, name, v)
            w = worst_margin(solve(s))
        except Exception:
            w = float("-inf")
        evaluated.append((p, w))

    feasible = [(p, w) for p, w in evaluated if w >= target]
    if not feasible:
        evaluated.sort(key=lambda t: -t[1])
        return [{"params": dict(zip(params, p)), "worst_margin": w,
                 "feasible": False} for p, w in evaluated[:3]]

    # greedy max-min selection in normalized coordinates
    def norm(p):
        return [(v - lo) / (hi - lo) for v, (lo, hi) in zip(p, bounds)]

    chosen = [max(feasible, key=lambda t: t[1])]
    while len(chosen) < min(req.n_suggestions, len(feasible)):
        def dist(c):
            return min(sum((a - b) ** 2 for a, b in
                           zip(norm(c[0]), norm(s[0]))) for s in chosen)
        chosen.append(max((f for f in feasible if f not in chosen),
                          key=dist))
    return [{"params": dict(zip(params, p)), "worst_margin": w,
             "feasible": True} for p, w in chosen]
