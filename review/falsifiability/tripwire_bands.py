"""Model predictions used as tripwire bands: floor-setting share in the first reform years."""

import dataclasses as dc
from pathlib import Path

import numpy as np

import pensionsim.simulation as sim
from pensionsim.config import load_config

REPO = Path(__file__).resolve().parents[2]
cfg = load_config(REPO / "config" / "default.toml", root=REPO)
cfg = dc.replace(cfg, outputs=dc.replace(cfg.outputs, plots=False))
res = sim.run_simulation(cfg)
tl = res.timeline
r = tl.reform_idx
gov = res.runs["anchored_triple_lock"]
for n_years in (5, 10, 31):
    hits = []
    for t in range(r, r + n_years):
        catch = (gov.earnings_index[:, t + 1] / gov.earnings_index[:, r]) / (
            gov.pension[:, t] / gov.pension[:, r]
        ) - 1
        hits.append((tl.cpi[:, t] < 0.025) & (catch < 0.025))
    share = np.mean(np.array(hits), axis=0)
    print(
        f"first {n_years} reform upratings ({int(tl.years[r])}-{int(tl.years[r + n_years - 1])}): "
        f"floor-setting share p10 {np.percentile(share, 10):.2f}, p50 {np.median(share):.2f}, p90 {np.percentile(share, 90):.2f}, mean {share.mean():.3f}"
    )
