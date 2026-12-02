"""Calibrate simulated shocks to the OBR's past forecast errors.

The VAR's residuals measure year-to-year surprises in the historical data. The OBR's
forecast errors measure how wrong a careful forecaster has been at each horizon. Scaling
the shocks so that the model's forecast-error spread matches the OBR's gives uncertainty
bands that reflect real forecasting performance, in the spirit of the OBR's fan charts.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from pensionsim.processes import VAR1, VARIABLES


@dataclass(frozen=True)
class Calibration:
    """Shock covariance used in the simulation and how it was set."""

    cov: np.ndarray
    scales: dict[str, float]
    source: str
    target_sd: pd.DataFrame
    model_sd: pd.DataFrame
    counts: pd.DataFrame

    def to_frame(self) -> pd.DataFrame:
        """One row per horizon: OBR error spread, model spread (per cent) and error counts."""
        frame = pd.DataFrame(index=self.target_sd.index)
        for name in VARIABLES:
            frame[f"{name}_target_sd_pct"] = self.target_sd[name] * 100
            frame[f"{name}_model_sd_pct"] = self.model_sd[name] * 100
            frame[f"{name}_n_errors"] = self.counts[name]
        return frame.reset_index()

    def to_dict(self) -> dict[str, Any]:
        """Summary in per cent, for run metadata."""
        return {
            "source": self.source,
            "scales": {key: round(value, 4) for key, value in self.scales.items()},
            "target_sd_pct": (self.target_sd * 100).round(3).to_dict(),
            "model_sd_pct": (self.model_sd * 100).round(3).to_dict(),
            "n_errors": self.counts.to_dict(),
        }


def _period_midpoint(period_start: int, period_type: str) -> pd.Timestamp:
    if period_type == "fiscal":
        return pd.Timestamp(year=period_start, month=10, day=1)
    return pd.Timestamp(year=period_start, month=7, day=1)


def _period_end(period_start: int, period_type: str) -> pd.Timestamp:
    if period_type == "fiscal":
        return pd.Timestamp(year=period_start + 1, month=3, day=31)
    return pd.Timestamp(year=period_start, month=12, day=31)


def outturns(vintages: pd.DataFrame, *, lag_months: int = 3) -> pd.DataFrame:
    """Latest published estimate of each period, from vintages made after it ended.

    Args:
        vintages: Tidy forecasts (see ``pensionsim.data.obr.TIDY_COLUMNS``).
        lag_months: Months after a period ends before a vintage counts as reporting it.

    Returns:
        Frame with ``variable``, ``period_start``, ``period_type`` and ``outturn``.
    """
    frame = vintages.copy()
    frame["available_from"] = [
        _period_end(start, kind) + pd.DateOffset(months=lag_months)
        for start, kind in zip(frame["period_start"], frame["period_type"], strict=True)
    ]
    eligible = frame[frame["vintage_date"] >= frame["available_from"]]
    latest = (
        eligible.sort_values("vintage_date")
        .groupby(["variable", "period_start", "period_type"], as_index=False)
        .tail(1)
    )
    return latest[["variable", "period_start", "period_type", "value"]].rename(
        columns={"value": "outturn"}
    )


def forecast_errors(
    vintages: pd.DataFrame,
    *,
    from_year: int,
    max_horizon: int,
    lag_months: int = 3,
    actual: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Errors of past OBR forecasts against later outturns.

    The horizon is the number of years from the vintage date to the middle of the forecast
    period, rounded: a November forecast of the next financial year has horizon 1.

    Args:
        vintages: Tidy forecasts.
        from_year: Earliest vintage year to include.
        max_horizon: Largest horizon kept.
        lag_months: See ``outturns``; unused when ``actual`` is given.
        actual: Outturns with ``variable``, ``period_start``, ``period_type`` and
            ``outturn``, such as the OBR database's own outturn rows. Variables it lacks are
            taken from later vintages instead.

    Returns:
        One row per forecast with ``horizon`` and ``error`` (forecast minus outturn, decimal).
    """
    derived = outturns(vintages, lag_months=lag_months)
    if actual is None:
        actual = derived
    else:
        missing = derived[~derived["variable"].isin(actual["variable"].unique())]
        actual = pd.concat([actual, missing], ignore_index=True)
    forecasts = vintages[vintages["vintage_date"].dt.year >= from_year].copy()
    midpoints = [
        _period_midpoint(start, kind)
        for start, kind in zip(forecasts["period_start"], forecasts["period_type"], strict=True)
    ]
    years_ahead = (pd.Series(midpoints, index=forecasts.index) - forecasts["vintage_date"]).dt.days
    forecasts["horizon"] = np.rint(years_ahead / 365.25).astype(int)
    forecasts = forecasts[(forecasts["horizon"] >= 1) & (forecasts["horizon"] <= max_horizon)]
    merged = forecasts.merge(actual, on=["variable", "period_start", "period_type"], how="inner")
    merged["error"] = (merged["value"] - merged["outturn"]) / 100.0
    return merged.reset_index(drop=True)


def rmse_by_horizon(errors: pd.DataFrame, max_horizon: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Root mean squared error and count by horizon and variable."""
    horizons = pd.Index(range(1, max_horizon + 1), name="horizon")
    grouped = errors.groupby(["horizon", "variable"])["error"]
    rmse = grouped.apply(lambda e: float(np.sqrt(np.mean(np.square(e))))).unstack("variable")
    counts = grouped.size().unstack("variable")
    rmse = rmse.reindex(index=horizons, columns=list(VARIABLES))
    counts = counts.reindex(index=horizons, columns=list(VARIABLES)).fillna(0).astype(int)
    return rmse, counts


def historical_calibration(model: VAR1, max_horizon: int) -> Calibration:
    """Use the VAR residual covariance unchanged."""
    sd = pd.DataFrame(
        model.error_sd(max_horizon),
        index=pd.Index(range(1, max_horizon + 1), name="horizon"),
        columns=list(VARIABLES),
    )
    return Calibration(
        cov=model.cov,
        scales=dict.fromkeys(VARIABLES, 1.0),
        source="var_residuals",
        target_sd=sd,
        model_sd=sd,
        counts=pd.DataFrame(0, index=sd.index, columns=sd.columns),
    )


def scale_to_forecast_errors(
    model: VAR1,
    target_sd: pd.DataFrame,
    counts: pd.DataFrame,
    *,
    min_count: int = 5,
) -> Calibration:
    """Scale each variable's shocks so model forecast errors match the OBR's.

    Shocks keep the VAR's correlation; each variable's standard deviation is multiplied by
    a factor chosen to minimise squared log differences between model and OBR error
    spreads across horizons. A variable with no usable OBR errors keeps a factor of 1.

    Args:
        model: Fitted VAR.
        target_sd: OBR root mean squared errors by horizon (decimals).
        counts: Number of errors behind each target value.
        min_count: Minimum errors for a horizon to be used.

    Returns:
        The calibrated covariance and diagnostics.

    Raises:
        ValueError: If there are no usable targets.
        RuntimeError: If the optimiser fails.
    """
    horizons = target_sd.index.to_numpy(dtype=int)
    targets = target_sd.reindex(columns=list(VARIABLES)).to_numpy(dtype=float)
    usable = np.isfinite(targets) & (targets > 0)
    usable &= counts.reindex(columns=list(VARIABLES)).to_numpy() >= min_count
    fitted = [i for i in range(2) if usable[:, i].any()]
    if not fitted:
        raise ValueError("No OBR forecast errors to calibrate against")

    def build(log_scales: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        scales = np.ones(2)
        scales[fitted] = np.exp(log_scales)
        scaling = np.diag(scales)
        cov = scaling @ model.cov @ scaling
        sd = np.array([np.sqrt(np.diag(model.error_cov(int(h), cov))) for h in horizons])
        return sd, cov, scales

    def loss(log_scales: np.ndarray) -> float:
        sd, _, _ = build(log_scales)
        gap = np.log(sd[usable]) - np.log(targets[usable])
        return float(gap @ gap)

    result = minimize(loss, np.zeros(len(fitted)), method="L-BFGS-B")
    if not result.success:
        raise RuntimeError(f"Calibration did not converge: {result.message}")
    sd, cov, scales = build(result.x)
    return Calibration(
        cov=cov,
        scales={name: float(scales[i]) for i, name in enumerate(VARIABLES)},
        source="obr_forecast_errors",
        target_sd=target_sd.reindex(columns=list(VARIABLES)),
        model_sd=pd.DataFrame(sd, index=target_sd.index, columns=list(VARIABLES)),
        counts=counts.reindex(columns=list(VARIABLES)),
    )
