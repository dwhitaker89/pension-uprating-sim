"""Write tables, run metadata and charts to the output directory."""

from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime
from importlib import metadata as importlib_metadata
from pathlib import Path
from typing import Any

import pandas as pd

from pensionsim import __version__
from pensionsim.config import Config
from pensionsim.rules import LABELS

logger = logging.getLogger(__name__)

LIBRARIES = ("numpy", "pandas", "scipy", "openpyxl", "matplotlib")

# Rules shown in the Markdown savings table, in order. All rules are in the CSV.
SAVINGS_TABLE_RULES = (
    "triple_lock",
    "anchored_triple_lock",
    "cbp_lookback",
    "smoothed_earnings_link",
    "proposal",
)
# How each baseline is named in a table heading.
BASELINE_NAMES = {
    "triple_lock": "the current triple lock",
    "anchored_triple_lock": "the government's 2030 reform (its stated policy)",
}


def write_tables(tables: dict[str, pd.DataFrame], out_dir: Path, prefix: str = "") -> list[Path]:
    """Write each table to ``out_dir/<prefix><name>.csv``."""
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, table in tables.items():
        path = out_dir / f"{prefix}{name}.csv"
        table.to_csv(path, index=False, float_format="%.6g")
        paths.append(path)
    logger.info("Wrote %d tables to %s", len(paths), out_dir)
    return paths


def _financial_year(year: int) -> str:
    return f"{year}-{(year + 1) % 100:02d}"


def _bn(value: float) -> str:
    # Adding 0.0 turns a rounded -0.0 into 0.0.
    return f"{round(float(value), 1) + 0.0:.1f}"


def _cell(row: pd.Series, prefix: str) -> str:
    mean, low, high = (row[f"{prefix}_bn"], row[f"{prefix}_p10_bn"], row[f"{prefix}_p90_bn"])
    return f"{_bn(mean)} ({_bn(low)} to {_bn(high)})"


def savings_markdown(
    table: pd.DataFrame,
    *,
    reference_rule: str,
    period: tuple[int, int],
    n_sims: int,
    income_tax_offset: float,
    rules: tuple[str, ...] = SAVINGS_TABLE_RULES,
) -> str:
    """Render ``metrics.savings_table`` as two Markdown tables, one per baseline.

    Each baseline's own row is left out of its table. Rules missing from ``table`` are
    skipped.
    """
    years = sorted(
        int(column.split("_")[1])
        for column in table.columns
        if column.startswith("net_") and column.endswith("_bn") and column.count("_") == 2
    )
    start, end = period
    with_caseload = "avg_net_caseload_bn" in table.columns
    header = ["Rule", f"Average, {_financial_year(start)} to {_financial_year(end)}"]
    if with_caseload:
        header.append("Average, projected pensioner numbers")
    header += [_financial_year(year) for year in years]
    header.append("Paths with a saving")
    panels = (
        ("triple_lock", "(a) Against " + BASELINE_NAMES["triple_lock"]),
        (reference_rule, "(b) Against " + BASELINE_NAMES.get(reference_rule, reference_rule)),
    )
    lines = [
        "# Simulated savings from each uprating rule",
        "",
        f"£bn a year in 2026-27 earnings terms, net of income tax "
        f"({income_tax_offset:.0%} of each pound), with pensioner numbers held fixed"
        + (
            ' except in the "projected pensioner numbers" column, which scales each year by '
            "the ONS-projected pension-age population relative to 2026-27. "
            if with_caseload
            else ". "
        )
        + f"Each cell is the mean across {n_sims:,} simulated paths, with the 10th to 90th "
        "percentile in brackets. A negative figure is a cost. "
        '"Paths with a saving" is the share of paths whose average saving is positive.',
        "",
    ]
    for baseline, title in panels:
        rows = table[table["baseline"] == baseline].set_index("rule")
        lines += [f"## {title}", "", "| " + " | ".join(header) + " |"]
        lines.append("|" + "---|" * len(header))
        for rule in rules:
            if rule == baseline or rule not in rows.index:
                continue
            row = rows.loc[rule]
            cells = [LABELS.get(rule, rule), _cell(row, "avg_net")]
            if with_caseload:
                cells.append(_cell(row, "avg_net_caseload"))
            cells += [_cell(row, f"net_{year}") for year in years]
            cells.append(f"{row['paths_with_saving_pct']:.0f}%")
            lines.append("| " + " | ".join(cells) + " |")
        lines.append("")
    lines.append(
        f"Gross figures (divide net by {1 - income_tax_offset:.2f}) and the other rules "
        "are in `savings_table.csv`."
    )
    return "\n".join(lines) + "\n"


def write_text(text: str, out_dir: Path, name: str) -> Path:
    """Write a text output such as a Markdown table."""
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / name
    path.write_text(text, encoding="utf-8")
    return path


def run_metadata(cfg: Config, details: dict[str, Any]) -> dict[str, Any]:
    """Provenance for a run: versions, configuration and model details."""
    versions = {}
    for library in LIBRARIES:
        try:
            versions[library] = importlib_metadata.version(library)
        except importlib_metadata.PackageNotFoundError:
            versions[library] = "not installed"
    return {
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "pensionsim_version": __version__,
        "python": sys.version.split()[0],
        "libraries": versions,
        "config_file": str(cfg.source),
        "config": cfg.to_dict(),
        **details,
    }


def write_metadata(payload: dict[str, Any], out_dir: Path, name: str = "run_metadata.json") -> Path:
    """Write run metadata as JSON."""
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / name
    path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    return path
