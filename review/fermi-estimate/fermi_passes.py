"""Three Fermi passes for (A) the cost of the reform's 2.5% floor and (B) the proposal's saving
against the reform. Written from scratch: no pensionsim imports, no simulation outputs.

Common basis: average over the years after the reform starts, level gaps relative to earnings,
times the triple-locked base (£130.9bn, 2026-27) times 0.84 (net of 16% income tax).
"""

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
BASE, NET, FLOOR, GUAR = 130.9, 0.84, 0.025, 238.00 / 241.30


def ons(series, month):
    with open(ROOT / f"data/raw/ons/{series}.json") as fh:
        d = json.load(fh)
    return {int(m["year"]) + 1: float(m["value"]) / 100 for m in d["months"] if m["month"] == month}


def run_rules(cpi, earn):
    """Levels (relative to the earnings index) under the reform, the reform without the floor, and the proposal.

    cpi, earn: arrays (paths, years) of uprating inputs from the reform's first year.
    """
    n, t_max = cpi.shape
    e = np.ones(n)
    reform, smooth, prop, guar = np.ones(n), np.ones(n), np.ones(n), np.full(n, GUAR)
    out = {k: np.empty((n, t_max)) for k in ("reform", "smooth", "prop")}
    for t in range(t_max):
        e = e * (1 + earn[:, t])
        reform = reform * (1 + np.maximum.reduce([cpi[:, t], np.full(n, FLOOR), e / reform - 1]))
        smooth = smooth * (1 + np.maximum.reduce([cpi[:, t], e / smooth - 1, np.zeros(n)]))
        guar = guar * (1 + np.maximum.reduce([cpi[:, t], GUAR * e / guar - 1, np.zeros(n)]))
        prop = np.maximum(prop * (1 + np.maximum(e / prop - 1, 0)), guar)
        for k, v in (("reform", reform), ("smooth", smooth), ("prop", prop)):
            out[k][:, t] = v / e
    return out


def savings(levels):
    a = BASE * NET * float((levels["reform"] - levels["smooth"]).mean())
    b = BASE * NET * float((levels["reform"] - levels["prop"]).mean())
    return a, b


# Pass B: bottom-up. Each year is a draw of CPI and earnings around the OBR long run; the cost
# builds up from how often each rule's floor binds and how long the excess lasts.
rng = np.random.default_rng(7)
n, years = 20000, 31
for sd, rho in ((2.0, 0.3), (1.5, 0.3), (2.0, 0.0)):
    z1, z2 = rng.standard_normal((2, n, years))
    cpi = 0.020 + sd / 100 * z1
    earn = 0.03755 + sd / 100 * (rho * z1 + np.sqrt(1 - rho**2) * z2)
    lv = run_rules(cpi, earn)
    a, b = savings(lv)
    print(
        f"Pass B bottom-up (iid shocks sd {sd}pt, corr {rho}): A floor £{a:.2f}bn | B proposal £{b:.2f}bn"
    )

# Pass C: analogy. Actual uprating inputs (September CPI, May-July AWE) as the reference class,
# reform anchored at each start year from 2003 to 2018, ten-year windows.
cpi_h, awe_h = ons("d7g7", "September"), ons("kac3", "July")
yrs = [y for y in range(2003, 2028) if y in cpi_h and y in awe_h]
res = []
for s in range(2003, 2019):
    w = [y for y in yrs if s <= y < s + 10]
    lv = run_rules(np.array([[cpi_h[y] for y in w]]), np.array([[awe_h[y] for y in w]]))
    res.append(savings(lv))
res = np.array(res)
print(
    f"Pass C analogy (history 2003-2027, 16 ten-year windows): A £{res[:, 0].mean():.2f}bn "
    f"(range {res[:, 0].min():.2f} to {res[:, 0].max():.2f}) | B £{res[:, 1].mean():.2f}bn "
    f"(range {res[:, 1].min():.2f} to {res[:, 1].max():.2f})"
)
print(
    f"   history means: CPI {100 * np.mean([cpi_h[y] for y in yrs]):.2f}%, AWE {100 * np.mean([awe_h[y] for y in yrs]):.2f}%"
)

# Pass A: top-down from published aggregates. IFS: old triple lock +£16bn vs earnings indexation
# by 2026-27; new rules £9bn below actual. So the reform ends 16 years about £7bn (5.3%) above an
# earnings link. Take the time-average of that excess as half the end value (it builds roughly
# linearly from zero), and split it between floor and CPI leg in proportion to the excess each
# contributed in the IFS period (floor years vs CPI years under the new rule).
end_excess = (16 - 9) / BASE
avg_excess = end_excess / 2
w = list(range(2011, 2027))
lv = run_rules(np.array([[cpi_h[y] for y in w]]), np.array([[awe_h[y] for y in w]]))
floor_part = float((lv["reform"] - lv["smooth"])[0].mean())
total_part = float((lv["reform"] - 1)[0].mean())
share = floor_part / total_part
print(
    f"Pass A top-down: IFS end excess {100 * end_excess:.1f}%, average {100 * avg_excess:.1f}%; "
    f"floor share {100 * share:.0f}% -> A £{BASE * NET * avg_excess * share:.2f}bn | "
    f"B (excess over an earnings link, less the guarantee's CPI protection) about £{BASE * NET * avg_excess * 0.9:.2f}bn"
)

# Reconciliation: which differences between Pass B and the simulation close the gap?
path = {
    2030: (2.137, 2.276),
    2031: (1.968, 2.478),
    2032: (2.000, 2.609),
    2033: (2.000, 2.838),
    2034: (2.000, 3.067),
    2035: (2.000, 3.297),
    2036: (2.000, 3.526),
}  # OBR-based central path, from central_path.csv
mean_cpi = np.array([path.get(2030 + t, (2.0, 3.755))[0] / 100 for t in range(years)])
mean_earn = np.array([path.get(2030 + t, (2.0, 3.755))[1] / 100 for t in range(years)])


def pass_b(cpi_mean, earn_mean, sd_c, sd_e, rho, phi, seed=11):
    g = np.random.default_rng(seed)
    z1, z2 = g.standard_normal((2, n, years))
    ec, ee = np.zeros(n), np.zeros(n)
    cpi, earn = np.empty((n, years)), np.empty((n, years))
    for t in range(years):
        ec = phi * ec + np.sqrt(1 - phi**2) * sd_c / 100 * z1[:, t]
        ee = phi * ee + np.sqrt(1 - phi**2) * sd_e / 100 * (
            rho * z1[:, t] + np.sqrt(1 - rho**2) * z2[:, t]
        )
        cpi[:, t], earn[:, t] = cpi_mean[t] + ec, earn_mean[t] + ee
    return savings(run_rules(cpi, earn))


flat_c, flat_e = np.full(years, 0.02), np.full(years, 0.03755)
for label, args in (
    ("long run only, sd 2.0/2.0, no persistence", (flat_c, flat_e, 2.0, 2.0, 0.3, 0.0)),
    ("+ OBR early path", (mean_cpi, mean_earn, 2.0, 2.0, 0.3, 0.0)),
    ("+ model-sized spreads (CPI 2.4, earnings 2.1)", (mean_cpi, mean_earn, 2.4, 2.1, 0.3, 0.0)),
    ("+ persistence 0.3", (mean_cpi, mean_earn, 2.4, 2.1, 0.3, 0.3)),
):
    a, b = pass_b(*args)
    print(f"Reconcile, {label:<46} A £{a:.2f}bn | B £{b:.2f}bn")

# Consensus variants: best-grounded elements (OBR early path, model-sized spreads calibrated to
# OBR errors, half the statistically weak persistence), with and without the AWE gap.
for label, shift in (("consensus, OBR measure", 0.0), ("consensus, AWE 0.34pt above", 0.0034)):
    a, b = pass_b(mean_cpi, mean_earn + shift, 2.4, 2.1, 0.3, 0.15)
    print(f"{label:<30} A £{a:.2f}bn | B £{b:.2f}bn")
