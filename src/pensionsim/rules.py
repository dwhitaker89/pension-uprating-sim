"""State Pension uprating rules, vectorised across simulated paths.

Timing convention: index ``t`` is an uprating year (April). ``cpi[:, t]`` and
``earnings[:, t]`` are the inputs that set that uprating: CPI inflation in the previous
September and average earnings growth in the previous May to July, as decimals.
``pension[:, t]`` is the pension level before uprating ``t`` and ``pension[:, t + 1]`` the
level after it. The earnings index follows the same convention, so
``earnings_index[:, t + 1] / earnings_index[:, t] == 1 + earnings[:, t]``.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class RuleParams:
    """Parameters shared by the uprating rules.

    Attributes:
        floor: Minimum annual uprating in the triple lock (0.025 = 2.5%). In the CBP
            look-back it is the minimum average annual growth over the window.
        lookback_window: Length in years of the CBP rolling window.
        earnings_smoothing_years: Years of earnings growth averaged by the earnings link.
        real_cut_cap: Largest real-terms cut the cushioned earnings link allows in one year
            (0.02 = 2 percentage points below CPI).
    """

    floor: float = 0.025
    lookback_window: int = 10
    earnings_smoothing_years: int = 1
    real_cut_cap: float = 0.02


@dataclass(frozen=True)
class RuleContext:
    """Arrays a rule may read when setting the uprating for year ``t``."""

    cpi: np.ndarray
    earnings: np.ndarray
    pension: np.ndarray
    earnings_index: np.ndarray
    reform_idx: int
    params: RuleParams


RuleFn = Callable[[RuleContext, int], np.ndarray]


def triple_lock(ctx: RuleContext, t: int) -> np.ndarray:
    """Highest of CPI, earnings growth and the floor, each measured over one year."""
    return np.maximum(np.maximum(ctx.cpi[:, t], ctx.earnings[:, t]), ctx.params.floor)


def double_lock(ctx: RuleContext, t: int) -> np.ndarray:
    """Higher of CPI and earnings growth, never a cash cut."""
    return np.maximum(np.maximum(ctx.cpi[:, t], ctx.earnings[:, t]), 0.0)


def earnings_link(ctx: RuleContext, t: int) -> np.ndarray:
    """Earnings growth alone, averaged over ``earnings_smoothing_years``, never a cash cut."""
    lo = max(0, t + 1 - ctx.params.earnings_smoothing_years)
    growth = ctx.earnings_index[:, t + 1] / ctx.earnings_index[:, lo]
    annual = growth ** (1.0 / (t + 1 - lo)) - 1.0
    return np.maximum(annual, 0.0)


def _catch_up_since(ctx: RuleContext, t: int, anchor: int) -> np.ndarray:
    """Uprating that makes pension growth since ``anchor`` equal earnings growth since then."""
    earnings_growth = ctx.earnings_index[:, t + 1] / ctx.earnings_index[:, anchor]
    pension_growth = ctx.pension[:, t] / ctx.pension[:, anchor]
    return earnings_growth / pension_growth - 1.0


def cbp_lookback(ctx: RuleContext, t: int) -> np.ndarray:
    """CBP's look-back reform (Fix the triple lock to save it, November 2025).

    Higher of CPI and the catch-up needed for pension growth over a rolling window of
    uprating years, ending with this one, to match the higher of earnings growth and
    ``floor`` a year over the same years. Never a cash cut. Because the window rolls, the
    pension can never be lower relative to earnings than it was a window ago.
    """
    return _lookback(ctx, t, with_floor=True)


def cbp_lookback_no_floor(ctx: RuleContext, t: int) -> np.ndarray:
    """CBP's look-back without its 2.5% element, used to cost CBP's averaged floor.

    As ``cbp_lookback``, but the catch-up targets earnings growth over the window alone.
    """
    return _lookback(ctx, t, with_floor=False)


def lookback_terms(
    ctx: RuleContext | RuleRun, t: int, *, window_years: int, floor: float
) -> tuple[np.ndarray, np.ndarray]:
    """Catch-ups to earnings growth and to ``floor`` a year over the look-back window.

    Works on a rule context during a run or on a finished run, since both carry the
    pension and earnings indices.
    """
    lo = max(0, t + 1 - window_years)
    n_years = t + 1 - lo
    pension_growth = ctx.pension[:, t] / ctx.pension[:, lo]
    earnings_growth = ctx.earnings_index[:, t + 1] / ctx.earnings_index[:, lo]
    return earnings_growth / pension_growth - 1.0, (1.0 + floor) ** n_years / pension_growth - 1.0


def _lookback(ctx: RuleContext, t: int, *, with_floor: bool) -> np.ndarray:
    to_earnings, to_floor = lookback_terms(
        ctx, t, window_years=ctx.params.lookback_window, floor=ctx.params.floor
    )
    catch_up = np.maximum(to_earnings, to_floor) if with_floor else to_earnings
    return np.maximum(np.maximum(ctx.cpi[:, t], catch_up), 0.0)


def anchored_triple_lock(ctx: RuleContext, t: int) -> np.ndarray:
    """The government's reform from 2030-31.

    Highest of CPI, the floor and the catch-up to earnings growth since the reform began.
    Inflation spikes raise the pension relative to earnings only until earnings catch up.
    """
    catch_up = _catch_up_since(ctx, t, ctx.reform_idx)
    return np.maximum(np.maximum(ctx.cpi[:, t], ctx.params.floor), catch_up)


def smoothed_earnings_link(ctx: RuleContext, t: int) -> np.ndarray:
    """Higher of CPI and the catch-up to earnings growth since the reform began.

    Tracks earnings over time without ever falling in real terms, and with no 2.5% floor.
    Used for the Pension Credit guarantee in the proposal.
    """
    catch_up = _catch_up_since(ctx, t, ctx.reform_idx)
    return np.maximum(np.maximum(ctx.cpi[:, t], catch_up), 0.0)


def anchored_earnings_link(ctx: RuleContext, t: int) -> np.ndarray:
    """Earnings since the reform began, never a cash cut.

    The pension tracks the level of average earnings from the reform's start, so a fall in
    cash earnings or a temporary distortion in the data washes out instead of ratcheting the
    pension up, as it does under ``earnings_link``. The State Pension rule in the proposal.
    """
    return np.maximum(_catch_up_since(ctx, t, ctx.reform_idx), 0.0)


def cushioned_earnings_link(ctx: RuleContext, t: int) -> np.ndarray:
    """Earnings since the reform began, never more than ``real_cut_cap`` behind CPI.

    The pension tracks the level of average earnings from the reform's start, so a
    temporary dip or distortion in earnings growth washes out rather than ratcheting. In a
    year when tracking earnings would cut the pension by more than the cap in real terms,
    it rises by CPI less the cap instead, and the excess over the earnings line is unwound
    in later years in steps no larger than the cap. Never a cash cut.
    """
    catch_up = _catch_up_since(ctx, t, ctx.reform_idx)
    cushion = ctx.cpi[:, t] - ctx.params.real_cut_cap
    return np.maximum(np.maximum(catch_up, cushion), 0.0)


RULES: dict[str, RuleFn] = {
    "triple_lock": triple_lock,
    "cbp_lookback": cbp_lookback,
    "cbp_lookback_no_floor": cbp_lookback_no_floor,
    "anchored_triple_lock": anchored_triple_lock,
    "smoothed_earnings_link": smoothed_earnings_link,
    "earnings_link": earnings_link,
    "anchored_earnings_link": anchored_earnings_link,
    "cushioned_earnings_link": cushioned_earnings_link,
    "double_lock": double_lock,
}

DESCRIPTIONS: dict[str, str] = {
    "triple_lock": "Current triple lock: highest of CPI, earnings and 2.5% each year",
    "cbp_lookback": "CBP look-back: CPI or catch-up to earnings over a rolling window",
    "cbp_lookback_no_floor": "CBP look-back without its 2.5% element (costs CBP's floor)",
    "anchored_triple_lock": "Government 2030 reform: CPI, 2.5% or catch-up since the reform",
    "smoothed_earnings_link": "CPI or catch-up to earnings since the reform, no 2.5% floor",
    "earnings_link": "Earnings growth only, never a cash cut",
    "anchored_earnings_link": "Earnings since the reform, never a cash cut",
    "cushioned_earnings_link": "Earnings since the reform, never over 2 points behind CPI",
    "proposal": "Proposal: earnings since the reform, never below the Pension Credit guarantee",
    "double_lock": "Higher of CPI and earnings each year",
}

# Rules with a 2.5% minimum, and how they apply it.
ANNUAL_FLOOR_RULES = ("triple_lock", "anchored_triple_lock")
LOOKBACK_FLOOR_RULES = ("cbp_lookback",)

# Short names for tables meant to be read rather than parsed.
LABELS: dict[str, str] = {
    "triple_lock": "Triple lock (current)",
    "cbp_lookback": "CBP look-back",
    "cbp_lookback_no_floor": "CBP look-back without the 2.5% floor",
    "anchored_triple_lock": "Government's 2030 reform",
    "smoothed_earnings_link": "Reform without the 2.5% floor",
    "earnings_link": "Earnings link, year by year",
    "anchored_earnings_link": "Earnings link since the reform",
    "cushioned_earnings_link": "Cushioned earnings link",
    "proposal": "Proposal",
    "double_lock": "Double lock",
}


@dataclass(frozen=True)
class RuleRun:
    """Result of applying one rule to every simulated path."""

    rule: str
    uprating: np.ndarray
    pension: np.ndarray
    earnings_index: np.ndarray

    @property
    def ratio(self) -> np.ndarray:
        """Pension relative to earnings after each uprating, shape (n_paths, n_years)."""
        return self.pension[:, 1:] / self.earnings_index[:, 1:]


def run_rule(
    rule: str,
    cpi: np.ndarray,
    earnings: np.ndarray,
    params: RuleParams,
    *,
    history_uprating: np.ndarray | None = None,
    reform_idx: int = 0,
    level_floor: np.ndarray | None = None,
) -> RuleRun:
    """Apply an uprating rule to paths of CPI and earnings growth.

    Years before ``len(history_uprating)`` take the historical upratings. Later years before
    ``reform_idx`` follow the triple lock (the status quo). The rule applies from
    ``reform_idx`` onwards.

    Args:
        rule: Name of a rule in ``RULES``.
        cpi: CPI inputs, shape (n_paths, n_years) or (n_years,), as decimals.
        earnings: Earnings growth inputs with the same shape as ``cpi``.
        params: Rule parameters.
        history_uprating: Upratings already made, as decimals, one per leading year.
        reform_idx: Index of the first year under the rule.
        level_floor: Optional minimum pension level on the pension index (1 before the first
            year), shape (n_paths, n_years + 1). From ``reform_idx``, the uprating is raised
            where needed so the pension never falls below it.

    Returns:
        The upratings, pension index and earnings index for every path.

    Raises:
        KeyError: If the rule is unknown.
        ValueError: If the inputs are inconsistent.
    """
    if rule not in RULES:
        raise KeyError(f"Unknown rule '{rule}'. Known rules: {', '.join(RULES)}")
    cpi = np.atleast_2d(np.asarray(cpi, dtype=float))
    earnings = np.atleast_2d(np.asarray(earnings, dtype=float))
    if cpi.shape != earnings.shape:
        raise ValueError(f"cpi shape {cpi.shape} does not match earnings shape {earnings.shape}")
    n_paths, n_years = cpi.shape
    history = np.asarray(history_uprating if history_uprating is not None else [], dtype=float)
    if not 0 <= reform_idx <= n_years:
        raise ValueError(f"reform_idx {reform_idx} is outside 0..{n_years}")
    if len(history) > reform_idx:
        raise ValueError("The uprating history must end before the reform starts")
    if level_floor is not None:
        try:
            level_floor = np.broadcast_to(
                np.asarray(level_floor, dtype=float), (n_paths, n_years + 1)
            )
        except ValueError as exc:
            raise ValueError(f"level_floor must have shape ({n_paths}, {n_years + 1})") from exc

    earnings_index = np.ones((n_paths, n_years + 1))
    earnings_index[:, 1:] = np.cumprod(1.0 + earnings, axis=1)
    pension = np.ones((n_paths, n_years + 1))
    uprating = np.empty((n_paths, n_years))
    ctx = RuleContext(cpi, earnings, pension, earnings_index, reform_idx, params)
    rule_fn = RULES[rule]

    for t in range(n_years):
        if t < len(history):
            step = np.full(n_paths, history[t])
        elif t < reform_idx:
            step = triple_lock(ctx, t)
        else:
            step = rule_fn(ctx, t)
            if level_floor is not None:
                step = np.maximum(step, level_floor[:, t + 1] / pension[:, t] - 1.0)
        uprating[:, t] = step
        pension[:, t + 1] = pension[:, t] * (1.0 + step)

    return RuleRun(rule, uprating, pension, earnings_index)
