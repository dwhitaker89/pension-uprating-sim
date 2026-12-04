# Explainer: how much should the State Pension rise each year?

This repository simulates how different State Pension uprating rules would play out from April 2030, across 10,000 possible paths for inflation and pay. It compares:

- the current triple lock;
- the reform the government has announced for April 2030;
- the Centre for British Progress (CBP) ten-year look-back;
- an alternative: link the State Pension to earnings, drop the 2.5% minimum, and protect the poorest through Pension Credit instead.

**In brief.** The government's reform removes most of the triple lock's ratchet, but keeps a 2.5% minimum rise. In the central case that minimum sets the rise in about two years in five and costs about £3.1bn a year after income tax. CBP's look-back averages the minimum over ten years, but still pays for it, and its rolling window brings past rises back a decade later. Linking the State Pension to earnings, with a Pension Credit guarantee that keeps pace with prices as the floor beneath it, saves about £3.6bn a year more than the reform. No pensioner on the guarantee loses in real terms.

All figures are averages over 2030 to 2060, in 2026-27 earnings terms, after income tax unless stated, with pensioner numbers held fixed. Allowing for the projected growth in pensioner numbers makes every saving about a fifth larger (see below). They are central estimates from a model, with the ranges and caveats set out below.

## The rules compared

| Rule | Each April the State Pension rises by... |
|---|---|
| **Triple lock** (current) | the highest of CPI inflation, earnings growth and 2.5% |
| **Government reform** (announced for April 2030) | the highest of CPI, 2.5%, and the catch-up needed to restore its link with earnings since 2030 |
| **CBP look-back** ([*Fix the triple lock to save it*](https://britishprogress.org/reports/fix-the-triple-lock-to-save-it), November 2025) | the higher of CPI and the catch-up needed for its growth over the last ten years to match the higher of earnings growth and 2.5% a year |
| **Reform without the 2.5% floor** | the higher of CPI and the catch-up to earnings since 2030 |
| **Proposal** | earnings growth since 2030, never cut in cash terms and never below the Pension Credit guarantee. The guarantee itself rises by the higher of CPI and the catch-up to earnings |

"Inflation" is CPI in the September before each April uprating. "Earnings growth" is average weekly earnings (AWE) growth over May to July. These are the measures DWP uses.

## Main results (central case)

| Rule | Saving against the triple lock, £bn a year | Saving against the reform, £bn a year | State Pension relative to earnings in 2060, change since 2026-27 (10th to 90th percentile) | Years with a real-terms fall |
|---|---|---|---|---|
| Triple lock | – | -9.9 | +25.2% (+15.1% to +36.3%) | none |
| Government reform | 9.9 | – | +6.2% (+1.0% to +13.1%) | none |
| CBP look-back | 11.5 | 1.6 | +7.2% (+1.9% to +14.3%) | none |
| Reform without the 2.5% floor | 13.0 | 3.1 | +3.3% (+0.3% to +6.7%) | none |
| Proposal | 13.5 | 3.6 | +2.9% (+0.1% to +6.1%) | 20%, never more than 1.4% |

Savings are after income tax; divide by 0.84 for the gross figure. Every rule includes a 2.6% rise relative to earnings from the triple lock before 2030.

![State Pension relative to average earnings under each rule](docs/figures/ratio_fan.png)

What the results show:

1. **The reform's 2.5% floor is costly.** With CPI expected at its 2% target, the floor sets the reform's rise in 43% of years. That cost is £3.1bn a year compared with the same rule without the floor. The minimum guards against neither inflation (the CPI leg does that) nor falling behind earnings (the catch-up does that).
2. **CBP's look-back keeps the floor and adds an echo.** Its 2.5% minimum is averaged over ten years, so it sets the rise in only 7% of years against 43% for the reform's, but it still costs £1.2bn a year (the gap between the look-back with and without it). Because the pension can never fall below its level relative to earnings ten years earlier, a past rise comes back a decade later. It saves £4.6bn more than the reform in 2035-36, but by 2060-61 it costs £1.1bn more.
3. **The proposal saves the most, with a bounded real-terms cost.**
   - It saves £3.6bn a year more than the reform, and more than CBP's look-back in about three of every four simulated paths.
   - In return, the State Pension falls in real terms in about one year in five. It never falls more than 1.4% behind prices, because it can never drop below the guarantee: 98.6% of the full new State Pension in 2026-27 (£238.00 against £241.30 a week), and rising at least with prices.
   - Anyone on the guarantee never loses in real terms. With the floor, the guarantee never overtakes the full new State Pension; without it, it would in about one year in five.

## Savings against each baseline

£bn a year, after income tax. Each cell is the mean across the 10,000 paths, with the 10th to 90th percentile in brackets. A negative figure is a cost. "Paths with a saving" is the share of paths in which the rule saves money on average over 2030-31 to 2060-61. Pensioner numbers are held fixed except in the "projected pensioner numbers" column, which scales each year by the ONS projection of the pension-age population relative to 2026-27.

**(a) Against the current triple lock**

| Rule | Average, 2030-31 to 2060-61 | Average, projected pensioner numbers | 2035-36 | 2040-41 | 2050-51 | 2060-61 | Paths with a saving |
|---|---|---|---|---|---|---|---|
| Government's 2030 reform | 9.9 (6.1 to 13.8) | 12.4 (7.6 to 17.2) | 2.3 (0.0 to 4.8) | 6.2 (2.5 to 10.1) | 13.5 (7.5 to 19.6) | 20.9 (12.6 to 29.5) | 100% |
| CBP look-back | 11.5 (7.4 to 15.8) | 14.3 (9.1 to 19.5) | 6.9 (3.0 to 10.8) | 8.4 (3.8 to 13.3) | 13.9 (7.7 to 20.4) | 19.8 (12.0 to 27.9) | 100% |
| Reform without the 2.5% floor | 13.0 (7.1 to 19.6) | 16.2 (8.9 to 24.3) | 5.6 (1.6 to 10.1) | 9.8 (4.1 to 16.2) | 16.8 (8.7 to 26.0) | 24.1 (13.9 to 35.4) | 100% |
| Proposal | 13.5 (7.4 to 20.2) | 16.7 (9.2 to 25.0) | 6.3 (2.2 to 10.9) | 10.2 (4.3 to 16.8) | 17.2 (9.0 to 26.4) | 24.5 (14.2 to 35.9) | 100% |

**(b) Against the government's 2030 reform (its stated policy)**

| Rule | Average, 2030-31 to 2060-61 | Average, projected pensioner numbers | 2035-36 | 2040-41 | 2050-51 | 2060-61 | Paths with a saving |
|---|---|---|---|---|---|---|---|
| Triple lock (current) | -9.9 (-13.8 to -6.1) | -12.4 (-17.2 to -7.6) | -2.3 (-4.8 to 0.0) | -6.2 (-10.1 to -2.5) | -13.5 (-19.6 to -7.5) | -20.9 (-29.5 to -12.6) | 0% |
| CBP look-back | 1.6 (-0.9 to 4.4) | 1.9 (-1.2 to 5.3) | 4.6 (0.8 to 8.4) | 2.2 (-1.5 to 6.6) | 0.4 (-4.2 to 5.6) | -1.1 (-6.9 to 4.5) | 79% |
| Reform without the 2.5% floor | 3.1 (0.5 to 7.4) | 3.8 (0.6 to 9.0) | 3.3 (0.0 to 8.3) | 3.6 (0.0 to 10.2) | 3.3 (0.0 to 10.3) | 3.2 (0.0 to 9.5) | 100% |
| Proposal | 3.6 (0.8 to 8.0) | 4.4 (1.0 to 9.7) | 4.0 (0.0 to 9.3) | 4.0 (0.0 to 10.8) | 3.7 (0.0 to 10.6) | 3.6 (0.0 to 10.1) | 100% |

Against the triple lock, every option saves more each year, because the gap in the pension's level compounds. Against the reform, the proposal saves a steady £3.6bn to £4.0bn a year. CBP's look-back saves more at first, but its echo turns that into a cost by 2060-61, and it saves money on average in four paths out of five. The table is also in [docs/results/](docs/results/savings_table.md), next to a CSV that adds gross figures and the other rules.

## How the rises behave

After the reform starts, across the 10,000 paths:

| Rule | Years in which the 2.5% floor alone sets the rise | Average change in the rise from one year to the next | Years in which the rise is above what the triple lock would give |
|---|---|---|---|
| Triple lock (current) | 24% | 1.4 points | n/a |
| Government's 2030 reform | 43% | 1.1 points | 0% |
| CBP look-back | 7% | 2.3 points | 25% |
| CBP look-back without the 2.5% floor | n/a | 2.3 points | 23% |
| Proposal | n/a | 1.9 points | 0% |

CBP's look-back gives the least even rises. They change by twice as much from one year to the next as the reform's, and in a quarter of years the look-back pays more than even the triple lock would, as it closes a gap that opened up to ten years earlier. Without its floor it behaves the same way, so the unevenness comes from the rolling catch-up, not the floor. These figures are columns of [docs/results/summary.csv](docs/results/summary.csv).

## How the model works

1. **Timing.** Each April uprating uses the previous September's CPI and May to July AWE growth. The model uses DWP's actual upratings for 2012 to 2027, simulates from 2028, and applies the triple lock until each reform starts in April 2030.
2. **Simulating inflation and pay.** CPI and AWE growth follow a vector autoregression fitted to the annual uprating inputs from 2002 to 2027. Shocks are scaled so the model's forecast errors, one to four years ahead, match the spread of the OBR's own past forecast errors. The 10,000 paths are centred on the OBR's October 2026 forecast for the 2028 to 2032 upratings. Over the next five years the centre fades to the OBR's long-run assumptions: CPI of 2.0% and earnings growth of 3.755%.
3. **Applying the rules.** Every rule is applied to the same 10,000 paths, so differences between rules come only from the rules.
4. **Costing.** The triple-locked part of the State Pension costs about £131bn in 2026-27: £154bn of State Pension spending, of which 85% is the flat-rate basic and new State Pension. A rule's cost is the gap in the pension relative to earnings, multiplied by that base. Savings are net of income tax at 16% (about 72% of people over State Pension age pay income tax, at an average marginal rate of about 22%).
5. **Pension Credit.** The guarantee is uprated by the "reform without the floor" rule. Under the proposal the State Pension rises just enough to stay level with it whenever earnings fall behind prices. Only the annual uprating rule is linked, so a discretionary increase in Pension Credit would stay targeted.

The technical detail is in [README.md](README.md).

## How it was tested

| Check | Question | Result |
|---|---|---|
| Rebuild official upratings, 2012-2027 | Does the data pipeline reproduce what DWP actually paid? | Yes, apart from later ONS revisions (up to 0.3 points) and the 2022 suspension |
| [DWP's costing of the reform](https://www.gov.uk/government/publications/state-pension-uprating-analysis-2026/state-pension-uprating) | Is the cash scale right? | With cash terms and projected pensioner numbers aligned, the model gives £11.7bn in 2039-40 and £39.3bn in 2049-50, against DWP's £15bn and £50bn. That is inside the ±25% band set in advance, but about a fifth low, so the £ figures here are probably conservative |
| [IFS back-cast, 2010-2026](https://ifs.org.uk/articles/how-will-new-triple-lock-work-and-what-effects-will-it-have) | Are the rules implemented as the IFS reads them? | Matches the IFS's £16bn cost of the old triple lock (£16.0bn) and £9bn saving under the new rules (£9.4bn). It does not reproduce the IFS's 6% real rise (10.3% with CPI), probably a difference in definitions |
| Hold-out on 16 past OBR forecasts | Would the model have predicted how often the floor binds? | Covered the outcome 10 times out of 16. Every miss under-predicted the floor. Too few independent periods to count as a pass |
| Three rough estimates built from scratch | Is the size plausible? | Floor £1.1bn to £2.0bn, proposal £1.5bn to £2.9bn. Adding the model's inputs one at a time takes them to £3.2bn and £3.8bn, close to its £3.1bn and £3.6bn |
| [CBP's report](https://britishprogress.org/reports/fix-the-triple-lock-to-save-it), element by element | Is CBP's rule modelled as CBP set it out? | Yes: every element the report specifies, and CBP's calculator where the report is silent. The model reproduces CBP's saving of over £36bn a year by 2045 against the triple lock (£36.1bn on CBP's likely basis). With CBP's own process model, CBP's rule saves less against the reform and the proposal's lead widens |
| [CBP's own calculator](https://triple-lock.britishprogress.org/solutions) | Does CBP's tool tell the same story? | Yes. Its look-back saves more than the government's reform at first and converges with it by 2049-50; the reform without its floor saves more than the look-back over 2030-49 (£19bn in the calculator, £26bn in the model). The model's cash figures are up to 35% lower, so conservative |
| Back-cast to 2012 | What would the rules have done on actual data? | The look-back's ratchet shows (the 2012 rise of 5.2% returns in 2022), but it would never have paid more than the triple lock over 2012-2027, against a quarter of simulated years |
| Sensitivities | Do the claims survive other assumptions? | The comparisons hold in every case but one: with shocks half as large, CBP's look-back saves more than the proposal. Sizes vary widely |
| README against code | Does the code do what the documentation says? | Yes; documentation fixes only |
| Tripwires | What future data would overturn the claims? | Seven dated checks, from 2027 to 2038 |

Test bands were written down before the tests ran. Details: [falsifiability-pensionsim.md](falsifiability-pensionsim.md), [tripwires-pensionsim.md](tripwires-pensionsim.md), [review/fermi-estimate/](review/fermi-estimate/), [cbp-implementation-check.md](cbp-implementation-check.md), [robustness-checks.md](robustness-checks.md) and [code-verification-pensionsim.md](code-verification-pensionsim.md).

## What could change the answer

**The pay measure.** The OBR forecasts National Accounts average earnings, not AWE. AWE has grown 0.34 points a year faster on average since 2010, and 0.83 points faster since 2020. If that continues, the floor binds less often:

| Scenario | Floor sets the reform's rise | Floor's cost | Proposal's saving against the reform | Proposal ÷ CBP look-back |
|---|---|---|---|---|
| Central | 43% of years | £3.1bn | £3.6bn | 2.2 |
| AWE 0.8 points above the OBR path, 2028 on | 39% | £2.3bn | £2.6bn | 1.6 |
| AWE 0.34 points above throughout | 35% | £1.7bn | £2.0bn | 1.6 |

**Pay growth and volatility.** The proposal's saving against the reform:

| Assumption | Saving |
|---|---|
| Long-run pay growth of 4.5% | £1.6bn |
| Long-run pay growth of 3.0% | £8.8bn |
| Shocks 1.5 times as large | £9.4bn |
| Shocks half as large | £0.5bn (CBP's look-back then saves more) |

The floor costs money because pay and prices are volatile, so the answer depends on how volatile they will be.

**Pensioner numbers.** The central figures hold the number of pensioners fixed, so that differences between rules come only from the rules. The ONS projects the GB pension-age population to be about 21% larger on average over 2030-60 than in 2026-27, and 34% larger by 2060, allowing for State Pension age rising to 68. Scaling each year's saving by that projection:

| Net £bn a year, average 2030-31 to 2060-61 | Fixed (central) | Projected pensioner numbers |
|---|---|---|
| Reform against the triple lock | 9.9 | 12.4 |
| CBP look-back against the reform | 1.6 | 1.9 |
| Floor's cost (reform without it, against the reform) | 3.1 | 3.8 |
| Proposal against the reform | 3.6 | 4.4 |

The ranking is unchanged and the proposal's lead over CBP's look-back widens slightly, because growth gives more weight to later years, when the look-back's echo costs money.

**The model.** None of the autoregression's dynamic coefficients is statistically significant on about 25 annual observations. Past forecasts suggest the simulated spread is, if anything, too narrow.

**Policy.** The reform is announced for April 2030 but depends on the next general election. Its catch-up formula has not yet been published; the model follows the IFS's description. Uprating law (section 150A of the Social Security Administration Act 1992) requires the State Pension and the Pension Credit guarantee to rise at least with earnings each year. The reform needs that changed for the State Pension, and the proposal needs it changed for the guarantee too; keeping the guarantee's annual earnings link while also protecting it against prices would turn the proposal's saving into a cost ([robustness-checks.md](robustness-checks.md#5-the-pension-credit-guarantee-rule)).

**Means-tested benefits.** Savings are before changes in Pension Credit, Housing Benefit and Council Tax Reduction. If the guarantee keeps its own path, about 11% of each saving comes back through them; if it moves with the State Pension, as it has under the triple lock, savings are about 5% larger. The ranking of rules is unchanged.

**Not modelled:**
- the rising share of spending that is triple-locked, as the new State Pension matures (growth in pensioner numbers is a sensitivity only, above);
- who claims Pension Credit: only [62% of those entitled](https://www.gov.uk/government/statistics/income-related-benefits-estimates-of-take-up-financial-year-ending-2025) did in 2024-25;
- discretionary top-ups or other political responses;
- effects on different groups of pensioners.

## Data sources

| Source | Used for |
|---|---|
| [ONS, CPI annual rate (D7G7)](https://www.ons.gov.uk/economy/inflationandpriceindices/timeseries/d7g7/mm23) | September CPI for each uprating, 2002 onwards |
| [ONS, AWE total pay growth, three-month average (KAC3)](https://www.ons.gov.uk/employmentandlabourmarket/peopleinwork/earningsandworkinghours/timeseries/kac3/lms) | May to July earnings growth for each uprating |
| [OBR, *Economic and fiscal outlook*, October 2026](https://obr.uk/efo/economic-and-fiscal-outlook-october-2026/), detailed economy tables 1.6 and 1.7 | Central path for 2028 to 2032 |
| [OBR, Historical official forecasts database and *Long-term economic determinants* (May 2026)](https://obr.uk/data/) | Past forecast errors (calibration and backtest); long-run CPI and earnings growth |
| [GOV.UK, *Benefit and pension rates 2026 to 2027*](https://www.gov.uk/government/publications/benefit-and-pension-rates-2026-to-2027) and DWP statutory uprating reviews | Official upratings 2012-2027; full new State Pension £241.30, Pension Credit guarantee £238.00 |
| [IFS, *How will the new triple lock work and what effects will it have?*](https://ifs.org.uk/articles/how-will-new-triple-lock-work-and-what-effects-will-it-have) | The reform's design; historical back-cast |
| [IFS, *What do you need to know about the triple lock?*](https://ifs.org.uk/articles/what-do-you-need-know-about-triple-lock) | State Pension spending of £154bn, of which £131bn is triple-locked |
| HMRC and DWP figures on income taxpayers and the State Pension caseload, as reported by [Full Fact](https://fullfact.org/economy/nigel-farage-income-tax-threshold-freeze/) | Income tax offset (16%): 9.58m of 13.3m people over State Pension age pay income tax |
| [CBP, *Fix the triple lock to save it*](https://britishprogress.org/reports/fix-the-triple-lock-to-save-it) and the [calculator methodology](https://triple-lock.britishprogress.org/methodology) | CBP's look-back rule |
| [CBP, *How much will the government's Triple Lock reform save?*](https://britishprogress.substack.com/p/how-much-will-the-governments-triple) (2 October 2026) | CBP's view of the reform |
| [DWP, *State Pension uprating analysis 2026*](https://www.gov.uk/government/publications/state-pension-uprating-analysis-2026/state-pension-uprating) | Validation: official costing of the reform |
| [ONS, 2024-based national population projections, GB summary](https://www.ons.gov.uk/peoplepopulationandcommunity/populationandmigration/populationprojections/datasets/tablea12principalprojectiongbsummary) | Projected pensioner numbers (sensitivity) and validation |
| [IFS, *Savings from triple lock reform could be large but will not be able to fund social care*](https://ifs.org.uk/articles/savings-triple-lock-reform-could-be-large-will-not-be-able-fund-social-care) | Validation: the range of likely savings |
| [DWP, *Income-related benefits: estimates of take-up*, 2024-25](https://www.gov.uk/government/statistics/income-related-benefits-estimates-of-take-up-financial-year-ending-2025) | Pension Credit take-up |

Downloaded data files are not committed. [data/README.md](data/README.md) explains how to fetch them.

## Reproducing the results

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pensionsim fetch-ons     # downloads the ONS series
# save the three OBR workbooks named in data/README.md into data/raw/obr/
uv run pensionsim simulate      # writes tables and charts to outputs/
uv run pensionsim backtest      # past OBR forecasts
uv run pytest                   # tests, no network needed
```

Results are reproducible from the seed in `config/default.toml` and the pinned `uv.lock`.
