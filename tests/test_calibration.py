import numpy as np
import pandas as pd
import pytest

from pensionsim.calibration import (
    forecast_errors,
    outturns,
    rmse_by_horizon,
    scale_to_forecast_errors,
)
from pensionsim.processes import VAR1

MODEL = VAR1(
    intercept=np.array([0.01, 0.02]),
    coef=np.array([[0.3, 0.1], [0.2, 0.2]]),
    cov=np.array([[4e-4, 1e-4], [1e-4, 5e-4]]),
    n_obs=25,
    wage_feedback=True,
)


def tidy(rows: list[tuple[str, str, int, float]]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            ("cpi", label, pd.Timestamp(date), start, "fiscal", value)
            for label, date, start, value in rows
        ],
        columns=[
            "variable",
            "vintage_label",
            "vintage_date",
            "period_start",
            "period_type",
            "value",
        ],
    )


VINTAGES = tidy(
    [
        ("March 2015", "2015-03-01", 2015, 2.0),
        ("March 2015", "2015-03-01", 2016, 2.5),
        ("November 2016", "2016-11-01", 2016, 0.8),
        ("November 2016", "2016-11-01", 2017, 2.0),
        ("March 2018", "2018-03-01", 2015, 0.0),
        ("March 2018", "2018-03-01", 2016, 1.0),
    ]
)


def test_outturns_come_from_vintages_after_the_period() -> None:
    actual = outturns(VINTAGES, lag_months=3).set_index("period_start")["outturn"]
    assert actual.to_dict() == {2015: 0.0, 2016: 1.0}


def test_forecast_errors_by_horizon() -> None:
    errors = forecast_errors(VINTAGES, from_year=2010, max_horizon=4)
    by_period = errors.set_index(["vintage_label", "period_start"])
    assert by_period.loc[("March 2015", 2015), "horizon"] == 1
    assert by_period.loc[("March 2015", 2016), "horizon"] == 2
    assert by_period.loc[("March 2015", 2015), "error"] == pytest.approx(0.02)
    assert by_period.loc[("March 2015", 2016), "error"] == pytest.approx(0.015)
    assert ("November 2016", 2017) not in by_period.index


def test_forecast_errors_prefer_supplied_outturns() -> None:
    actual = pd.DataFrame(
        {
            "variable": ["cpi", "cpi", "cpi"],
            "period_start": [2015, 2016, 2017],
            "period_type": ["fiscal"] * 3,
            "outturn": [0.5, 1.0, 3.0],
        }
    )
    errors = forecast_errors(VINTAGES, from_year=2010, max_horizon=4, actual=actual)
    by_period = errors.set_index(["vintage_label", "period_start"])
    assert by_period.loc[("March 2015", 2015), "error"] == pytest.approx(0.015)
    assert by_period.loc[("November 2016", 2017), "error"] == pytest.approx(-0.01)


def test_rmse_by_horizon_counts() -> None:
    errors = forecast_errors(VINTAGES, from_year=2010, max_horizon=3)
    rmse, counts = rmse_by_horizon(errors, 3)
    assert rmse.loc[1, "cpi"] == pytest.approx(0.02)
    assert counts.loc[1, "cpi"] == 1
    assert np.isnan(rmse.loc[3, "cpi"])


def test_scaling_recovers_known_factors() -> None:
    scaling = np.diag([1.5, 0.7])
    target = pd.DataFrame(
        MODEL.error_sd(4, scaling @ MODEL.cov @ scaling),
        index=pd.Index(range(1, 5), name="horizon"),
        columns=["cpi", "earnings"],
    )
    counts = pd.DataFrame(20, index=target.index, columns=target.columns)
    result = scale_to_forecast_errors(MODEL, target, counts)
    assert result.scales["cpi"] == pytest.approx(1.5, rel=1e-3)
    assert result.scales["earnings"] == pytest.approx(0.7, rel=1e-3)
    assert result.source == "obr_forecast_errors"


def test_scaling_with_cpi_only_keeps_earnings_shocks() -> None:
    target = pd.DataFrame(
        {"cpi": MODEL.error_sd(3)[:, 0] * 2, "earnings": np.nan},
        index=pd.Index(range(1, 4), name="horizon"),
    )
    counts = pd.DataFrame({"cpi": 10, "earnings": 0}, index=target.index)
    result = scale_to_forecast_errors(MODEL, target, counts)
    assert result.scales["earnings"] == 1.0
    assert result.scales["cpi"] > 1.0


def test_scaling_without_targets_fails() -> None:
    target = pd.DataFrame(
        np.nan, index=pd.Index([1, 2], name="horizon"), columns=["cpi", "earnings"]
    )
    with pytest.raises(ValueError):
        scale_to_forecast_errors(
            MODEL, target, pd.DataFrame(0, index=target.index, columns=target.columns)
        )
