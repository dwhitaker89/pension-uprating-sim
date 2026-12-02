"""Run configuration, read from a TOML file and validated in one place."""

from __future__ import annotations

import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from pensionsim.rules import RULES

MONTHS = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")
_MISSING = object()


class ConfigError(ValueError):
    """Raised when the configuration is missing a value or holds an invalid one."""


@dataclass(frozen=True)
class OnsSeries:
    """An ONS time series and the month whose value sets each April uprating."""

    cdid: str
    dataset: str
    topic: str
    month: str

    @property
    def url(self) -> str:
        """JSON endpoint for the series on the ONS website."""
        return (
            f"https://www.ons.gov.uk/{self.topic}/timeseries/"
            f"{self.cdid.lower()}/{self.dataset.lower()}/data"
        )


@dataclass(frozen=True)
class DataConfig:
    raw_dir: Path
    reference_dir: Path
    history_start_year: int
    cpi: OnsSeries
    earnings: OnsSeries


@dataclass(frozen=True)
class ObrConfig:
    hofd_file: Path
    cpi_sheet: str
    earnings_sheet: str | None
    header_row: int
    first_data_row: int
    lted_file: Path
    lted_sheet: str | None
    central_source: str
    efo_file: Path
    efo_cpi_sheet: str
    efo_earnings_sheet: str
    central_vintage: str | None
    fade_years: int
    use_forecast_paths: bool
    calibrate_to_forecast_errors: bool
    max_error_horizon: int
    error_vintages_from: int
    outturn_lag_months: int


@dataclass(frozen=True)
class LongRunConfig:
    """Long-run values as decimals; None means take them from the LTED workbook."""

    cpi: float | None
    earnings: float | None


@dataclass(frozen=True)
class ModelConfig:
    n_sims: int
    seed: int
    end_year: int
    reform_start_year: int
    wage_feedback: bool


@dataclass(frozen=True)
class RulesConfig:
    compare: tuple[str, ...]
    lookback_window: int
    earnings_smoothing_years: int
    floor: float
    real_cut_cap: float


@dataclass(frozen=True)
class PensionCreditConfig:
    enabled: bool
    guarantee_rule: str
    state_pension_rule: str
    guarantee_weekly: float
    full_new_state_pension_weekly: float
    spend_bn: float | None
    floor_state_pension_at_guarantee: bool


@dataclass(frozen=True)
class CostingConfig:
    state_pension_spend_bn: float
    base_year: int
    flat_rate_share: float
    income_tax_offset: float
    pensioner_projection_file: Path | None = None


@dataclass(frozen=True)
class OutputConfig:
    dir: Path
    jump_threshold: float
    report_years: tuple[int, ...]
    reference_rule: str
    plots: bool


@dataclass(frozen=True)
class BacktestConfig:
    first_vintage_year: int
    n_sims: int
    max_years: int
    rules: tuple[str, ...]


@dataclass(frozen=True)
class DemoConfig:
    earnings_growth: float
    cpi: float
    spike_cpi: float
    years: int
    spike_year: int


@dataclass(frozen=True)
class Config:
    """Validated configuration for every command."""

    data: DataConfig
    obr: ObrConfig
    long_run: LongRunConfig
    model: ModelConfig
    rules: RulesConfig
    pension_credit: PensionCreditConfig
    costing: CostingConfig
    outputs: OutputConfig
    backtest: BacktestConfig
    demo: DemoConfig
    source: Path

    def to_dict(self) -> dict[str, Any]:
        """Plain dictionary of the configuration, with paths as strings, for run metadata."""
        return _stringify(asdict(self))


def _stringify(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _stringify(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [_stringify(item) for item in value]
    if isinstance(value, Path):
        return str(value)
    return value


def _table(raw: dict[str, Any], name: str) -> dict[str, Any]:
    value = raw.get(name, {})
    if not isinstance(value, dict):
        raise ConfigError(f"[{name}] must be a table")
    return value


def _get(table: dict[str, Any], key: str, kind: type, where: str, default: Any = _MISSING) -> Any:
    if key not in table:
        if default is _MISSING:
            raise ConfigError(f"Missing '{key}' in [{where}]")
        return default
    value = table[key]
    if kind is float and isinstance(value, int) and not isinstance(value, bool):
        value = float(value)
    if kind in (int, float) and isinstance(value, bool):
        raise ConfigError(f"'{key}' in [{where}] must be a number")
    if not isinstance(value, kind):
        raise ConfigError(
            f"'{key}' in [{where}] must be {kind.__name__}, got {type(value).__name__}"
        )
    return value


def _optional_text(table: dict[str, Any], key: str, where: str) -> str | None:
    text = _get(table, key, str, where, default="").strip()
    return text or None


def _rule_list(table: dict[str, Any], key: str, where: str) -> tuple[str, ...]:
    names = _get(table, key, list, where)
    if not names or not all(isinstance(name, str) for name in names):
        raise ConfigError(f"'{key}' in [{where}] must be a non-empty list of rule names")
    for name in names:
        _check_rule(name, f"{where}.{key}")
    return tuple(names)


def _check_rule(name: str, where: str) -> str:
    if name not in RULES:
        raise ConfigError(f"Unknown rule '{name}' in {where}. Known rules: {', '.join(RULES)}")
    return name


def _ons_series(table: dict[str, Any], where: str) -> OnsSeries:
    month = _get(table, "month", str, where).upper()
    if month not in MONTHS:
        raise ConfigError(f"'month' in [{where}] must be one of {', '.join(MONTHS)}")
    return OnsSeries(
        cdid=_get(table, "cdid", str, where).upper(),
        dataset=_get(table, "dataset", str, where).upper(),
        topic=_get(table, "topic", str, where).strip("/"),
        month=month,
    )


def _check(condition: bool, message: str) -> None:
    if not condition:
        raise ConfigError(message)


def load_config(path: Path, root: Path | None = None) -> Config:
    """Read and validate a TOML configuration file.

    Args:
        path: Path to the TOML file.
        root: Directory that relative paths in the file are resolved against. Defaults to the
            current working directory.

    Returns:
        The validated configuration.

    Raises:
        ConfigError: If the file is missing, malformed or holds an invalid value.
    """
    if not path.is_file():
        raise ConfigError(f"Configuration file not found: {path}")
    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"Could not parse {path}: {exc}") from exc
    base = (root or Path.cwd()).resolve()

    def resolve(text: str) -> Path:
        candidate = Path(text)
        return candidate if candidate.is_absolute() else base / candidate

    data_t = _table(raw, "data")
    data = DataConfig(
        raw_dir=resolve(_get(data_t, "raw_dir", str, "data")),
        reference_dir=resolve(_get(data_t, "reference_dir", str, "data")),
        history_start_year=_get(data_t, "history_start_year", int, "data"),
        cpi=_ons_series(_table(data_t, "cpi"), "data.cpi"),
        earnings=_ons_series(_table(data_t, "earnings"), "data.earnings"),
    )

    obr_t = _table(raw, "obr")
    obr = ObrConfig(
        hofd_file=resolve(_get(obr_t, "hofd_file", str, "obr")),
        cpi_sheet=_get(obr_t, "cpi_sheet", str, "obr"),
        earnings_sheet=_optional_text(obr_t, "earnings_sheet", "obr"),
        header_row=_get(obr_t, "header_row", int, "obr"),
        first_data_row=_get(obr_t, "first_data_row", int, "obr"),
        lted_file=resolve(_get(obr_t, "lted_file", str, "obr")),
        lted_sheet=_optional_text(obr_t, "lted_sheet", "obr"),
        central_source=_get(obr_t, "central_source", str, "obr", default="hofd").lower(),
        efo_file=resolve(_get(obr_t, "efo_file", str, "obr", default="")),
        efo_cpi_sheet=_get(obr_t, "efo_cpi_sheet", str, "obr", default="1.7"),
        efo_earnings_sheet=_get(obr_t, "efo_earnings_sheet", str, "obr", default="1.6"),
        central_vintage=_optional_text(obr_t, "central_vintage", "obr"),
        fade_years=_get(obr_t, "fade_years", int, "obr"),
        use_forecast_paths=_get(obr_t, "use_forecast_paths", bool, "obr"),
        calibrate_to_forecast_errors=_get(obr_t, "calibrate_to_forecast_errors", bool, "obr"),
        max_error_horizon=_get(obr_t, "max_error_horizon", int, "obr"),
        error_vintages_from=_get(obr_t, "error_vintages_from", int, "obr"),
        outturn_lag_months=_get(obr_t, "outturn_lag_months", int, "obr"),
    )
    _check(obr.header_row >= 1, "[obr] header_row must be at least 1")
    _check(obr.first_data_row > obr.header_row, "[obr] first_data_row must follow header_row")
    _check(obr.central_source in ("efo", "hofd"), "[obr] central_source must be 'efo' or 'hofd'")
    _check(obr.fade_years >= 0, "[obr] fade_years cannot be negative")
    _check(1 <= obr.max_error_horizon <= 10, "[obr] max_error_horizon must be between 1 and 10")

    long_t = _table(raw, "long_run")
    cpi_pct = _get(long_t, "cpi_pct", float, "long_run", default=None)
    earnings_pct = _get(long_t, "earnings_pct", float, "long_run", default=None)
    long_run = LongRunConfig(
        cpi=None if cpi_pct is None else cpi_pct / 100.0,
        earnings=None if earnings_pct is None else earnings_pct / 100.0,
    )

    model_t = _table(raw, "model")
    model = ModelConfig(
        n_sims=_get(model_t, "n_sims", int, "model"),
        seed=_get(model_t, "seed", int, "model"),
        end_year=_get(model_t, "end_year", int, "model"),
        reform_start_year=_get(model_t, "reform_start_year", int, "model"),
        wage_feedback=_get(model_t, "wage_feedback", bool, "model"),
    )
    _check(model.n_sims >= 100, "[model] n_sims must be at least 100")
    _check(model.end_year > model.reform_start_year, "[model] end_year must follow reform_start")

    rules_t = _table(raw, "rules")
    rules = RulesConfig(
        compare=_rule_list(rules_t, "compare", "rules"),
        lookback_window=_get(rules_t, "lookback_window", int, "rules"),
        earnings_smoothing_years=_get(rules_t, "earnings_smoothing_years", int, "rules"),
        floor=_get(rules_t, "floor_pct", float, "rules") / 100.0,
        real_cut_cap=_get(rules_t, "real_cut_cap_pct", float, "rules", default=2.0) / 100.0,
    )
    _check(rules.lookback_window >= 2, "[rules] lookback_window must be at least 2")
    _check(rules.earnings_smoothing_years >= 1, "[rules] earnings_smoothing_years must be >= 1")
    _check(-0.05 <= rules.floor <= 0.10, "[rules] floor_pct must be between -5 and 10")
    _check(0 <= rules.real_cut_cap <= 0.10, "[rules] real_cut_cap_pct must be between 0 and 10")

    pc_t = _table(raw, "pension_credit")
    pension_credit = PensionCreditConfig(
        enabled=_get(pc_t, "enabled", bool, "pension_credit"),
        guarantee_rule=_check_rule(
            _get(pc_t, "guarantee_rule", str, "pension_credit"), "pension_credit.guarantee_rule"
        ),
        state_pension_rule=_check_rule(
            _get(pc_t, "state_pension_rule", str, "pension_credit"),
            "pension_credit.state_pension_rule",
        ),
        guarantee_weekly=_get(pc_t, "guarantee_weekly", float, "pension_credit"),
        full_new_state_pension_weekly=_get(
            pc_t, "full_new_state_pension_weekly", float, "pension_credit"
        ),
        spend_bn=_get(pc_t, "spend_bn", float, "pension_credit", default=None),
        floor_state_pension_at_guarantee=_get(
            pc_t, "floor_state_pension_at_guarantee", bool, "pension_credit", default=False
        ),
    )
    _check(pension_credit.guarantee_weekly > 0, "[pension_credit] guarantee_weekly must be > 0")
    _check(
        pension_credit.full_new_state_pension_weekly > 0,
        "[pension_credit] full_new_state_pension_weekly must be > 0",
    )

    cost_t = _table(raw, "costing")
    costing = CostingConfig(
        state_pension_spend_bn=_get(cost_t, "state_pension_spend_bn", float, "costing"),
        base_year=_get(cost_t, "base_year", int, "costing"),
        flat_rate_share=_get(cost_t, "flat_rate_share", float, "costing"),
        income_tax_offset=_get(cost_t, "income_tax_offset", float, "costing", default=0.0),
        pensioner_projection_file=(
            resolve(projection)
            if (projection := _optional_text(cost_t, "pensioner_projection_file", "costing"))
            else None
        ),
    )
    _check(0 < costing.flat_rate_share <= 1, "[costing] flat_rate_share must be in (0, 1]")
    _check(0 <= costing.income_tax_offset < 1, "[costing] income_tax_offset must be in [0, 1)")
    _check(
        costing.base_year < model.reform_start_year,
        "[costing] base_year must be before [model] reform_start_year",
    )

    out_t = _table(raw, "outputs")
    report_years = _get(out_t, "report_years", list, "outputs")
    _check(
        all(isinstance(year, int) for year in report_years),
        "[outputs] report_years must be a list of years",
    )
    outputs = OutputConfig(
        dir=resolve(_get(out_t, "dir", str, "outputs")),
        jump_threshold=_get(out_t, "jump_threshold_pp", float, "outputs") / 100.0,
        report_years=tuple(sorted(report_years)),
        reference_rule=_check_rule(
            _get(out_t, "reference_rule", str, "outputs"), "outputs.reference_rule"
        ),
        plots=_get(out_t, "plots", bool, "outputs"),
    )

    back_t = _table(raw, "backtest")
    backtest = BacktestConfig(
        first_vintage_year=_get(back_t, "first_vintage_year", int, "backtest"),
        n_sims=_get(back_t, "n_sims", int, "backtest"),
        max_years=_get(back_t, "max_years", int, "backtest"),
        rules=_rule_list(back_t, "rules", "backtest"),
    )
    _check(backtest.n_sims >= 100, "[backtest] n_sims must be at least 100")
    _check(backtest.max_years >= 1, "[backtest] max_years must be at least 1")

    demo_t = _table(raw, "demo")
    demo = DemoConfig(
        earnings_growth=_get(demo_t, "earnings_growth_pct", float, "demo") / 100.0,
        cpi=_get(demo_t, "cpi_pct", float, "demo") / 100.0,
        spike_cpi=_get(demo_t, "spike_cpi_pct", float, "demo") / 100.0,
        years=_get(demo_t, "years", int, "demo"),
        spike_year=_get(demo_t, "spike_year", int, "demo"),
    )
    _check(0 <= demo.spike_year < demo.years, "[demo] spike_year must fall within the years")

    return Config(
        data=data,
        obr=obr,
        long_run=long_run,
        model=model,
        rules=rules,
        pension_credit=pension_credit,
        costing=costing,
        outputs=outputs,
        backtest=backtest,
        demo=demo,
        source=path.resolve(),
    )
