"""Download and parse the ONS series that set State Pension uprating."""

from __future__ import annotations

import json
import logging
import urllib.request
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from pensionsim import __version__
from pensionsim.config import MONTHS, OnsSeries

logger = logging.getLogger(__name__)

USER_AGENT = f"pensionsim/{__version__} (pension uprating research)"


@dataclass(frozen=True)
class SeriesMeta:
    """Provenance of a downloaded series."""

    cdid: str
    title: str
    release_date: str
    url: str
    retrieved_at: str


def series_path(raw_dir: Path, spec: OnsSeries) -> Path:
    """Where the JSON for a series is stored."""
    return raw_dir / "ons" / f"{spec.cdid.lower()}.json"


def download_series(spec: OnsSeries, raw_dir: Path, timeout: float = 60.0) -> Path:
    """Download a series from the ONS website and check it before saving.

    Args:
        spec: The series to download.
        raw_dir: Root of the raw data directory; the file goes in ``raw_dir/ons``.
        timeout: Seconds to wait for the response.

    Returns:
        Path of the saved JSON file.

    Raises:
        ValueError: If the response is not the expected series.
        urllib.error.URLError: If the download fails.
    """
    request = urllib.request.Request(spec.url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = response.read()
    document = json.loads(payload)
    _check_document(document, spec.cdid, source=spec.url)

    target = series_path(raw_dir, spec)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(payload)
    meta = {"url": spec.url, "retrieved_at": datetime.now(UTC).isoformat(timespec="seconds")}
    target.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    logger.info("Saved %s (%d monthly values) to %s", spec.cdid, len(document["months"]), target)
    return target


def _check_document(document: object, expected_cdid: str, source: str) -> None:
    if not isinstance(document, dict) or "months" not in document:
        raise ValueError(f"{source} is not an ONS time series document")
    cdid = str(document.get("description", {}).get("cdid", "")).upper()
    if cdid != expected_cdid.upper():
        raise ValueError(f"{source} holds series {cdid or 'unknown'}, expected {expected_cdid}")
    if not document["months"]:
        raise ValueError(f"{source} has no monthly values")


def load_series(path: Path, spec: OnsSeries) -> tuple[pd.Series, SeriesMeta]:
    """Read a saved ONS series as a monthly series of floats.

    Args:
        path: JSON file saved by ``download_series``.
        spec: The series the file should contain.

    Returns:
        The monthly values (indexed by monthly period) and their provenance.

    Raises:
        FileNotFoundError: If the file is missing.
        ValueError: If the file is not the expected series or holds bad values.
    """
    if not path.is_file():
        raise FileNotFoundError(f"{path} not found. Run `pensionsim fetch-ons` first.")
    document = json.loads(path.read_text(encoding="utf-8"))
    _check_document(document, spec.cdid, source=str(path))

    values: dict[pd.Period, float] = {}
    for entry in document["months"]:
        year_text, month_text = str(entry["date"]).split()
        month = MONTHS.index(month_text.upper()[:3]) + 1
        raw_value = str(entry.get("value", "")).strip()
        if not raw_value:
            continue
        try:
            values[pd.Period(year=int(year_text), month=month, freq="M")] = float(raw_value)
        except ValueError as exc:
            raise ValueError(f"Bad value {raw_value!r} for {entry['date']} in {path}") from exc
    series = pd.Series(values, name=spec.cdid).sort_index()

    sidecar = path.with_suffix(".meta.json")
    extra = json.loads(sidecar.read_text(encoding="utf-8")) if sidecar.is_file() else {}
    description = document.get("description", {})
    meta = SeriesMeta(
        cdid=spec.cdid,
        title=str(description.get("title", "")),
        release_date=str(description.get("releaseDate", "")),
        url=str(extra.get("url", spec.url)),
        retrieved_at=str(extra.get("retrieved_at", "")),
    )
    return series, meta


def uprating_inputs(
    cpi: pd.Series,
    earnings: pd.Series,
    *,
    cpi_month: str,
    earnings_month: str,
    start_year: int,
) -> pd.DataFrame:
    """Annual inputs for each April uprating, as decimals.

    The uprating in year Y uses the ``cpi_month`` value of year Y-1 and the
    ``earnings_month`` value of year Y-1.

    Args:
        cpi: Monthly CPI annual rate in per cent.
        earnings: Monthly earnings growth in per cent.
        cpi_month: Month whose CPI value sets the uprating, such as "SEP".
        earnings_month: Month whose earnings value sets the uprating, such as "JUL".
        start_year: First uprating year to return.

    Returns:
        Frame indexed by uprating year with columns ``cpi`` and ``earnings``.

    Raises:
        ValueError: If a year is missing in the middle of the range or none are available.
    """
    cpi_m = MONTHS.index(cpi_month) + 1
    earn_m = MONTHS.index(earnings_month) + 1
    cpi_annual = {p.year + 1: v for p, v in cpi.items() if p.month == cpi_m}
    earn_annual = {p.year + 1: v for p, v in earnings.items() if p.month == earn_m}
    years = sorted(set(cpi_annual) & set(earn_annual))
    years = [year for year in years if year >= start_year]
    if not years:
        raise ValueError("No uprating years have both CPI and earnings data")
    expected = list(range(years[0], years[-1] + 1))
    if years != expected:
        missing = sorted(set(expected) - set(years))
        raise ValueError(f"Uprating inputs are missing for years {missing}")
    frame = pd.DataFrame(
        {
            "cpi": [cpi_annual[year] / 100.0 for year in years],
            "earnings": [earn_annual[year] / 100.0 for year in years],
        },
        index=pd.Index(years, name="uprating_year"),
    )
    return frame
