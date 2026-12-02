# Tripwires: pensionsim and its headline claims
Registered 2026-12-01. Each coding rule is fixed now, so a miss cannot be recoded later. Not yet git-dated: commit this file to fix the date.

**Escalation contract (all entries):** when a tripwire fires, the model is not changed automatically and the result is not buried. The entry is reopened with a decision memo giving the candidate diagnoses, what each implies for the numbers, and the decision needed. "No change" is allowed only if argued in writing.

### TW-1 · How often the 2.5% floor sets the reform's rise (first ten years)
- **Observable:** share of the ten upratings from April 2030 to April 2039 in which 2.5% sets the rise under the reform's rule.
- **Predicted:** 2 to 8 of 10 (model 80% interval; median 5, mean 4.7). Early warning, first five (April 2030 to April 2034): the 80% interval is 0 to 4 of 5, so flag if all five.
- **Resolution:** October 2033 (early warning); October 2038 (main), when September CPI for the last uprating is published.
- **Coding rule:** use the first-published September CPI 12-month rate and May to July AWE total-pay growth used in each statutory uprating review. Anchor on the level in force in 2029-30. Each year the rise is the highest of CPI, 2.5% and the catch-up (AWE growth since the anchor divided by pension growth since the anchor, minus one). A year counts when 2.5% is strictly above both CPI and the catch-up. Compute this whether or not the reform is enacted. If the government's published formula differs, report both; this rule is the registered one.
- **Stakes:** the 43%; the £3.1bn cost of the floor; most of the £3.6bn (87% of it comes from dropping the floor).

### TW-2 · Next official costing of the reform
- **Observable:** the next DWP or OBR costing of the reform (bill impact assessment, DWP update, or OBR fiscal risks report).
- **Predicted:** the model, aligned as in FT-1, within ±25% of each published year's figure.
- **Resolution:** on publication, expected before April 2030.
- **Coding rule:** run `review/falsifiability/ft1_dwp.py` for the published years, with the same alignment and the latest ONS projection.
- **Stakes:** the cash scale of every £ figure.

### TW-3 · The guarantee's share of the full new State Pension when the reform starts
- **Observable:** single standard minimum guarantee divided by the full new State Pension, April 2030 rates (GOV.UK, *Benefit and pension rates 2030 to 2031*, around November 2029).
- **Predicted:** 98.4% to 98.8%, so the cap on real falls stays 1.2% to 1.6% (the text says 98.6% and 1.4%). April 2027 has already resolved: both rise 3.9%, so the share is unchanged. April 2028 and 2029 are the risks: if the pension gets CPI or 2.5% while the guarantee gets earnings, the share falls and the cap widens.
- **Coding rule:** the published weekly rates, rounded as published.
- **Stakes:** "now 98.6% of it, so never more than 1.4% behind prices".

### TW-4 · OBR long-run pay growth
- **Observable:** long-run nominal average earnings growth in the next OBR long-term economic determinants release.
- **Predicted:** 3.0% to 4.5% (now 3.755%).
- **Resolution:** the next release with an EFO (2027).
- **Coding rule:** the OBR's stated long-run assumption, not a single year's figure.
- **Stakes:** the £3.6bn and its £1.6bn to £8.8bn range. Outside the band, the range no longer brackets the central case.

### TW-5 · Vintage stability
- **Observable:** the model re-run unchanged except for the new OBR EFO and long-run assumptions (spring and autumn 2027).
- **Predicted:** proposal's net saving against the reform £2.7bn to £4.5bn; floor sets the reform's rise in 38% to 48% of years; proposal's saving at least 1.5 times CBP's look-back.
- **Resolution:** each EFO in 2027.
- **Coding rule:** `uv run pensionsim simulate` with default config and the new files; read `summary.csv`.
- **Stakes:** every headline number. A miss means the results are vintage-fragile.

### TW-6 · The government's published catch-up formula
- **Observable:** the formula in the legislation or a DWP technical note.
- **Predicted:** catch-up measured from the level at the reform's start, applied in full each year, with a minimum of the higher of CPI and 2.5%, as modelled and as the IFS describes it.
- **Resolution:** publication, before April 2030.
- **Coding rule:** any difference (rolling window, partial catch-up, another earnings measure) counts as a miss. Then implement the published formula as a new rule and re-run.
- **Stakes:** the 43%, £3.1bn, £3.6bn and the comparison with CBP's look-back.

### TW-7 · Whether the ratchet is in fact going
- **Observable:** legislation that sets the April 2030 uprating by the reformed rule.
- **Predicted (the critique says the ratchet "is set to go"):** in force before the April 2030 uprating.
- **Resolution:** April 2030. The next general election gives an earlier signal.
- **Coding rule:** primary or secondary legislation; announcements and manifestos do not count.
- **Stakes:** the critique's framing. If this misses, the baseline is the triple lock, against which the proposal saves about £13.5bn a year after tax (model, 2030-60 average).
