# pensionsim

By David Whitaker, December 2026.

Stochastic simulation of UK State Pension uprating rules. It compares the current triple
lock with reform options, including the
[Centre for British Progress (CBP) look-back proposal](https://britishprogress.org/reports/fix-the-triple-lock-to-save-it),
the government's announced reform from 2030-31 (the policy baseline), and a proposal: an
earnings link anchored to 2030 that never falls below a Pension Credit guarantee given full
inflation protection. CPI inflation and earnings growth are
simulated with an annual VAR, centred on the latest OBR forecast and with shocks calibrated
to the OBR's past forecast errors. Long-run values come from the OBR's long-term economic
determinants.

**New here? Start with [EXPLAINER.md](EXPLAINER.md)**: what the model does, the main results, the data
sources, how it was tested and what it cannot tell you. This README is the technical reference.

## Quick start

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync                          # install pinned dependencies from uv.lock
uv run pensionsim fetch-ons      # download CPI (D7G7) and earnings (KAC3) from the ONS
uv run pensionsim validate       # check the triple lock against official upratings
uv run pensionsim demo           # deterministic single-spike example and chart
uv run pensionsim simulate       # full stochastic simulation
```

To use OBR forecasts, download the workbooks by hand (see [data/README.md](data/README.md)),
then:

```bash
uv run pensionsim inspect-obr    # check the sheets, long-run values and EFO path are read
uv run pensionsim simulate       # now centred on the OBR forecast, shocks scaled to its errors
uv run pensionsim backtest       # re-run the rules from past OBR forecasts
```

Without the OBR workbook, `simulate` still runs: the central path decays from the latest
data to the long-run values, and shocks come from the VAR residuals. The run metadata
records which was used.

Options: `--config PATH`, `--root DIR` (base for relative paths), `-v`; `simulate` and
`backtest` take `--n-sims` and `--seed`; `simulate` and `demo` take `--no-plots`; `simulate`
takes `--no-obr`.

## Method

### Timing

An uprating year Y is the April Y uprating. It applies to financial year Y-(Y+1) and is set
by CPI inflation in September Y-1 and average weekly earnings growth in May to July Y-1.
Upratings from 2012 to 2027 are the official ones (`data/reference/official_upratings.csv`).
Simulated years start in 2028. Upratings before the reform start year (2030 by default)
follow the triple lock. If the reference file lacks a year that has data, the triple lock is
computed from current data for it, with a warning.

### Inputs: a VAR with wage feedback

The two inputs, x = (CPI, earnings growth), follow a VAR(1) fitted by least squares to the
annual uprating inputs from 2002:

    x_t = c + A x_{t-1} + e_t,    e_t ~ N(0, Σ)

`A[earnings, cpi]` lets last year's inflation feed into this year's pay growth, the
mechanism behind the triple lock's "double counting". Setting `wage_feedback = false`
switches to independent AR(1) processes with uncorrelated shocks, as a sensitivity test.
This is not CBP's specification: CBP's calculator is a monthly model in which earnings
growth depends on inflation in the previous one and two months, and earnings do not feed
back into inflation. None of the VAR's dynamic coefficients is statistically significant
on 25 observations (the wage feedback term has a t-statistic of about 0.8), so results that
depend on them should be read as sensitivities.

### Central path

The expected path follows the OBR's latest forecast where it has one. By default it comes
from the quarterly detailed economy tables of the latest *Economic and fiscal outlook*
(October 2026), which match the months that set upratings: CPI for uprating year Y is the
year-on-year rate in Q3 of Y-1 (closer to the September figure than an interpolation), and
earnings growth is two-thirds of Q2 plus one-third of Q3 of Y-1, centred on May to July.
If the EFO file is absent, or `[obr] central_vintage` names a vintage, the annual forecasts
in the Historical official forecasts database are used instead, with the period starting in
Y-1 setting uprating year Y.

After the forecast ends (uprating year 2032 for the October 2026 EFO), the path moves
linearly to long-run values over `fade_years` (5). The long-run values are those in the
OBR's *Long-term economic determinants* (May 2026): 2% CPI and 3.755% average earnings
growth. Simulated paths are the central path plus VAR deviations that start from zero, so
the fitted intercept c is used only when there is no OBR path.

### Shocks calibrated to OBR forecast errors

From the Historical official forecasts database, each forecast made since 2010 is compared
with the outturn in the sheet's "Outturn data" row, which the OBR publishes on the same
definition as the forecasts. (For a sheet without that row, the latest estimate published
at least three months after the period ended is used.) Root mean squared errors are
computed by horizon (years from the forecast date to the middle of the period, 1 to 4).
Each variable's shocks are then scaled, keeping the VAR's correlation, so that the model's
forecast-error spread at each horizon best matches the OBR's (least squares in logs).

### Uprating rules

With P the pension, E the earnings index, π CPI and g earnings growth in year t, and f the
2.5% floor:

| Rule | Uprating in year t |
| --- | --- |
| `triple_lock` | max(π, g, f) |
| `cbp_lookback` | max(π, catch-up, 0), where the catch-up makes pension growth over the last 10 uprating years equal max(earnings growth, (1+f)^10) over the same years |
| `cbp_lookback_no_floor` | As `cbp_lookback`, with the catch-up to earnings growth alone. The gap between the two costs CBP's averaged floor |
| `anchored_triple_lock` | max(π, f, catch-up to earnings growth since the reform began) |
| `smoothed_earnings_link` | max(π, catch-up to earnings growth since the reform began, 0) |
| `earnings_link` | max(g, 0), optionally averaged over several years |
| `anchored_earnings_link` | max(catch-up to earnings growth since the reform began, 0) |
| `cushioned_earnings_link` | max(catch-up to earnings growth since the reform began, π − c, 0), where c is the real-cut cap (2 points) |
| `double_lock` | max(π, g, 0) |

The CBP rule follows the methodology page of CBP's triple lock calculator: a rolling window
that compares the same years for pensions and earnings, with the full gap closed in one
year. Because the window rolls, the pension can never be lower relative to earnings than it
was ten years earlier, so an inflation spike that lifted it is replayed a decade later
(`pensionsim demo`). The government's reform follows the IFS's description: the catch-up is
measured from the reform's start, so a spike's effect fades once earnings catch up.

The anchored earnings link is the proposal's State Pension rule. It tracks the level of
average earnings from the reform's start, so a fall in cash earnings or a temporary
distortion in the data washes out instead of ratcheting the pension up, as it does under
`earnings_link`. It never falls in cash terms and has no catch-up jumps. The cushioned
earnings link adds a cap of 2 points on any year's real-terms cut. It is kept for
sensitivity tests only: once the State Pension is floored at the Pension Credit guarantee,
the cushion never binds.

### Pension Credit

The proposal pairs the anchored State Pension with a Pension Credit guarantee uprated by
`smoothed_earnings_link`, which protects it fully from inflation without a ratchet. The
guarantee is tracked relative to the full new State Pension (£238.00 and £241.30 a week in
2026-27). Because the guarantee is already 98.6% of the full new State Pension, it would
rise above it whenever prices outpace pay, bringing people living on the full State Pension
alone into Pension Credit. With `floor_state_pension_at_guarantee` (on by default), the
State Pension rises just enough in those years to stay level with the guarantee, and then
returns to the earnings line. This combined rule is the proposal, reported as `proposal`.
Because the guarantee is 98.6% of the full State Pension, the floor also caps any real-terms
fall at about 1.4%. The floor follows the guarantee's annual uprating rule only: a
discretionary rise in the guarantee, such as the 2001 increase in the Minimum Income
Guarantee, would stay targeted rather than pass to every pensioner. The model has no
discretionary rises, so this does not change the results.
`pension_credit.csv` shows how often the guarantee would overtake the full State Pension
with and without the floor, and what the protection costs relative to an earnings-only
guarantee. Caseloads, take-up and the benefits that Pension Credit unlocks (such as Housing
Benefit and Council Tax Reduction) are not modelled. The backtest covers single rules, so it
reports the anchored link without the floor.

### Outputs

All statistics refer to years from the reform start unless stated. Ratios are the pension
relative to average earnings, indexed to 1 in the costing base year (2026-27). Savings hold
the number of pensioners fixed and are in 2026-27 earnings terms. They apply to the
triple-locked flat-rate parts of the State Pension only: `state_pension_spend_bn` (£154bn)
times `flat_rate_share` (0.85, the IFS's £131bn), since earnings-related state pensions
already rise with CPI. Savings are reported against the triple lock and against
`reference_rule`, the government's reform. It is announced for April 2030, depends on the
next election, and is used as the policy baseline.
As a sensitivity, the savings table also gives each average with every year's saving scaled
by the projected number of pensioners relative to 2026-27 (`pensioner_projection_file`: the
ONS 2024-based projection of the GB pension-age population, which allows for State Pension
age rising to 68 under current law). Over 2030-60 that population is about 21% larger on
average, so these figures are about a fifth higher. Leave the setting empty to skip it.
Gross savings are also shown net of income tax: `income_tax_offset` (0.16) is the share of
each pound of State Pension that comes back as income tax, given that about 72% of people
over State Pension age pay it, at an average marginal rate of about 22%.

| File | Contents |
| --- | --- |
| `summary.csv` | Per rule: ratio change, cost against the triple lock and the reference rule, gross and net savings against both (average, and by report year), share of paths with a catch-up jump (an uprating at least 4 points above CPI, earnings and the floor), average uprating less earnings growth (comparable with the OBR's long-run triple lock assumption of earnings plus 0.6 points), uprating volatility, share of real-terms cuts. Also how the rises behave: the share of years in which the 2.5% floor alone sets the rise (annual for the triple lock and the reform, the ten-year term for CBP's look-back), the average change in the rise from one year to the next, and the share of years in which the rise exceeds what the triple lock would give on the same inputs |
| `uprating_by_year.csv` | Mean and spread of each year's uprating, and how far it exceeds the triple lock inputs |
| `ratio_percentiles.csv`, `ratio_fan.png` | Pension-to-earnings ratio by year: mean, 10th, 50th and 90th percentiles |
| `savings_vs_triple_lock.csv`, `savings_vs_anchored_triple_lock.csv` | Gross savings by year against the triple lock and against the government's reform |
| `savings_table.csv`, `savings_table.md` | Savings of every rule against the triple lock and against the government's reform, net of income tax: the average from the reform's start and each report year, with the 10th and 90th percentiles across paths and the share of paths with a saving. With a pensioner projection, the average is repeated with projected pensioner numbers. The Markdown file shows the main rules as two tables, one per baseline. A snapshot of the central run is in `docs/results/` |
| `caseload.csv` | Projected pension-age population for each financial year from the reform, and its ratio to 2026-27 |
| `pension_credit.csv` | Guarantee statistics for the proposal, including how often the guarantee would overtake the full new State Pension with and without the floor |
| `central_path.csv`, `calibration.csv` | The central path, and OBR error spreads against model spreads by horizon |
| `obr_forecast_errors.csv` | Each past OBR forecast used in the calibration, with its horizon, outturn and error |
| `run_metadata.json` | Configuration, data releases, VAR parameters, calibration, library versions |
| `backtest_detail.csv`, `backtest_summary.csv` | Where each realised outcome fell in the simulated spread, by vintage and rule |
| `validation.csv`, `demo_spike_echo.*` | Outputs of `validate` and `demo` |

## Validation

Tests against independent figures, with bands set before they ran, are recorded in
`falsifiability-pensionsim.md`. The scripts are in `review/falsifiability/`, and future
checks are in `tripwires-pensionsim.md`.

- **DWP's costing of the reform.** Aligned for cash terms and ONS-projected pensioner numbers,
  the model's savings against the triple lock are £11.7bn in 2039-40 and £39.3bn in 2049-50.
  DWP's are £15bn and £50bn. That is inside the ±25% band, but steadily about a fifth low,
  so the £ figures are likely conservative.
- **IFS back-cast, 2010-11 to 2026-27.** The model reproduces the IFS's £16bn cost of the old
  triple lock (£16.0bn) and the £9bn saving had the new rules applied (£9.4bn). It does not
  reproduce the IFS's 6% real rise under the new rules (10.3% with CPI). This is accepted as a
  difference in how the IFS defines that figure; no output here depends on it.
- **Hold-out.** On 16 past OBR forecasts, the model's spread for how often the 2.5% floor sets
  the reform's rise covered the outcome 10 times. Where it missed, it predicted the floor
  would bind less often than it did. Too few independent windows to count as a pass.
- **Robustness.** `robustness-checks.md` (from `review/robustness/robustness_checks.py`) holds a
  back-cast of the rules to 2012, the main claims under every sensitivity, an estimate of
  means-tested benefit offsets, a comparison with CBP's own calculator, the Pension Credit
  guarantee rule under uprating law, and a check of the look-back's ratchet.
- **CBP's report.** `cbp-implementation-check.md` compares `cbp_lookback` with *Fix the triple
  lock to save it*, element by element, and with CBP's calculator where the report is silent.
  The rule matches. The model reproduces CBP's saving of over £36bn a year by 2045 (£36.1bn in
  cash, with projected pensioner numbers, across all State Pension spending). CBP's £6.2bn in
  2030 implies the rule starting in 2026 or 2027. With CBP's own process model (independent
  AR(1)), the CBP rule saves less against the reform and the proposal's lead widens.

## Limitations

- **Revised data.** The VAR and realised backtest paths use today's ONS estimates. Upratings
  were set on first estimates, which differ in some years (see `pensionsim validate`).
- **Definitions.** The OBR forecasts wages and salaries per employee from the National
  Accounts (labelled average earnings), not the ONS AWE series that sets upratings. The two
  can differ by most of a point in a year: for the April 2026 uprating, the OBR measure was
  4.0% against AWE's 4.8%. The database's forecasts and outturns are calendar-year
  averages, so the calibration matches the spread of annual-average errors, which may be
  narrower than the spread of single-month readings.
- **Backtest coverage.** Across 31 past vintages, the realised triple lock outcome fell
  inside the simulated 80% band only about half the time: near or above its top for
  forecasts made in the 2010s, when the OBR kept expecting a pay recovery that did not come,
  and below it for forecasts made after 2022, when pay outgrew both inflation and the floor.
  The windows overlap, so this rests on few independent episodes, but treat the tails of
  the simulated distributions as too narrow. In the October 2026 run, the cost ranking of
  the four main options (the proposal, CBP's look-back, the reform and the triple lock) was
  unchanged with unscaled shocks, without wage feedback, with long-run earnings growth of
  3.0% or 4.5%, and with the database's annual central path. Close pairs among the other
  rules swapped places.
- **Small sample.** The VAR is fitted to about 25 annual observations, including the
  pandemic and the 2022-23 energy shock. Shocks are normal, so tails may be too thin.
- **Means-tested benefits.** Savings are before changes in Pension Credit, Housing Benefit and
  Council Tax Reduction: between about 11% lower and 5% higher, depending on how the guarantee
  is uprated (`robustness-checks.md`).
- **Demographics.** Savings hold the pensioner population fixed, so the comparison between
  rules is clean but the £ figures are conservative; the savings table shows the average
  with projected pensioner numbers as a sensitivity. The share of spending that is
  triple-locked is also held at 85%, though it will rise as the new State Pension matures.
- **No discretion.** Rules are applied mechanically, with no suspensions such as April 2022.
  A government that topped up every real-terms cut under `earnings_link` would turn it into
  the double lock, whose savings are about half as large. In the proposal, the floor at the
  guarantee limits any real fall to about 1.4%, which reduces that pressure but does not
  remove it.
- **Net savings** use an average income tax offset; offsets through Pension Credit and
  Housing Benefit, which differ between rules, are not modelled.
- **Pension Credit** is modelled through the guarantee level only, without caseload,
  eligibility, take-up or passported-benefit effects. There is no distributional analysis:
  losses for pensioners just above the guarantee need survey-based microsimulation.

## Development

```bash
uv run pytest          # unit and integration tests (no network access needed)
uv run ruff format .
uv run ruff check .
```

Tests use embedded ONS figures and synthetic OBR workbooks. Runs are reproducible from the
seed in the config, the pinned `uv.lock`, and the provenance in `run_metadata.json`.

### Layout

```
config/default.toml          run configuration
data/reference/              official uprating history (committed)
data/raw/                    downloaded ONS and OBR files (not committed)
src/pensionsim/
  cli.py                     commands
  config.py                  configuration loading and validation
  data/ons.py, data/obr.py   ONS download and parsing; OBR workbook parsing
  processes.py               VAR fitting, central path, simulation
  calibration.py             OBR forecast errors and shock scaling
  rules.py                   uprating rules
  simulation.py, metrics.py  projection and statistics
  backtest.py, demo.py       backtest; single-spike example
  plotting.py, outputs.py    charts; tables and metadata
tests/
review/falsifiability/       scripts behind the falsifiability tests and tripwire bands
review/fermi-estimate/       independent rough estimates of the floor's cost and the proposal's saving
review/cbp-check/            script comparing the CBP rule with the figures in CBP's report
review/robustness/           back-cast, sensitivities, offsets, calculator comparison
EXPLAINER.md                 plain-English guide, results and data sources
docs/figures/                charts used in the explainer
docs/results/                summary, savings table and pensioner projection from the central run
cbp-implementation-check.md  the CBP rule checked against CBP's report and calculator
robustness-checks.md         robustness of the main claims
crux-analysis-*.md           crux analysis
code-verification-*.md       this README checked against the code
falsifiability-*.md, tripwires-*.md    tests against independent data, and future checks
```

## Sources

- ONS series D7G7 and KAC3.
- OBR Historical official forecasts database (Autumn 2026); *Economic and fiscal outlook*,
  October 2026, detailed forecast tables: economy (Tables 1.6 and 1.7); *Long-term economic
  determinants* (May 2026).
- CBP, [*Fix the triple lock to save it*](https://britishprogress.org/reports/fix-the-triple-lock-to-save-it) (Ezra Cohen and Matthew Stubbs,
  19 November 2025), and its triple lock calculator
  methodology: https://triple-lock.britishprogress.org/methodology
- IFS, *How will the new triple lock work, and what effects will it have?* (2026), and
  *What do you need to know about the triple lock?* (2026).
- HMRC and DWP: income taxpayers over State Pension age and State Pension caseload, 2026-27.
- DWP statutory uprating reviews and benefit and pension rates 2026-27.
- Full list with links, including the sources used for validation: [EXPLAINER.md](EXPLAINER.md#data-sources).
