"""FT-2: back-cast the reform's rules over 2011-2026 and compare with the IFS (pre-registered)."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

import pensionsim.simulation as sim
from pensionsim.config import load_config
from pensionsim.rules import run_rule

REPO = Path(__file__).resolve().parents[2]
cfg = load_config(REPO / "config" / "default.toml", root=REPO)
inputs, _ = sim.load_inputs(cfg)
off = (
    pd.read_csv(REPO / "data/reference/official_upratings.csv").set_index("uprating_year")[
        "rate_pct"
    ]
    / 100
)
off.loc[2011] = 0.046  # April 2011: RPI 4.6% (£97.65 to £102.15)
years = list(range(2011, 2027))
cpi = inputs.loc[years, "cpi"].to_numpy()
earn = inputs.loc[years, "earnings"].to_numpy()
BASE = 130.9

A = np.prod(1 + off.loc[years].to_numpy())  # actual State Pension growth, April 2010 to April 2026
E = np.prod(1 + earn)  # earnings indexation


def new_rule(cpi_in):
    level, earnings_level, ups = 1.0, 1.0, []
    for c, g in zip(cpi_in, earn, strict=True):
        earnings_level *= 1 + g
        catch = earnings_level / level - 1
        u = max(c, 0.025, catch)
        ups.append((u, c, catch))
        level *= 1 + u
    return level, ups


P_cpi, ups = new_rule(cpi)
P_rpi, _ = new_rule(np.r_[0.046, cpi[1:]])
pkg = run_rule("anchored_triple_lock", cpi, earn, sim.rule_params(cfg), reform_idx=0)
print("package rule matches own rebuild:", bool(np.isclose(pkg.pension[0, -1], P_cpi)))

with open(REPO / "data/raw/ons/d7g7.json") as fh:
    d = json.load(fh)
apr = {int(m["year"]): float(m["value"]) / 100 for m in d["months"] if m["month"] == "April"}
cpi_chain = np.prod([1 + apr[y] for y in range(2011, 2027)])

print(f"\nInputs 2011-2026: CPI {np.round(100 * cpi, 1).tolist()}")
print(f"                  AWE {np.round(100 * earn, 1).tolist()}")
print(
    f"Growth April 2010 to April 2026: actual x{A:.4f}, earnings x{E:.4f}, new rule x{P_cpi:.4f} (RPI-2011 variant x{P_rpi:.4f}), CPI x{cpi_chain:.4f}"
)
a = BASE * (1 - E / A)
b = BASE * (1 - P_cpi / A)
b_rpi = BASE * (1 - P_rpi / A)
c = P_cpi / cpi_chain - 1
c_rpi = P_rpi / cpi_chain - 1
print(
    f"\n(a) old triple lock vs earnings indexation, 2026-27: £{a:.2f}bn (IFS £16bn; band £12.8bn to £19.2bn) -> {'inside' if 12.8 <= a <= 19.2 else 'OUTSIDE'}"
)
print(
    f"(b) new rules vs actual, 2026-27: £{b:.2f}bn lower (IFS £9bn; band £7.2bn to £10.8bn) -> {'inside' if 7.2 <= b <= 10.8 else 'OUTSIDE'}   [RPI-2011 variant £{b_rpi:.2f}bn]"
)
print(
    f"(c) real growth under new rules, 2010 to 2026: {100 * c:.2f}% (IFS 6%; band 4% to 8%) -> {'inside' if 0.04 <= c <= 0.08 else 'OUTSIDE'}   [RPI-2011 variant {100 * c_rpi:.2f}%]"
)
floor_years = [
    y for y, (u, cc, ca) in zip(years, ups, strict=True) if u == 0.025 and cc < 0.025 and ca < 0.025
]
print(
    f"\nUnregistered: 2.5% sets the new rule's rise in {len(floor_years)} of 16 years: {floor_years}"
)
print(
    "new-rule upratings:", [(y, round(100 * u, 2)) for y, (u, _, _) in zip(years, ups, strict=True)]
)
