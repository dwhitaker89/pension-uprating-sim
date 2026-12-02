import numpy as np
import pandas as pd
import pytest

from pensionsim.processes import VAR1, central_path, fit_var1, simulate

COEF = np.array([[0.5, 0.1], [0.3, 0.4]])
INTERCEPT = np.array([0.01, 0.015])
COV = np.array([[1e-4, 3e-5], [3e-5, 2e-4]])


def generate(n: int, seed: int = 1) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    chol = np.linalg.cholesky(COV)
    x = np.zeros((n, 2))
    x[0] = np.linalg.solve(np.eye(2) - COEF, INTERCEPT)
    for t in range(1, n):
        x[t] = INTERCEPT + COEF @ x[t - 1] + chol @ rng.standard_normal(2)
    return pd.DataFrame(x, columns=["cpi", "earnings"])


def known_model() -> VAR1:
    return VAR1(intercept=INTERCEPT, coef=COEF, cov=COV, n_obs=100, wage_feedback=True)


def test_fit_recovers_parameters() -> None:
    model = fit_var1(generate(20_000))
    np.testing.assert_allclose(model.coef, COEF, atol=0.03)
    np.testing.assert_allclose(model.intercept, INTERCEPT, atol=0.002)
    # Sampling error on each covariance element is about 1e-6 with 20,000 draws.
    np.testing.assert_allclose(model.cov, COV, atol=4e-6)


def test_independent_fit_has_no_cross_terms() -> None:
    model = fit_var1(generate(500), wage_feedback=False)
    assert model.coef[0, 1] == 0 and model.coef[1, 0] == 0
    assert model.cov[0, 1] == 0


def test_fit_rejects_short_or_missing_data() -> None:
    data = generate(50)
    with pytest.raises(ValueError):
        fit_var1(data.iloc[:5])
    broken = data.copy()
    broken.iloc[3, 0] = np.nan
    with pytest.raises(ValueError):
        fit_var1(broken)


def test_central_path_decays_to_long_run() -> None:
    long_run = np.array([0.02, 0.037])
    path = central_path(
        range(2028, 2070), last_obs=np.array([0.06, 0.06]), model=known_model(), long_run=long_run
    )
    np.testing.assert_allclose(path.iloc[-1].to_numpy(), long_run, atol=1e-6)


def test_central_path_uses_forecast_then_fades() -> None:
    forecast = pd.DataFrame(
        {"cpi": [0.03, 0.025], "earnings": [np.nan, np.nan]}, index=pd.Index([2028, 2029])
    )
    path = central_path(
        range(2028, 2033),
        last_obs=np.array([0.02, 0.037]),
        model=known_model(),
        long_run=np.array([0.02, 0.037]),
        forecast=forecast,
        fade_years=2,
    )
    np.testing.assert_allclose(path["cpi"].to_numpy(), [0.03, 0.025, 0.0225, 0.02, 0.02])


def test_simulation_is_reproducible_and_centred() -> None:
    central = central_path(
        range(2028, 2038),
        last_obs=np.array([0.02, 0.037]),
        model=known_model(),
        long_run=np.array([0.02, 0.037]),
    )
    first = simulate(central, known_model(), COV, 4000, np.random.default_rng(3))
    second = simulate(central, known_model(), COV, 4000, np.random.default_rng(3))
    np.testing.assert_array_equal(first[0], second[0])
    assert first[0].shape == (4000, 10)
    np.testing.assert_allclose(first[1].mean(axis=0), central["earnings"].to_numpy(), atol=0.002)


def test_error_sd_matches_simulated_spread() -> None:
    model = known_model()
    central = pd.DataFrame(0.0, index=range(3), columns=["cpi", "earnings"])
    cpi, earnings = simulate(central, model, COV, 40_000, np.random.default_rng(5))
    expected = model.error_sd(3)
    np.testing.assert_allclose(cpi.std(axis=0), expected[:, 0], rtol=0.03)
    np.testing.assert_allclose(earnings.std(axis=0), expected[:, 1], rtol=0.03)
