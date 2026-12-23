"""Train the trust network and keep the version that does best on the tuning area."""

from pathlib import Path

import numpy as np
import torch

from streetshift.dataset import Table
from streetshift.net import TrustNet, flip, flip_wide, log_scales, t_loss, to_device
from streetshift.rivals import signals


def train(tables: list[Table], tune: Table, seed: int, out: Path, epochs: int = 12, batch: int = 512,
          rate: float = 1e-3) -> Path:
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    net = TrustNet().to(dev)
    sigs = [signals(t) for t in tables]
    every = np.concatenate(sigs)
    net.mean.copy_(torch.as_tensor(every.mean(0)))
    net.spread.copy_(torch.as_tensor(every.std(0)).clamp_min(1e-3))
    errors = [torch.as_tensor(t.error_m, dtype=torch.float32, device=dev) for t in tables]
    owner = np.concatenate([np.full(len(t), i) for i, t in enumerate(tables)])
    row = np.concatenate([np.arange(len(t)) for t in tables])
    steps = epochs * (len(row) // batch)
    opt = torch.optim.AdamW(net.parameters(), lr=rate, weight_decay=0.01)
    plan = torch.optim.lr_scheduler.OneCycleLR(opt, rate, total_steps=steps)
    tune_error, best = torch.as_tensor(tune.error_m, dtype=torch.float32, device=dev), np.inf
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    for epoch in range(epochs):
        net.train()
        order, total = rng.permutation(len(row)), 0.0
        for s in range(0, len(order) - batch + 1, batch):
            pick, parts = order[s : s + batch], []
            for i in np.unique(owner[pick]):
                idx = np.sort(row[pick[owner[pick] == i]])
                parts.append((*to_device(tables[i], idx, sigs[i], dev), errors[i][torch.as_tensor(idx, device=dev)]))
            a, b, m, w, sig, error = (torch.cat(p) for p in zip(*parts))
            coin = torch.rand(2, len(a), device=dev) < 0.5
            loss = t_loss(net(*flip(a, b, m, *coin), flip_wide(w, *coin), sig), error)
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            opt.step()
            plan.step()
            total += loss.item()
        score = t_loss(log_scales(net, tune), tune_error).item()
        kept = score < best
        if kept:
            best = score
            torch.save(net.state_dict(), out)
        print(f"seed {seed} epoch {epoch + 1:2d}: train {total / (len(order) // batch):.3f}, tune {score:.3f}{' kept' if kept else ''}", flush=True)
    return out
