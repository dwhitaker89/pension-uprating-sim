from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from pensionsim.backtest import first_unknown_uprating_year, run_backtest
from pensionsim.config import Config
from pensionsim.data.obr import ObrInputs
from pensionsim.metrics import Window, floor_sets_rise, savings_table
from pensionsim.outputs import savings_markdown
from pensionsim.processes import fit_var1
from pensionsim.rules import RuleParams, run_rule
from pensionsim.simulation import rule_params, run_simulation

REFORMS = [
    "cbp_lookback",
    "anchored_triple_lock",
    "smoothed_earnings_link",
    "earnings_link",
    "anchored_earnings_link",
]


def test_simulation_end_to_end(
    cfg: Config, observed_inputs: pd.DataFrame, official: pd.DataFrame
) -> None:
    result = run_simulation(cfg, inputs=observed_inputs, official=official, load_obr=False)
    summary = result.tables["summary"].set_index("rule")

    assert summary.loc["triple_lock", "cost_vs_triple_lock_avg_pct"] == 0
    for rule in REFORMS:
        assert summary.loc[rule, "cost_vs_triple_lock_avg_pct"] < 0
    for rule in ("triple_lock", "anchored_triple_lock", "earnings_link"):
        assert summary.loc[rule, "paths_with_catch_up_jump_pct"] == 0
    assert summary.loc["cbp_lookback", "paths_with_catch_up_jump_pct"] > 0
    assert summary.loc["earnings_link", "real_terms_cut_years_pct"] > 0
    assert summary.loc["anchored_triple_lock", "real_terms_cut_years_pct"] == 0

    history = result.runs["triple_lock"].uprating[:, : len(official)]
    np.testing.assert_allclose(history, np.broadcast_to(official["rate"].to_numpy(), history.shape))
    assert {
        "ratio_percentiles",
        "uprating_by_year",
        "savings_vs_triple_lock",
        "pension_credit",
    } <= set(result.tables)
    assert result.calibration.source == "var_residuals"


def test_savings_against_reference_and_net_of_tax(
    cfg: Config, observed_inputs: pd.DataFrame, official: pd.DataFrame
) -> None:
    result = run_simulation(cfg, inputs=observed_inputs, official=official, load_obr=False)
    summary = result.tables["summary"].set_index("rule")
    ref = cfg.outputs.reference_rule
    net = 1 - cfg.costing.income_tax_offset
    assert summary.loc[ref, f"saving_vs_{ref}_avg_bn"] == pytest.approx(0)
    for rule in ("cbp_lookback", "anchored_earnings_link", "proposal"):
        gross_tl = summary.loc[rule, "saving_vs_triple_lock_avg_bn"]
        gross_ref = summary.loc[rule, f"saving_vs_{ref}_avg_bn"]
        assert summary.loc[rule, "saving_vs_triple_lock_avg_net_bn"] == pytest.approx(
            gross_tl * net
        )
        assert gross_ref == pytest.approx(
            gross_tl - summary.loc[ref, "saving_vs_triple_lock_avg_bn"]
        )
    assert f"savings_vs_{ref}" in result.tables


def test_savings_table_matches_summary_and_yearly_savings(
    cfg: Config, observed_inputs: pd.DataFrame, official: pd.DataFrame
) -> None:
    result = run_simulation(cfg, inputs=observed_inputs, official=official, load_obr=False)
    ref = cfg.outputs.reference_rule
    net = 1 - cfg.costing.income_tax_offset
    table = result.tables["savings_table"].set_index(["baseline", "rule"])
    summary = result.tables["summary"].set_index("rule")

    assert set(table.index.get_level_values("baseline")) == {"triple_lock", ref}
    years = [year for year in cfg.outputs.report_years if f"net_{year}_bn" in table.columns]
    assert years
    for baseline in ("triple_lock", ref):
        assert table.loc[(baseline, baseline), "avg_net_bn"] == pytest.approx(0)
        assert table.loc[(baseline, baseline), "paths_with_saving_pct"] == 0
        yearly = result.tables[f"savings_vs_{baseline}"].set_index(["rule", "uprating_year"])
        for rule in summary.index:
            row = table.loc[(baseline, rule)]
            assert row["avg_net_bn"] == pytest.approx(
                summary.loc[rule, f"saving_vs_{baseline}_avg_net_bn"]
            )
            assert row["avg_gross_bn"] == pytest.approx(
                summary.loc[rule, f"saving_vs_{baseline}_avg_bn"]
            )
            assert row["avg_net_p10_bn"] <= row["avg_net_p90_bn"]
            for year in years:
                assert row[f"net_{year}_bn"] == pytest.approx(
                    yearly.loc[(rule, year), "mean_bn"] * net
                )
    assert table.loc[("triple_lock", ref), "paths_with_saving_pct"] == 100


def test_savings_table_scales_by_projected_pensioner_numbers(
    cfg: Config, observed_inputs: pd.DataFrame, official: pd.DataFrame
) -> None:
    result = run_simulation(cfg, inputs=observed_inputs, official=official, load_obr=False)
    caseload = result.tables["caseload"].set_index("uprating_year")
    assert caseload.index[0] == cfg.model.reform_start_year
    assert (caseload["factor"] > 1).all()
    table = result.tables["savings_table"].set_index(["baseline", "rule"])
    row = table.loc[("triple_lock", "proposal")]
    # Pensioner numbers grow, so scaling raises the saving but by less than the largest factor.
    assert row["avg_net_bn"] < row["avg_net_caseload_bn"]
    assert row["avg_net_caseload_bn"] < row["avg_net_bn"] * caseload["factor"].max()


def test_savings_table_caseload_of_one_changes_nothing() -> None:
    years = np.arange(2026, 2032)
    window = Window(years, base_idx=0, first_projection_idx=1, reform_idx=2)
    rng = np.random.default_rng(0)
    cpi = rng.normal(0.02, 0.01, (50, len(years)))
    earnings = rng.normal(0.035, 0.015, (50, len(years)))
    runs = {
        name: run_rule(name, cpi, earnings, RuleParams(), reform_idx=2)
        for name in ("triple_lock", "anchored_triple_lock", "smoothed_earnings_link")
    }
    kwargs = dict(baselines=["triple_lock"], spend_bn=100.0, report_years=[2030])
    ones = savings_table(runs, window, caseload=np.ones(len(years)), **kwargs)
    twos = savings_table(runs, window, caseload=np.full(len(years), 2.0), **kwargs)
    np.testing.assert_allclose(ones["avg_net_caseload_bn"], ones["avg_net_bn"])
    np.testing.assert_allclose(twos["avg_net_caseload_bn"], 2 * ones["avg_net_bn"])
    with pytest.raises(ValueError, match="one factor per year"):
        savings_table(runs, window, caseload=np.ones(3), **kwargs)
    with pytest.raises(ValueError, match="cover every year"):
        savings_table(runs, window, caseload=np.full(len(years), np.nan), **kwargs)


def test_savings_markdown_has_both_baselines(
    cfg: Config, observed_inputs: pd.DataFrame, official: pd.DataFrame
) -> None:
    result = run_simulation(cfg, inputs=observed_inputs, official=official, load_obr=False)
    text = savings_markdown(
        result.tables["savings_table"],
        reference_rule=cfg.outputs.reference_rule,
        period=(2030, 2060),
        n_sims=cfg.model.n_sims,
        income_tax_offset=cfg.costing.income_tax_offset,
    )
    first, second = text.split("## (b)")
    assert "## (a) Against the current triple lock" in first
    assert "government's 2030 reform" in second
    assert "| Government's 2030 reform |" in first
    assert "| Government's 2030 reform |" not in second
    assert "| Triple lock (current) |" in second
    assert "| Proposal |" in first and "| Proposal |" in second
    assert "2035-36" in text and "2030-31 to 2060-61" in text
    assert "| Average, projected pensioner numbers |" in text
    assert "—" not in text
    assert "-0.0" not in text


def test_cushioned_link_never_cuts_more_than_the_cap(
    cfg: Config, observed_inputs: pd.DataFrame, official: pd.DataFrame
) -> None:
    result = run_simulation(cfg, inputs=observed_inputs, official=official, load_obr=False)
    timeline = result.timeline
    post = slice(timeline.reform_idx, len(timeline.years))
    cushioned = run_rule(
        "cushioned_earnings_link",
        timeline.cpi,
        timeline.earnings,
        rule_params(cfg),
        history_uprating=timeline.history_uprating,
        reform_idx=timeline.reform_idx,
    )
    uprating = cushioned.uprating[:, post]
    cpi = timeline.cpi[:, post]
    assert (uprating >= cpi - cfg.rules.real_cut_cap - 1e-12).all()
    highest_input = np.maximum(np.maximum(cpi, timeline.earnings[:, post]), cfg.rules.floor)
    assert (uprating <= highest_input + 1e-12).all()


def test_proposal_keeps_state_pension_above_guarantee(
    cfg: Config, observed_inputs: pd.DataFrame, official: pd.DataFrame
) -> None:
    result = run_simulation(cfg, inputs=observed_inputs, official=official, load_obr=False)
    summary = result.tables["summary"].set_index("rule")
    assert "proposal" in summary.index
    pc = result.tables["pension_credit"].set_index("statistic")["value"]
    assert pc["path_years_guarantee_above_full_new_state_pension_pct"] == 0
    assert pc["path_years_above_without_floor_pct"] > 0
    timeline = result.timeline
    post = slice(timeline.reform_idx, len(timeline.years))
    proposal = result.runs["proposal"]
    unfloored = result.runs["anchored_earnings_link"]
    assert (proposal.pension >= unfloored.pension * (1 - 1e-12)).all()
    # The floor limits any real-terms fall to the guarantee's headroom below the State Pension.
    headroom = (
        1 - cfg.pension_credit.guarantee_weekly / cfg.pension_credit.full_new_state_pension_weekly
    )
    cpi = timeline.cpi[:, post]
    assert (proposal.uprating[:, post] >= cpi - headroom * (1 + cpi) - 1e-9).all()


def test_simulation_is_reproducible(
    cfg: Config, observed_inputs: pd.DataFrame, official: pd.DataFrame
) -> None:
    first = run_simulation(cfg, inputs=observed_inputs, official=official, load_obr=False)
    second = run_simulation(cfg, inputs=observed_inputs, official=official, load_obr=False)
    pd.testing.assert_frame_equal(first.tables["summary"], second.tables["summary"])


def test_simulation_uses_obr_forecasts_and_errors(
    cfg: Config,
    observed_inputs: pd.DataFrame,
    official: pd.DataFrame,
    synthetic_vintages: pd.DataFrame,
) -> None:
    obr_inputs = ObrInputs(
        vintages=synthetic_vintages, outturns=None, efo_path=None, efo_label=None
    )
    result = run_simulation(cfg, inputs=observed_inputs, official=official, obr_inputs=obr_inputs)
    assert result.calibration.source == "obr_forecast_errors"
    assert all(scale > 0 for scale in result.calibration.scales.values())
    latest = synthetic_vintages[synthetic_vintages["vintage_label"] == "November 2026"]
    expected = latest[(latest["variable"] == "cpi") & (latest["period_start"] == 2027)][
        "value"
    ].item()
    assert result.central.loc[2028, "cpi"] == pytest.approx(expected / 100)
    assert "obr_forecast_errors" in result.tables
    assert result.metadata["obr"]["latest_vintage"] == "November 2026"


def test_simulation_prefers_the_efo_path(
    cfg: Config,
    observed_inputs: pd.DataFrame,
    official: pd.DataFrame,
    synthetic_vintages: pd.DataFrame,
) -> None:
    efo = pd.DataFrame(
        {"cpi": [0.031, 0.022], "earnings": [0.035, 0.03]},
        index=pd.Index([2028, 2029], name="uprating_year"),
    )
    obr_inputs = ObrInputs(
        vintages=synthetic_vintages, outturns=None, efo_path=efo, efo_label="Test EFO"
    )
    result = run_simulation(cfg, inputs=observed_inputs, official=official, obr_inputs=obr_inputs)
    assert result.central.loc[2028, "cpi"] == pytest.approx(0.031)
    assert result.central.loc[2029, "earnings"] == pytest.approx(0.03)
    assert result.central.loc[2029 + cfg.obr.fade_years, "earnings"] == pytest.approx(
        cfg.long_run.earnings
    )
    assert result.central_source.startswith("OBR Test EFO")

    named = replace(cfg, obr=replace(cfg.obr, central_vintage="March 2026"))
    result = run_simulation(named, inputs=observed_inputs, official=official, obr_inputs=obr_inputs)
    assert result.central_source.startswith("OBR March 2026 forecast")


def test_reform_must_follow_the_data(
    cfg: Config, observed_inputs: pd.DataFrame, official: pd.DataFrame
) -> None:
    early = replace(cfg, model=replace(cfg.model, reform_start_year=2027))
    with pytest.raises(ValueError, match="already set"):
        run_simulation(early, inputs=observed_inputs, official=official, load_obr=False)


def test_first_unknown_uprating_year() -> None:
    assert first_unknown_uprating_year(pd.Timestamp(2025, 11, 26)) == 2027
    assert first_unknown_uprating_year(pd.Timestamp(2026, 3, 3)) == 2027
    assert first_unknown_uprating_year(pd.Timestamp(2025, 10, 14)) == 2026


def test_backtest_on_synthetic_vintages(
    cfg: Config,
    observed_inputs: pd.DataFrame,
    official: pd.DataFrame,
    synthetic_vintages: pd.DataFrame,
) -> None:
    result = run_backtest(
        cfg,
        inputs=observed_inputs,
        official=official,
        vintages=synthetic_vintages,
        full_model=fit_var1(observed_inputs),
        scales={"cpi": 1.0, "earnings": 1.0},
        long_run=np.array([0.02, 0.037]),
    )
    assert set(result.summary["rule"]) == set(cfg.backtest.rules)
    assert result.detail["percentile_of_realised"].between(0, 1).all()
    assert (result.detail["start_year"] > official.index.min()).all()
    assert (result.detail["end_year"] <= observed_inputs.index.max()).all()


def test_floor_sets_rise_by_rule() -> None:
    years = np.arange(2026, 2046)
    window = Window(years, base_idx=0, first_projection_idx=1, reform_idx=4)
    weak = (np.full((1, len(years)), 0.01), np.full((1, len(years)), 0.015))
    strong = (np.full((1, len(years)), 0.02), np.full((1, len(years)), 0.04))
    kwargs = dict(floor=0.025, lookback_window=10)

    def sets(rule: str, inputs: tuple[np.ndarray, np.ndarray]) -> np.ndarray | None:
        run = run_rule(rule, *inputs, RuleParams(), reform_idx=4)
        return floor_sets_rise(run, window, **kwargs)

    assert sets("anchored_triple_lock", weak).all()
    assert not sets("anchored_triple_lock", strong).any()
    assert sets("cbp_lookback", weak)[:, -1].all()
    assert not sets("cbp_lookback", strong).any()
    assert sets("cbp_lookback_no_floor", weak) is None
    assert sets("smoothed_earnings_link", weak) is None


def test_summary_reports_how_rises_behave(
    cfg: Config, observed_inputs: pd.DataFrame, official: pd.DataFrame
) -> None:
    result = run_simulation(cfg, inputs=observed_inputs, official=official, load_obr=False)
    summary = result.tables["summary"].set_index("rule")
    assert summary.loc["triple_lock", "rise_above_triple_lock_pct"] == 0
    assert 0 < summary.loc["anchored_triple_lock", "floor_sets_rise_pct"] <= 100
    assert np.isnan(summary.loc["smoothed_earnings_link", "floor_sets_rise_pct"])
    assert (summary["mean_abs_change_pp"] >= 0).all()
    if "cbp_lookback_no_floor" in summary.index:
        ref = cfg.outputs.reference_rule
        floor_cost = (
            summary.loc["cbp_lookback_no_floor", f"saving_vs_{ref}_avg_net_bn"]
            - summary.loc["cbp_lookback", f"saving_vs_{ref}_avg_net_bn"]
        )
        assert floor_cost > 0
