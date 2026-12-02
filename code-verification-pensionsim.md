# Methodology-Code Verification Report

**Methodology:** `README.md` (Method, Outputs, Validation, Limitations, quick start) and `data/README.md`
**Implementation:** `src/pensionsim/*.py`, `config/default.toml`
**Verification date:** 2026-12-01 (line numbers refer to the README on that date)

## Summary

| Category | Count |
|----------|-------|
| ✓ Matches | 30 |
| ✗ Discrepancies | 3 |
| ⚠ Partial matches | 4 |
| ? Unverifiable | 0 |
| ∅ Not implemented | 0 |
| Orphaned code items | 4 |

**Overall status:** FAIL before fixes. Every discrepancy is in documentation (README wording or config comments); no code had to change. All items below have been fixed in the README and config comments, and the tests and linter pass.

## Discrepancies (fixed)

**D1 · Config comment contradicts the README on CBP's model.** README lines 60-62: "CBP's calculator is a monthly model in which earnings growth depends on inflation in the previous one and two months". `config/default.toml` line 90: `false: independent AR(1) processes with uncorrelated shocks (the CBP calculator's assumption).` The comment predates the correction to the README. **Fix:** comment now calls independent shocks a sensitivity test and describes CBP's model as in the README.

**D2 · Robustness claim overstated.** README lines 202-204: "the ranking of rules by cost was unchanged with unscaled shocks, without wage feedback, with long-run earnings growth of 3.0% or 4.5%, and with the database's annual central path". Re-run today: the order of the four main options (proposal < CBP look-back < reform < triple lock) holds in all five cases. The full eight-rule order changes with unscaled shocks, without wage feedback and at 4.5% pay growth: `earnings_link` and `smoothed_earnings_link` swap, and without wage feedback `earnings_link` moves ahead of `proposal`. **Fix:** the claim is restricted to the four main options.

**D3 · Policy status stated as fact.** README line 152 ("the policy baseline from April 2030") and config lines 151-153 ("The government announced in September 2026 that this reform replaces the triple lock from April 2030"). The reform is announced for April 2030, but it depends on the next election (see `tripwires-pensionsim.md`, TW-7). **Fix:** both now say "announced for April 2030", and that it is used as the policy baseline.

## Partial matches (fixed)

- **P1 · Long-run earnings.** README line 79 says 3.75%; config line 80 uses `earnings_pct = 3.755`. Now 3.755%.
- **P2 · Catch-up jump definition.** README line 159 ("at least 4 points above CPI, earnings and the floor") matches `metrics.py` lines 131-132 and 171-172 (`uprating > highest_input + jump_threshold`, where the highest input includes the floor). The config comment at lines 147-148 left out the floor; it now includes it. The strict ">" against "at least" makes no practical difference.
- **P3 · CLI flags.** README line 38 says `simulate` takes `--no-plots`; `cli.py` lines 188-189 also give it to `demo`. README updated.
- **P4 · VAR equation.** README line 55 shows an intercept `c`. `processes.fit_var1` estimates it (lines 101-105), but projections use the central path plus VAR deviations (`simulate`, lines 212-218), so `c` is never used. README line 80 says this; a clause now makes it explicit.

## Orphaned code (now documented)

- **O1 · `use_forecast_paths`.** Config line 62; `simulation.central_forecast` line 232. An undocumented switch that drops the OBR path. Now commented in the config.
- **O2 · `obr_forecast_errors.csv`.** Written by `simulation.py` line 398, not listed in the README's output table. Added.
- **O3 · Missing official uprating.** In `build_timeline` (`simulation.py`), a history year missing from the reference file is filled with the triple lock computed from current data, with a warning. Now stated under Timing.
- **O4 · Layout and lint commands.** README Layout omitted `review/` and the review documents, and Development linted only `src tests` although `review/` holds scripts. Both updated (`ruff check .`).

## Verified matches

| # | Claim (README line) | Code evidence |
|---|---|---|
| 1 | Uprating Y uses September Y-1 CPI and May-July Y-1 AWE (44-45) | `ons.uprating_inputs` lines 149-152 (`p.year + 1`); config `month = "SEP"`, `"JUL"` |
| 2 | Official upratings 2012-2027 from the reference file (46) | `build_timeline` uses `official.index.min()` to `inputs.index.max()`; CSV covers 2012-2027 |
| 3 | Simulation starts 2028 (47) | `first_projection_idx = len(history_years)`, last data year 2027 |
| 4 | Years before the reform follow the triple lock (47-48) | `run_rule`, `elif t < reform_idx: step = triple_lock(ctx, t)` |
| 5 | VAR(1) by least squares from 2002 (52-55) | `fit_var1` lines 98-106; `history_start_year = 2002` |
| 6 | `wage_feedback = false`: independent AR(1), uncorrelated (58-59) | `fit_var1` lines 107-117, `cov = np.diag(variances)` |
| 7 | No dynamic coefficient significant; feedback t about 0.8 (62-64) | Recomputed: t = 0.92, 1.34, 0.78, 0.81 (n = 25) |
| 8 | EFO: CPI from Q3; earnings 2/3 Q2 + 1/3 Q3 (68-72) | `obr.read_efo_quarterly` lines 353-357 |
| 9 | Annual database path if no EFO or a vintage is named (73-75) | `central_forecast` lines 233-237 |
| 10 | Linear fade over 5 years after 2032 (77-78) | `central_path` lines 170-176; `central_path.csv` reaches 3.755% in 2037 |
| 11 | Paths = central path + deviations from zero (80) | `simulate` lines 212-218 |
| 12 | Without OBR data: VAR decay and VAR residual shocks (33-35) | `central_path` lines 156-162; `historical_calibration` |
| 13 | Errors from vintages since 2010 against "Outturn data"; 3-month fallback (84-87) | config `error_vintages_from = 2010`, `outturn_lag_months = 3`; `calibration.outturns` |
| 14 | RMSE by horizon 1-4 to the period midpoint (87-88) | `forecast_errors` lines 100-128 |
| 15 | Scale each variable, keep correlation, least squares in logs (89-90) | `scale_to_forecast_errors` lines 171-206 |
| 16-23 | Eight rule formulas (99-106) | `rules.py`: `triple_lock` 53-55, `double_lock` 56-58, `earnings_link` 61-66, `cbp_lookback` 78-92, `anchored_triple_lock` 95-102, `smoothed_earnings_link` 105-112, `anchored_earnings_link` 115-124, `cushioned_earnings_link` 127-138 |
| 24 | CBP rule: rolling window, full gap closed in one year (108-111) | Independent rebuild from CBP's report gives identical upratings |
| 25 | Guarantee by `smoothed_earnings_link`, 238.00/241.30, floor on by default (125-132) | config lines 116-126; `run_rule` floor step at reform years |
| 26 | Floor caps real falls at about 1.4% (133-134) | Worst one-year real change -1.368% |
| 27 | Backtest reports the anchored link without the floor (141-142) | config `[backtest] rules` |
| 28 | Statistics from the reform start; ratios indexed to 2026-27 (146-147) | `summary_table` `post` slice; `relative_ratio` `base_idx` |
| 29 | £154bn × 0.85, fixed pensioners, 2026-27 earnings terms (148-150) | config lines 133-138; `summary_table` line 158 |
| 30 | Net savings: 1 - 0.16 (72% × 22%) (153-155) | config line 143; 0.72 × 0.22 = 0.158 |
