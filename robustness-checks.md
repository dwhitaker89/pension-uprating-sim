# Robustness checks

Checked 4 December 2026. Every figure below comes from `review/robustness/robustness_checks.py` (run from the repository root), except the calculator figures, which were read from CBP's calculator on that date. Savings are net of income tax, GBP bn a year, average 2030-31 to 2060-61, unless stated.

## Summary

- **CBP's look-back is a ratchet.** After every uprating, the State Pension relative to earnings is at least its level ten upratings earlier. That follows from the rule's formula, and it holds in every year of all 10,000 paths. A test (`tests/test_rules.py`) checks it on random paths.
- **CBP's own calculator agrees with the model's comparisons.** CBP's look-back saves more than the government's reform at first, and the two converge by 2049-50. Dropping the reform's 2.5% floor saves more than CBP's look-back over 2030-49. The model's cash figures are up to 35% below the calculator's, so they are conservative.
- **The comparisons hold across the sensitivities, except with shocks half as large as calibrated.** In that case CBP's look-back saves more than the proposal. The sizes of the savings vary widely.
- **History is kinder to the look-back than the simulations.** Over 2012 to 2027 it would never have paid more than the triple lock, against about a quarter of simulated years.
- **Means-tested benefits change the savings by between minus 11% and plus 5%**, depending on how the Pension Credit guarantee is uprated. The ranking of rules is unchanged.
- **The proposal's Guarantee Credit rule needs the law changed**, as the government's reform does for the State Pension. Keeping the guarantee's statutory earnings link while also protecting it against prices would turn the proposal's saving into a cost.

## 1. Historical back-cast

Each rule applied to the actual inputs (September CPI, May to July AWE) with reforms starting in April 2012, upratings %:

| Year | CPI | AWE | Paid | Triple lock (formula) | CBP look-back | Government's reform |
|---|---|---|---|---|---|---|
| 2012 | 5.2 | 2.8 | 5.2 | 5.2 | 5.2 | 5.2 |
| 2013 | 2.2 | 1.5 | 2.5 | 2.5 | 2.2 | 2.5 |
| 2014 | 2.7 | 1.2 | 2.7 | 2.7 | 2.7 | 2.7 |
| 2015 | 1.2 | 0.5 | 2.5 | 2.5 | 1.2 | 2.5 |
| 2016 | -0.1 | 2.8 | 2.9 | 2.8 | 1.3 | 2.5 |
| 2017 | 1.0 | 2.5 | 2.5 | 2.5 | 2.5 | 2.5 |
| 2018 | 3.0 | 2.2 | 3.0 | 3.0 | 3.0 | 3.0 |
| 2019 | 2.4 | 2.7 | 2.6 | 2.7 | 2.4 | 2.5 |
| 2020 | 1.7 | 4.0 | 3.9 | 4.0 | 2.1 | 2.5 |
| 2021 | 0.5 | -0.9 | 2.5 | 2.5 | 2.5 | 2.5 |
| 2022 | 3.1 | 8.4 | 3.1 | 8.4 | 5.2 | 3.1 |
| 2023 | 10.1 | 5.5 | 10.1 | 10.1 | 10.1 | 10.1 |
| 2024 | 6.7 | 8.5 | 8.5 | 8.5 | 6.7 | 6.7 |
| 2025 | 1.7 | 4.4 | 4.1 | 4.4 | 4.3 | 2.5 |
| 2026 | 3.8 | 4.8 | 4.8 | 4.8 | 3.8 | 3.8 |
| 2027 | 3.5 | 3.9 | 3.9 | 3.9 | 3.5 | 3.5 |

The look-back never paid more than the triple lock: pay growth was weak through the 2010s, and the first echo of a spike in this period falls in 2022, when furlough had pushed AWE growth to 8.4%. The echo is visible all the same: the 2012 rise of 5.2% returns as a 5.2% rise in 2022, when inflation was 3.1%. The 2023 spike's echo would fall in 2033.

## 2. Sensitivity of the claims

| | Central | CBP's process model (independent AR(1)) | Shocks x0.5 | Shocks x1.5 | Long-run pay growth 3.0% | Long-run pay growth 4.5% | AWE 0.34 points above the OBR path |
|---|---|---|---|---|---|---|---|
| Reform's floor sets the rise, % of years | 43 | 39 | 23 | 49 | 53 | 30 | 35 |
| Floor's cost | 3.1 | 3.2 | 0.4 | 8.5 | 8.0 | 1.3 | 1.7 |
| CBP floor's cost | 1.2 | 0.4 | 0.2 | 2.5 | 2.9 | 0.6 | 0.6 |
| CBP rise above the triple lock's, % of years | 25 | 22 | 30 | 19 | 20 | 28 | 26 |
| Jump ten years after an inflation spike, % of cases | 61 | 53 | 90 | 43 | 39 | 77 | 69 |
| Proposal vs reform | 3.6 | 3.9 | 0.5 | 9.4 | 8.8 | 1.6 | 2.0 |
| CBP look-back vs reform | 1.6 | 1.0 | 0.8 | 4.0 | 4.2 | 0.9 | 1.3 |
| Proposal ÷ CBP look-back | 2.2 | 4.1 | 0.6 | 2.3 | 2.1 | 1.7 | 1.6 |
| Proposal vs triple lock | 13.5 | 15.2 | 3.7 | 25.5 | 18.1 | 10.1 | 10.7 |
| CBP look-back vs triple lock | 11.5 | 12.3 | 3.9 | 20.1 | 13.6 | 9.4 | 9.9 |
| 2060 range, proposal ÷ reform | 0.50 | 0.55 | 0.94 | 0.34 | 0.27 | 0.84 | 0.64 |

A jump is a rise at least 2 points above both CPI and earnings growth, ten years after a year in which CPI beat earnings growth by 2 points or more and set the look-back's rise (look-back without its floor). The 2060 range is the gap between the 10th and 90th percentiles of the State Pension relative to earnings.

## 3. Means-tested benefit offsets

The savings are before any change in Pension Credit, Housing Benefit or Council Tax Reduction. For someone on Guarantee Credit, a lower State Pension is topped up pound for pound if the guarantee itself is unchanged. A rough estimate of the share of each pound saved that would come back:

| Benefit | Share | Basis |
|---|---|---|
| Guarantee Credit | 7.6% | 1.39m Pension Credit recipients, 86% on Guarantee Credit, of 13.31m State Pension recipients; assumed to receive 85% of the average flat-rate State Pension |
| Savings Credit | 0.6% | The other 14%, losing an assumed 40% of any rise |
| Housing Benefit | 2.4% | 1.1m pension-age recipients, an assumed 45% not on Guarantee Credit, 65% taper |
| Council Tax Reduction | 0.9% | An assumed 0.6m pensioners not on Guarantee Credit, 20% taper |
| **Total** | **11.5%** | If the guarantee keeps its own path in every scenario |

If instead the guarantee moves with the State Pension, as it has under the triple lock, Pension Credit spending (about £6.5bn) falls too, and savings are about 5% larger. The true effect lies between minus 11% and plus 5%. It scales every rule's saving by a similar proportion, so the comparisons between rules hold. Sources: DWP benefit statistics (February 2023, February 2026 and March 2026 releases); DWP, Abstract of benefit rate statistics 2025.

## 4. CBP's calculator

CBP's [calculator](https://triple-lock.britishprogress.org/solutions), with its defaults (alternatives from April 2030, ten-year window), gives mean nominal savings against the triple lock before income tax. "RF Smoothed Triple Lock" is its label for the government's plan; "RF Smoothed Earnings Link" is that plan without the 2.5% floor (`smoothed_earnings_link`). The model is put on the same basis: cash terms, projected pensioner numbers, flat-rate parts, before tax.

| GBP bn | 2039-40 | 2044-45 | 2049-50 | Total 2030-31 to 2049-50 |
|---|---|---|---|---|
| CBP look-back: model (calculator) | 17.0 (19.8) | 28.0 (36.4) | 41.5 (60.8) | 401 (502) |
| Government's reform | 11.7 (14.9) | 23.6 (32.7) | 39.3 (60.1) | 300 (424) |
| Reform without the floor | 18.9 (18.9) | 31.6 (39.9) | 48.5 (71.7) | 427 (521) |

- The calculator's levels are higher; the model is conservative.
- **Same pattern in both.** The look-back saves more than the reform at first, by 1.33 times in 2039-40 in the calculator (1.44 in the model), and the two converge by 2049-50 (1.01 and 1.06).
- **In CBP's own calculator, dropping the floor saves more than CBP's look-back.** The reform without its floor overtakes the look-back by the mid-2040s and saves £19bn more over 2030-49 (the model: £26bn). Dropping the floor from the government's reform saves £97bn over the period (the model: £127bn).

## 5. The Pension Credit guarantee rule

Section 150A of the Social Security Administration Act 1992 requires the basic and new State Pensions and the Pension Credit standard minimum guarantee to rise at least in line with earnings. The government's reform needs that changed for the State Pension. The proposal also needs it changed for the guarantee, whose rule (prices each year, earnings over time) can fall below a year's earnings growth after an inflation spike. The alternatives:

| Guarantee rule | Proposal vs reform | Proposal vs triple lock | Years with a real-terms cut | 2060 range, points |
|---|---|---|---|---|
| Prices each year, earnings over time (the proposal) | 3.6 | 13.5 | 20% | 6.0 |
| Earnings each year (statutory minimum) | 3.7 | 13.6 | 25% | 6.5 |
| Higher of earnings and prices each year | -2.4 | 7.5 | 5% | 14.5 |

Keeping only the statutory earnings link costs nothing but removes the guarantee's protection against prices, and with it the cap on the State Pension's real-terms fall. Adding price protection to the earnings link turns the guarantee into a double lock that ratchets up; because the State Pension cannot fall below it, the proposal would then cost £2.4bn a year more than the government's reform.

## 6. The ratchet

Share of years after the reform in which the State Pension relative to earnings is below its level ten upratings earlier: CBP look-back 0%, CBP look-back without its floor 0%, government's reform 33%, proposal 17%.
