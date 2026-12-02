# Crux analysis: refined State Pension proposal against CBP's look-back

Date: 1 December 2026 · Model: `pensionsim` (central run: 10,000 paths, OBR October 2026 forecast, reforms from April 2030) · Sensitivity runs change one parameter at a time from the central case.

## Claims under test

- **H1.** The proposal saves £3.6bn a year more than the government's 2030 reform, after income tax. The proposal is an earnings link anchored to April 2030, never cut in cash terms, never more than 2 points below CPI in a year, and never below a CPI-protected Pension Credit guarantee. The figure is a 2030-60 average in today's terms, on the £131bn triple-locked base.
- **H2.** That is about twice CBP's saving on the same basis (£1.6bn).
- **H3.** Real-terms cuts are limited: 20% of simulated years, none deeper than about 1.5 points.

Written for an earlier version of the proposal, which also limited real-terms falls to 2 points a year (a "cushion"). This analysis led to dropping the cushion.

No separate mechanism-scoping note exists. The mechanisms below are taken from the README method.

- **M1. Baseline cost.** The government's reform pays more than earnings when its 2.5% floor or CPI protection binds.
- **M2. Proposal's deviations from the earnings line.** These come from the cash floor, the floor at the guarantee, and the cushion.
- **M3. CBP's window dynamics.** Rises are clawed back while past increases sit inside the ten-year window, then caught up when they leave it.
- **M4. Translation to pounds.** Triple-locked base, income tax offset, pensioner numbers.

**What the headline is made of.** Of the £3.6bn:
- £3.1bn (87%) is the government's 2.5% floor, which the proposal drops. The floor binds in 31% of simulated years after 2030.
- £0.45bn (13%) comes from letting the State Pension fall up to about 1.4% behind prices before the Pension Credit floor stops it.

So H1 rests on one question above all: how often nominal pay growth falls below 2.5%. In the simulation it does so in 31% of years. In the actual uprating data it did so in 27% of years over 2002-27: none in 2002-09 and 39% in 2010-27.

## Phase 1: Parameters

| # | Parameter | Mechanism | What it represents |
|---|-----------|-----------|-------------------|
| 1 | Long-run nominal earnings growth (3.75%) | M1, M3 | Where pay growth settles from 2037; sets how often it falls below 2.5% |
| 2 | Long-run CPI (2.0%) | M1, M2 | With parameter 1, sets real pay growth and how often prices beat pay |
| 3 | Medium-term earnings path, 2028-32 (OBR EFO, 2.1% to 2.6%) | M1 | Pay growth in the first reform years; the OBR forecasts wages and salaries per employee, not the AWE series that sets upratings |
| 4 | Fade to the long run (5 years, linear) | M1 | How fast the path moves from the last OBR forecast year to long-run values |
| 5 | Shock size (scaled to OBR forecast errors: CPI x1.07, earnings x0.90) | All | Spread of CPI and pay around the central path |
| 6 | Shock shape (normal) | All | Weight of extreme years |
| 7 | Dynamics: persistence and wage feedback (VAR coefficients) | All, especially M3 | How long deviations last, and how inflation feeds into later pay |
| 8 | Guarantee headroom (guarantee is 98.6% of the full new State Pension) | M2 | How far the State Pension can fall behind prices before the floor binds |
| 9 | Cushion (2 points a year) | M2 | Largest real cut allowed in a single year |
| 10 | Anchor credibility (political overrides) | M2, M1 | Whether a rise above the earnings line is later unwound or locked in |
| 11 | CBP catch-up specification (gap closed in one year) | M3 | How CBP's rule repays a shortfall |
| 12 | Triple-locked base (£131bn) | M4 | Spending the rules apply to |
| 13 | Income tax offset (0.16) | M4 | Share of each pound saved that returns as lower income tax |
| 14 | Pensioner numbers (held fixed) | M4 | Caseload growth to 2060 |
| 15 | Reform start (April 2030) and pre-reform triple lock years (2028-29) | M1, M3 | Starting point, set by policy |

## Phase 2: Parameter assessment

Sensitivity is measured against H1 (central £3.6bn net) and, where it differs, H2 (central ratio 2.2).

| # | Parameter | Tested range: H1, with H2 or H3 where relevant | Sensitivity | Source quality | Verdict |
|---|-----------|------------------------------------|-------------|---------------|---------|
| 1 | Long-run earnings growth | 2.5%: £13.3bn · 3.0%: £8.8bn · 4.5%: £1.6bn · 5.0%: £1.1bn. Ratio to CBP 2.1 to 1.2 | High | Moderate: one official projection (OBR LTED, 3.75%); actual averages 4.2% (2002-09) and 3.2% (2010-27) | **CRUX** |
| 2 | Long-run CPI | 1.5%: £3.0bn · 2.5%: £4.5bn · 2.9%: £5.4bn | Medium | Strong: 2% target, OBR assumption | Standard |
| 3 | Medium-term earnings path | -0.5pp: £4.5bn · +0.5pp: £2.9bn | Medium | Moderate: OBR forecast on a different earnings measure (4.0% against AWE's 4.8% for April 2026) | Standard |
| 4 | Fade to the long run | 2 years: £3.1bn · 10 years: £4.5bn | Medium | Weak: the linear fade is an assumption; the OBR's long-term determinants have their own year-by-year path | Standard |
| 5 | Shock size | x0.5: £0.5bn, and CBP then saves more (ratio 0.6) · x0.75: £1.6bn · x1.5: £9.4bn · x2: £15.3bn | High | Moderate: matched to OBR errors on annual averages, but the backtest put only 52% of outcomes inside an 80% band, suggesting the spread is too narrow | **CRUX** |
| 6 | Shock shape | Fat-tailed shocks (Student t, 4 df, same variance): £3.0bn, ratio 2.4 | Medium | Weak: normal assumed; CBP's own methodology says normal shocks understate large inflation surprises | Standard |
| 7 | Dynamics | No persistence: £3.1bn, ratio 1.7 · double persistence: £7.9bn, ratio 6.7 · no wage feedback: £3.9bn, ratio 4.1 | High (H2), Medium-High (H1) | Weak: 25 annual observations; no dynamic coefficient significant (t-statistics 0.8 to 1.3) | **CRUX** |
| 8 | Guarantee headroom | 95%: £3.9bn, real cuts in 26% of years · 100%: £3.1bn, no real cuts | Medium (H1), High (H3) | Strong: DWP rates; a design choice | Anchor |
| 9 | Cushion | 1 point: £3.55bn · 2, 3 or 4 points, or none: £3.59bn. Never binds, because the floor at the guarantee binds first | Low | Strong: a design choice | Simple |
| 10 | Anchor credibility | Override paying CPI but keeping the anchor (the smoothed link): £3.1bn · re-anchoring after each squeeze (the double lock): **-£3.9bn**, costing more than the government's reform | High (sign flips) | Weak: political judgement | **CRUX** |
| 11 | CBP catch-up specification | Spread over 3 years: CBP saves £10.6bn, but the pension ends 9% behind earnings by 2060 | High (H2 only) | Moderate: the report defines the keep-up factor as "the amount needed for pensions to have kept pace over the previous decade"; the methodology page does not confirm one-year closure | **CRUX** (H2) |
| 12 | Triple-locked base | All State Pension spending (£154bn): £4.2bn | Proportional to pounds, none on percentages | Strong: IFS | Anchor |
| 13 | Income tax offset | 0.10: £3.8bn · 0.25: £3.2bn | Low | Moderate: HMRC counts times an assumed average marginal rate | Simple |
| 14 | Pensioner numbers | +0.5% a year: x1.10 · +1% a year: x1.22 | Medium | Strong once projections are used (ONS, OBR); not yet in the model | Standard |
| 15 | Reform start and pre-reform years | Set by policy; a 2028 start changed little in earlier runs | Low | Strong | Simple |

**Note:** parameters 1, 5 and 7 act through one channel: how often nominal pay growth falls below 2.5% and the government's floor binds. Together they move H1 from under £1bn to over £15bn. Everything else is scaffolding. H2 also depends on parameters 7 and 11. The ranking against CBP held in every run except shocks halved, which the OBR's forecast record makes implausible.

## Phase 3: Crux disposition

### Long-run nominal earnings growth (#1)
**Disposition:** Bound and scenario

This is a long-run projection, and splitting it into productivity growth plus the GDP deflator does not reduce the uncertainty, because productivity growth is the uncertain part. Use low, central and high values of 3.0%, 3.75% and 4.5%:
- 3.0% is close to the 2010-27 average of 3.2%;
- 3.75% is the OBR's 2026 long-term determinants assumption;
- 4.5% is near the 2002-09 average of 4.2%.

Report H1 as conditional: £8.8bn, £3.6bn and £1.6bn a year. Weak pay growth makes the government's floor bind more often, so the proposal's advantage is largest exactly when pay disappoints.

### Shock size (#5)
**Disposition:** Triangulate

The saving is close to the cost of the options embedded in the government's floor and CPI protection, so it scales with volatility. Build a defensible range from four estimates:
1. OBR forecast errors by horizon (the current calibration).
2. The Bank of England's and the OBR's fan charts for CPI and earnings.
3. Historical volatility of the uprating inputs themselves (September CPI and May to July AWE).
4. The scale at which the backtest's coverage reaches the nominal 80%.

The present evidence points to a scale at or above 1, which would raise H1.

### Dynamics: persistence and wage feedback (#7)
**Disposition:** Triangulate

These are single matrices, poorly pinned down by 25 annual points. Three approaches:
1. Bootstrap the VAR, so that parameter uncertainty flows through to the headline distribution.
2. Re-estimate on a longer history, CPI from 1989 and average earnings from the 1960s, noting structural breaks.
3. Cross-check against external estimates of UK wage-price persistence, and against CBP's monthly model, in which pay responds to inflation with a one- to two-month lag.

### Anchor credibility (#10)
**Disposition:** Fractal down

This is a claim about political behaviour, not a model parameter.

**Sub-claim for mechanism-scoping:** "Under an anchored earnings link, UK governments would unwind, rather than lock in, a rise above the earnings line within N years of an inflation squeeze, with probability p over 2030-60."

Evidence to weigh:
- the 75p backlash of 2000;
- the 2022 suspension of the earnings link;
- the 1980-2010 price link, which let the pension fall relative to earnings for three decades.

probabilistic-forecast fits this sub-claim. The government's own reform relies on the same anchor, so the exposure is partly shared. A government that only ever pays CPI in place of a real cut, keeping the anchor, costs £0.45bn, not the whole saving.

### CBP catch-up specification (#11, H2 only)
**Disposition:** Triangulate

The question is resolvable rather than genuinely uncertain:
1. CBP's definition and worked example for 2030 (keep-up factor of 3.1%).
2. Reproduce a published CBP figure with our implementation (CBP's own estimate of £6.2bn in 2030, or its estimate of the government reform's saving).
3. Ask the authors.

## Phase 4: Effort allocation

**Focus here** (the cruxes, where the estimate lives or dies):
- **Shock size:** triangulate with fan charts, input volatility and backtest coverage, and rerun with the supported scale; this alone could double or halve H1.
- **Dynamics:** bootstrap the VAR and re-estimate on a longer history, then report H1 and H2 as distributions, not points.
- **Long-run earnings growth:** stop defending one number; publish H1 at 3.0%, 3.75% and 4.5%.
- **Anchor credibility:** scope the override sub-claim and report the CPI-override and re-anchoring scenarios next to the headline.
- **CBP specification (H2):** confirm one-year closure by reproducing a published CBP number.

**Get right but don't overthink** (anchors and standard parameters):
- Medium-term earnings path: adjust the OBR's measure towards AWE using the historical gap between them.
- Fade: replace the linear fade with the OBR's year-by-year long-term determinants path.
- Shock shape: keep the fat-tailed run as a robustness line (-17%).
- Guarantee headroom: present it as a design choice; it sets the deepest possible real cut (about 1.4%).
- Pensioner numbers: scale savings by ONS or OBR caseload projections (+10% to +22%).
- Long-run CPI and the £131bn base: keep, with sources.

**Keep simple** (low sensitivity):
- Cushion: drop it. Once the State Pension is floored at the guarantee, the cushion never binds, so the rule is simpler without it.
- Income tax offset: keep 0.16 and quote £3.2bn to £3.8bn if challenged.
- Reform start: set by policy.

## Implications for the proposal

1. The cushion clause can go. "Never cut in cash terms and never below the Pension Credit guarantee" gives the same results and keeps any real fall under about 1.5 points.
2. £3.6bn is a central estimate that rises sharply if pay growth is weak or volatile. A range ("£1.6bn to £8.8bn depending on pay growth") is more defensible than a point.
3. Most of the advantage over the government's reform comes from not keeping its 2.5% floor. That is a sharper argument than the cushion.
