"""Compare the model's CBP look-back with the figures in CBP's report.

CBP, "Fix the triple lock to save it" (November 2025), gives two savings figures against the
triple lock: about GBP 6.2bn a year in 2030 ("nominal average saving across all of these
runs") and "over GBP 36 billion per annum by 2045". It does not say when the rule starts,
what spending it covers, or whether pensioner numbers grow. This script puts the model's
savings on each of those bases in turn, and re-runs the model with CBP's stated simulation
method (independent AR(1) processes for inflation and earnings) to test whether the
critique's comparisons depend on the process model.

Run from the repository root: uv run python review/cbp-check/cbp_report_check.py
Needs the OBR workbooks in data/raw/obr/ (see data/README.md).
"""

import dataclasses as dc
from pathlib import Path

import numpy as np

import pensionsim.simulation as sim
from pensionsim.config import Config, load_config
from pensionsim.history import load_caseload_factors
from pensionsim.metrics import Window, relative_ratio

REPO = Path(__file__).resolve().parents[2]
NET = 0.84
CBP_FIGURES = {2030: 6.2, 2045: 36.0}


def run(cfg: Config) -> dict[str, object]:
    res = sim.run_simulation(cfg)
    tl = res.timeline
    base = cfg.costing.base_year - int(tl.years[0])
    window = Window(tl.years, base, tl.first_projection_idx, tl.reform_idx)
    spend = cfg.costing.state_pension_spend_bn * cfg.costing.flat_rate_share
    caseload = load_caseload_factors(
        cfg.costing.pensioner_projection_file, tl.years, cfg.costing.base_year
    )["factor"].to_numpy()
    earnings = res.runs["triple_lock"].earnings_index[:, 1:]
    tri = relative_ratio(res.runs["triple_lock"], window)
    cbp = relative_ratio(res.runs["cbp_lookback"], window)
    by_year = {}
    for year in CBP_FIGURES:
        j = year - int(tl.years[0])
        model_basis = spend * (tri[:, j] - cbp[:, j])
        cash = model_basis * earnings[:, j] / earnings[:, base]
        by_year[year] = {
            "model basis": model_basis.mean(),
            "cash": cash.mean(),
            "cash, projected pensioners": (cash * caseload[j]).mean(),
            "cash, projected pensioners, all State Pension spending": (
                cash * caseload[j] / cfg.costing.flat_rate_share
            ).mean(),
        }
    summary = res.tables["summary"].set_index("rule")
    ref = cfg.outputs.reference_rule
    return {
        "by_year": by_year,
        "cbp_vs_reform": summary.loc["cbp_lookback", f"saving_vs_{ref}_avg_net_bn"],
        "proposal_vs_reform": summary.loc["proposal", f"saving_vs_{ref}_avg_net_bn"],
        "floor_cost": summary.loc["smoothed_earnings_link", f"saving_vs_{ref}_avg_net_bn"],
    }


def main() -> None:
    central = load_config(REPO / "config" / "default.toml", root=REPO)
    central = dc.replace(central, outputs=dc.replace(central.outputs, plots=False))
    cases = {
        "Central (rule starts April 2030)": central,
        "Rule starts April 2028": dc.replace(
            central, model=dc.replace(central.model, reform_start_year=2028)
        ),
        "CBP's process model (independent AR(1), start 2030)": dc.replace(
            central, model=dc.replace(central.model, wage_feedback=False)
        ),
    }
    for name, cfg in cases.items():
        out = run(cfg)
        print(f"\n== {name} ==")
        print("CBP look-back vs triple lock, gross GBP bn (mean across paths):")
        for year, values in out["by_year"].items():
            print(f"  {year} (CBP report: {CBP_FIGURES[year]:.1f}):")
            for basis, value in values.items():
                print(f"    {basis:<58} {value:6.2f}")
        print(
            "Net GBP bn a year, average from the reform start, against the reform: "
            f"CBP look-back {out['cbp_vs_reform']:.2f}, "
            f"proposal {out['proposal_vs_reform']:.2f}, "
            f"floor's cost {out['floor_cost']:.2f}, "
            f"proposal / CBP {out['proposal_vs_reform'] / out['cbp_vs_reform']:.2f}"
        )


if __name__ == "__main__":
    np.set_printoptions(precision=3)
    main()
