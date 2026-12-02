## Fermi Estimate (top-down): cost of the reform's 2.5% floor (A) and the proposal's saving against the reform (B)

Average a year over 2030-60, 2026-27 earnings terms, net of 16% income tax, £130.9bn triple-locked base, pensioner numbers fixed. All three passes were produced together, after the simulation's results were known, so they are less independent than the method intends.

### Overall Estimate
A ≈ **£1.7bn**; B ≈ **£2.7bn**.

### Methodology
Start from the IFS's published back-cast. Over 2010-11 to 2026-27, the old triple lock added £16bn to 2026-27 spending compared with earnings indexation, and the new rules would have cut it by £9bn. So the reform ends 16 years about £7bn (5.3%) above an earnings link. That excess builds up from zero, so take the time-average as half the end value (2.7%). Split it between the floor and the CPI leg using their shares of the excess in a back-cast over the same years. B is the reform's whole excess over an earnings link, less about 10% for the guarantee's CPI protection.

### Key Assumptions
| Variable | Value | Units | Basis | Rationale |
|---|---|---|---|---|
| Reform's excess over an earnings link, 2026-27 | 5.3 | % | Data [1] | (16 - 9) / 131 |
| Time-average ÷ end value | 0.5 | ratio | Judgement | Excess builds roughly linearly from zero |
| Floor's share of the excess | 59 | % | Derived | Back-cast 2011-2026 with actual September CPI and May to July AWE |
| B ÷ whole excess | 0.9 | ratio | Judgement | The guarantee keeps some CPI protection |

### Key Sources
| # | Source | Link/Reference | Short Description |
|---|---|---|---|
| 1 | IFS | https://ifs.org.uk/articles/how-will-new-triple-lock-work-and-what-effects-will-it-have | £16bn and £9bn back-cast figures |

### Python Code
`review/fermi-estimate/fermi_passes.py`, section "Pass A".

### Sanity Check
History had CPI averaging 2.7% and real pay growth well below the OBR's long run, so this pass leans on one 16-year episode.
