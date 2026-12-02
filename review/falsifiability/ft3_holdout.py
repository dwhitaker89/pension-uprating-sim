"""FT-3: hold-out test of how often the 2.5% floor sets the reform's rise (pre-registered)."""

from pathlib import Path

import numpy as np

from pensionsim.backtest import _real_time_model, first_unknown_uprating_year
from pensionsim.config import load_config
from pensionsim.data import obr
from pensionsim.history import load_official_upratings
from pensionsim.processes import central_path, fit_var1, simulate
from pensionsim.rules import run_rule
from pensionsim.simulation import calibrate, load_inputs, resolve_long_run, rule_params

REPO = Path(__file__).resolve().parents[2]
cfg = load_config(REPO / "config" / "default.toml", root=REPO)
oi = obr.load_obr_inputs(cfg.obr)
inputs, _ = load_inputs(cfg)
official = load_official_upratings(cfg.data.reference_dir)
full = fit_var1(
    inputs.loc[inputs.index >= cfg.data.history_start_year], wage_feedback=cfg.model.wage_feedback
)
long_run, _ = resolve_long_run(cfg)
cal, _ = calibrate(cfg, full, oi)
scaling = np.diag([cal.scales["cpi"], cal.scales["earnings"]])
params = rule_params(cfg)
rng = np.random.default_rng(cfg.model.seed)
last_year = int(inputs.index.max())
first_official = int(official.index.min())
W = 9
n = cfg.backtest.n_sims


def floor_share(run, cpi, r):
    """Share of the W upratings from index r in which 2.5% exceeds both CPI and the catch-up."""
    hits = []
    for t in range(r, r + W):
        catch = (run.earnings_index[:, t + 1] / run.earnings_index[:, r]) / (
            run.pension[:, t] / run.pension[:, r]
        ) - 1
        hits.append((cpi[:, t] < 0.025) & (catch < 0.025))
    return np.mean(np.array(hits), axis=0)


events = (
    oi.vintages[["vintage_label", "vintage_date"]]
    .drop_duplicates()
    .sort_values("vintage_date")
    .loc[lambda f: f["vintage_date"].dt.year >= cfg.backtest.first_vintage_year]
)
rows = []
for label, date in events.itertuples(index=False):
    s = first_unknown_uprating_year(date)
    end = s + W - 1
    if s <= first_official or end > last_year:
        continue
    model, sample = _real_time_model(cfg, inputs, s, full)
    forecast, _ = obr.forecast_path(oi.vintages, label)
    central = central_path(
        range(s, end + 1),
        last_obs=inputs.loc[s - 1].to_numpy(dtype=float),
        model=model,
        long_run=long_run,
        forecast=forecast,
        fade_years=cfg.obr.fade_years,
    )
    sc, se = simulate(central, model, scaling @ model.cov @ scaling, n, rng)
    hy = list(range(first_official, s))
    hist = official.loc[hy, "rate"].to_numpy()
    obs = inputs.loc[hy]
    cpi = np.concatenate([np.broadcast_to(obs["cpi"].to_numpy(), (n, len(hy))), sc], axis=1)
    earn = np.concatenate([np.broadcast_to(obs["earnings"].to_numpy(), (n, len(hy))), se], axis=1)
    r = s - first_official
    simrun = run_rule(
        "anchored_triple_lock", cpi, earn, params, history_uprating=hist, reform_idx=r
    )
    act = inputs.loc[first_official:end]
    a_cpi, a_earn = act["cpi"].to_numpy()[None, :], act["earnings"].to_numpy()[None, :]
    realrun = run_rule(
        "anchored_triple_lock", a_cpi, a_earn, params, history_uprating=hist, reform_idx=r
    )
    sim_share = floor_share(simrun, cpi, r)
    real = float(floor_share(realrun, a_cpi, r)[0])
    pct = float((sim_share < real).mean() + 0.5 * (sim_share == real).mean())
    rows.append(
        (
            label,
            s,
            end,
            sample,
            np.percentile(sim_share, 10),
            np.median(sim_share),
            np.percentile(sim_share, 90),
            real,
            pct,
        )
    )

print(
    f"{'vintage':<16}{'window':<11}{'VAR':<19}{'p10':>6}{'p50':>6}{'p90':>6}{'real':>7}{'pctile':>8}"
)
for label, s, e, sample, p10, p50, p90, real, pct in rows:
    print(f"{label:<16}{s}-{e:<6}{sample:<19}{p10:6.2f}{p50:6.2f}{p90:6.2f}{real:7.2f}{pct:8.2f}")
pcts = np.array([x[-1] for x in rows])
inside = (pcts >= 0.1) & (pcts <= 0.9)
print(
    f"\n{len(rows)} vintages; inside 80% interval: {inside.sum()} ({100 * inside.mean():.0f}%); mean percentile {pcts.mean():.2f}"
)
fail = (inside.mean() < 0.5) and (pcts.mean() < 0.15 or pcts.mean() > 0.85)
print("Pre-registered grade:", "FAIL" if fail else "UNDERPOWERED")
