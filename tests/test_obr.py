from datetime import datetime
from pathlib import Path

import pandas as pd
import pytest
from openpyxl import Workbook

from pensionsim.data.obr import (
    describe_workbook,
    forecast_path,
    parse_period_label,
    parse_vintage_label,
    read_efo_quarterly,
    read_long_run,
    read_outturns,
    read_vintage_matrix,
)


def write_hofd(path: Path) -> Path:
    """A workbook laid out like the OBR Historical official forecasts database."""
    book = Workbook()
    sheet = book.active
    sheet.title = "CPI"
    sheet.append(["CPI inflation (per cent)"])
    sheet.append([])
    sheet.append([])
    sheet.append([None, "2014-15", "2015-16", "2016-17", "2017-18"])
    sheet.append(["March 2015", 1.0, 2.0, 2.5, 2.0])
    sheet.append(["November 2016", None, 0.5, 0.8, 2.0])
    sheet.append(["March 2018", None, 0.0, 1.0, 2.6])
    sheet.append([])
    sheet.append(["Outturn data*", 0.3, 0.1, 1.1, None])
    sheet.append(["Source: OBR", None, None, None, None])
    other = book.create_sheet("Notes")
    other.append(["This sheet has no forecasts"])
    book.save(path)
    return path


def test_parse_vintage_labels() -> None:
    assert parse_vintage_label("March 2026") == pd.Timestamp(2026, 3, 1)
    assert parse_vintage_label("Autumn Statement 2015") == pd.Timestamp(2015, 11, 1)
    assert parse_vintage_label(datetime(2024, 10, 30)) == pd.Timestamp(2024, 10, 30)
    assert parse_vintage_label("Budget 2016") is None
    assert parse_vintage_label("Source: OBR") is None


def test_parse_period_labels() -> None:
    assert parse_period_label("2026-27") == (2026, "fiscal")
    assert parse_period_label("2026" + chr(0x2013) + "27") == (2026, "fiscal")
    assert parse_period_label("1999-00") == (1999, "fiscal")
    assert parse_period_label(2026) == (2026, "calendar")
    assert parse_period_label("2026-28") is None
    assert parse_period_label("Outturn") is None


def test_read_vintage_matrix(tmp_path: Path) -> None:
    tidy = read_vintage_matrix(write_hofd(tmp_path / "hofd.xlsx"), "CPI", variable="cpi")
    assert set(tidy["vintage_label"]) == {"March 2015", "November 2016", "March 2018"}
    assert len(tidy) == 4 + 3 + 3
    row = tidy[(tidy["vintage_label"] == "March 2018") & (tidy["period_start"] == 2017)]
    assert row["value"].item() == pytest.approx(2.6)


def test_missing_sheet_lists_available_sheets(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Sheets: CPI, Notes"):
        read_vintage_matrix(write_hofd(tmp_path / "hofd.xlsx"), "AWE", variable="earnings")


def test_missing_workbook(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        read_vintage_matrix(tmp_path / "absent.xlsx", "CPI", variable="cpi")


def test_forecast_path_maps_fiscal_years_to_upratings(tmp_path: Path) -> None:
    tidy = read_vintage_matrix(write_hofd(tmp_path / "hofd.xlsx"), "CPI", variable="cpi")
    path, label = forecast_path(tidy)
    assert label == "March 2018"
    assert path.loc[2018, "cpi"] == pytest.approx(0.026)
    assert path["earnings"].isna().all()
    with pytest.raises(ValueError):
        forecast_path(tidy, "June 2010")


def test_describe_workbook(tmp_path: Path) -> None:
    summary = describe_workbook(write_hofd(tmp_path / "hofd.xlsx"), 4, 5).set_index("sheet")
    assert summary.loc["CPI", "status"].startswith("3 vintages")
    assert summary.loc["Notes", "status"].startswith("not a vintage matrix")


def test_read_long_run(tmp_path: Path) -> None:
    book = Workbook()
    sheet = book.active
    sheet.append(["Determinant", 2030, 2040, 2050, 2060, 2070, 2075])
    sheet.append(["CPI inflation", 2.1, 2.0, 2.0, 2.0, 2.0, 2.0])
    sheet.append(["Average earnings growth", 3.9, 3.7, 3.7, 3.7, 3.7, 3.7])
    path = tmp_path / "lted.xlsx"
    book.save(path)
    found = read_long_run(path)
    assert found["cpi"] == pytest.approx(0.02)
    assert found["earnings"] == pytest.approx(0.037)


def test_read_outturns(tmp_path: Path) -> None:
    path = write_hofd(tmp_path / "hofd.xlsx")
    actual = read_outturns(path, "CPI", variable="cpi").set_index("period_start")["outturn"]
    assert actual.to_dict() == pytest.approx({2014: 0.3, 2015: 0.1, 2016: 1.1})
    tidy = read_vintage_matrix(path, "CPI", variable="cpi")
    assert not tidy["vintage_label"].str.startswith("Outturn").any()


def write_efo(path: Path) -> Path:
    """A workbook laid out like the OBR's detailed forecast tables for the economy."""
    book = Workbook()
    contents = book.active
    contents.title = "Contents"
    contents.append([])
    contents.append([None, "October 2026 Economic and fiscal outlook"])
    quarters = [f"{year}Q{q}" for year in (2025, 2026, 2027) for q in (1, 2, 3, 4)]
    labour = book.create_sheet("1.6")
    labour.append(["Back to contents"])
    labour.append([None, "1.6 Labour market"])
    labour.append([None, None, "Employment (16+, millions)", "Average weekly earnings growth"])
    for k, quarter in enumerate(quarters):
        labour.append([None, quarter, 33.0, 3.0 + 0.1 * k])
    inflation = book.create_sheet("1.7")
    inflation.append(["Back to contents"])
    inflation.append([None, "1.7 Inflation"])
    inflation.append([None, None, "Year-on-year growth"])
    inflation.append([None, None, "RPI", "CPI", "CPI"])
    for k, quarter in enumerate(quarters):
        inflation.append([None, quarter, 4.0, 2.0 + 0.1 * k, 130.0 + k])
    book.save(path)
    return path


def test_read_efo_quarterly_maps_quarters_to_upratings(tmp_path: Path) -> None:
    path, label = read_efo_quarterly(write_efo(tmp_path / "efo.xlsx"))
    assert label == "October 2026 EFO (quarterly)"
    # April 2027 uprating: CPI in 2026 Q3 (k = 6); earnings 2/3 of Q2 (k = 5) plus 1/3 of Q3.
    assert path.loc[2027, "cpi"] == pytest.approx(0.026)
    assert path.loc[2027, "earnings"] == pytest.approx((2 / 3 * 3.5 + 1 / 3 * 3.6) / 100)
    assert list(path.index) == [2026, 2027, 2028]


def test_read_efo_quarterly_reports_missing_sheet(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Sheets: Contents"):
        read_efo_quarterly(write_efo(tmp_path / "efo.xlsx"), cpi_sheet="9.9")
