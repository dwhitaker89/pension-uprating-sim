"""Summary statistics for simulated uprating rules.

All ratios are the pension relative to average earnings, indexed to 1 in the costing base
year. Savings hold the number of pensioners fixed and are in base-year earnings terms, so
GBP 1bn means the same share of national pay in every year.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd

from pensionsim.rules import (
    ANNUAL_FLOOR_RULES,
    DESCRIPTIONS,
    LOOKBACK_FLOOR_RULES,
    RuleRun,
    lookback_terms,
)

PERCENTILES = (10, 50, 90)


TIE_TOLERANCE = 1e-9


@dataclass(frozen=True)
class Window:
    """Indices that the statistics refer to."""

    years: np.ndarray
    base_idx: int
    first_projection_idx: int
    reform_idx: int

    def index_of(self, year: int) -> int | None:
        matches = np.flatnonzero(self.years == year)
        return int(matches[0]) if matches.size else None


def relative_ratio(run: RuleRun, window: Window) -> np.ndarray:
    """Pension-to-earnings ratio relative to the base year, shape (n_paths, n_years)."""
    ratio = run.ratio
    return ratio / ratio[:, [window.base_idx]]


def ratio_percentiles(runs: dict[str, RuleRun], window: Window) -> pd.DataFrame:
    """Mean and percentiles of the relative ratio for each rule and projection year."""
    rows = []
    for name, run in runs.items():
        relative = relative_ratio(run, window)
        for t in range(window.first_projection_idx, len(window.years)):
            column = relative[:, t]
            rows.append(
                {
                    "rule": name,
                    "uprating_year": int(window.years[t]),
                    "mean": float(column.mean()),
                    **{f"p{q}": float(np.percentile(column, q)) for q in PERCENTILES},
                }
            )
    return pd.DataFrame(rows)


def uprating_by_year(
    runs: dict[str, RuleRun],
    window: Window,
    *,
    cpi: np.ndarray,
    earnings: np.ndarray,
    floor: float,
) -> pd.DataFrame:
    """Mean and spread of each year's uprating, and its excess over the triple lock inputs."""
    highest_input = np.maximum(np.maximum(cpi, earnings), floor)
    rows = []
    for name, run in runs.items():
        for t in range(window.first_projection_idx, len(window.years)):
            uprating = run.uprating[:, t]
            excess = uprating - highest_input[:, t]
            rows.append(
                {
                    "rule": name,
                    "uprating_year": int(window.years[t]),
                    "mean_pct": 100 * float(uprating.mean()),
                    "p10_pct": 100 * float(np.percentile(uprating, 10)),
                    "p90_pct": 100 * float(np.percentile(uprating, 90)),
                    "mean_excess_over_inputs_pp": 100 * float(excess.mean()),
                    "paths_excess_over_2pp_pct": 100 * float((excess > 0.02).mean()),
                }
            )
    return pd.DataFrame(rows)


def savings_by_year(
    runs: dict[str, RuleRun], window: Window, *, baseline: str, spend_bn: float
) -> pd.DataFrame:
    """Savings against the baseline rule (GBP bn, base-year earnings terms) by year."""
    base = relative_ratio(runs[baseline], window)
    rows = []
    for name, run in runs.items():
        saving = spend_bn * (base - relative_ratio(run, window))
        for t in range(window.reform_idx, len(window.years)):
            column = saving[:, t]
            rows.append(
                {
                    "rule": name,
                    "uprating_year": int(window.years[t]),
                    "mean_bn": float(column.mean()),
                    **{f"p{q}_bn": float(np.percentile(column, q)) for q in PERCENTILES},
                }
            )
    return pd.DataFrame(rows)


def floor_sets_rise(
    run: RuleRun, window: Window, *, floor: float, lookback_window: int
) -> np.ndarray | None:
    """Where the 2.5% minimum alone sets the rise, for each path and year from the reform.

    For an annual floor that is a rise exactly equal to the floor. For CBP's look-back it is
    a rise equal to the catch-up to ``floor`` a year over the window, when that catch-up is
    above the catch-up to earnings. Returns None for rules without a 2.5% minimum.
    """
    post = range(window.reform_idx, len(window.years))
    if run.rule in ANNUAL_FLOOR_RULES:
        return np.abs(run.uprating[:, window.reform_idx :] - floor) < TIE_TOLERANCE
    if run.rule in LOOKBACK_FLOOR_RULES:
        columns = []
        for t in post:
            to_earnings, to_floor = lookback_terms(
                run, t, window_years=lookback_window, floor=floor
            )
            columns.append(
                (to_floor > to_earnings) & (np.abs(run.uprating[:, t] - to_floor) < TIE_TOLERANCE)
            )
        return np.column_stack(columns)
    return None


def _spread(prefix: str, values: np.ndarray) -> dict[str, float]:
    """Mean and 10th and 90th percentiles of ``values`` across paths."""
    return {
        f"{prefix}_bn": float(values.mean()),
        f"{prefix}_p10_bn": float(np.percentile(values, 10)),
        f"{prefix}_p90_bn": float(np.percentile(values, 90)),
    }


def savings_table(
    runs: dict[str, RuleRun],
    window: Window,
    *,
    baselines: Sequence[str],
    spend_bn: float,
    report_years: Sequence[int],
    net_factor: float = 1.0,
    caseload: np.ndarray | None = None,
) -> pd.DataFrame:
    """Savings of every rule against each baseline, with their spread across paths.

    One row per baseline and rule. The ``avg_net`` columns average each path's savings over
    the years from the reform start, then give the mean and the 10th and 90th percentiles of
    those path averages. The ``net_<year>`` columns do the same for single report years.
    Net figures are gross savings times ``net_factor``; ``avg_gross_bn`` is the gross mean.
    ``paths_with_saving_pct`` is the share of paths whose average saving is positive.

    With ``caseload`` (one factor per year, relative to the base year), the
    ``avg_net_caseload`` columns repeat the average with each year's saving scaled by the
    number of pensioners. All other columns hold pensioner numbers fixed.
    """
    post = slice(window.reform_idx, len(window.years))
    if caseload is not None:
        caseload = np.asarray(caseload, dtype=float)
        if caseload.shape != (len(window.years),):
            raise ValueError("caseload must have one factor per year")
        if np.isnan(caseload[post]).any():
            raise ValueError("caseload must cover every year from the reform start")
    year_idx = {
        year: t
        for year in report_years
        if (t := window.index_of(year)) is not None and t >= window.reform_idx
    }
    rows = []
    for baseline in baselines:
        base = relative_ratio(runs[baseline], window)
        for name, run in runs.items():
            gross = spend_bn * (base - relative_ratio(run, window))
            path_avg = gross[:, post].mean(axis=1)
            row: dict[str, object] = {
                "baseline": baseline,
                "rule": name,
                "description": DESCRIPTIONS.get(name, name),
                **_spread("avg_net", path_avg * net_factor),
                "avg_gross_bn": float(path_avg.mean()),
            }
            if caseload is not None:
                scaled = (gross[:, post] * caseload[post]).mean(axis=1)
                row.update(_spread("avg_net_caseload", scaled * net_factor))
            for year, t in year_idx.items():
                row.update(_spread(f"net_{year}", gross[:, t] * net_factor))
            row["paths_with_saving_pct"] = 100 * float((path_avg > TIE_TOLERANCE).mean())
            rows.append(row)
    return pd.DataFrame(rows)


def summary_table(
    runs: dict[str, RuleRun],
    window: Window,
    *,
    cpi: np.ndarray,
    earnings: np.ndarray,
    spend_bn: float,
    reference_rule: str,
    report_years: Sequence[int],
    jump_threshold: float,
    floor: float,
    net_factor: float = 1.0,
    lookback_window: int = 10,
) -> pd.DataFrame:
    """One row per rule with level, cost and behaviour statistics after the reform starts.

    Savings are in GBP bn in base-year earnings terms, against the triple lock and against
    ``reference_rule``. Gross savings are multiplied by ``net_factor`` to give savings net
    of the income tax the State Pension would have paid back.

    A catch-up jump is a year in which the uprating exceeds CPI, earnings growth and the
    floor by at least ``jump_threshold``: something no single-year triple lock input
    explains.

    Behaviour of the rises, all over the years from the reform start:
    ``floor_sets_rise_pct`` is the share of years in which the 2.5% minimum alone sets the
    rise (blank for rules without one); ``mean_abs_change_pp`` is the average change in the
    rise from one year to the next; ``rise_above_triple_lock_pct`` is the share of years in
    which the rise exceeds what the triple lock would give on the same inputs.
    """
    post = slice(window.reform_idx, len(window.years))
    triple = runs["triple_lock"].ratio
    reference = runs[reference_rule].ratio
    triple_relative = relative_ratio(runs["triple_lock"], window)
    reference_relative = relative_ratio(runs[reference_rule], window)
    highest_input = np.maximum(np.maximum(cpi, earnings), floor)[:, post]
    rows = []
    for name, run in runs.items():
        relative = relative_ratio(run, window)
        uprating = run.uprating[:, post]
        row: dict[str, object] = {
            "rule": name,
            "description": DESCRIPTIONS.get(name, name),
            "ratio_change_end_mean_pct": 100 * float(relative[:, -1].mean() - 1),
            "ratio_change_end_p10_pct": 100 * float(np.percentile(relative[:, -1], 10) - 1),
            "ratio_change_end_p90_pct": 100 * float(np.percentile(relative[:, -1], 90) - 1),
            "ratio_change_avg_pct": 100 * float(relative[:, post].mean() - 1),
            "cost_vs_triple_lock_avg_pct": 100
            * float((run.ratio[:, post] / triple[:, post]).mean() - 1),
            f"cost_vs_{reference_rule}_avg_pct": 100
            * float((run.ratio[:, post] / reference[:, post]).mean() - 1),
        }
        for label, base in (("triple_lock", triple_relative), (reference_rule, reference_relative)):
            gross = spend_bn * float((base[:, post] - relative[:, post]).mean())
            row[f"saving_vs_{label}_avg_bn"] = gross
            row[f"saving_vs_{label}_avg_net_bn"] = gross * net_factor
        for year in report_years:
            t = window.index_of(year)
            if t is not None and t >= window.reform_idx:
                for label, base in (
                    ("triple_lock", triple_relative),
                    (reference_rule, reference_relative),
                ):
                    row[f"saving_vs_{label}_{year}_bn"] = spend_bn * float(
                        (base[:, t] - relative[:, t]).mean()
                    )
        row["paths_with_catch_up_jump_pct"] = 100 * float(
            (uprating > highest_input + jump_threshold).any(axis=1).mean()
        )
        # Comparable with the OBR's long-run triple lock assumption of earnings plus 0.6pp.
        row["uprating_minus_earnings_avg_pp"] = 100 * float((uprating - earnings[:, post]).mean())
        row["uprating_sd_pp"] = 100 * float(uprating.std(axis=1).mean())
        sets = floor_sets_rise(run, window, floor=floor, lookback_window=lookback_window)
        row["floor_sets_rise_pct"] = np.nan if sets is None else 100 * float(sets.mean())
        row["mean_abs_change_pp"] = 100 * float(np.abs(np.diff(uprating, axis=1)).mean())
        row["rise_above_triple_lock_pct"] = 100 * float(
            (uprating > highest_input + TIE_TOLERANCE).mean()
        )
        row["real_terms_cut_years_pct"] = 100 * float((uprating < cpi[:, post] - 1e-12).mean())
        rows.append(row)
    return pd.DataFrame(rows)


def pension_credit_table(
    *,
    guarantee: RuleRun,
    state_pension: RuleRun,
    earnings_linked_guarantee: RuleRun,
    triple_lock: RuleRun,
    window: Window,
    starting_ratio: float,
    spend_bn: float | None,
    state_pension_without_floor: RuleRun | None = None,
) -> pd.DataFrame:
    """Statistics for the Pension Credit guarantee under the proposal.

    Args:
        guarantee: Guarantee uprated by the proposal's guarantee rule.
        state_pension: State Pension uprated by the proposal's State Pension rule.
        earnings_linked_guarantee: Guarantee uprated by earnings alone, the cheapest option.
        triple_lock: Guarantee matched to the triple lock, as in recent practice.
        window: Year indices.
        starting_ratio: Guarantee divided by the full new State Pension in the base year.
        spend_bn: Pension Credit spending in the base year, or None.
        state_pension_without_floor: The State Pension rule before any floor at the
            guarantee, to show how often the guarantee would overtake it without one.

    Returns:
        A two-column table of statistics.
    """
    post = slice(window.reform_idx, len(window.years))

    def level(run: RuleRun) -> np.ndarray:
        after = run.pension[:, 1:]
        return after / after[:, [window.base_idx]]

    guarantee_level = level(guarantee)
    to_state_pension = starting_ratio * guarantee_level / level(state_pension)
    # A tolerance, so years in which a floor holds the two exactly level do not count.
    above = to_state_pension[:, post] > 1.0 + TIE_TOLERANCE
    vs_earnings = (guarantee_level[:, post] / level(earnings_linked_guarantee)[:, post]).mean() - 1
    vs_triple = (guarantee_level[:, post] / level(triple_lock)[:, post]).mean() - 1
    rows = [
        ("guarantee_to_full_new_state_pension_base", starting_ratio),
        ("guarantee_to_full_new_state_pension_end_mean", float(to_state_pension[:, -1].mean())),
        ("path_years_guarantee_above_full_new_state_pension_pct", 100 * float(above.mean())),
        ("paths_ever_above_full_new_state_pension_pct", 100 * float(above.any(axis=1).mean())),
        ("guarantee_cost_vs_earnings_link_avg_pct", 100 * float(vs_earnings)),
        ("guarantee_cost_vs_triple_lock_avg_pct", 100 * float(vs_triple)),
    ]
    if state_pension_without_floor is not None:
        unfloored = starting_ratio * guarantee_level / level(state_pension_without_floor)
        above_unfloored = unfloored[:, post] > 1.0 + TIE_TOLERANCE
        rows.append(("path_years_above_without_floor_pct", 100 * float(above_unfloored.mean())))
        rows.append(
            ("paths_ever_above_without_floor_pct", 100 * float(above_unfloored.any(axis=1).mean()))
        )
    if spend_bn is not None:
        rows.append(("guarantee_cost_vs_earnings_link_avg_bn", spend_bn * float(vs_earnings)))
        rows.append(("guarantee_cost_vs_triple_lock_avg_bn", spend_bn * float(vs_triple)))
    return pd.DataFrame(rows, columns=["statistic", "value"])
