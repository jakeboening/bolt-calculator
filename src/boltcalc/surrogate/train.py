"""Train the bj-mlp surrogate and export weights.json + card.json.

Usage:
    python -m boltcalc.surrogate.train --train samples/bj-space-1/train \
        --holdout samples/bj-space-1/holdout --out models/bj-mlp-0.1.0
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from datetime import date
from pathlib import Path

import numpy as np

from boltcalc.sampling.space import SPACE_VERSION, X_NAMES, Y_NAMES
from boltcalc.surrogate.model import ASINH_OUTPUTS, HIDDEN, Normalizer, build_mlp


def load_shard(path: Path) -> tuple[np.ndarray, np.ndarray]:
    z = np.load(path / "samples.npz", allow_pickle=False)
    X, Y, conv = z["X"], z["Y"], z["converged"]
    keep = conv & np.isfinite(Y).all(axis=1) & np.isfinite(X).all(axis=1)
    return X[keep], Y[keep]


def train(train_dir: Path, holdout_dir: Path, out_dir: Path, *,
          epochs: int = 400, batch: int = 1024, lr: float = 3e-3,
          seed: int = 7, device_pref: str = "auto") -> dict:
    import torch

    from boltcalc.surrogate.device import get_device

    torch.manual_seed(seed)
    np.random.seed(seed)

    Xtr, Ytr = load_shard(train_dir)
    Xho, Yho = load_shard(holdout_dir)
    norm = Normalizer(Xtr, Ytr)

    dev, dev_label = get_device(device_pref)
    print(f"device: {dev_label}; train {len(Xtr)}, holdout {len(Xho)}")

    model = build_mlp().to(dev)
    xt = torch.tensor(norm.x(Xtr), dtype=torch.float32, device=dev)
    yt = torch.tensor(norm.y(Ytr), dtype=torch.float32, device=dev)
    xh = torch.tensor(norm.x(Xho), dtype=torch.float32, device=dev)
    yh = torch.tensor(norm.y(Yho), dtype=torch.float32, device=dev)

    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-5)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(
        opt, T_max=epochs, eta_min=lr / 100)
    loss_fn = torch.nn.HuberLoss(delta=1.0)

    best = (float("inf"), None, -1)
    n = len(xt)
    t0 = time.perf_counter()
    for ep in range(epochs):
        model.train()
        perm = torch.randperm(n, device=dev)
        for i in range(0, n, batch):
            idx = perm[i:i + batch]
            opt.zero_grad()
            loss = loss_fn(model(xt[idx]), yt[idx])
            loss.backward()
            opt.step()
        sched.step()
        model.eval()
        with torch.no_grad():
            hl = float(loss_fn(model(xh), yh))
        if hl < best[0]:
            best = (hl, {k: v.detach().cpu().clone()
                         for k, v in model.state_dict().items()}, ep)
        if ep - best[2] > 60:       # early stop
            break
        if ep % 20 == 0:
            print(f"  ep {ep:4d} holdout {hl:.5f} best {best[0]:.5f} "
                  f"({time.perf_counter() - t0:.0f}s)")
    model.load_state_dict(best[1])

    # per-output holdout metrics in PHYSICAL space
    model_cpu = model.to("cpu").eval()
    with torch.no_grad():
        pred_n = model_cpu(torch.tensor(norm.x(Xho), dtype=torch.float32)).numpy()
    pred = norm.y_inverse(pred_n.astype(np.float64))
    metrics = {}
    for j, name in enumerate(Y_NAMES):
        err = np.abs(pred[:, j] - Yho[:, j])
        p1, p99 = np.percentile(Yho[:, j], [1, 99])
        # floor the range at 5% of magnitude: near-constant outputs (e.g.
        # sig_ax_pre ~ 1.0 by construction) otherwise explode the ratio
        rng = max(p99 - p1, 0.05 * max(abs(p1), abs(p99)), 1e-9)
        metrics[f"p95_err_over_range.{name}"] = float(
            np.percentile(err, 95) / rng)
        metrics[f"p99_err_over_range.{name}"] = float(
            np.percentile(err, 99) / rng)
        metrics[f"max_err_over_range.{name}"] = float(err.max() / rng)

    export(model_cpu, norm, out_dir, metrics=metrics,
           dataset=(train_dir, len(Xtr), len(Xho)), dev_label=dev_label,
           best_epoch=best[2])
    print(json.dumps({k: round(v, 4) for k, v in metrics.items()
                      if k.startswith("p95")}, indent=2))
    return metrics


def export(model, norm: Normalizer, out_dir: Path, *, metrics: dict,
           dataset, dev_label: str, best_epoch: int) -> None:
    import torch

    out_dir.mkdir(parents=True, exist_ok=True)
    layers = []
    for mod in model:
        if isinstance(mod, torch.nn.Linear):
            layers.append({
                "w": mod.weight.detach().numpy().tolist(),
                "b": mod.bias.detach().numpy().tolist(),
            })
    train_dir, n_train, n_holdout = dataset
    ds_hash = hashlib.sha256(
        (train_dir / "samples.npz").read_bytes()).hexdigest()[:16]
    card = {
        "model_version": out_dir.name,
        "space_version": SPACE_VERSION,
        "arch": [len(X_NAMES), *HIDDEN, len(Y_NAMES)],
        "activation": "silu",
        "input_names": list(X_NAMES),
        "output_names": list(Y_NAMES),
        "x_mean": norm.x_mean.tolist(),
        "x_std": norm.x_std.tolist(),
        "y_mean": norm.y_mean.tolist(),
        "y_std": norm.y_std.tolist(),
        "y_asinh": [n for n in Y_NAMES if n in ASINH_OUTPUTS],
        "classifier_outputs": [],
        "dataset_hash": ds_hash,
        "n_train": n_train,
        "n_holdout": n_holdout,
        "metrics": metrics,
        "trained_on": dev_label,
        "trained_date": date.today().isoformat(),
        "best_epoch": best_epoch,
        "format_version": 1,
    }
    (out_dir / "card.json").write_text(json.dumps(card, indent=1))
    (out_dir / "weights.json").write_text(json.dumps(
        {"card": card, "layers": layers}))
    print(f"exported {out_dir}\\weights.json "
          f"({(out_dir / 'weights.json').stat().st_size // 1024} KB)")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", default="samples/bj-space-1/train")
    ap.add_argument("--holdout", default="samples/bj-space-1/holdout")
    ap.add_argument("--out", default="models/bj-mlp-0.1.0")
    ap.add_argument("--epochs", type=int, default=400)
    ap.add_argument("--device", default="auto")
    a = ap.parse_args()
    train(Path(a.train), Path(a.holdout), Path(a.out), epochs=a.epochs,
          device_pref=a.device)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
