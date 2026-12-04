"""Robustness checks behind robustness-checks.md.

1. Historical back-cast: each rule applied to the actual uprating inputs from April 2012.
2. Sensitivity of the headline claims to the process model, shock size and pay growth.
3. Means-tested benefit offsets: a rough estimate from DWP statistics.
4. CBP's own calculator against the model on the calculator's basis.
5. The Pension Credit guarantee rule, including its statutory annual earnings link.
6. The look-back ratchet: pension relative to earnings against its value ten upratings earlier.

Run from the repository root: uv run python review/robustness/robustness_checks.py
Needs the ONS series and OBR workbooks (see data/README.md). Takes a few minutes.
"""

import dataclasses as dc
from pathlib import Path

import numpy as np
import pandas as pd

import pensionsim.simulation as sim
from pensionsim.config import Config, load_config
from pensionsim.data import obr
from pensionsim.history import load_caseload_factors
from pensionsim.metrics import Window, relative_ratio
from pensionsim.rules import run_rule

REPO = Path(__file__).resolve().parents[2]
REF = "saving_vs_anchored_triple_lock_avg_net_bn"
TL = "saving_vs_triple_lock_avg_net_bn"

# CBP's calculator, https://triple-lock.britishprogress.org/solutions, read on 4 December 2026
# with its defaults (alternatives from April 2030, 10-year window): mean nominal savings
# against the triple lock before income tax, GBP bn. "RF Smoothed Triple Lock" is the
# calculator's label for the government's plan; "RF Smoothed Earnings Link" is that plan
# without the 2.5% floor (smoothed_earnings_link here).
CALCULATOR = {
    "cbp_lookback": {2039: 19.8, 2044: 36.4, 2049: 60.8, "2030-49": 502.1},
    "anchored_triple_lock": {2039: 14.9, 2044: 32.7, 2049: 60.1, "2030-49": 423.9},
    "smoothed_earnings_link": {2039: 18.9, 2044: 39.9, 2049: 71.7, "2030-49": 521.4},
}

# Means-tested offsets. DWP benefit statistics: 13.31m State Pension recipients (March 2026);
# 1.39m Pension Credit recipients (August 2025), of whom 86% receive Guarantee Credit and 14%
# Savings Credit only (February 2023 split); about 1.1m pension-age Housing Benefit
# recipients (May 2023). Assumptions, not DWP figures: Guarantee Credit recipients receive
# 85% of the average flat-rate State Pension; 45% of pension-age Housing Benefit recipients
# are not on Guarantee Credit (taper 65%); 0.6m pensioners get Council Tax Reduction without
# Guarantee Credit (taper 20%); Savings Credit-only recipients lose 40% of any rise.
OFFSET_INPUTS = {
    "state_pension_recipients_m": 13.31,
    "pension_credit_recipients_m": 1.39,
    "guarantee_credit_share": 0.86,
    "gc_relative_state_pension": 0.85,
    "pension_age_housing_benefit_m": 1.1,
    "hb_not_on_gc_share": 0.45,
    "hb_taper": 0.65,
    "ctr_not_on_gc_m": 0.6,
    "ctr_taper": 0.20,
    "savings_credit_taper": 0.40,
    "pension_credit_spend_bn": 6.5,
}


def base_config() -> Config:
    cfg = load_config(REPO / "config" / "default.toml", root=REPO)
    return dc.replace(cfg, outputs=dc.replace(cfg.outputs, plots=False))


def backcast(res: sim.SimulationResult, cfg: Config) -> pd.DataFrame:
    """Each rule on the actual uprating inputs, with reforms from April 2012."""
    tl = res.timeline
    n = len(tl.history_uprating)
    years = tl.years[:n]
    cpi, earnings = tl.cpi[:1, :n], tl.earnings[:1, :n]
    start = int(np.where(years == 2012)[0][0])
    params = sim.rule_params(cfg)
    out = pd.DataFrame(
        {"cpi": cpi[0], "earnings": earnings[0], "official": tl.history_uprating}, index=years
    )
    for rule in ("triple_lock", "cbp_lookback", "anchored_triple_lock", "smoothed_earnings_link"):
        out[rule] = run_rule(rule, cpi, earnings, params, reform_idx=start).uprating[0]
    return out.loc[2012:]


def claims(res: sim.SimulationResult) -> dict[str, float]:
    s = res.tables["summary"].set_index("rule")
    tl = res.timeline
    r0 = tl.reform_idx
    uprating = res.runs["cbp_lookback_no_floor"].uprating
    spike = np.zeros_like(uprating, dtype=bool)
    spike[:, r0:] = (tl.cpi[:, r0:] - tl.earnings[:, r0:] > 0.02) & (
        np.abs(uprating[:, r0:] - tl.cpi[:, r0:]) < 1e-12
    )
    later = np.zeros_like(spike)
    later[:, 10:] = spike[:, :-10]
    excess = uprating - np.maximum(tl.cpi, tl.earnings)

    def width(rule: str) -> float:
        return s.loc[rule, "ratio_change_end_p90_pct"] - s.loc[rule, "ratio_change_end_p10_pct"]

    return {
        "Reform's floor sets the rise, % of years": s.loc[
            "anchored_triple_lock", "floor_sets_rise_pct"
        ],
        "Floor's cost, GBP bn": s.loc["smoothed_earnings_link", REF],
        "CBP floor's cost, GBP bn": s.loc["cbp_lookback_no_floor", REF]
        - s.loc["cbp_lookback", REF],
        "CBP above triple lock, % of years": s.loc["cbp_lookback", "rise_above_triple_lock_pct"],
        "Jump 10 years after a spike, % of cases": 100 * float(np.mean(excess[later] > 0.02)),
        "Proposal vs reform, GBP bn": s.loc["proposal", REF],
        "CBP vs reform, GBP bn": s.loc["cbp_lookback", REF],
        "Proposal / CBP": s.loc["proposal", REF] / s.loc["cbp_lookback", REF],
        "Proposal vs triple lock, GBP bn": s.loc["proposal", TL],
        "CBP vs triple lock, GBP bn": s.loc["cbp_lookback", TL],
        "2060 range, proposal / reform": width("proposal") / width("anchored_triple_lock"),
    }


def sensitivities(cfg: Config, oi: obr.ObrInputs) -> pd.DataFrame:
    rows = {"Central": claims(sim.run_simulation(cfg, obr_inputs=oi))}
    ar1 = dc.replace(cfg, model=dc.replace(cfg.model, wage_feedback=False))
    rows["CBP's process model (independent AR(1))"] = claims(sim.run_simulation(ar1, obr_inputs=oi))
    original = sim.calibrate
    for factor in (0.5, 1.5):

        def scaled(c, model, o, factor=factor):
            cal, errors = original(c, model, o)
            return dc.replace(cal, cov=cal.cov * factor**2), errors

        sim.calibrate = scaled
        try:
            rows[f"Shocks x{factor}"] = claims(sim.run_simulation(cfg, obr_inputs=oi))
        finally:
            sim.calibrate = original
    for growth in (0.030, 0.045):
        lr = dc.replace(cfg, long_run=dc.replace(cfg.long_run, earnings=growth))
        rows[f"Long-run pay growth {growth:.1%}"] = claims(sim.run_simulation(lr, obr_inputs=oi))
    efo = oi.efo_path.copy()
    efo.loc[efo.index >= 2028, "earnings"] += 0.0034
    awe = dc.replace(
        cfg, long_run=dc.replace(cfg.long_run, earnings=cfg.long_run.earnings + 0.0034)
    )
    rows["AWE 0.34 points above the OBR path"] = claims(
        sim.run_simulation(awe, obr_inputs=dc.replace(oi, efo_path=efo))
    )
    return pd.DataFrame(rows)


def offsets() -> dict[str, float]:
    """Share of a flat-rate State Pension saving returned through means-tested benefits."""
    x = OFFSET_INPUTS
    n = x["state_pension_recipients_m"]
    gc = (
        x["pension_credit_recipients_m"]
        * x["guarantee_credit_share"]
        / n
        * x["gc_relative_state_pension"]
    )
    sc = (
        x["pension_credit_recipients_m"]
        * (1 - x["guarantee_credit_share"])
        / n
        * x["savings_credit_taper"]
    )
    hb = x["pension_age_housing_benefit_m"] * x["hb_not_on_gc_share"] / n * x["hb_taper"]
    ctr = x["ctr_not_on_gc_m"] / n * x["ctr_taper"]
    return {
        "Guarantee Credit": gc,
        "Savings Credit": sc,
        "Housing Benefit": hb,
        "Council Tax Reduction": ctr,
        "Total if the guarantee keeps its own path": gc + sc + hb + ctr,
        "Extra saving if the guarantee moves with the State Pension": x["pension_credit_spend_bn"]
        / (130.9),
    }


def calculator_comparison(res: sim.SimulationResult, cfg: Config) -> pd.DataFrame:
    """The model on the calculator's basis: cash terms, projected pensioners, before tax."""
    tl = res.timeline
    y0 = int(tl.years[0])
    base = cfg.costing.base_year - y0
    window = Window(tl.years, base, tl.first_projection_idx, tl.reform_idx)
    spend = cfg.costing.state_pension_spend_bn * cfg.costing.flat_rate_share
    caseload = load_caseload_factors(
        cfg.costing.pensioner_projection_file, tl.years, cfg.costing.base_year
    )["factor"].to_numpy()
    earnings = res.runs["triple_lock"].earnings_index[:, 1:]
    triple = relative_ratio(res.runs["triple_lock"], window)
    rows = []
    for rule, figures in CALCULATOR.items():
        cash = spend * (triple - relative_ratio(res.runs[rule], window))
        cash = cash * earnings / earnings[:, [base]] * caseload
        model = {y: cash[:, y - y0].mean() for y in (2039, 2044, 2049)}
        model["2030-49"] = cash[:, 2030 - y0 : 2049 - y0 + 1].sum(axis=1).mean()
        for key, value in figures.items():
            rows.append({"rule": rule, "year": key, "model": model[key], "calculator": value})
    return pd.DataFrame(rows)


def guarantee_rules(cfg: Config, oi: obr.ObrInputs) -> pd.DataFrame:
    rows = {}
    for rule in ("smoothed_earnings_link", "earnings_link", "double_lock"):
        c = dc.replace(cfg, pension_credit=dc.replace(cfg.pension_credit, guarantee_rule=rule))
        res = sim.run_simulation(c, obr_inputs=oi)
        s = res.tables["summary"].set_index("rule")
        rows[rule] = {
            "Proposal vs reform, GBP bn": s.loc["proposal", REF],
            "Proposal vs triple lock, GBP bn": s.loc["proposal", TL],
            "Years with a real-terms cut, %": s.loc["proposal", "real_terms_cut_years_pct"],
            "2060 range, points": s.loc["proposal", "ratio_change_end_p90_pct"]
            - s.loc["proposal", "ratio_change_end_p10_pct"],
        }
    return pd.DataFrame(rows).T


def ratchet(res: sim.SimulationResult) -> pd.Series:
    r0 = res.timeline.reform_idx
    n = len(res.timeline.years)
    out = {}
    for rule in ("cbp_lookback", "cbp_lookback_no_floor", "anchored_triple_lock", "proposal"):
        ratio = res.runs[rule].ratio
        change = ratio[:, r0:] / ratio[:, r0 - 10 : n - 10] - 1
        out[rule] = 100 * float(np.mean(change < -1e-12))
    return pd.Series(out, name="% of years below the level ten upratings earlier")


def main() -> None:
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 20)
    cfg = base_config()
    oi = obr.load_obr_inputs(cfg.obr)
    central = sim.run_simulation(cfg, obr_inputs=oi)

    bc = backcast(central, cfg)
    above = bc["cbp_lookback"] > bc["triple_lock"] + 1e-9
    print("1. Back-cast, upratings % (reforms from April 2012):")
    print((bc * 100).round(1).to_string())
    print(f"   CBP look-back above the triple lock: {int(above.sum())} of {len(bc)} years\n")

    print("2. Sensitivity of the claims:")
    print(sensitivities(cfg, oi).round(2).to_string(), "\n")

    print("3. Means-tested offsets, share of each GBP of State Pension saving:")
    for key, value in offsets().items():
        print(f"   {key}: {value:.1%}")

    print("\n4. CBP's calculator against the model (cash, projected pensioners, before tax):")
    print(calculator_comparison(central, cfg).round(1).to_string(index=False), "\n")

    print("5. Guarantee rule under the proposal:")
    print(guarantee_rules(cfg, oi).round(2).to_string(), "\n")

    print("6. Ratchet check:")
    print(ratchet(central).round(1).to_string())


if __name__ == "__main__":
    main()
