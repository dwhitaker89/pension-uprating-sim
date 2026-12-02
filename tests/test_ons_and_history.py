import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from pensionsim.config import OnsSeries
from pensionsim.data.ons import load_series, uprating_inputs
from pensionsim.history import compare_triple_lock, load_caseload_factors

CPI = OnsSeries(cdid="D7G7", dataset="MM23", topic="economy/inflationandpriceindices", month="SEP")
AWE = OnsSeries(
    cdid="KAC3",
    dataset="LMS",
    topic="employmentandlabourmarket/peopleinwork/earningsandworkinghours",
    month="JUL",
)


def write_series(path: Path, cdid: str, values: dict[str, str]) -> Path:
    document = {
        "description": {"cdid": cdid, "title": f"Test {cdid}", "releaseDate": "2026-11-18"},
        "months": [{"date": date, "value": value} for date, value in values.items()],
    }
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def test_series_url() -> None:
    assert CPI.url == (
        "https://www.ons.gov.uk/economy/inflationandpriceindices/timeseries/d7g7/mm23/data"
    )


def test_load_series_and_build_uprating_inputs(tmp_path: Path) -> None:
    cpi, meta = load_series(
        write_series(
            tmp_path / "d7g7.json",
            "D7G7",
            {"2024 SEP": "1.7", "2025 AUG": "3.8", "2025 SEP": "3.8"},
        ),
        CPI,
    )
    awe, _ = load_series(
        write_series(
            tmp_path / "kac3.json", "KAC3", {"2024 JUL": "4.4", "2025 JUL": "4.8", "2025 AUG": ""}
        ),
        AWE,
    )
    assert meta.release_date == "2026-11-18"
    inputs = uprating_inputs(cpi, awe, cpi_month="SEP", earnings_month="JUL", start_year=2000)
    assert inputs.index.tolist() == [2025, 2026]
    assert inputs.loc[2026, "cpi"] == pytest.approx(0.038)
    assert inputs.loc[2025, "earnings"] == pytest.approx(0.044)


def test_load_series_rejects_the_wrong_series(tmp_path: Path) -> None:
    path = write_series(tmp_path / "d7g7.json", "KAC4", {"2024 SEP": "1.7"})
    with pytest.raises(ValueError, match="expected D7G7"):
        load_series(path, CPI)


def test_load_series_reports_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="fetch-ons"):
        load_series(tmp_path / "absent.json", CPI)


def test_uprating_inputs_reject_gaps() -> None:
    months = pd.period_range("2020-09", periods=1, freq="M").append(
        pd.period_range("2022-09", periods=1, freq="M")
    )
    series = pd.Series([1.0, 2.0], index=months)
    earnings = pd.Series([1.0, 2.0], index=months.asfreq("M") - 2)
    with pytest.raises(ValueError, match="missing"):
        uprating_inputs(series, earnings, cpi_month="SEP", earnings_month="JUL", start_year=2000)


def test_official_history(official: pd.DataFrame) -> None:
    assert official.index.min() == 2012 and official.index.max() == 2027
    assert official.loc[2023, "rate"] == pytest.approx(0.101)


def test_triple_lock_matches_official_except_revisions(
    observed_inputs: pd.DataFrame, official: pd.DataFrame
) -> None:
    table = compare_triple_lock(observed_inputs, official)
    differs = set(table.index[table["note"] != "matches"])
    assert differs == {2016, 2019, 2020, 2022, 2025}
    assert table.loc[2022, "note"] == "earnings link suspended"


def write_projection(path: Path, rows: dict[int, float]) -> Path:
    pd.DataFrame({"mid_year": list(rows), "pension_age_thousands": list(rows.values())}).to_csv(
        path, index=False
    )
    return path


def test_caseload_factors_use_financial_year_means(tmp_path: Path) -> None:
    path = write_projection(
        tmp_path / "pop.csv", {2025: 100.0, 2026: 110.0, 2027: 130.0, 2028: 150.0}
    )
    factors = load_caseload_factors(path, np.array([2025, 2026, 2027, 2028]), base_year=2026)
    # Financial year 2026-27 is the mean of mid-years 2026 and 2027: 120.
    assert factors.loc[2026, "pension_age_thousands"] == pytest.approx(120.0)
    assert factors.loc[2026, "factor"] == pytest.approx(1.0)
    assert factors.loc[2027, "factor"] == pytest.approx(140.0 / 120.0)
    assert factors.loc[2025, "factor"] == pytest.approx(105.0 / 120.0)
    assert np.isnan(factors.loc[2028, "factor"])


def test_caseload_factors_reject_bad_files(tmp_path: Path) -> None:
    gappy = write_projection(tmp_path / "gappy.csv", {2025: 1.0, 2027: 1.0})
    with pytest.raises(ValueError, match="gaps"):
        load_caseload_factors(gappy, np.array([2030]), base_year=2025)
    short = write_projection(tmp_path / "short.csv", {2030: 1.0, 2031: 1.0})
    with pytest.raises(ValueError, match="does not cover"):
        load_caseload_factors(short, np.array([2030]), base_year=2026)
    with pytest.raises(FileNotFoundError):
        load_caseload_factors(tmp_path / "absent.csv", np.array([2030]), base_year=2026)
