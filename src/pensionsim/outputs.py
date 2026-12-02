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

logger = logging.getLogger(__name__)

LIBRARIES = ("numpy", "pandas", "scipy", "openpyxl", "matplotlib")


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
