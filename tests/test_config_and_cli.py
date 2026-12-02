from pathlib import Path

import pandas as pd
import pytest

from pensionsim.cli import main
from pensionsim.config import ConfigError, load_config
from pensionsim.demo import spike_echo
from pensionsim.plotting import plot_spike_echo
from pensionsim.rules import RuleParams

REPO = Path(__file__).resolve().parents[1]
DEFAULT = REPO / "config" / "default.toml"


def test_default_config_loads_and_converts_units() -> None:
    cfg = load_config(DEFAULT, root=REPO)
    assert cfg.rules.floor == pytest.approx(0.025)
    assert cfg.long_run.cpi == pytest.approx(0.02)
    assert cfg.long_run.earnings == pytest.approx(0.03755)
    assert cfg.obr.central_source == "efo"
    assert cfg.rules.real_cut_cap == pytest.approx(0.02)
    assert cfg.costing.flat_rate_share == pytest.approx(0.85)
    assert cfg.costing.income_tax_offset == pytest.approx(0.16)
    assert cfg.costing.pensioner_projection_file == (
        REPO / "data" / "reference" / "ons_pension_age_population.csv"
    )
    assert cfg.costing.pensioner_projection_file.is_file()
    assert cfg.pension_credit.state_pension_rule == "anchored_earnings_link"
    assert cfg.pension_credit.floor_state_pension_at_guarantee
    assert cfg.obr.earnings_sheet == "Earnings"
    assert cfg.data.raw_dir == REPO / "data" / "raw"
    assert "cbp_lookback" in cfg.rules.compare


def test_invalid_rule_is_rejected(tmp_path: Path) -> None:
    text = DEFAULT.read_text(encoding="utf-8").replace('"double_lock",', '"quadruple_lock",')
    path = tmp_path / "bad.toml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ConfigError, match="quadruple_lock"):
        load_config(path)


def test_invalid_central_source_is_rejected(tmp_path: Path) -> None:
    text = DEFAULT.read_text(encoding="utf-8").replace(
        'central_source = "efo"', 'central_source = "guess"'
    )
    path = tmp_path / "bad.toml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ConfigError, match="central_source"):
        load_config(path)


def test_invalid_income_tax_offset_is_rejected(tmp_path: Path) -> None:
    text = DEFAULT.read_text(encoding="utf-8").replace(
        "income_tax_offset = 0.16", "income_tax_offset = 1.5"
    )
    path = tmp_path / "bad.toml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ConfigError, match="income_tax_offset"):
        load_config(path)


def test_missing_config_file(tmp_path: Path) -> None:
    with pytest.raises(ConfigError):
        load_config(tmp_path / "absent.toml")


def test_spike_echo_demo_and_chart(tmp_path: Path) -> None:
    cfg = load_config(DEFAULT, root=REPO)
    frame = spike_echo(cfg.demo, RuleParams())
    lookback = frame[frame["rule"] == "cbp_lookback"].set_index("year")["uprating_pct"]
    assert lookback.loc[20] == pytest.approx(10.0)
    assert plot_spike_echo(frame, tmp_path / "echo.png").is_file()


def test_cli_demo_writes_outputs(tmp_path: Path) -> None:
    code = main(["--config", str(DEFAULT), "--root", str(tmp_path), "demo", "--no-plots"])
    assert code == 0
    table = pd.read_csv(tmp_path / "outputs" / "demo_spike_echo.csv")
    assert set(table["rule"]) == {"triple_lock", "cbp_lookback", "anchored_triple_lock"}


def test_cli_reports_missing_data(tmp_path: Path) -> None:
    code = main(["--config", str(DEFAULT), "--root", str(tmp_path), "simulate", "--no-plots"])
    assert code == 1


def test_cli_rejects_tiny_simulation(tmp_path: Path) -> None:
    code = main(["--config", str(DEFAULT), "--root", str(tmp_path), "simulate", "--n-sims", "5"])
    assert code == 1
