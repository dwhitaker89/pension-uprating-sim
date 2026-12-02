# Falsifiability tests: pre-registration

Written 2026-12-01 19:26 UTC, before any of the results below were computed. Not yet git-dated: the branch has no commits, and commits wait for the owner's go-ahead.

Edited on 2 December 2026 for publication: references to an unpublished critique and an internal review were made general. Observables, bands and stakes are unchanged.

Disclosed in advance: an earlier internal red-team review had already shown an unaligned gap of about 23% and 29% between this model's cash savings from the reform (uprating years 2040 and 2050) and DWP's figures. The model's triple lock premium (0.65 points a year over earnings) was also already visible in `summary.csv`. Neither aligned figure below had been computed when the bands were set.

## FT-1 · Nearest existing refuter: DWP's costing of the reform

- **Claim under test:** the cash scale of the model's savings from changing the uprating rule, which underpins the headline £3.1bn, £3.6bn and £1.2bn.
- **Comparator (independent; never used in calibration):** DWP, *State Pension uprating analysis 2026*. The reform against the current triple lock saves £15bn in 2039-40 and £50bn in 2049-50 in nominal terms (£11bn and £30bn in 2025-26 prices), excluding tax.
- **Observable:** the model's mean saving from `anchored_triple_lock` against `triple_lock` in fiscal years 2039-40 and 2049-50 (uprating years 2039 and 2049), gross of tax. To align:
  1. Convert to cash with each path's simulated earnings index relative to 2026-27.
  2. Scale by the GB population of State Pension age (ONS 2024-based principal projection; fiscal year t is the mean of mid-years t and t+1), relative to 2026-27.
  3. Keep the flat-rate share at 0.85 (no adjustment).
- **Pass band:** both aligned figures within ±25% of DWP's (£11.25bn to £18.75bn for 2039-40; £37.5bn to £62.5bn for 2049-50). Otherwise FAIL.
- **Reported, not graded:** the comparison in 2025-26 prices (using the model's CPI path) against £11bn and £30bn, and against CBP's calculator (£14.3bn and £55.7bn before tax).
- **Stakes:** the headline £ levels. Rankings, ratios and the 43% do not depend on the cash scale.

## FT-2 · Independent back-cast: IFS on the reform's rules, 2010-11 to 2026-27

- **Claim under test:** the rule implementations (anchored catch-up and 2.5% floor) and the £131bn costing base behind the £3.1bn and £3.6bn.
- **Comparator (independent):** IFS, *How will the new triple lock work and what effects will it have?* (September 2026):
  - (a) the old triple lock added £16bn to annual spending by 2026-27 compared with earnings indexation since 2010-11;
  - (b) had the new rules applied, 2026-27 spending would be £9bn lower than it is;
  - (c) under the new rules the State Pension would still have risen 6% in real terms from 2010 to 2026.
- **Observables:** the model's rules applied to actual inputs (September CPI, May to July AWE, as in `pensionsim validate`) from April 2011 to April 2026, with the new rule anchored on 2010-11. Costs use £131bn, the 2026-27 flat-rate spending base. The actual path is the official upratings (including the 2022 suspension). Earnings indexation is AWE growth. The real change in (c) is deflated by CPI from April 2010 to April 2026.
- **Coding rule:** the April 2011 uprating uses CPI under the rule definition. The actual 2011 uprating used RPI; that variant is reported, not graded.
- **Pass bands:** (a) £12.8bn to £19.2bn; (b) £7.2bn to £10.8bn; (c) 4% to 8%. PASS only if all three are inside; FAIL if any is outside.
- **Stakes:** a fail on (b) or (c) puts the floor and anchor machinery behind the £3.1bn and £3.6bn in doubt; a fail on (a) only puts the costing base in doubt.

## FT-3 · Hold-out: how often the 2.5% floor sets the reform's rise

- **Claim under test:** "sets the reform's rise in 43% of years".
- **Design:** take each backtest vintage whose first unknown uprating year s leaves nine realised upratings (s + 8 ≤ 2027). For each, simulate from that vintage's OBR forecast with the VAR fitted only to data before s, exactly as `backtest.py` does. Apply the government's rule from s, anchored at s. Record the model's distribution of the share of the nine upratings in which 2.5% exceeds both CPI and the catch-up. Realised: the same statistic on actual inputs.
- **Statistics:** the share of vintages whose realised value falls inside the model's 80% interval, and the mean percentile of the realised value.
- **Grading:** 2002 to 2027 holds at most two independent nine-year windows, so this test cannot PASS. It FAILS if the realised share is outside the 80% interval in more than half the vintages and the mean percentile is below 0.15 or above 0.85 (systematic bias). Otherwise UNDERPOWERED.
- **Known contamination:** shock scales come from OBR errors over the whole period.
- **Stakes:** the 43%, and through it the £3.1bn cost of the floor.
