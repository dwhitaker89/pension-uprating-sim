# Simulated savings from each uprating rule

Snapshot of `outputs/savings_table.md` from the central run: OBR October 2026 forecast, 10,000 paths, seed 20261201. Run `uv run pensionsim simulate` to regenerate it. The pensioner projection behind the second column is in `caseload.csv`; `summary.csv` has every rule's full statistics.

£bn a year in 2026-27 earnings terms, net of income tax (16% of each pound), with pensioner numbers held fixed except in the "projected pensioner numbers" column, which scales each year by the ONS-projected pension-age population relative to 2026-27. Each cell is the mean across 10,000 simulated paths, with the 10th to 90th percentile in brackets. A negative figure is a cost. "Paths with a saving" is the share of paths whose average saving is positive.

## (a) Against the current triple lock

| Rule | Average, 2030-31 to 2060-61 | Average, projected pensioner numbers | 2035-36 | 2040-41 | 2050-51 | 2060-61 | Paths with a saving |
|---|---|---|---|---|---|---|---|
| Government's 2030 reform | 9.9 (6.1 to 13.8) | 12.4 (7.6 to 17.2) | 2.3 (0.0 to 4.8) | 6.2 (2.5 to 10.1) | 13.5 (7.5 to 19.6) | 20.9 (12.6 to 29.5) | 100% |
| CBP look-back | 11.5 (7.4 to 15.8) | 14.3 (9.1 to 19.5) | 6.9 (3.0 to 10.8) | 8.4 (3.8 to 13.3) | 13.9 (7.7 to 20.4) | 19.8 (12.0 to 27.9) | 100% |
| Reform without the 2.5% floor | 13.0 (7.1 to 19.6) | 16.2 (8.9 to 24.3) | 5.6 (1.6 to 10.1) | 9.8 (4.1 to 16.2) | 16.8 (8.7 to 26.0) | 24.1 (13.9 to 35.4) | 100% |
| Proposal | 13.5 (7.4 to 20.2) | 16.7 (9.2 to 25.0) | 6.3 (2.2 to 10.9) | 10.2 (4.3 to 16.8) | 17.2 (9.0 to 26.4) | 24.5 (14.2 to 35.9) | 100% |

## (b) Against the government's 2030 reform (its stated policy)

| Rule | Average, 2030-31 to 2060-61 | Average, projected pensioner numbers | 2035-36 | 2040-41 | 2050-51 | 2060-61 | Paths with a saving |
|---|---|---|---|---|---|---|---|
| Triple lock (current) | -9.9 (-13.8 to -6.1) | -12.4 (-17.2 to -7.6) | -2.3 (-4.8 to 0.0) | -6.2 (-10.1 to -2.5) | -13.5 (-19.6 to -7.5) | -20.9 (-29.5 to -12.6) | 0% |
| CBP look-back | 1.6 (-0.9 to 4.4) | 1.9 (-1.2 to 5.3) | 4.6 (0.8 to 8.4) | 2.2 (-1.5 to 6.6) | 0.4 (-4.2 to 5.6) | -1.1 (-6.9 to 4.5) | 79% |
| Reform without the 2.5% floor | 3.1 (0.5 to 7.4) | 3.8 (0.6 to 9.0) | 3.3 (0.0 to 8.3) | 3.6 (0.0 to 10.2) | 3.3 (0.0 to 10.3) | 3.2 (0.0 to 9.5) | 100% |
| Proposal | 3.6 (0.8 to 8.0) | 4.4 (1.0 to 9.7) | 4.0 (0.0 to 9.3) | 4.0 (0.0 to 10.8) | 3.7 (0.0 to 10.6) | 3.6 (0.0 to 10.1) | 100% |

Gross figures (divide net by 0.84) and the other rules are in `savings_table.csv`.
