"""Command-line entry point: ``pensionsim <command>``."""

from __future__ import annotations

import argparse
import logging
import sys
import urllib.error
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

import pandas as pd

from pensionsim.backtest import run_backtest
from pensionsim.config import Config, ConfigError, load_config
from pensionsim.data import obr, ons
from pensionsim.demo import spike_echo
from pensionsim.history import compare_triple_lock, load_official_upratings
from pensionsim.outputs import (
    run_metadata,
    savings_markdown,
    write_metadata,
    write_tables,
    write_text,
)
from pensionsim.processes import fit_var1
from pensionsim.simulation import (
    PROPOSAL,
    calibrate,
    load_inputs,
    resolve_long_run,
    rule_params,
    run_simulation,
)

logger = logging.getLogger("pensionsim")


def summary_columns(reference_rule: str) -> list[str]:
    """Columns of the summary table printed by ``simulate``."""
    return [
        "rule",
        "ratio_change_end_mean_pct",
        "cost_vs_triple_lock_avg_pct",
        f"cost_vs_{reference_rule}_avg_pct",
        f"saving_vs_{reference_rule}_avg_net_bn",
        "paths_with_catch_up_jump_pct",
        "real_terms_cut_years_pct",
    ]


def _fetch_ons(cfg: Config, args: argparse.Namespace) -> None:
    for spec in (cfg.data.cpi, cfg.data.earnings):
        path = ons.download_series(spec, cfg.data.raw_dir)
        print(f"Saved {spec.cdid} to {path}")


def _validate(cfg: Config, args: argparse.Namespace) -> None:
    inputs, _ = load_inputs(cfg)
    official = load_official_upratings(cfg.data.reference_dir)
    table = compare_triple_lock(inputs, official, floor=cfg.rules.floor)
    with pd.option_context("display.width", 120, "display.max_columns", 10):
        print(table.to_string(float_format=lambda value: f"{value:.1f}"))
    write_tables({"validation": table.reset_index()}, cfg.outputs.dir)


def _inspect_obr(cfg: Config, args: argparse.Namespace) -> None:
    if not cfg.obr.hofd_file.is_file():
        raise FileNotFoundError(f"{cfg.obr.hofd_file} not found. See data/README.md.")
    summary = obr.describe_workbook(cfg.obr.hofd_file, cfg.obr.header_row, cfg.obr.first_data_row)
    with pd.option_context("display.width", 160, "display.max_colwidth", 80):
        print(summary.to_string(index=False))
    found = obr.read_long_run(cfg.obr.lted_file, cfg.obr.lted_sheet)
    if found:
        print("Long run:", {key: f"{value * 100:.2f}%" for key, value in found.items()})
    if cfg.obr.efo_file.is_file():
        path, label = obr.read_efo_quarterly(
            cfg.obr.efo_file,
            cpi_sheet=cfg.obr.efo_cpi_sheet,
            earnings_sheet=cfg.obr.efo_earnings_sheet,
        )
        print(f"{label}, mapped to uprating years (per cent):")
        print((path * 100).round(2).tail(8).to_string())


def _simulate(cfg: Config, args: argparse.Namespace) -> None:
    result = run_simulation(cfg, load_obr=not args.no_obr)
    out_dir = cfg.outputs.dir
    write_tables(result.tables, out_dir)
    write_metadata(run_metadata(cfg, result.metadata), out_dir)
    write_text(
        savings_markdown(
            result.tables["savings_table"],
            reference_rule=cfg.outputs.reference_rule,
            period=(cfg.model.reform_start_year, int(result.timeline.years[-1])),
            n_sims=cfg.model.n_sims,
            income_tax_offset=cfg.costing.income_tax_offset,
        ),
        out_dir,
        "savings_table.md",
    )
    if cfg.outputs.plots and not args.no_plots:
        from pensionsim.plotting import plot_ratio_fan

        rules = list(dict.fromkeys(["triple_lock", *cfg.rules.compare]))
        if PROPOSAL in result.runs:
            rules.append(PROPOSAL)
        plot_ratio_fan(
            result.tables["ratio_percentiles"],
            rules,
            cfg.costing.base_year,
            out_dir / "ratio_fan.png",
        )
    summary = result.tables["summary"][summary_columns(cfg.outputs.reference_rule)]
    print(f"Central path: {result.central_source}")
    print(f"Shocks: {result.calibration.source}")
    print(summary.to_string(index=False, float_format=lambda value: f"{value:.2f}"))
    if "pension_credit" in result.tables:
        print(
            result.tables["pension_credit"].to_string(
                index=False, float_format=lambda v: f"{v:.3f}"
            )
        )
    print(f"Outputs written to {out_dir}")


def _backtest(cfg: Config, args: argparse.Namespace) -> None:
    obr_inputs = obr.load_obr_inputs(cfg.obr)
    if obr_inputs is None:
        raise FileNotFoundError("The backtest needs the OBR forecasts database; see data/README.md")
    inputs, _ = load_inputs(cfg)
    official = load_official_upratings(cfg.data.reference_dir)
    model = fit_var1(
        inputs.loc[inputs.index >= cfg.data.history_start_year],
        wage_feedback=cfg.model.wage_feedback,
    )
    long_run, long_run_info = resolve_long_run(cfg)
    calibration, _ = calibrate(cfg, model, obr_inputs)
    result = run_backtest(
        cfg,
        inputs=inputs,
        official=official,
        vintages=obr_inputs.vintages,
        full_model=model,
        scales=calibration.scales,
        long_run=long_run,
    )
    write_tables(
        {"detail": result.detail, "summary": result.summary}, cfg.outputs.dir, prefix="backtest_"
    )
    write_metadata(
        run_metadata(
            cfg,
            {
                "long_run": long_run_info,
                "calibration": calibration.to_dict(),
                "var": model.to_dict(),
            },
        ),
        cfg.outputs.dir,
        name="backtest_metadata.json",
    )
    print(result.summary.to_string(index=False, float_format=lambda value: f"{value:.2f}"))


def _demo(cfg: Config, args: argparse.Namespace) -> None:
    frame = spike_echo(cfg.demo, rule_params(cfg))
    write_tables({"demo_spike_echo": frame}, cfg.outputs.dir)
    if cfg.outputs.plots and not args.no_plots:
        from pensionsim.plotting import plot_spike_echo

        plot_spike_echo(frame, cfg.outputs.dir / "demo_spike_echo.png")
    spike = cfg.demo.spike_year
    years = [spike, spike + 1, spike + 10, spike + 20]
    view = frame[frame["year"].isin(years)].pivot(
        index="year", columns="rule", values="uprating_pct"
    )
    print("Uprating (%) in the spike year, the year after, and 10 and 20 years later:")
    print(view.to_string(float_format=lambda value: f"{value:.1f}"))


COMMANDS = {
    "fetch-ons": (_fetch_ons, "Download the ONS CPI and earnings series"),
    "validate": (_validate, "Compare the triple lock from ONS data with official upratings"),
    "inspect-obr": (_inspect_obr, "List the sheets in the OBR forecasts database"),
    "simulate": (_simulate, "Run the stochastic simulation of every rule"),
    "backtest": (_backtest, "Backtest the rules from past OBR forecasts"),
    "demo": (_demo, "Show how each rule responds to one inflation spike"),
}


def build_parser() -> argparse.ArgumentParser:
    """Argument parser for every command."""
    parser = argparse.ArgumentParser(prog="pensionsim", description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("config/default.toml"))
    parser.add_argument("--root", type=Path, default=None, help="Base for relative paths")
    parser.add_argument("-v", "--verbose", action="store_true")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, (_, help_text) in COMMANDS.items():
        command = commands.add_parser(name, help=help_text)
        if name in ("simulate", "backtest"):
            command.add_argument("--n-sims", type=int, default=None)
            command.add_argument("--seed", type=int, default=None)
        if name in ("simulate", "demo"):
            command.add_argument("--no-plots", action="store_true")
        if name == "simulate":
            command.add_argument("--no-obr", action="store_true", help="Ignore the OBR workbook")
    return parser


def _apply_overrides(cfg: Config, args: argparse.Namespace) -> Config:
    n_sims = getattr(args, "n_sims", None)
    seed = getattr(args, "seed", None)
    if n_sims is not None and n_sims < 100:
        raise ConfigError("--n-sims must be at least 100")
    if args.command == "simulate" and (n_sims or seed is not None):
        cfg = replace(
            cfg,
            model=replace(
                cfg.model,
                n_sims=n_sims or cfg.model.n_sims,
                seed=cfg.model.seed if seed is None else seed,
            ),
        )
    if args.command == "backtest":
        if n_sims:
            cfg = replace(cfg, backtest=replace(cfg.backtest, n_sims=n_sims))
        if seed is not None:
            cfg = replace(cfg, model=replace(cfg.model, seed=seed))
    return cfg


def main(argv: Sequence[str] | None = None) -> int:
    """Run a command and return the process exit code."""
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )
    try:
        cfg = _apply_overrides(load_config(args.config, root=args.root), args)
        COMMANDS[args.command][0](cfg, args)
    except (ConfigError, FileNotFoundError, ValueError, KeyError, urllib.error.URLError) as exc:
        logger.error("%s", exc)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
