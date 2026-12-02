"""Backtest the rules from past OBR forecast dates against what then happened.

For each past fiscal event, the simulation starts from that event's OBR forecast, with
shocks scaled as in the main run, and applies each rule from the first uprating whose
inputs were not yet published. The same rule is then applied to the inputs that actually
occurred. Comparing the two shows how well the simulated spread covered reality, and how
each rule would actually have behaved.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import numpy as np
import pandas as pd

from pensionsim.config import Config
from pensionsim.data import obr
from pensionsim.processes import VAR1, central_path, fit_var1, simulate
from pensionsim.rules import run_rule
from pensionsim.simulation import rule_params

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class BacktestResult:
    detail: pd.DataFrame
    summary: pd.DataFrame


def first_unknown_uprating_year(vintage_date: pd.Timestamp) -> int:
    """First uprating year whose inputs were unpublished at the vintage date.

    September CPI is published in mid-October, after the May to July earnings figure, so a
    forecast made before 15 October of year Y does not know the April Y+1 uprating.
    """
    published = pd.Timestamp(year=vintage_date.year, month=10, day=15)
    return vintage_date.year + (2 if vintage_date >= published else 1)


def _real_time_model(cfg: Config, inputs: pd.DataFrame, start: int, full: VAR1) -> tuple[VAR1, str]:
    known = inputs.loc[(inputs.index >= cfg.data.history_start_year) & (inputs.index < start)]
    try:
        return fit_var1(known, wage_feedback=cfg.model.wage_feedback), "data before start"
    except ValueError as exc:
        logger.info("Using the full-sample VAR for a %d start: %s", start, exc)
        return full, "full sample"


def run_backtest(
    cfg: Config,
    *,
    inputs: pd.DataFrame,
    official: pd.DataFrame,
    vintages: pd.DataFrame,
    full_model: VAR1,
    scales: dict[str, float],
    long_run: np.ndarray,
) -> BacktestResult:
    """Run the backtest for every vintage from ``[backtest] first_vintage_year``.

    Args:
        cfg: Validated configuration.
        inputs: Observed uprating inputs (decimals).
        official: Official uprating history.
        vintages: Tidy OBR forecasts.
        full_model: VAR fitted to all data, used when too little data preceded a vintage.
        scales: Shock scale factors from the main calibration.
        long_run: Long-run (cpi, earnings) values.

    Returns:
        Per-vintage detail and a per-rule summary.
    """
    params = rule_params(cfg)
    rng = np.random.default_rng(cfg.model.seed)
    last_year = int(inputs.index.max())
    first_official = int(official.index.min())
    events = (
        vintages[["vintage_label", "vintage_date"]]
        .drop_duplicates()
        .sort_values("vintage_date")
        .loc[lambda frame: frame["vintage_date"].dt.year >= cfg.backtest.first_vintage_year]
    )
    scaling = np.diag([scales["cpi"], scales["earnings"]])
    rows = []
    for label, vintage_date in events.itertuples(index=False):
        start = first_unknown_uprating_year(vintage_date)
        if start > last_year or start <= first_official:
            continue
        end = min(last_year, start + cfg.backtest.max_years - 1)
        model, sample = _real_time_model(cfg, inputs, start, full_model)
        forecast, _ = obr.forecast_path(vintages, label)
        central = central_path(
            range(start, end + 1),
            last_obs=inputs.loc[start - 1].to_numpy(dtype=float),
            model=model,
            long_run=long_run,
            forecast=forecast,
            fade_years=cfg.obr.fade_years,
        )
        sim_cpi, sim_earnings = simulate(
            central, model, scaling @ model.cov @ scaling, cfg.backtest.n_sims, rng
        )

        history_years = list(range(first_official, start))
        history = official.loc[history_years, "rate"].to_numpy()
        observed = inputs.loc[history_years]
        n = cfg.backtest.n_sims
        cpi = np.concatenate(
            [np.broadcast_to(observed["cpi"].to_numpy(), (n, len(history_years))), sim_cpi], axis=1
        )
        earnings = np.concatenate(
            [
                np.broadcast_to(observed["earnings"].to_numpy(), (n, len(history_years))),
                sim_earnings,
            ],
            axis=1,
        )
        actual = inputs.loc[first_official:end]
        reform_idx = start - first_official

        for rule in cfg.backtest.rules:
            simulated = run_rule(
                rule, cpi, earnings, params, history_uprating=history, reform_idx=reform_idx
            )
            realised = run_rule(
                rule,
                actual["cpi"].to_numpy(),
                actual["earnings"].to_numpy(),
                params,
                history_uprating=history,
                reform_idx=reform_idx,
            )
            base = reform_idx - 1
            sim_change = simulated.ratio[:, -1] / simulated.ratio[:, base] - 1
            real_change = float(realised.ratio[0, -1] / realised.ratio[0, base] - 1)
            rows.append(
                {
                    "vintage": label,
                    "vintage_date": vintage_date.date().isoformat(),
                    "start_year": start,
                    "end_year": end,
                    "rule": rule,
                    "model_sample": sample,
                    "realised_ratio_change_pct": 100 * real_change,
                    "simulated_mean_pct": 100 * float(sim_change.mean()),
                    "simulated_p10_pct": 100 * float(np.percentile(sim_change, 10)),
                    "simulated_p90_pct": 100 * float(np.percentile(sim_change, 90)),
                    "percentile_of_realised": float((sim_change <= real_change).mean()),
                }
            )
    detail = pd.DataFrame(rows)
    if detail.empty:
        raise ValueError("No vintages could be backtested: check the dates in the OBR database")
    inside = detail["percentile_of_realised"].between(0.1, 0.9)
    summary = (
        detail.assign(inside_80=inside)
        .groupby("rule", sort=False)
        .agg(
            n_vintages=("vintage", "nunique"),
            realised_change_mean_pct=("realised_ratio_change_pct", "mean"),
            simulated_change_mean_pct=("simulated_mean_pct", "mean"),
            mean_percentile_of_realised=("percentile_of_realised", "mean"),
            share_inside_80pct_band=("inside_80", "mean"),
        )
        .reset_index()
    )
    return BacktestResult(detail=detail, summary=summary)
