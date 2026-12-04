"""Run the stochastic projection of every uprating rule."""

from __future__ import annotations

import logging
from dataclasses import asdict, dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from pensionsim.calibration import (
    Calibration,
    forecast_errors,
    historical_calibration,
    rmse_by_horizon,
    scale_to_forecast_errors,
)
from pensionsim.config import Config
from pensionsim.data import obr, ons
from pensionsim.history import load_caseload_factors, load_official_upratings
from pensionsim.metrics import (
    Window,
    pension_credit_table,
    ratio_percentiles,
    savings_by_year,
    savings_table,
    summary_table,
    uprating_by_year,
)
from pensionsim.processes import VAR1, central_path, fit_var1, simulate
from pensionsim.rules import RuleParams, RuleRun, run_rule

logger = logging.getLogger(__name__)

PROPOSAL = "proposal"


@dataclass(frozen=True)
class Timeline:
    """Uprating years from the start of the official history to the end of the projection.

    Leading years carry observed inputs (identical on every path) and official upratings;
    later years carry simulated inputs.
    """

    years: np.ndarray
    cpi: np.ndarray
    earnings: np.ndarray
    history_uprating: np.ndarray
    first_projection_idx: int
    reform_idx: int


@dataclass
class SimulationResult:
    """Everything a run produces, ready to be written out."""

    timeline: Timeline
    runs: dict[str, RuleRun]
    model: VAR1
    calibration: Calibration
    central: pd.DataFrame
    central_source: str
    long_run: dict[str, Any]
    tables: dict[str, pd.DataFrame]
    metadata: dict[str, Any] = field(default_factory=dict)


def rule_params(cfg: Config) -> RuleParams:
    """Rule parameters from the configuration."""
    return RuleParams(
        floor=cfg.rules.floor,
        lookback_window=cfg.rules.lookback_window,
        earnings_smoothing_years=cfg.rules.earnings_smoothing_years,
        real_cut_cap=cfg.rules.real_cut_cap,
    )


def load_inputs(cfg: Config) -> tuple[pd.DataFrame, list[ons.SeriesMeta]]:
    """Annual uprating inputs from the downloaded ONS series."""
    cpi, cpi_meta = ons.load_series(ons.series_path(cfg.data.raw_dir, cfg.data.cpi), cfg.data.cpi)
    earnings, earnings_meta = ons.load_series(
        ons.series_path(cfg.data.raw_dir, cfg.data.earnings), cfg.data.earnings
    )
    inputs = ons.uprating_inputs(
        cpi,
        earnings,
        cpi_month=cfg.data.cpi.month,
        earnings_month=cfg.data.earnings.month,
        start_year=cfg.data.history_start_year,
    )
    logger.info(
        "Uprating inputs for %d to %d from ONS %s and %s",
        inputs.index.min(),
        inputs.index.max(),
        cfg.data.cpi.cdid,
        cfg.data.earnings.cdid,
    )
    return inputs, [cpi_meta, earnings_meta]


def resolve_long_run(cfg: Config) -> tuple[np.ndarray, dict[str, Any]]:
    """Long-run CPI and earnings growth, from the configuration or the LTED workbook.

    Raises:
        ValueError: If a value is in neither place.
    """
    values = {"cpi": cfg.long_run.cpi, "earnings": cfg.long_run.earnings}
    sources = {key: "config" for key, value in values.items() if value is not None}
    if any(value is None for value in values.values()):
        found = obr.read_long_run(cfg.obr.lted_file, cfg.obr.lted_sheet)
        for key, value in values.items():
            if value is None and key in found:
                values[key] = found[key]
                sources[key] = f"LTED workbook {cfg.obr.lted_file.name}"
    missing = [key for key, value in values.items() if value is None]
    if missing:
        raise ValueError(
            f"No long-run value for {missing}: set [long_run] or provide the LTED workbook"
        )
    array = np.array([values["cpi"], values["earnings"]], dtype=float)
    info = {
        "cpi_pct": round(array[0] * 100, 3),
        "earnings_pct": round(array[1] * 100, 3),
        "sources": sources,
    }
    return array, info


def build_timeline(
    inputs: pd.DataFrame,
    official: pd.DataFrame,
    sim_cpi: np.ndarray,
    sim_earnings: np.ndarray,
    *,
    reform_start_year: int,
    floor: float,
) -> Timeline:
    """Join observed history and simulated projection into one set of arrays.

    Raises:
        ValueError: If observed inputs are missing for a history year, or the reform starts
            before the projection.
    """
    first_year = int(official.index.min())
    last_data_year = int(inputs.index.max())
    history_years = list(range(first_year, last_data_year + 1))
    missing = [year for year in history_years if year not in inputs.index]
    if missing:
        raise ValueError(f"Observed inputs are missing for uprating years {missing}")

    history = []
    for year in history_years:
        if year in official.index:
            history.append(float(official.loc[year, "rate"]))
        else:
            computed = max(inputs.loc[year, "cpi"], inputs.loc[year, "earnings"], floor)
            logger.warning(
                "No official uprating for %d in the reference file; using the triple lock "
                "computed from current data (%.1f%%)",
                year,
                computed * 100,
            )
            history.append(float(computed))

    n_paths, n_projection = sim_cpi.shape
    observed = inputs.loc[history_years]
    cpi = np.concatenate(
        [np.broadcast_to(observed["cpi"].to_numpy(), (n_paths, len(history_years))), sim_cpi],
        axis=1,
    )
    earnings = np.concatenate(
        [
            np.broadcast_to(observed["earnings"].to_numpy(), (n_paths, len(history_years))),
            sim_earnings,
        ],
        axis=1,
    )
    years = np.arange(first_year, last_data_year + 1 + n_projection)
    if reform_start_year <= last_data_year:
        raise ValueError(
            f"The reform starts in {reform_start_year}, but upratings up to {last_data_year} "
            "are already set by observed data"
        )
    if reform_start_year > years[-1]:
        raise ValueError(f"The reform starts after the last projection year {years[-1]}")
    return Timeline(
        years=years,
        cpi=cpi,
        earnings=earnings,
        history_uprating=np.array(history),
        first_projection_idx=len(history_years),
        reform_idx=reform_start_year - first_year,
    )


def calibrate(
    cfg: Config, model: VAR1, obr_inputs: obr.ObrInputs | None
) -> tuple[Calibration, pd.DataFrame | None]:
    """Shock covariance, scaled to OBR forecast errors when they are available."""
    horizon = cfg.obr.max_error_horizon
    if not cfg.obr.calibrate_to_forecast_errors or obr_inputs is None:
        return historical_calibration(model, horizon), None
    errors = forecast_errors(
        obr_inputs.vintages,
        from_year=cfg.obr.error_vintages_from,
        max_horizon=horizon,
        lag_months=cfg.obr.outturn_lag_months,
        actual=obr_inputs.outturns,
    )
    if errors.empty:
        logger.warning("No OBR forecast errors could be computed; using VAR residuals")
        return historical_calibration(model, horizon), errors
    rmse, counts = rmse_by_horizon(errors, horizon)
    calibration = scale_to_forecast_errors(model, rmse, counts)
    logger.info(
        "Scaled shocks to OBR forecast errors: CPI x%.2f, earnings x%.2f",
        calibration.scales["cpi"],
        calibration.scales["earnings"],
    )
    return calibration, errors


def central_forecast(
    cfg: Config, obr_inputs: obr.ObrInputs | None
) -> tuple[pd.DataFrame | None, str]:
    """The OBR path the central projection follows, and a description of it.

    The quarterly EFO path is preferred because it matches the months that set upratings;
    a vintage named in ``[obr] central_vintage`` overrides it.
    """
    fade = f"then fade to long run over {cfg.obr.fade_years} years"
    if obr_inputs is None or not cfg.obr.use_forecast_paths:
        return None, "VAR mean reversion to long-run values"
    if obr_inputs.efo_path is not None and cfg.obr.central_vintage is None:
        return obr_inputs.efo_path, f"OBR {obr_inputs.efo_label}, {fade}"
    forecast, label = obr.forecast_path(obr_inputs.vintages, cfg.obr.central_vintage)
    return forecast, f"OBR {label} forecast (annual), {fade}"


def _obr_metadata(obr_inputs: obr.ObrInputs) -> dict[str, Any]:
    vintages = obr_inputs.vintages
    outturns = obr_inputs.outturns
    return {
        "n_vintages": int(vintages["vintage_label"].nunique()),
        "latest_vintage": obr.latest_vintage(vintages),
        "variables": sorted(vintages["variable"].unique().tolist()),
        "outturns": None
        if outturns is None
        else {
            variable: [int(group["period_start"].min()), int(group["period_start"].max())]
            for variable, group in outturns.groupby("variable")
        },
        "efo": obr_inputs.efo_label,
    }


def run_simulation(
    cfg: Config,
    *,
    inputs: pd.DataFrame | None = None,
    official: pd.DataFrame | None = None,
    obr_inputs: obr.ObrInputs | None = None,
    load_obr: bool = True,
) -> SimulationResult:
    """Fit the model, simulate inputs and apply every rule.

    Args:
        cfg: Validated configuration.
        inputs: Observed uprating inputs; loaded from the ONS files if None.
        official: Official uprating history; loaded from the reference file if None.
        obr_inputs: OBR forecasts and outturns; read from the workbooks if None and
            ``load_obr``.
        load_obr: Whether to look for the OBR workbooks when ``obr_inputs`` is None.

    Returns:
        The simulation result with summary tables.
    """
    series_meta: list[ons.SeriesMeta] = []
    if inputs is None:
        inputs, series_meta = load_inputs(cfg)
    if official is None:
        official = load_official_upratings(cfg.data.reference_dir)
    if obr_inputs is None and load_obr:
        obr_inputs = obr.load_obr_inputs(cfg.obr)

    fit_data = inputs.loc[inputs.index >= cfg.data.history_start_year]
    model = fit_var1(fit_data, wage_feedback=cfg.model.wage_feedback)
    long_run, long_run_info = resolve_long_run(cfg)

    last_year = int(inputs.index.max())
    projection_years = range(last_year + 1, cfg.model.end_year + 1)
    forecast, central_source = central_forecast(cfg, obr_inputs)
    central = central_path(
        projection_years,
        last_obs=inputs.loc[last_year].to_numpy(dtype=float),
        model=model,
        long_run=long_run,
        forecast=forecast,
        fade_years=cfg.obr.fade_years,
    )
    calibration, errors = calibrate(cfg, model, obr_inputs)

    rng = np.random.default_rng(cfg.model.seed)
    sim_cpi, sim_earnings = simulate(central, model, calibration.cov, cfg.model.n_sims, rng)
    timeline = build_timeline(
        inputs,
        official,
        sim_cpi,
        sim_earnings,
        reform_start_year=cfg.model.reform_start_year,
        floor=cfg.rules.floor,
    )

    params = rule_params(cfg)
    names = list(dict.fromkeys(["triple_lock", *cfg.rules.compare, cfg.outputs.reference_rule]))
    if cfg.pension_credit.enabled:
        names = list(
            dict.fromkeys([*names, cfg.pension_credit.state_pension_rule, "earnings_link"])
        )
    runs = {
        name: run_rule(
            name,
            timeline.cpi,
            timeline.earnings,
            params,
            history_uprating=timeline.history_uprating,
            reform_idx=timeline.reform_idx,
        )
        for name in names
    }

    pc = cfg.pension_credit
    guarantee = None
    starting_ratio = pc.guarantee_weekly / pc.full_new_state_pension_weekly
    if pc.enabled:
        guarantee = run_rule(
            pc.guarantee_rule,
            timeline.cpi,
            timeline.earnings,
            params,
            history_uprating=timeline.history_uprating,
            reform_idx=timeline.reform_idx,
        )
        if pc.floor_state_pension_at_guarantee:
            # Both indices share the official history, so at the base year the levels are in
            # the ratio of the weekly rates; the floor keeps the State Pension at or above it.
            floored = run_rule(
                pc.state_pension_rule,
                timeline.cpi,
                timeline.earnings,
                params,
                history_uprating=timeline.history_uprating,
                reform_idx=timeline.reform_idx,
                level_floor=starting_ratio * guarantee.pension,
            )
            runs[PROPOSAL] = RuleRun(
                PROPOSAL, floored.uprating, floored.pension, floored.earnings_index
            )

    base_idx = cfg.costing.base_year - int(timeline.years[0])
    if not 0 <= base_idx < timeline.reform_idx:
        raise ValueError("[costing] base_year must fall between the history start and the reform")
    window = Window(timeline.years, base_idx, timeline.first_projection_idx, timeline.reform_idx)
    spend_bn = cfg.costing.state_pension_spend_bn * cfg.costing.flat_rate_share
    shown_names = ["triple_lock", *cfg.rules.compare, cfg.outputs.reference_rule]
    if PROPOSAL in runs:
        shown_names.append(PROPOSAL)
    shown = {name: runs[name] for name in dict.fromkeys(shown_names)}
    caseload = None
    if cfg.costing.pensioner_projection_file is not None:
        caseload = load_caseload_factors(
            cfg.costing.pensioner_projection_file, timeline.years, cfg.costing.base_year
        )

    tables = {
        "summary": summary_table(
            shown,
            window,
            cpi=timeline.cpi,
            earnings=timeline.earnings,
            spend_bn=spend_bn,
            reference_rule=cfg.outputs.reference_rule,
            report_years=cfg.outputs.report_years,
            jump_threshold=cfg.outputs.jump_threshold,
            floor=cfg.rules.floor,
            net_factor=1.0 - cfg.costing.income_tax_offset,
            lookback_window=cfg.rules.lookback_window,
        ),
        "ratio_percentiles": ratio_percentiles(shown, window),
        "uprating_by_year": uprating_by_year(
            shown, window, cpi=timeline.cpi, earnings=timeline.earnings, floor=cfg.rules.floor
        ),
        "savings_vs_triple_lock": savings_by_year(
            shown, window, baseline="triple_lock", spend_bn=spend_bn
        ),
        f"savings_vs_{cfg.outputs.reference_rule}": savings_by_year(
            shown, window, baseline=cfg.outputs.reference_rule, spend_bn=spend_bn
        ),
        "savings_table": savings_table(
            shown,
            window,
            baselines=list(dict.fromkeys(["triple_lock", cfg.outputs.reference_rule])),
            spend_bn=spend_bn,
            report_years=cfg.outputs.report_years,
            net_factor=1.0 - cfg.costing.income_tax_offset,
            caseload=None if caseload is None else caseload["factor"].to_numpy(),
        ),
        "central_path": (central * 100).add_suffix("_pct").reset_index(),
        "calibration": calibration.to_frame(),
    }
    if errors is not None and not errors.empty:
        tables["obr_forecast_errors"] = errors
    if caseload is not None:
        tables["caseload"] = caseload.iloc[timeline.reform_idx :].reset_index()
    if guarantee is not None:
        floored_run = runs.get(PROPOSAL)
        tables["pension_credit"] = pension_credit_table(
            guarantee=guarantee,
            state_pension=floored_run or runs[pc.state_pension_rule],
            earnings_linked_guarantee=runs["earnings_link"],
            triple_lock=runs["triple_lock"],
            window=window,
            starting_ratio=starting_ratio,
            spend_bn=pc.spend_bn,
            state_pension_without_floor=runs[pc.state_pension_rule] if floored_run else None,
        )

    metadata = {
        "last_data_year": last_year,
        "first_projection_year": int(projection_years[0]),
        "reform_start_year": cfg.model.reform_start_year,
        "n_sims": cfg.model.n_sims,
        "seed": cfg.model.seed,
        "costing": {
            "spend_bn": round(spend_bn, 2),
            "income_tax_offset": cfg.costing.income_tax_offset,
            "reference_rule": cfg.outputs.reference_rule,
            "pensioner_projection": (
                None
                if caseload is None
                else {
                    "file": str(cfg.costing.pensioner_projection_file),
                    "mean_factor_after_reform": round(
                        float(caseload["factor"].iloc[timeline.reform_idx :].mean()), 4
                    ),
                }
            ),
        },
        "central_path": central_source,
        "long_run": long_run_info,
        "var": model.to_dict(),
        "calibration": calibration.to_dict(),
        "ons_series": [asdict(meta) for meta in series_meta],
        "obr": None if obr_inputs is None else _obr_metadata(obr_inputs),
    }
    return SimulationResult(
        timeline=timeline,
        runs=runs,
        model=model,
        calibration=calibration,
        central=central,
        central_source=central_source,
        long_run=long_run_info,
        tables=tables,
        metadata=metadata,
    )
