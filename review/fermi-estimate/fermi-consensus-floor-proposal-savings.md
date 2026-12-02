# Consensus Fermi Estimate: cost of the reform's 2.5% floor (A) and the proposal's saving against the reform (B)

Average a year over 2030-60, 2026-27 earnings terms, net of 16% income tax, £130.9bn base, pensioner numbers fixed. Simulation: A £3.1bn, B £3.6bn.

## Summary comparison

| | Top-down (IFS aggregates) | Bottom-up (yearly draws) | Analogy (history 2003-2027) |
|---|---|---|---|
| A, floor's cost | £1.7bn | £1.1bn (£0.4bn to £1.2bn) | £2.0bn (£0.3bn to £4.3bn) |
| B, proposal's saving | £2.7bn | £1.5bn (£0.6bn to £1.7bn) | £2.9bn (£0.8bn to £5.7bn) |
| Data-based assumptions | 1 | 2 | 1 |
| Judgement-based assumptions | 2 | 3 | 2 |

The passes agree on the order of magnitude (£1bn to £4bn) and that B exceeds A, but they sit below the simulation.

## Convergence and divergence

Rebuilding the bottom-up pass step by step shows what lifts the simulation:

| Step | A | B |
|---|---|---|
| Long run only, 2.0-point shocks, no persistence | £1.1bn | £1.5bn |
| + OBR's weak early pay path (2.3% to 3.5% in 2030-36) | £1.9bn | £2.3bn |
| + spreads matching the model's calibration (CPI 2.4, AWE 2.1 points) | £2.7bn | £3.2bn |
| + persistence of 0.3 | £3.2bn | £3.8bn |

All three additions come from the simulation's own inputs, so its figures can be reproduced from first principles. They are not an artefact of its code. Two of the three are weakly grounded:
- The early pay path is the OBR's National Accounts earnings measure, not AWE, which has run 0.34 points higher on average since 2010 (0.83 points since 2020; see `EXPLAINER.md`).
- The VAR's persistence coefficients are not statistically significant.

## Assumption audit
- **Crux, shock size:** all passes depend on it, at very different values. The simulation's spreads come from OBR forecast errors (data), and the backtest says they may still be too narrow. Best grounded: the model's.
- **Crux, earnings measure:** only the simulation and a separate source-quality check consider it. It moves A by more than £1bn.
- **One pass only, persistence:** the simulation includes it; history embeds whatever persistence actually occurred.

## Consensus estimate

Built from the best-grounded elements: the OBR early path, the model's calibrated spreads, and half the weak persistence.
- **A, the floor's cost:** about **£2.5bn** a year, plausible range £1.5bn to £3.5bn. It is £2.9bn if the OBR measure is right for AWE, and £1.7bn if AWE runs 0.34 points higher.
- **B, the proposal's saving:** about **£3bn**, plausible range £2bn to £4bn. It is £3.5bn and £2.1bn in the same two cases.

The simulation's £3.1bn and £3.6bn sit in the upper half of these ranges, near the "OBR measure is right" case. Every pass agrees the proposal saves more than the reform; history and the top-down pass put B about £1bn above A.

## Residual uncertainty
Whether AWE will keep growing faster than the OBR's earnings measure, how volatile pay and prices will be, and how persistent shocks are. These cannot be settled now; TW-1, TW-4 and TW-5 track them.

Code: `review/fermi-estimate/fermi_passes.py` (all passes, the reconciliation and the consensus).
