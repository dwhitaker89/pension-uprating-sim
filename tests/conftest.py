"""Shared fixtures. Tests use embedded figures and synthetic data; none touch the network."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from pensionsim.config import Config, load_config
from pensionsim.history import load_official_upratings

REPO = Path(__file__).resolve().parents[1]

# Uprating inputs for April 2002 to April 2027: CPI (D7G7) in the previous September and AWE
# total pay growth (KAC3) in the previous May to July, in per cent, ONS November 2026 releases.
OBSERVED_CPI = [1.3, 1.0, 1.4, 1.1, 2.5, 2.4, 1.8, 5.2, 1.1, 3.1, 5.2, 2.2, 2.7, 1.2, -0.1, 1.0,
                3.0, 2.4, 1.7, 0.5, 3.1, 10.1, 6.7, 1.7, 3.8, 3.5]  # fmt: skip
OBSERVED_AWE = [5.2, 3.8, 2.7, 4.1, 4.6, 5.0, 4.6, 3.7, 0.9, 1.2, 2.8, 1.5, 1.2, 0.5, 2.8, 2.5,
                2.2, 2.7, 4.0, -0.9, 8.4, 5.5, 8.5, 4.4, 4.8, 3.9]  # fmt: skip


@pytest.fixture
def observed_inputs() -> pd.DataFrame:
    return pd.DataFrame(
        {"cpi": np.array(OBSERVED_CPI) / 100, "earnings": np.array(OBSERVED_AWE) / 100},
        index=pd.Index(range(2002, 2028), name="uprating_year"),
    )


@pytest.fixture
def official() -> pd.DataFrame:
    return load_official_upratings(REPO / "data" / "reference")


@pytest.fixture
def cfg(tmp_path: Path) -> Config:
    """Default configuration, small enough to run quickly, writing to a temporary folder."""
    base = load_config(REPO / "config" / "default.toml", root=REPO)
    return replace(
        base,
        model=replace(base.model, n_sims=400, end_year=2050),
        outputs=replace(base.outputs, dir=tmp_path / "outputs", plots=False),
        obr=replace(
            base.obr,
            hofd_file=tmp_path / "absent.xlsx",
            efo_file=tmp_path / "absent_efo.xlsx",
            earnings_sheet="AWE",
        ),
        backtest=replace(base.backtest, n_sims=200),
    )


@pytest.fixture
def synthetic_vintages(observed_inputs: pd.DataFrame) -> pd.DataFrame:
    """Two forecasts a year from 2009, with errors that grow with the horizon.

    The "true" value for a fiscal year starting in April Y is the observed input for the
    April Y+1 uprating. Each vintage reports past years at their true values and forecasts
    the next five years with noise.
    """
    rng = np.random.default_rng(7)
    truth = {
        "cpi": {year - 1: value * 100 for year, value in observed_inputs["cpi"].items()},
        "earnings": {year - 1: value * 100 for year, value in observed_inputs["earnings"].items()},
    }
    rows = []
    for year in range(2009, 2027):
        for month, label in ((3, f"March {year}"), (11, f"November {year}")):
            date = pd.Timestamp(year=year, month=month, day=1)
            for variable, series in truth.items():
                for start in range(year - 3, year + 6):
                    if start >= 2026:
                        value = (2.0 if variable == "cpi" else 3.7) + rng.normal(0, 0.5)
                    elif pd.Timestamp(year=start + 1, month=7, day=1) <= date:
                        value = series[start]
                    else:
                        horizon = max(start - year, 0) + 1
                        value = series[start] + rng.normal(0, 0.8 * horizon)
                    rows.append((variable, label, date, start, "fiscal", float(value)))
    return pd.DataFrame(
        rows,
        columns=[
            "variable",
            "vintage_label",
            "vintage_date",
            "period_start",
            "period_type",
            "value",
        ],
    )
