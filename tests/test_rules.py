import numpy as np
import pytest

from pensionsim.rules import RuleParams, run_rule

PARAMS = RuleParams()


def spike_inputs(years: int = 40, spike: int = 10) -> tuple[np.ndarray, np.ndarray]:
    cpi = np.full(years, 0.02)
    cpi[spike] = 0.10
    return cpi, np.full(years, 0.04)


def test_lookback_replays_spike_every_window() -> None:
    cpi, earnings = spike_inputs()
    uprating = run_rule("cbp_lookback", cpi, earnings, PARAMS).uprating[0]
    assert uprating[10] == pytest.approx(0.10)
    assert uprating[11] == pytest.approx(0.02)
    assert uprating[20] == pytest.approx(0.10)
    assert uprating[30] == pytest.approx(0.10)


def test_anchored_reform_absorbs_spike_without_echo() -> None:
    cpi, earnings = spike_inputs()
    run = run_rule("anchored_triple_lock", cpi, earnings, PARAMS)
    uprating = run.uprating[0]
    assert uprating[10] == pytest.approx(0.10)
    assert uprating[11] == pytest.approx(0.025)
    assert uprating[20] == pytest.approx(0.04)
    assert uprating[30] == pytest.approx(0.04)
    assert run.ratio[0, -1] == pytest.approx(run.ratio[0, 9])


def test_triple_lock_ratchets_permanently() -> None:
    cpi, earnings = spike_inputs()
    run = run_rule("triple_lock", cpi, earnings, PARAMS)
    assert run.ratio[0, -1] == pytest.approx(1.10 / 1.04)


def test_earnings_link_never_cuts_cash() -> None:
    run = run_rule("earnings_link", np.zeros(4), np.array([0.03, -0.02, 0.04, 0.05]), PARAMS)
    np.testing.assert_allclose(run.uprating[0], [0.03, 0.0, 0.04, 0.05])


def test_earnings_link_smoothing_averages_growth() -> None:
    params = RuleParams(earnings_smoothing_years=2)
    run = run_rule("earnings_link", np.zeros(3), np.array([0.02, 0.06, 0.04]), params)
    assert run.uprating[0, 1] == pytest.approx(np.sqrt(1.02 * 1.06) - 1)


def test_smoothed_link_protects_against_inflation_then_tracks_earnings() -> None:
    cpi = np.array([0.08, 0.02, 0.02, 0.02])
    earnings = np.array([0.03, 0.06, 0.06, 0.06])
    run = run_rule("smoothed_earnings_link", cpi, earnings, PARAMS)
    assert run.uprating[0, 0] == pytest.approx(0.08)
    assert run.uprating[0, 1] == pytest.approx(0.02)
    assert run.ratio[0, -1] == pytest.approx(1.0)


def test_double_lock_takes_higher_input() -> None:
    run = run_rule("double_lock", np.array([0.01, 0.05]), np.array([0.03, 0.02]), PARAMS)
    np.testing.assert_allclose(run.uprating[0], [0.03, 0.05])


def test_history_then_status_quo_then_rule() -> None:
    cpi = np.array([0.05, 0.05, 0.01, 0.01])
    earnings = np.array([0.0, 0.0, 0.03, 0.03])
    run = run_rule(
        "earnings_link", cpi, earnings, PARAMS, history_uprating=np.array([0.031]), reform_idx=2
    )
    np.testing.assert_allclose(run.uprating[0], [0.031, 0.05, 0.03, 0.03])


def test_rules_are_vectorised_across_paths() -> None:
    cpi = np.array([[0.02, 0.10], [0.02, 0.02]])
    earnings = np.full((2, 2), 0.04)
    run = run_rule("triple_lock", cpi, earnings, PARAMS)
    np.testing.assert_allclose(run.uprating, [[0.04, 0.10], [0.04, 0.04]])


def test_invalid_calls_fail_loudly() -> None:
    with pytest.raises(KeyError):
        run_rule("unknown", np.zeros(3), np.zeros(3), PARAMS)
    with pytest.raises(ValueError):
        run_rule("triple_lock", np.zeros(3), np.zeros(4), PARAMS)
    with pytest.raises(ValueError):
        run_rule(
            "triple_lock",
            np.zeros(3),
            np.zeros(3),
            PARAMS,
            history_uprating=np.zeros(2),
            reform_idx=1,
        )


def test_cushioned_link_caps_real_cuts_and_returns_to_earnings() -> None:
    cpi, earnings = spike_inputs()
    run = run_rule("cushioned_earnings_link", cpi, earnings, PARAMS)
    uprating = run.uprating[0]
    assert uprating[9] == pytest.approx(0.04)
    assert uprating[10] == pytest.approx(0.08)
    assert (uprating >= cpi - PARAMS.real_cut_cap - 1e-12).all()
    assert uprating[11] < 0.02
    assert run.ratio[0, -1] == pytest.approx(1.0)


def test_cushioned_link_unwinds_a_fall_in_cash_earnings() -> None:
    cpi = np.full(20, 0.02)
    earnings = np.full(20, 0.04)
    cpi[5], earnings[5] = 0.0, -0.03
    plain = run_rule("earnings_link", cpi, earnings, PARAMS)
    cushioned = run_rule("cushioned_earnings_link", cpi, earnings, PARAMS)
    assert plain.uprating[0, 5] == 0.0
    assert cushioned.uprating[0, 5] == 0.0
    assert plain.ratio[0, -1] == pytest.approx(1 / 0.97)
    assert cushioned.ratio[0, -1] == pytest.approx(1.0)


def test_level_floor_keeps_the_pension_above_a_path() -> None:
    cpi = np.full(8, 0.02)
    earnings = np.full(8, 0.03)
    floor_path = np.concatenate([[1.0], np.cumprod(np.full(8, 1.04))])
    run = run_rule("earnings_link", cpi, earnings, PARAMS, level_floor=floor_path)
    np.testing.assert_allclose(run.uprating[0], 0.04)
    np.testing.assert_allclose(run.pension[0], floor_path)
    below = run_rule("earnings_link", cpi, earnings, PARAMS, level_floor=floor_path * 0.5)
    np.testing.assert_allclose(below.uprating[0], 0.03)
    with pytest.raises(ValueError, match="level_floor"):
        run_rule("earnings_link", cpi, earnings, PARAMS, level_floor=np.ones(3))


def test_anchored_link_returns_to_earnings_after_a_cash_fall() -> None:
    cpi = np.full(20, 0.02)
    earnings = np.full(20, 0.04)
    earnings[5] = -0.03
    run = run_rule("anchored_earnings_link", cpi, earnings, PARAMS)
    assert run.uprating[0, 5] == 0.0
    assert run.uprating[0, 6] == pytest.approx(1.04 * 0.97 - 1)
    assert run.ratio[0, -1] == pytest.approx(1.0)


def test_lookback_without_floor_matches_when_pay_outgrows_the_floor() -> None:
    cpi, earnings = np.full(30, 0.02), np.full(30, 0.04)
    with_floor = run_rule("cbp_lookback", cpi, earnings, PARAMS).uprating
    without = run_rule("cbp_lookback_no_floor", cpi, earnings, PARAMS).uprating
    np.testing.assert_allclose(without, with_floor)


def test_lookback_floor_lifts_the_rise_when_pay_is_weak() -> None:
    cpi, earnings = np.full(30, 0.01), np.full(30, 0.015)
    with_floor = run_rule("cbp_lookback", cpi, earnings, PARAMS).uprating[0]
    without = run_rule("cbp_lookback_no_floor", cpi, earnings, PARAMS).uprating[0]
    # Without the floor the pension tracks earnings; with it, it grows 2.5% a year.
    assert without[-1] == pytest.approx(0.015)
    assert with_floor[-1] == pytest.approx(0.025)


@pytest.mark.parametrize("rule", ["cbp_lookback", "cbp_lookback_no_floor"])
def test_lookback_never_falls_against_earnings_over_its_window(rule: str) -> None:
    # The ratchet: after every uprating, the pension relative to earnings is at least what it
    # was ten upratings earlier, whatever inflation and pay do.
    rng = np.random.default_rng(7)
    cpi = rng.normal(0.02, 0.025, (500, 50))
    earnings = rng.normal(0.035, 0.03, (500, 50))
    window = PARAMS.lookback_window
    ratio = run_rule(rule, cpi, earnings, PARAMS, reform_idx=window).ratio
    assert np.all(ratio[:, window:] >= ratio[:, :-window] * (1 - 1e-12))
    # A rule without a look-back does fall over ten years, so the test can fail.
    other = run_rule("smoothed_earnings_link", cpi, earnings, PARAMS, reform_idx=window).ratio
    assert np.any(other[:, window:] < other[:, :-window] * (1 - 1e-6))
