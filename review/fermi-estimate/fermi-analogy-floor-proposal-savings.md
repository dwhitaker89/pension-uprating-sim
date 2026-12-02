## Fermi Estimate (analogy): cost of the reform's 2.5% floor (A) and the proposal's saving against the reform (B)

Same basis as the top-down pass.

### Overall Estimate
A ≈ **£2.0bn** (£0.3bn to £4.3bn across windows); B ≈ **£2.9bn** (£0.8bn to £5.7bn).

### Methodology
Use the UK's actual uprating inputs (September CPI, May to July AWE) for 2003 to 2027 as the reference class. Start the reform in each year from 2003 to 2018, run it for ten years, and average the level gaps across the 16 windows.

### Key Assumptions
| Variable | Value | Units | Basis | Rationale |
|---|---|---|---|---|
| Uprating inputs | actual | | Data [1] | ONS D7G7 (September), KAC3 (July) |
| Window length | 10 | years | Judgement | Enough for catch-ups to complete |
| History as representative | yes | | Judgement | CPI averaged 2.73%, AWE 3.42%: higher inflation and much lower real pay growth than the OBR long run |

### Key Sources
| # | Source | Link/Reference | Short Description |
|---|---|---|---|
| 1 | ONS | https://www.ons.gov.uk/ | CPI annual rate (D7G7), AWE total pay growth (KAC3) |

### Python Code
`review/fermi-estimate/fermi_passes.py`, section "Pass C".

### Sanity Check
The windows overlap, so the spread understates the uncertainty. The 2010s (weak pay) dominate the high end.
