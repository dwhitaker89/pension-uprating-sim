"""Official uprating history and checks of the data against it."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

OFFICIAL_FILE = "official_upratings.csv"


def load_official_upratings(reference_dir: Path) -> pd.DataFrame:
    """Read the official State Pension upratings since the triple lock began.

    Returns:
        Frame indexed by uprating year with ``rate`` (decimal), ``basis`` and ``source``.

    Raises:
        FileNotFoundError: If the reference file is missing.
        ValueError: If years are missing or rates are implausible.
    """
    path = reference_dir / OFFICIAL_FILE
    if not path.is_file():
        raise FileNotFoundError(f"{path} not found")
    table = pd.read_csv(path)
    expected = {"uprating_year", "rate_pct", "basis", "source"}
    if not expected.issubset(table.columns):
        raise ValueError(f"{path} must have columns {sorted(expected)}")
    table = table.set_index("uprating_year").sort_index()
    years = table.index.to_list()
    if years != list(range(years[0], years[-1] + 1)):
        raise ValueError(f"{path} has gaps in its years")
    if not table["rate_pct"].between(-5, 25).all():
        raise ValueError(f"{path} holds an implausible rate")
    table["rate"] = table["rate_pct"] / 100.0
    return table[["rate", "basis", "source"]]


def compare_triple_lock(
    inputs: pd.DataFrame, official: pd.DataFrame, floor: float = 0.025
) -> pd.DataFrame:
    """Compare the triple lock computed from today's data with the official upratings.

    Differences arise because upratings use first estimates, which the ONS later revises,
    and because the earnings link was suspended for April 2022.

    Returns:
        One row per year with inputs, computed and official rates (per cent) and a note.
    """
    years = official.index.intersection(inputs.index)
    frame = pd.DataFrame(index=years)
    frame["cpi_pct"] = inputs.loc[years, "cpi"] * 100
    frame["earnings_pct"] = inputs.loc[years, "earnings"] * 100
    computed = np.maximum(
        np.maximum(inputs.loc[years, "cpi"], inputs.loc[years, "earnings"]), floor
    )
    frame["triple_lock_pct"] = (computed * 100).round(1)
    frame["official_pct"] = official.loc[years, "rate"] * 100
    frame["difference_pp"] = (frame["triple_lock_pct"] - frame["official_pct"]).round(1)
    suspended = official.loc[years, "basis"].str.contains("suspended", case=False)
    frame["note"] = np.where(
        suspended,
        "earnings link suspended",
        np.where(frame["difference_pp"].abs() < 0.05, "matches", "differs: later data revisions"),
    )
    frame.index.name = "uprating_year"
    return frame
