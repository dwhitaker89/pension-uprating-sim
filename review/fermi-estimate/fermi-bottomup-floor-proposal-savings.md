## Fermi Estimate (bottom-up): cost of the reform's 2.5% floor (A) and the proposal's saving against the reform (B)

Same basis as the top-down pass.

### Overall Estimate
A ≈ **£1.1bn** (£0.4bn to £1.2bn); B ≈ **£1.5bn** (£0.6bn to £1.7bn).

### Methodology
Build the cost one uprating year at a time. Each year, draw CPI and AWE growth around the OBR's long-run values, with independent shocks. Apply each rule's formula, written from scratch. Each year, the floor either binds (adding an excess) or the catch-up wears earlier excess down. Average the level gaps relative to earnings over 31 years and 20,000 draws.

### Key Assumptions
| Variable | Value | Units | Basis | Rationale |
|---|---|---|---|---|
| CPI mean | 2.0 | % | Data [1] | OBR long run |
| AWE growth mean | 3.755 | % | Data [1] | OBR long run, treated as AWE |
| Shock spread | 2.0 (1.5 low case) | points | Judgement | Close to OBR one-year forecast errors |
| Correlation of shocks | 0.3 (0 alt.) | | Judgement | |
| Persistence | 0 | | Judgement | Simplest case |

### Key Sources
| # | Source | Link/Reference | Short Description |
|---|---|---|---|
| 1 | OBR long-term economic determinants, May 2026 | https://obr.uk/data/ | Long-run CPI and earnings growth |

### Python Code
`review/fermi-estimate/fermi_passes.py`, section "Pass B".

### Sanity Check
The result is very sensitive to the shock spread (A falls to £0.4bn at 1.5 points). The floor's cost comes from volatility, not from the means.
