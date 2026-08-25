"""Sampling campaign: Sobol -> feasibility screen -> FEM -> TrainingSamples.

Ring-stack patterns: per-sample cache keyed on the design vector PLUS the
solver source bytes (editing the FEM invalidates results), spawn
ProcessPoolExecutor, in-memory solves.

Usage:
    python -m boltcalc.sampling.campaign --n 4096 --seed 1 --out samples
    python -m boltcalc.sampling.campaign --n 64 --serial   (pilot/smoke)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from boltcalc.sampling import space as sp
from boltcalc_contracts.jointspec import (
    JointGeometry, JointSpec, LoadSet, MaterialRef, PreloadSpec, ThreadRef,
)

_SOLVER_SOURCES = ("fem/kernel.py", "fem/assembly_numba.py",
                   "fem/mesh_blocks.py", "fem/model.py", "fem/contact.py",
                   "fem/preload_fem.py", "fem/newton.py", "fem/kpis.py",
                   "fem/solve_joint.py", "sampling/space.py")


def solver_hash() -> str:
    import boltcalc

    h = hashlib.sha256()
    root = Path(boltcalc.__file__).parent
    for rel in _SOLVER_SOURCES:
        h.update((root / rel).read_bytes())
    return h.hexdigest()[:16]


def design_hash(x: dict[str, float], code_hash: str) -> str:
    blob = json.dumps({"x": x, "code": code_hash, "space": sp.SPACE_VERSION},
                      sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def spec_for(design: sp.Design) -> JointSpec:
    """Synthetic JointSpec for the FEM (strengths are placeholders — the
    linear-elastic solve only uses E/nu; margins never see these)."""
    td = design.thread
    bolt = MaterialRef("sampled-bolt", sp.E_BOLT_MPA, sp.NU, 1000.0, 1200.0)
    member = MaterialRef("sampled-member", design.E_member_mpa, sp.NU,
                         1000.0, 1200.0)
    return JointSpec(
        thread=ThreadRef(td.designation, td.series, td.fit, td.d_mm,
                         td.pitch_mm),
        geometry=JointGeometry(
            joint_type="single_bolt",
            flange_od_mm=design.flange_od_mm, flange_id_mm=0.0,
            flange1_thk_mm=design.t1_mm, flange2_thk_mm=design.t2_mm,
            hole_dia_mm=design.hole_dia_mm, tapped=False),
        bolt_material=bolt, flange1_material=member, flange2_material=member,
        nut_material=member,
        preload=PreloadSpec(method="direct", friction_class="Krytox 240",
                            direct_force_n=design.preload_n),
        loads=LoadSet(axial_force_n=design.external_n),
    )


def solve_x(u: np.ndarray, code_hash: str, cache_dir: Path) -> dict:
    """One Sobol point -> TrainingSample dict (cached)."""
    design = sp.realize(u)
    key = design_hash(design.x, code_hash)
    cached = cache_dir / f"{key}.json"
    if cached.exists():
        return json.loads(cached.read_text())

    sample = {
        "space_version": sp.SPACE_VERSION,
        "x": design.x,
        "y": {},
        "converged": False,
        "wall_s": 0.0,
        "case_hash": key,
        "solver_version": code_hash,
        "format_version": 1,
    }
    if not sp.feasible(design):
        sample["y"] = {k: float("nan") for k in sp.Y_NAMES}
        sample["skip"] = "infeasible"
    else:
        from boltcalc.fem.solve_joint import fem_solve

        try:
            res = fem_solve(spec_for(design), level=1, n_increments=8,
                            preload_n=design.preload_n,
                            external_n=design.external_n)
            sample["y"] = sp.normalize_y(design, res.kpis)
            sample["converged"] = bool(res.converged)
            sample["wall_s"] = res.wall_s
        except Exception as exc:  # noqa: BLE001 - recorded, not fatal
            sample["y"] = {k: float("nan") for k in sp.Y_NAMES}
            sample["error"] = f"{type(exc).__name__}: {exc}"[:300]

    cached.write_text(json.dumps(sample))
    return sample


def _pool_init():
    """Per-worker env: single-threaded BLAS/Numba.  24 workers each opening
    a 24-thread OpenMP arena balloons memory and oversubscribes the box
    (measured: MemoryError ~400 samples into the 2^16 run)."""
    import os

    for var in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
                "OPENBLAS_NUM_THREADS"):
        os.environ[var] = "1"


def _worker(args):
    u, code_hash, cache_dir = args
    try:
        return solve_x(np.asarray(u), code_hash, Path(cache_dir))
    except BaseException as exc:  # noqa: BLE001 - a dying worker must not
        # take the whole pool.map down; report a poisoned sample instead
        if isinstance(exc, KeyboardInterrupt):
            raise
        return {"space_version": sp.SPACE_VERSION, "x": {}, "y": {},
                "converged": False, "wall_s": 0.0, "case_hash": "",
                "solver_version": code_hash, "format_version": 1,
                "skip": "worker-crash",
                "error": f"{type(exc).__name__}: {exc}"[:300]}


def run_campaign(n: int, *, seed: int = 1, out_dir: Path,
                 workers: int | None = None, serial: bool = False) -> dict:
    from scipy.stats import qmc

    out_dir.mkdir(parents=True, exist_ok=True)
    cache_dir = out_dir / "cache"
    cache_dir.mkdir(exist_ok=True)
    code_hash = solver_hash()

    sob = qmc.Sobol(d=len(sp.SAMPLED), scramble=True, seed=seed)
    m = int(np.ceil(np.log2(max(n, 2))))
    u_all = sob.random_base2(m=m)[:n]

    t0 = time.perf_counter()
    results = []
    if serial:
        for i, u in enumerate(u_all):
            results.append(solve_x(u, code_hash, cache_dir))
            if (i + 1) % 16 == 0:
                print(f"  {i + 1}/{n} ({time.perf_counter() - t0:.0f}s)")
    else:
        import os

        nw = workers or max(1, (os.cpu_count() or 4) - 2)
        args = [(u.tolist(), code_hash, str(cache_dir)) for u in u_all]
        # Batched pools: one hard-crashed worker (uncatchable native fault)
        # can deadlock a long-lived pool.map (measured: the 2^16 run froze
        # at 11k with all workers dead).  A fresh pool per batch bounds the
        # blast radius; the per-sample cache makes batch retries cheap.
        BATCH = 1024
        for lo in range(0, len(args), BATCH):
            chunk = args[lo:lo + BATCH]
            try:
                with ProcessPoolExecutor(max_workers=nw,
                                         initializer=_pool_init) as pool:
                    futs = [pool.submit(_worker, a) for a in chunk]
                    got = []
                    for f in futs:
                        try:
                            got.append(f.result(timeout=300))
                        except Exception as exc:  # noqa: BLE001
                            got.append({
                                "space_version": sp.SPACE_VERSION, "x": {},
                                "y": {}, "converged": False, "wall_s": 0.0,
                                "case_hash": "", "solver_version": code_hash,
                                "format_version": 1, "skip": "pool-failure",
                                "error": f"{type(exc).__name__}: {exc}"[:200],
                            })
                    results.extend(got)
            except Exception as exc:  # noqa: BLE001 - broken pool: log, go on
                print(f"  batch {lo}: pool failure "
                      f"{type(exc).__name__}: {exc}", flush=True)
                results.extend([{
                    "space_version": sp.SPACE_VERSION, "x": {}, "y": {},
                    "converged": False, "wall_s": 0.0, "case_hash": "",
                    "solver_version": code_hash, "format_version": 1,
                    "skip": "pool-failure", "error": str(exc)[:200],
                }] * len(chunk))
            print(f"  {min(lo + BATCH, len(args))}/{n} "
                  f"({time.perf_counter() - t0:.0f}s)", flush=True)

    manifest = write_shards(results, out_dir, seed=seed, code_hash=code_hash)
    manifest["wall_s"] = time.perf_counter() - t0
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest


def write_shards(samples: list[dict], out_dir: Path, *, seed: int,
                 code_hash: str) -> dict:
    """npz shards (pyarrow optional dep not required): X, Y, converged."""
    ok = [s for s in samples if "skip" not in s]
    X = np.array([[s["x"][k] for k in sp.X_NAMES] for s in ok])
    Y = np.array([[s["y"][k] for k in sp.Y_NAMES] for s in ok])
    conv = np.array([s["converged"] for s in ok], dtype=bool)
    wall = np.array([s["wall_s"] for s in ok])
    np.savez_compressed(
        out_dir / "samples.npz", X=X, Y=Y, converged=conv, wall_s=wall,
        x_names=np.array(sp.X_NAMES), y_names=np.array(sp.Y_NAMES))
    finite = conv & np.isfinite(Y).all(axis=1)
    return {
        "space_version": sp.SPACE_VERSION,
        "code_hash": code_hash,
        "seed": seed,
        "n_requested": len(samples),
        "n_infeasible": sum(1 for s in samples if s.get("skip")),
        "n_error": sum(1 for s in samples if s.get("error")),
        "n_converged": int(conv.sum()),
        "n_trainable": int(finite.sum()),
        "wall_s_solve_p50": float(np.median(wall[conv])) if conv.any() else None,
        "wall_s_solve_p95": float(np.percentile(wall[conv], 95)) if conv.any() else None,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=64)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default="samples/bj-space-1")
    ap.add_argument("--workers", type=int, default=None)
    ap.add_argument("--serial", action="store_true")
    a = ap.parse_args()
    manifest = run_campaign(a.n, seed=a.seed, out_dir=Path(a.out),
                            workers=a.workers, serial=a.serial)
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
