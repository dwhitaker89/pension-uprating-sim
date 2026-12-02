# Falsifiability Audit: pensionsim and its headline claims
Date: 2026-12-01 · Target: README method, code and outputs, and the headline claims drawn from them · Tests: 3 run (1 PASS, 1 FAIL, 1 UNDERPOWERED) · 7 tripwires registered (`tripwires-pensionsim.md`)

The headline claims tested here come from a short written critique of CBP's position on the triple lock, which is not in this repository. The figures themselves are listed in the scorecard and the tests.

Bands were written down before the tests ran (`falsifiability-preregistration.md`, 19:26 UTC). The scripts are in `review/falsifiability/`.

## Summary

The facts the critique cites can be checked now, and they hold. The cash scale behind its £ figures passes against DWP's costing, though the model sits about a fifth below DWP. The rule machinery matches the IFS's back-cast of the reform to within a few per cent; one IFS figure, a real-terms growth rate that the critique doesn't use, does not match. Every number the argument rests on (43%, £3.1bn, £1.2bn, £3.6bn, "about twice", "by 2060 costs more") is a forecast that cannot be tested until the reform's inputs arrive from October 2029. The test of the 43% on past forecasts is too weak to pass, and where it missed, it predicted the floor would bind *less* often than it did. The protections in the proposal (never more than 1.4% behind prices, nobody on the full State Pension drawn into means-testing) are true by construction, not findings.

## Scorecard

| Class | Share of what the critique rests on | Notes |
|---|---|---|
| (a) falsifiable now | 10 of 21 figures: the facts cited (CBP's words, the IFS quote, the floor in both designs, 98.6%, 62%, October 2026 forecast), plus the cash scale and rule machinery | Data check: all facts match their sources. FT-1 PASS, FT-2 FAIL (part c only), FT-3 UNDERPOWERED |
| (b) falsifiable by year | 8 of 21 figures, and all of the quantitative case: 43%, £3.1bn, £1.2bn, £3.6bn, £1.6bn to £8.8bn, "about twice", "saves more at first", "by 2060 costs more". Also "The triple lock's ratchet is going" | Savings are counterfactual but computable afterwards, because the rules are mechanical. First data: October 2029 (April 2030 uprating). The 43% over ten years resolves October 2038; the 2060 claims in 2059-60 |
| (c) no data pathway | None of the 21 figures. Who actually gains from the guarantee depends on take-up and caseloads the model leaves out | Would need survey-based microsimulation (FRS) |
| (d) convention or true by construction | 3 of 21: "never more than 1.4% behind prices", "Anyone on the guarantee never loses in real terms", "nobody on the full State Pension is drawn into means-testing". Costing conventions: fixed caseload, 2026-27 earnings terms, 16% tax offset, 0.85 flat-rate share, 2030-60 average. The £1.6bn to £8.8bn is a scenario range, not a confidence interval | Must not be described as tested |

The quantitative case is mostly class (b): honest as forecasts, not yet evidence.

## Check-bucket audit

| Existing check | Bucket | Finding |
|---|---|---|
| `pensionsim validate`: official upratings rebuilt from ONS inputs, 2012-2027 | Falsification (implementation) | PASS. Matches except data revisions (at most 0.3 points) and the 2022 suspension. Comparator independent (DWP's record) |
| Calibration: model shock spreads against OBR forecast-error spreads | Consistency | Agreement is by construction (shocks scaled to match). Never call it validation; the README does not |
| Backtest, 31 OBR vintages: triple lock inside its 80% band 52% of the time | Falsification, partly contaminated (shock scale fitted on errors from the same years) | No pre-set band; windows overlap, so effective n is about 2. UNDERPOWERED, with a clear direction: too narrow in the 2010s (pay optimism) and after 2022. README already says to treat tails as too narrow |
| Model triple lock premium 0.65 points a year vs the OBR's long-run 0.6 | Plausibility (independent comparator, no band set) | Consistent. Not a test |
| Crux sensitivity runs | Plausibility | Scenario ranges. The £1.6bn to £8.8bn must not be presented as uncertainty about the central case |
| Proposal back-cast 2002-2027 | Plausibility | Illustration of behaviour, no band |
| Independent rebuilds of CBP's rule and the reform's rule | Consistency with spec | Code matches the rules as published (CBP report; IFS description). Says nothing about the world |
| Data check of the critique | Consistency, plus Type M reconciliation | Quotes, rates and take-up reconcile to sources |
| Earlier internal red-team review (gap to DWP) | n/a | Converted into FT-1 |

## Test register

### FT-1 · PASS (near the lower edge) Nearest existing refuter: DWP's costing of the reform
**Claim under test:** the cash scale of the model's savings from changing the uprating rule (Type F, class a via refuter). Underpins £3.1bn, £3.6bn and £1.2bn.
**Test:** model's saving from the reform against the triple lock, gross, in fiscal years 2039-40 and 2049-50. Aligned by converting to cash with each path's earnings index, and by scaling with the GB population of State Pension age (ONS 2024-based principal projection: 12.33m in 2026-27, 14.88m in 2039-40, 14.95m in 2049-50). Comparator: DWP, State Pension uprating analysis 2026, £15bn and £50bn nominal (https://www.gov.uk/government/publications/state-pension-uprating-analysis-2026/state-pension-uprating).
**Pre-committed band:** within ±25% of DWP for both years (set 19:26 UTC, before the aligned figures were computed; the unaligned gap was already known).
**Stakes:** the headline £ levels. Not the rankings, ratios or 43%.
**Result:** 2039-40 £11.7bn (-21.7%); 2049-50 £39.3bn (-21.4%). Both inside, near the edge. Not graded: in 2025-26 prices £8.6bn and £23.9bn against DWP's £11bn and £30bn (-22%, -20%); against CBP's calculator, -18% and -29%.
**Note:** the shortfall is steady at about a fifth in both years, which points to something systematic rather than noise. One likely cause is the fixed 0.85 flat-rate share: as pre-2016 additional pensions (uprated by CPI) die out, more spending is triple-locked, and a share near 1.0 by the 2040s would close most of the gap. If DWP is right, the critique's £ figures are conservative.
**Disposition:** passed; no action. Logged as TW-2 for the next official costing.

### FT-2 · FAIL (part c only) Independent back-cast: IFS on the reform's rules, 2010-11 to 2026-27
**Claim under test:** the rule implementations and the £131bn base behind the £3.1bn and £3.6bn.
**Test:** model rules applied to actual inputs from April 2011, new rule anchored on 2010-11. Comparator: IFS, *How will the new triple lock work and what effects will it have?* (https://ifs.org.uk/articles/how-will-new-triple-lock-work-and-what-effects-will-it-have).
**Pre-committed bands:** (a) £12.8bn to £19.2bn; (b) £7.2bn to £10.8bn; (c) 4% to 8%. All three inside to pass.
**Stakes:** (b) tests the floor and anchor machinery; (c) only how the history is described.
**Result:** (a) old triple lock vs earnings indexation, 2026-27: **£16.0bn** (IFS £16bn). (b) new rules vs actual: **£9.4bn lower** (IFS £9bn); our rebuild and the package rule agree exactly. (c) real growth under the new rules, CPI-deflated April 2010 to April 2026: **10.3%** (IFS 6%): outside.
**Escalation (decision memo):**
- *Diagnosis 1, comparator definition:* the IFS's 6% may not be CPI-deflated. Relative to earnings, the back-cast gives 5.75%, but the IFS text says "faster than inflation". If this is right, no model change is needed.
- *Diagnosis 2, deflator:* checked post hoc. From 2010 to 2025 the GDP deflator rose 50% against CPI's 55% (OBR database), so a GDP deflator moves the result further from 6%, not closer.
- *Diagnosis 3, rule difference:* largely ruled out, because (b) matches the 2026-27 level to within 0.3%.
- *Implications:* no headline figure depends on (c). Parts (a) and (b), which do bear on them, pass.
- *Decision requested:* accept as a comparator mismatch with no model change, or ask the IFS for the series behind its Figure 2. Recommended: accept, and note it in the README.

**Disposition:** dispositioned 2026-12-01. The owner accepted it as a difference in how the IFS defines its 6%; no model change. Rationale: parts (a) and (b), which test the cost machinery, match; no headline figure depends on (c).

### FT-3 · UNDERPOWERED Hold-out: how often the 2.5% floor sets the reform's rise
**Claim under test:** "sets the reform's rise in 43% of years" (Type F, class b; partial class a via hold-out).
**Test:** 16 OBR vintages (2011-2018). Each simulates from that vintage's forecast with the VAR fitted only to earlier data, applies the reform's rule for nine years, and compares the predicted floor-setting share with what actual inputs give.
**Pre-committed band:** cannot pass (at most two independent windows). FAIL if more than half fall outside the 80% interval *and* the mean percentile is below 0.15 or above 0.85.
**Stakes:** the 43%, and through it the £3.1bn.
**Result:** 10 of 16 inside (62%), mean percentile 0.69. UNDERPOWERED. Where it missed (windows starting 2013 to 2015), the floor bound in 67% to 78% of years against a predicted 90th percentile of 44% to 56%. The model under-predicted, probably because the OBR kept expecting a pay recovery that did not come. Later windows sit inside the band.
**Implication:** no evidence that 43% is too high; the miss runs the other way.

### Unregistered observations (not tests; no bands were set)
- In 2039-40 the model's aligned 10th to 90th percentile (£4.2bn to £19.9bn) matches the IFS's "anywhere between £4 billion and £20 billion" (https://ifs.org.uk/articles/savings-triple-lock-reform-could-be-large-will-not-be-able-fund-social-care). It is the same concept, but the IFS does not say how its range was made.
- Applied to 2011-2026, the reform's rule would have had the 2.5% floor set the rise in 8 of 16 years (50%), against the model's 43% for 2030-60.

## Decisions (owner, 2026-12-01)
1. **FT-2(c):** accepted as a comparator mismatch; no model change (see FT-2).
2. **Too-narrow tails (backtest, FT-3):** keep the README caveat; no change to the numbers. Written rationale: both tests are underpowered, and their misses were under-predictions of how often the floor binds, which makes the 43% conservative. Wider shocks (x1.5) would raise the proposal's saving to £9.4bn against the reform and keep its lead over CBP's look-back. Narrower shocks (x0.5) would cut it to £0.5bn, below CBP's. Both stay reported in the crux analysis rather than adopted.
3. **Wording:** the critique's last line now reads "The triple lock's ratchet is set to go", since the reform starts in April 2030 only if Labour wins the next election (TW-7).
4. **Pay measure (source-quality check, later the same day):** the critique now says the floor sets the rise "in about 40% of years" (model 43%; 35% to 39% if AWE keeps running above the OBR's earnings measure) and that the proposal saves "well above" CBP's look-back (2.2 times central, 1.6 times in those cases). The £ figures stay at the model's central case with their range.
