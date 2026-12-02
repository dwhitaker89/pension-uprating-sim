"""FT-1: align the model's savings from the reform with DWP's costing (pre-registered)."""

import dataclasses as dc
from pathlib import Path

import numpy as np
import openpyxl

import pensionsim.simulation as sim
from pensionsim.config import load_config
from pensionsim.metrics import Window, relative_ratio

REPO = Path(__file__).resolve().parents[2]
cfg = load_config(REPO / "config" / "default.toml", root=REPO)
cfg = dc.replace(cfg, outputs=dc.replace(cfg.outputs, plots=False))
res = sim.run_simulation(cfg)
tl = res.timeline
y0 = int(tl.years[0])
base = cfg.costing.base_year - y0
w = Window(tl.years, base, tl.first_projection_idx, tl.reform_idx)
spend = cfg.costing.state_pension_spend_bn * cfg.costing.flat_rate_share
tri = relative_ratio(res.runs["triple_lock"], w)
gov = relative_ratio(res.runs["anchored_triple_lock"], w)
E = res.runs["triple_lock"].earnings_index[:, 1:]  # aligned with ratio columns (after uprating t)

# GB population of State Pension age, ONS 2024-based principal projection (thousands, mid-year)
ws = openpyxl.load_workbook(
    REPO / "data/raw/ons/gbpppsummary2024.xlsx", read_only=True, data_only=True
)["PERSONS"]
rows = list(ws.iter_rows(values_only=True))
years = [int(v) for v in rows[45][1:] if v is not None]
pop = dict(zip(years, [float(v) for v in rows[48][1 : len(years) + 1]], strict=True))


def fy(t):
    """Fiscal year t as the mean of mid-years t and t+1."""
    return (pop[t] + pop[t + 1]) / 2


print(
    f"GB pension-age population: FY2026-27 {fy(2026):,.0f}k, FY2039-40 {fy(2039):,.0f}k, FY2049-50 {fy(2049):,.0f}k"
)

cpi = tl.cpi
dwp = {2039: (15.0, 11.0), 2049: (50.0, 30.0)}
cbp = {2039: 14.3, 2049: 55.7}
print(f"\nBase: £{spend:.1f}bn flat-rate spending in 2026-27; {cpi.shape[0]:,} paths")
for t, (dwp_nom, dwp_real) in dwp.items():
    j = t - y0
    s_earn = spend * (tri[:, j] - gov[:, j])  # 2026-27 earnings terms, fixed caseload
    cash_fixed = s_earn * E[:, j] / E[:, base]
    case = fy(t) / fy(2026)
    cash = cash_fixed * case
    # price level FY t vs FY 2025-26, approximated by September CPI: uprating inputs for 2027..t+1
    pidx = np.prod(1 + cpi[:, (2027 - y0) : (t + 1 - y0) + 1], axis=1)
    real = cash / pidx
    lo, hi = 0.75 * dwp_nom, 1.25 * dwp_nom
    m = float(cash.mean())
    print(f"\nFY{t}-{str(t + 1)[2:]} (uprating year {t}):")
    print(
        f"  earnings terms, fixed caseload: £{s_earn.mean():.2f}bn | cash, fixed caseload: £{cash_fixed.mean():.2f}bn"
    )
    print(
        f"  caseload factor {case:.4f} -> aligned cash: £{m:.2f}bn vs DWP £{dwp_nom:.0f}bn "
        f"({100 * (m / dwp_nom - 1):+.1f}%); band £{lo:.2f}bn to £{hi:.2f}bn -> {'inside' if lo <= m <= hi else 'OUTSIDE'}"
    )
    print(
        f"  10th-90th percentile of aligned cash: £{np.percentile(cash, 10):.1f}bn to £{np.percentile(cash, 90):.1f}bn"
    )
    print(
        f"  2025-26 prices (model CPI): £{real.mean():.2f}bn vs DWP £{dwp_real:.0f}bn ({100 * (real.mean() / dwp_real - 1):+.1f}%)"
    )
    print(f"  vs CBP calculator £{cbp[t]}bn: {100 * (m / cbp[t] - 1):+.1f}%")
    print(
        f"  mean earnings index vs 2026-27: x{float((E[:, j] / E[:, base]).mean()):.3f}; mean price index vs 2025-26: x{float(pidx.mean()):.3f}"
    )
