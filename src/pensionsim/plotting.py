"""Charts of the simulation results, saved as PNG files."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import pandas as pd

from pensionsim.rules import DESCRIPTIONS

LABELS = {
    "triple_lock": "Current triple lock",
    "cbp_lookback": "CBP look-back",
    "anchored_triple_lock": "Government 2030 reform",
    "smoothed_earnings_link": "Smoothed earnings link",
    "earnings_link": "Earnings link only",
    "anchored_earnings_link": "Anchored earnings link",
    "cushioned_earnings_link": "Cushioned earnings link",
    "proposal": "Proposal: earnings link, never below Pension Credit",
    "double_lock": "Double lock",
}
LINE = "#1f3a5f"
BAND = "#9db4cf"
MUTED = "#8c8c8c"


def _pyplot():  # type: ignore[no-untyped-def]
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    return plt


def _tidy(ax) -> None:  # type: ignore[no-untyped-def]
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(length=0)
    ax.grid(axis="y", color="#e5e5e5", linewidth=0.8)
    ax.set_axisbelow(True)


def plot_spike_echo(frame: pd.DataFrame, path: Path) -> Path:
    """One panel per rule showing each year's uprating after a single inflation spike."""
    plt = _pyplot()
    rules = list(dict.fromkeys(frame["rule"]))
    fig, axes = plt.subplots(
        len(rules), 1, figsize=(9, 2.2 * len(rules) + 1), sharex=True, sharey=True
    )
    for ax, rule in zip(axes, rules, strict=True):
        data = frame[frame["rule"] == rule]
        ax.plot(data["year"], data["cpi_pct"], color=MUTED, linewidth=1, linestyle="--")
        ax.plot(data["year"], data["uprating_pct"], color=LINE, linewidth=2)
        ax.set_title(LABELS.get(rule, rule), loc="left", fontsize=10)
        ax.set_ylabel("%")
        _tidy(ax)
    axes[-1].set_xlabel("Year")
    axes[0].annotate(
        "CPI (dashed)",
        xy=(frame["year"].max(), frame["cpi_pct"].min()),
        xytext=(0, 6),
        textcoords="offset points",
        ha="right",
        fontsize=8,
        color=MUTED,
    )
    fig.suptitle(
        "A rolling look-back replays an inflation spike every decade",
        x=0.01,
        ha="left",
        fontsize=13,
    )
    fig.text(
        0.01,
        0.935,
        "Pension uprating each year (%), with earnings growth steady and one year of high CPI",
        ha="left",
        fontsize=9,
        color="#444444",
    )
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_ratio_fan(ratios: pd.DataFrame, rules: Sequence[str], base_year: int, path: Path) -> Path:
    """Median and 10th to 90th percentile band of the pension-to-earnings ratio, per rule."""
    plt = _pyplot()
    columns = 3
    rows = -(-len(rules) // columns)
    fig, axes = plt.subplots(
        rows, columns, figsize=(12, 3.4 * rows + 0.8), sharex=True, sharey=True
    )
    flat = axes.ravel() if hasattr(axes, "ravel") else [axes]
    for ax, rule in zip(flat, rules, strict=False):
        data = ratios[ratios["rule"] == rule]
        years = data["uprating_year"]
        ax.fill_between(
            years,
            (data["p10"] - 1) * 100,
            (data["p90"] - 1) * 100,
            color=BAND,
            alpha=0.6,
            linewidth=0,
        )
        ax.plot(years, (data["p50"] - 1) * 100, color=LINE, linewidth=2)
        ax.axhline(0, color=MUTED, linewidth=0.8)
        ax.set_title(LABELS.get(rule, DESCRIPTIONS.get(rule, rule)), loc="left", fontsize=10)
        _tidy(ax)
    for ax in list(flat)[len(rules) :]:
        ax.set_visible(False)
    base_label = f"{base_year}-{(base_year + 1) % 100:02d}"
    fig.suptitle(
        f"State Pension relative to average earnings, change since {base_label} (%)",
        x=0.01,
        ha="left",
        fontsize=13,
    )
    fig.text(
        0.01,
        0.93,
        "Median (line) and 10th to 90th percentile (band) across simulated paths",
        ha="left",
        fontsize=9,
        color="#444444",
    )
    fig.tight_layout(rect=(0, 0, 1, 0.91))
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path
