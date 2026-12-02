"""Deterministic example of how each rule responds to a single inflation spike."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd

from pensionsim.config import DemoConfig
from pensionsim.rules import RuleParams, run_rule

DEMO_RULES = ("triple_lock", "cbp_lookback", "anchored_triple_lock")


def spike_echo(
    cfg: DemoConfig, params: RuleParams, rules: Sequence[str] = DEMO_RULES
) -> pd.DataFrame:
    """Upratings and pension-to-earnings ratio under steady inputs with one CPI spike.

    Every rule applies from the first year, with no earlier history.

    Returns:
        Long table with ``year``, ``rule``, ``uprating_pct`` and ``ratio_to_earnings``.
    """
    cpi = np.full(cfg.years, cfg.cpi)
    cpi[cfg.spike_year] = cfg.spike_cpi
    earnings = np.full(cfg.years, cfg.earnings_growth)
    frames = []
    for rule in rules:
        run = run_rule(rule, cpi, earnings, params, reform_idx=0)
        frames.append(
            pd.DataFrame(
                {
                    "year": np.arange(cfg.years),
                    "rule": rule,
                    "cpi_pct": cpi * 100,
                    "earnings_pct": earnings * 100,
                    "uprating_pct": run.uprating[0] * 100,
                    "ratio_to_earnings": run.ratio[0],
                }
            )
        )
    return pd.concat(frames, ignore_index=True)
