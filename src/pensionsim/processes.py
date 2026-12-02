"""Annual VAR(1) for the two uprating inputs, central paths and simulated paths."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

VARIABLES = ("cpi", "earnings")
MIN_OBSERVATIONS = 10


@dataclass(frozen=True)
class VAR1:
    """x_t = intercept + coef @ x_{t-1} + e_t, with e_t ~ N(0, cov) and x = (cpi, earnings).

    ``coef[1, 0]`` is the effect of last year's inflation on this year's earnings growth:
    the wage feedback that the CBP calculator assumes away.
    """

    intercept: np.ndarray
    coef: np.ndarray
    cov: np.ndarray
    n_obs: int
    wage_feedback: bool

    def unconditional_mean(self) -> np.ndarray:
        """Long-run mean implied by the fitted intercept."""
        return np.linalg.solve(np.eye(2) - self.coef, self.intercept)

    def spectral_radius(self) -> float:
        """Largest absolute eigenvalue of ``coef``; below 1 means the process is stable."""
        return float(np.max(np.abs(np.linalg.eigvals(self.coef))))

    def error_cov(self, horizon: int, cov: np.ndarray | None = None) -> np.ndarray:
        """Covariance of the ``horizon``-step forecast error from a known starting point."""
        if horizon < 1:
            raise ValueError("horizon must be at least 1")
        shock = self.cov if cov is None else cov
        total = np.zeros((2, 2))
        power = np.eye(2)
        for _ in range(horizon):
            total += power @ shock @ power.T
            power = self.coef @ power
        return total

    def error_sd(self, max_horizon: int, cov: np.ndarray | None = None) -> np.ndarray:
        """Forecast-error standard deviations, shape (max_horizon, 2), for horizons 1..max."""
        return np.array(
            [np.sqrt(np.diag(self.error_cov(h, cov))) for h in range(1, max_horizon + 1)]
        )

    def to_dict(self) -> dict[str, Any]:
        """Parameters in per cent and plain lists, for run metadata."""
        return {
            "variables": list(VARIABLES),
            "intercept_pct": (self.intercept * 100).round(4).tolist(),
            "coef": self.coef.round(4).tolist(),
            "shock_sd_pct": (np.sqrt(np.diag(self.cov)) * 100).round(4).tolist(),
            "shock_correlation": round(float(_correlation(self.cov)), 4),
            "unconditional_mean_pct": (self.unconditional_mean() * 100).round(4).tolist(),
            "spectral_radius": round(self.spectral_radius(), 4),
            "n_obs": self.n_obs,
            "wage_feedback": self.wage_feedback,
        }


def _correlation(cov: np.ndarray) -> float:
    denominator = np.sqrt(cov[0, 0] * cov[1, 1])
    return float(cov[0, 1] / denominator) if denominator > 0 else 0.0


def fit_var1(inputs: pd.DataFrame, *, wage_feedback: bool = True) -> VAR1:
    """Fit the VAR(1) to annual uprating inputs by ordinary least squares.

    Args:
        inputs: Frame with ``cpi`` and ``earnings`` columns as decimals, one row per year.
        wage_feedback: If False, fit independent AR(1) processes with uncorrelated shocks.

    Returns:
        The fitted model.

    Raises:
        ValueError: If there are too few observations, missing values, or the fit is unstable.
    """
    missing = [name for name in VARIABLES if name not in inputs]
    if missing:
        raise ValueError(f"Inputs are missing columns: {missing}")
    data = inputs[list(VARIABLES)].to_numpy(dtype=float)
    if len(data) < MIN_OBSERVATIONS:
        raise ValueError(f"Need at least {MIN_OBSERVATIONS} years to fit the VAR, got {len(data)}")
    if not np.isfinite(data).all():
        raise ValueError("Inputs contain missing or non-finite values")

    current, lagged = data[1:], data[:-1]
    n = len(current)
    if wage_feedback:
        regressors = np.column_stack([np.ones(n), lagged])
        beta, *_ = np.linalg.lstsq(regressors, current, rcond=None)
        residuals = current - regressors @ beta
        intercept = beta[0]
        coef = beta[1:].T
        cov = residuals.T @ residuals / (n - regressors.shape[1])
    else:
        intercept = np.empty(2)
        coef = np.zeros((2, 2))
        variances = np.empty(2)
        for i in range(2):
            regressors = np.column_stack([np.ones(n), lagged[:, i]])
            beta, *_ = np.linalg.lstsq(regressors, current[:, i], rcond=None)
            residual = current[:, i] - regressors @ beta
            intercept[i], coef[i, i] = beta
            variances[i] = residual @ residual / (n - 2)
        cov = np.diag(variances)

    model = VAR1(intercept=intercept, coef=coef, cov=cov, n_obs=n, wage_feedback=wage_feedback)
    if model.spectral_radius() >= 1.0:
        raise ValueError(
            f"Fitted VAR is not stable (spectral radius {model.spectral_radius():.2f})"
        )
    return model


def central_path(
    years: Sequence[int],
    *,
    last_obs: np.ndarray,
    model: VAR1,
    long_run: np.ndarray,
    forecast: pd.DataFrame | None = None,
    fade_years: int = 5,
) -> pd.DataFrame:
    """Expected uprating inputs for each projection year, as decimals.

    Without a forecast, the path decays from the last observation to ``long_run`` at the
    speed implied by the VAR. Where an OBR forecast (indexed by uprating year) has a value,
    that value is used; after the forecast's last year the path moves linearly to
    ``long_run`` over ``fade_years``.

    Args:
        years: Consecutive projection years.
        last_obs: Inputs in the year before the first projection year.
        model: Fitted VAR, whose coefficients set the speed of decay.
        long_run: Long-run values for (cpi, earnings).
        forecast: Optional OBR path with ``cpi`` and ``earnings`` columns.
        fade_years: Years to move from the last forecast value to the long run.

    Returns:
        Frame indexed by year with ``cpi`` and ``earnings`` columns.
    """
    year_list = list(years)
    long_run = np.asarray(long_run, dtype=float)
    deviation = np.asarray(last_obs, dtype=float) - long_run
    path = np.empty((len(year_list), 2))
    for k in range(len(year_list)):
        deviation = model.coef @ deviation
        path[k] = long_run + deviation
    frame = pd.DataFrame(path, index=pd.Index(year_list, name="uprating_year"), columns=VARIABLES)

    if forecast is None:
        return frame
    for column, name in enumerate(VARIABLES):
        if name not in forecast:
            continue
        values = forecast[name].dropna()
        values = values[values.index.isin(year_list)]
        if values.empty:
            continue
        frame.loc[values.index, name] = values.to_numpy()
        last_year = int(values.index.max())
        last_value = float(values.loc[last_year])
        for year in year_list:
            if year > last_year:
                weight = 1.0 if fade_years == 0 else min((year - last_year) / fade_years, 1.0)
                frame.loc[year, name] = last_value + (long_run[column] - last_value) * weight
    return frame


def _cholesky(cov: np.ndarray) -> np.ndarray:
    try:
        return np.linalg.cholesky(cov)
    except np.linalg.LinAlgError:
        jitter = 1e-12 * max(float(np.trace(cov)), 1e-12)
        return np.linalg.cholesky(cov + jitter * np.eye(len(cov)))


def simulate(
    central: pd.DataFrame,
    model: VAR1,
    cov: np.ndarray,
    n_sims: int,
    rng: np.random.Generator,
) -> tuple[np.ndarray, np.ndarray]:
    """Draw paths: the central path plus VAR(1) deviations that start from zero.

    Args:
        central: Expected inputs from ``central_path``.
        model: Fitted VAR, whose coefficients carry deviations from year to year.
        cov: Shock covariance (the VAR's own or a calibrated one).
        n_sims: Number of paths.
        rng: Random number generator.

    Returns:
        CPI and earnings paths, each of shape (n_sims, n_years), as decimals.
    """
    chol = _cholesky(np.asarray(cov, dtype=float))
    means = central[list(VARIABLES)].to_numpy(dtype=float)
    deviation = np.zeros((n_sims, 2))
    draws = np.empty((n_sims, len(means), 2))
    for k in range(len(means)):
        shocks = rng.standard_normal((n_sims, 2)) @ chol.T
        deviation = deviation @ model.coef.T + shocks
        draws[:, k, :] = means[k] + deviation
    return draws[:, :, 0], draws[:, :, 1]
