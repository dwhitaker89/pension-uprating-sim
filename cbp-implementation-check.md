# Check: does `cbp_lookback` implement CBP's proposal?

Checked 2 December 2026 against:

- CBP, [*Fix the triple lock to save it*](https://britishprogress.org/reports/fix-the-triple-lock-to-save-it) (Ezra Cohen and Matthew Stubbs, 19 November 2025): the proposal, its appendix worked example and its costings.
- CBP's [triple lock calculator methodology](https://triple-lock.britishprogress.org/methodology), including its changelog. This is used only where the report is silent.
- The code: `src/pensionsim/rules.py` (`cbp_lookback`, lines 78 to 92; `run_rule`, lines 252 to 262) and `config/default.toml`.

## Summary

The model follows every element of the rule that the report specifies. Where the report is silent (start date, measures, how the window lines up, spending covered), the model follows CBP's own calculator. The model reproduces CBP's 2045 saving almost exactly once it is put on a cash basis with projected pensioner numbers. CBP's 2030 figure implies that the rule starts before 2028, so that figure is not comparable with a reform starting in 2030. Re-running the model with CBP's own process model (independent AR(1) processes for inflation and earnings) leaves the floor's cost almost unchanged, reduces CBP's saving against the government's reform and widens the proposal's lead, so the critique does not depend on the model's VAR.

## Element by element

| # | CBP's proposal | Model | Code | Verdict |
|---|---|---|---|---|
| 1 | Inflation lock: inflation over the last 12 months | September CPI 12-month rate (ONS D7G7), the input for each April uprating | `rules.py:92`, `cpi[:, t]` | Matches |
| 2 | Earnings lock over ten years: the rise needed for pension growth over the last ten years to match earnings growth | Catch-up that sets pension growth over the ten uprating years ending with this one equal to earnings growth over the same years | `rules.py:86-91` | Matches. The appendix example is a level catch-up: earnings 134%, pensions 130%, so 1.34 / 1.30 gives 3.1% |
| 3 | 2.5% lock over ten years: 2.5% a year compounded (the appendix uses 1.025 to the tenth power, 128%) | `(1 + floor) ** n_years` with the floor at 2.5% | `rules.py:89` | Matches |
| 4 | Keep-up factor: the higher of 2 and 3 | `np.maximum(earnings_growth, (1 + floor) ** n_years)` | `rules.py:89` | Matches |
| 5 | Uprating: the greater of inflation and the keep-up factor | `np.maximum(cpi, catch_up)` | `rules.py:92` | Matches |
| 6 | No cash cut if inflation and the keep-up factor are both negative | Outer `max(..., 0)` | `rules.py:92` | Matches |
| 7 | Years before the reform count in the window (the 2030 example uses 2020-29) | The pension index carries the official upratings up to 2027 and the triple lock for 2028 and 2029, and the window's start can fall before the reform | `rules.py:86`; `run_rule`, lines 252 to 262 | Matches. The calculator says the same: rules that look back count earlier triple lock upratings |
| 8 | How the window lines up: the report is ambiguous; since 1 October 2026 the calculator compares the same years for pensions and earnings, with the window ending in the current year | Each of the ten upratings is paired with the earnings input that set it | `rules.py:86-91` | Matches the calculator. The other reading (ten earlier upratings against ten years of earnings) would let the pension grow by only ten-elevenths of earnings growth in a steady state, so it is unlikely to be intended |
| 9 | Measures: not stated in the report; the calculator uses September CPI and May to July AWE | D7G7 and KAC3 | `config/default.toml`, `[data]` | Matches the calculator |
| 10 | Start date: not stated in the report; the calculator defaults to April 2030 | Every rule starts in April 2030, the same as the government's reform | `config/default.toml`, `reform_start_year` | Matches the calculator |
| 11 | Scope: the report says "pensions"; the calculator costs full new and basic State Pension rates, ignoring additional State Pension | The triple-locked flat-rate parts, £131bn of £154bn | `config/default.toml`, `flat_rate_share` | Consistent with the calculator; the same base for every rule |
| 12 | Simulation: the report uses independent AR(1) processes fitted to data since 2000; the calculator uses a monthly model | VAR(1) with wage feedback; independent AR(1) processes with `wage_feedback = false` | `config/default.toml`, `[model]` | Different by design; tested below |
| 13 | Costing basis: the report's 2030 figure is nominal; the calculator shows cash terms with projected pensioner numbers, net of tax at actual rates | 2026-27 earnings terms, fixed pensioner numbers, 16% average tax offset; projected pensioner numbers as a sensitivity | `config/default.toml`, `[costing]` | Different by design; recast below |

Not modelled: the calculator's "CBP Lookback + 2.5% Floor" variant, added on 5 October 2026, which is not in the report.

## CBP's own figures

The report gives two savings against the triple lock: about £6.2bn a year in 2030, described as a nominal average across its simulation runs, and over £36bn a year by 2045. It does not say when the rule starts, which spending it covers or whether pensioner numbers grow. `review/cbp-check/cbp_report_check.py` puts the model's savings on each basis in turn (gross, £bn, mean across 10,000 paths):

| Basis | 2030, rule from April 2030 | 2030, rule from April 2028 | 2045, rule from April 2030 |
|---|---|---|---|
| Model basis (2026-27 earnings terms, flat-rate parts, fixed pensioner numbers) | 1.6 | 3.8 | 14.1 |
| Cash | 1.8 | 4.3 | 25.8 |
| Cash, projected pensioner numbers | 1.9 | 4.5 | 30.7 |
| Cash, projected pensioner numbers, all State Pension spending | 2.2 | 5.2 | 36.1 |
| **CBP's report** | **6.2** | **6.2** | **over 36** |

- **2045:** reproduced. The model matches CBP's figure on a cash basis, with projected pensioner numbers, across all State Pension spending.
- **2030:** not reproduced, and not expected to be. With the rule starting in April 2030, 2030 has only one reformed uprating. Starting in 2028 (the earliest the model allows, because the 2026 and 2027 upratings are known) gives £4.3bn to £5.2bn, so CBP's £6.2bn implies a start in 2026 or 2027. CBP's calculator now defaults to 2030, as the model does.

## CBP's process model

The report simulates inflation and earnings as independent AR(1) processes. Re-running with `wage_feedback = false` (net £bn a year, average 2030-31 to 2060-61, against the government's reform):

| | Central (VAR with wage feedback) | Independent AR(1), as in CBP's report |
|---|---|---|
| CBP look-back | 1.6 | 1.0 |
| Reform without the 2.5% floor (the floor's cost) | 3.1 | 3.2 |
| Proposal | 3.6 | 3.9 |
| Proposal ÷ CBP look-back | 2.2 | 4.1 |

The critique's comparisons hold, and are stronger, under CBP's own process model.

## What this means for the critique

- Describing CBP's floor as a 2.5% minimum averaged over ten years matches elements 3 and 4.
- CBP's averaged floor costs £1.2bn a year (net, average 2030-31 to 2060-61): the gap between `cbp_lookback` and `cbp_lookback_no_floor`, which drops element 3, in `summary.csv`. It sets the rise in 7% of years, against 43% for the reform's annual floor (`floor_sets_rise_pct`).
- CBP's rises are the least even of any rule: the rise changes by 2.3 points a year on average, against 1.1 under the reform, and in a quarter of years exceeds what the triple lock would give (`mean_abs_change_pp`, `rise_above_triple_lock_pct`). The look-back without its floor behaves the same way, so this comes from the rolling catch-up, not the floor.
- The decade-later echo is a consequence of elements 7 and 8: the window rolls over past upratings, so the pension can never fall below its level relative to earnings ten years earlier. The report does not discuss this; `pensionsim demo` shows it.

To reproduce: `uv run python review/cbp-check/cbp_report_check.py` (needs the OBR workbooks; see `data/README.md`).
