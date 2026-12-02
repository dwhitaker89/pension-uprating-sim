"""Parse OBR forecast workbooks into tidy tables.

The Historical official forecasts database holds one sheet per variable. Each sheet is a
vintage matrix: period labels (usually fiscal years such as "2026-27") along a header row,
and one row per fiscal event below it, with the event's label (such as "March 2026") in the
first column. ``read_vintage_matrix`` turns a sheet into one row per vintage and period.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from pensionsim.config import ObrConfig

logger = logging.getLogger(__name__)

TIDY_COLUMNS = ["variable", "vintage_label", "vintage_date", "period_start", "period_type", "value"]

_MONTHS = {
    name: number
    for number, names in enumerate(
        [
            ("january", "jan"),
            ("february", "feb"),
            ("march", "mar"),
            ("april", "apr"),
            ("may",),
            ("june", "jun"),
            ("july", "jul"),
            ("august", "aug"),
            ("september", "sep", "sept"),
            ("october", "oct"),
            ("november", "nov"),
            ("december", "dec"),
        ],
        start=1,
    )
    for name in names
}
_SEASONS = {"spring": 3, "summer": 7, "autumn": 11, "winter": 12}
_FISCAL = re.compile(r"^\s*(\d{4})\s*[-/\N{EN DASH}\N{EM DASH}]\s*(\d{2}|\d{4})\s*$")
_CALENDAR = re.compile(r"^\s*(\d{4})(?:\.0)?\s*$")


def parse_vintage_label(label: object) -> pd.Timestamp | None:
    """Date of a fiscal event from labels such as "March 2026" or "Autumn 2015".

    Returns None if the label has no recognisable year.
    """
    if label is None or (isinstance(label, float) and np.isnan(label)):
        return None
    if isinstance(label, datetime | date):
        return pd.Timestamp(label).normalize()
    text = str(label).strip().lower()
    years = re.findall(r"(?<!\d)(19\d{2}|20\d{2})(?!\d)", text)
    if not years:
        return None
    year = int(years[-1])
    words = re.findall(r"[a-z]+", text)
    month = next((_MONTHS[word] for word in words if word in _MONTHS), None)
    if month is None:
        month = next((_SEASONS[word] for word in words if word in _SEASONS), None)
    if month is None:
        return None
    return pd.Timestamp(year=year, month=month, day=1)


def parse_period_label(label: object) -> tuple[int, str] | None:
    """Start year and type of a period label: "2026-27" is fiscal, "2026" is calendar."""
    if label is None or (isinstance(label, float) and np.isnan(label)):
        return None
    if isinstance(label, int | float) and float(label).is_integer():
        year = int(label)
        return (year, "calendar") if 1900 <= year <= 2100 else None
    text = str(label)
    fiscal = _FISCAL.match(text)
    if fiscal:
        start = int(fiscal.group(1))
        end = fiscal.group(2)
        end_year = int(end) if len(end) == 4 else (start // 100) * 100 + int(end)
        if end_year % 100 != (start + 1) % 100:
            return None
        return start, "fiscal"
    calendar = _CALENDAR.match(text)
    if calendar:
        return int(calendar.group(1)), "calendar"
    return None


def list_sheets(path: Path) -> list[str]:
    """Sheet names in a workbook."""
    with pd.ExcelFile(path, engine="openpyxl") as workbook:
        return [str(name) for name in workbook.sheet_names]


def _read_matrix_sheet(
    path: Path, sheet: str, header_row: int, first_data_row: int
) -> tuple[pd.DataFrame, dict[int, tuple[int, str]]]:
    """Raw sheet contents and the columns holding period labels."""
    if not path.is_file():
        raise FileNotFoundError(f"{path} not found. See data/README.md for how to get it.")
    sheets = list_sheets(path)
    if sheet not in sheets:
        raise ValueError(f"Sheet '{sheet}' not in {path.name}. Sheets: {', '.join(sheets)}")
    raw = pd.read_excel(path, sheet_name=sheet, header=None, engine="openpyxl")
    if len(raw) < first_data_row:
        raise ValueError(f"Sheet '{sheet}' has fewer than {first_data_row} rows")
    periods: dict[int, tuple[int, str]] = {}
    for column, label in raw.iloc[header_row - 1].items():
        if column == raw.columns[0]:
            continue
        parsed = parse_period_label(label)
        if parsed is not None:
            periods[column] = parsed
    if len(periods) < 3:
        raise ValueError(
            f"Row {header_row} of sheet '{sheet}' does not hold period labels; "
            "check header_row in [obr]"
        )
    return raw, periods


def read_outturns(
    path: Path,
    sheet: str,
    *,
    variable: str,
    header_row: int = 4,
    first_data_row: int = 5,
) -> pd.DataFrame:
    """The outturn row that the OBR places below the vintages, if the sheet has one.

    The OBR labels it "Outturn data" and notes that it holds data as available at the last
    forecast, on the same definition as the forecasts.

    Returns:
        Rows with ``variable``, ``period_start``, ``period_type`` and ``outturn`` (per cent);
        empty if there is no outturn row.
    """
    raw, periods = _read_matrix_sheet(path, sheet, header_row, first_data_row)
    labels = raw.iloc[first_data_row - 1 :, 0].astype(str).str.strip().str.lower()
    rows = labels[labels.str.startswith("outturn")]
    records = []
    if not rows.empty:
        row = raw.loc[rows.index[0]]
        for column, (period_start, period_type) in periods.items():
            value = pd.to_numeric(row[column], errors="coerce")
            if pd.notna(value):
                records.append((variable, period_start, period_type, float(value)))
    return pd.DataFrame.from_records(
        records, columns=["variable", "period_start", "period_type", "outturn"]
    )


def read_vintage_matrix(
    path: Path,
    sheet: str,
    *,
    variable: str,
    header_row: int = 4,
    first_data_row: int = 5,
) -> pd.DataFrame:
    """Read one vintage-matrix sheet into a tidy table.

    Args:
        path: Workbook path.
        sheet: Sheet name.
        variable: Name to give the variable in the output, such as "cpi".
        header_row: 1-based row holding the period labels.
        first_data_row: 1-based row of the first forecast vintage.

    Returns:
        Rows of ``TIDY_COLUMNS``; values in per cent as published.

    Raises:
        FileNotFoundError: If the workbook is missing.
        ValueError: If the sheet is missing or holds no recognisable vintage matrix.
    """
    raw, periods = _read_matrix_sheet(path, sheet, header_row, first_data_row)
    records = []
    skipped = 0
    for _, row in raw.iloc[first_data_row - 1 :].iterrows():
        label = row.iloc[0]
        vintage_date = parse_vintage_label(label)
        if vintage_date is None:
            if isinstance(label, str) and label.strip():
                skipped += 1
            continue
        for column, (period_start, period_type) in periods.items():
            value = pd.to_numeric(row[column], errors="coerce")
            if pd.notna(value):
                records.append(
                    (variable, str(label).strip(), vintage_date, period_start, period_type, value)
                )
    if skipped:
        logger.info("Skipped %d rows without a recognisable vintage in '%s'", skipped, sheet)
    if not records:
        raise ValueError(f"No forecast vintages found in sheet '{sheet}'")
    tidy = pd.DataFrame.from_records(records, columns=TIDY_COLUMNS)
    tidy["value"] = tidy["value"].astype(float)
    return tidy


@dataclass(frozen=True)
class ObrInputs:
    """Everything read from the OBR workbooks.

    Attributes:
        vintages: Tidy forecasts from the Historical official forecasts database.
        outturns: The database's outturn rows, or None if it has none.
        efo_path: Quarterly EFO forecasts mapped to uprating years, or None.
        efo_label: Description of the EFO path, such as "October 2026 EFO (quarterly)".
    """

    vintages: pd.DataFrame
    outturns: pd.DataFrame | None
    efo_path: pd.DataFrame | None
    efo_label: str | None


def load_obr_inputs(cfg: ObrConfig) -> ObrInputs | None:
    """Read the OBR workbooks named in the configuration.

    Returns:
        The OBR inputs, or None if the forecasts database is absent.
    """
    if not cfg.hofd_file.is_file():
        logger.warning(
            "OBR forecasts database not found at %s; using the VAR alone. See data/README.md.",
            cfg.hofd_file,
        )
        return None
    sheets = {"cpi": cfg.cpi_sheet}
    if cfg.earnings_sheet:
        sheets["earnings"] = cfg.earnings_sheet
    else:
        logger.warning("[obr] earnings_sheet is not set; OBR forecasts are used for CPI only")
    vintage_frames, outturn_frames = [], []
    for variable, sheet in sheets.items():
        kwargs = {
            "variable": variable,
            "header_row": cfg.header_row,
            "first_data_row": cfg.first_data_row,
        }
        vintage_frames.append(read_vintage_matrix(cfg.hofd_file, sheet, **kwargs))
        outturn_frames.append(read_outturns(cfg.hofd_file, sheet, **kwargs))
    vintages = pd.concat(vintage_frames, ignore_index=True)
    outturns = pd.concat(outturn_frames, ignore_index=True)
    logger.info(
        "Read %d OBR forecast values across %d vintages, and %d outturns",
        len(vintages),
        vintages["vintage_label"].nunique(),
        len(outturns),
    )

    efo_path, efo_label = None, None
    if cfg.central_source == "efo":
        if cfg.efo_file.is_file():
            efo_path, efo_label = read_efo_quarterly(
                cfg.efo_file, cpi_sheet=cfg.efo_cpi_sheet, earnings_sheet=cfg.efo_earnings_sheet
            )
        else:
            logger.warning(
                "EFO tables not found at %s; using the database's latest vintage instead",
                cfg.efo_file,
            )
    return ObrInputs(
        vintages=vintages,
        outturns=None if outturns.empty else outturns,
        efo_path=efo_path,
        efo_label=efo_label,
    )


_QUARTER = re.compile(r"^\s*(\d{4})\s*Q([1-4])\s*$")


def _quarterly_column(raw: pd.DataFrame, header: re.Pattern[str], sheet: str) -> pd.Series:
    """Values of the first column whose header (in the top rows) matches ``header``."""
    quarter_column = next(
        (
            column
            for column in raw.columns
            if raw[column].astype(str).str.match(_QUARTER).sum() >= 8
        ),
        None,
    )
    if quarter_column is None:
        raise ValueError(f"Sheet '{sheet}' has no column of quarter labels such as 2026Q3")
    top = raw.iloc[:8]
    value_column = next(
        (
            column
            for column in raw.columns
            if column != quarter_column
            and any(isinstance(cell, str) and header.search(cell) for cell in top[column])
        ),
        None,
    )
    if value_column is None:
        raise ValueError(f"Sheet '{sheet}' has no column headed like '{header.pattern}'")
    is_quarter = raw[quarter_column].astype(str).str.match(_QUARTER)
    labels = raw.loc[is_quarter, quarter_column].astype(str).str.strip()
    values = pd.to_numeric(raw.loc[is_quarter, value_column], errors="coerce")
    index = pd.PeriodIndex([label.replace(" ", "") for label in labels], freq="Q")
    return pd.Series(values.to_numpy(dtype=float), index=index).dropna()


def read_efo_quarterly(
    path: Path, *, cpi_sheet: str = "1.7", earnings_sheet: str = "1.6"
) -> tuple[pd.DataFrame, str]:
    """Quarterly CPI and earnings forecasts from the EFO economy tables, by uprating year.

    September CPI is taken as the Q3 year-on-year rate, which tracks it more closely than
    interpolating between quarters. May to July earnings growth is two-thirds Q2 plus
    one-third Q3, which centres on June. The OBR's earnings measure is wages and salaries
    per employee, labelled "average weekly earnings growth" in Table 1.6; it is a proxy for
    the ONS AWE series that sets upratings.

    Args:
        path: The "detailed forecast tables: economy" workbook.
        cpi_sheet: Sheet holding year-on-year CPI by quarter (Table 1.7).
        earnings_sheet: Sheet holding earnings growth by quarter (Table 1.6).

    Returns:
        Frame indexed by uprating year with ``cpi`` and ``earnings`` (decimals) and a label.

    Raises:
        FileNotFoundError: If the workbook is missing.
        ValueError: If a sheet or column cannot be found.
    """
    if not path.is_file():
        raise FileNotFoundError(f"{path} not found")
    sheets = list_sheets(path)
    for sheet in (cpi_sheet, earnings_sheet):
        if sheet not in sheets:
            raise ValueError(f"Sheet '{sheet}' not in {path.name}. Sheets: {', '.join(sheets)}")
    cpi_raw = pd.read_excel(path, sheet_name=cpi_sheet, header=None, engine="openpyxl")
    earn_raw = pd.read_excel(path, sheet_name=earnings_sheet, header=None, engine="openpyxl")
    cpi = _quarterly_column(cpi_raw, re.compile(r"^\s*CPI\s*$"), cpi_sheet)
    earnings = _quarterly_column(
        earn_raw, re.compile(r"average weekly earnings growth", re.I), earnings_sheet
    )

    rows = {}
    for year in range(int(cpi.index.min().year), int(cpi.index.max().year) + 1):
        q2, q3 = pd.Period(f"{year}Q2"), pd.Period(f"{year}Q3")
        rows[year + 1] = {
            "cpi": cpi.get(q3, np.nan) / 100.0,
            "earnings": (2 / 3 * earnings.get(q2, np.nan) + 1 / 3 * earnings.get(q3, np.nan))
            / 100.0,
        }
    frame = pd.DataFrame.from_dict(rows, orient="index").dropna(how="all")
    frame.index.name = "uprating_year"

    label = "EFO (quarterly)"
    if "Contents" in sheets:
        contents = pd.read_excel(path, sheet_name="Contents", header=None, nrows=4)
        title = next((cell for cell in contents.stack() if isinstance(cell, str)), "")
        when = parse_vintage_label(title)
        if when is not None:
            label = f"{when:%B %Y} EFO (quarterly)"
    return frame, label


def latest_vintage(vintages: pd.DataFrame) -> str:
    """Label of the most recent vintage."""
    ordered = vintages.sort_values("vintage_date")
    return str(ordered["vintage_label"].iloc[-1])


def forecast_path(
    vintages: pd.DataFrame, vintage_label: str | None = None
) -> tuple[pd.DataFrame, str]:
    """A vintage's forecasts mapped to uprating years, as decimals.

    A fiscal year starting in April Y-1 contains the September CPI and May to July
    earnings figures that set the April Y uprating, so period start Y-1 maps to uprating
    year Y. Calendar years map the same way.

    Args:
        vintages: Tidy forecasts, as in ``ObrInputs.vintages``.
        vintage_label: Vintage to use; the latest if None.

    Returns:
        Frame indexed by uprating year with ``cpi`` and ``earnings`` columns (NaN where the
        vintage has no forecast), and the label used.

    Raises:
        ValueError: If the vintage is not in the table.
    """
    label = vintage_label or latest_vintage(vintages)
    chosen = vintages[vintages["vintage_label"] == label]
    if chosen.empty:
        known = ", ".join(vintages["vintage_label"].drop_duplicates().tail(8))
        raise ValueError(f"Vintage '{label}' not found. Recent vintages: {known}")
    frame = (
        chosen.assign(uprating_year=chosen["period_start"] + 1, value=chosen["value"] / 100.0)
        .pivot_table(index="uprating_year", columns="variable", values="value", aggfunc="first")
        .reindex(columns=["cpi", "earnings"])
    )
    frame.index.name = "uprating_year"
    return frame, label


def read_long_run(path: Path, sheet: str | None = None) -> dict[str, float]:
    """Best-effort read of long-run CPI and earnings growth from an LTED workbook.

    Looks for rows whose first text cell mentions CPI or average earnings and averages the
    last five numeric values in each, which sit in the long-run steady state. Check the
    logged row labels against the workbook before relying on the result.

    Returns:
        Any of ``cpi`` and ``earnings`` that were found, as decimals.
    """
    if not path.is_file():
        logger.warning("Long-term determinants workbook not found at %s", path)
        return {}
    patterns = {"cpi": re.compile(r"\bcpi\b", re.I), "earnings": re.compile(r"earnings", re.I)}
    found: dict[str, float] = {}
    sheets = [sheet] if sheet else list_sheets(path)
    for name in sheets:
        raw = pd.read_excel(path, sheet_name=name, header=None, engine="openpyxl")
        for _, row in raw.iterrows():
            texts = [cell for cell in row if isinstance(cell, str) and cell.strip()]
            if not texts:
                continue
            numbers = pd.to_numeric(row, errors="coerce").dropna()
            if len(numbers) < 5:
                continue
            for key, pattern in patterns.items():
                if key not in found and pattern.search(texts[0]):
                    # OBR tables publish growth rates in per cent.
                    found[key] = float(numbers.iloc[-5:].mean()) / 100.0
                    if not -0.05 < found[key] < 0.20:
                        logger.warning(
                            "Long-run %s of %.2f%% looks implausible; check the workbook",
                            key,
                            found[key] * 100,
                        )
                    logger.info(
                        "Long-run %s from sheet '%s', row '%s': %.2f%%",
                        key,
                        name,
                        texts[0].strip(),
                        found[key] * 100,
                    )
    return found


def describe_workbook(path: Path, header_row: int, first_data_row: int) -> pd.DataFrame:
    """Summarise each sheet: whether it parses as a vintage matrix and its first labels.

    Use this to find the sheet holding average earnings forecasts.
    """
    rows = []
    for name in list_sheets(path):
        raw = pd.read_excel(path, sheet_name=name, header=None, engine="openpyxl", nrows=12)
        title = next(
            (str(cell).strip() for cell in raw.stack().tolist() if isinstance(cell, str)), ""
        )
        try:
            tidy = read_vintage_matrix(
                path, name, variable=name, header_row=header_row, first_data_row=first_data_row
            )
            n_vintages = tidy["vintage_label"].nunique()
            n_periods = tidy["period_start"].nunique()
            status = f"{n_vintages} vintages, {n_periods} periods"
        except ValueError as exc:
            status = f"not a vintage matrix ({exc})"
        rows.append({"sheet": name, "first_text": title[:80], "status": status})
    return pd.DataFrame(rows)
