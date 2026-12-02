# Data

Nothing under `data/raw/` is committed. Recreate it as follows.

## ONS series (automatic)

```bash
uv run pensionsim fetch-ons
```

This saves two series as JSON, each with a `.meta.json` file recording the URL and the time
it was retrieved:

| Series | ONS ID | What it is | Used for |
| --- | --- | --- | --- |
| CPI annual rate, all items | D7G7 (MM23) | 12-month CPI inflation, monthly | September value sets the next April's uprating |
| AWE, whole economy, total pay | KAC3 (LMS) | Three-month average year-on-year growth | July value (May to July) sets the next April's uprating |

## ONS population projections (for the validation scripts only)

`review/falsifiability/ft1_dwp.py` reads the GB summary of the ONS 2024-based national
population projections (principal projection, table A1-2). Save it as
`data/raw/ons/gbpppsummary2024.xlsx` from
<https://www.ons.gov.uk/peoplepopulationandcommunity/populationandmigration/populationprojections/datasets/tablea12principalprojectiongbsummary>.
The simulation uses a committed extract of it instead (see Reference data below).

## OBR workbooks (download by hand)

The OBR website does not allow scripted downloads, so save these yourself from
<https://obr.uk/data/>:

1. **Historical official forecasts database** (Autumn 2026 at the time of writing). Save
   as `data/raw/obr/historical-official-forecasts-database.xlsx`. Used for past forecast
   errors (the `CPI` and `Earnings` sheets and their "Outturn data" rows) and the backtest.
2. **Economic and fiscal outlook, detailed forecast tables: economy** (October 2026). Save
   as `data/raw/obr/efo-october-2026-economy.xlsx`, or change `[obr] efo_file`. Tables 1.6
   and 1.7 give the quarterly central path. Optional: without it, the database's latest
   annual forecast is used.
3. **Long-term economic determinants** (May 2026). Save as
   `data/raw/obr/long-term-economic-determinants.xlsx`. The config copies its long-run
   values; the workbook is read only if `[long_run]` leaves a value out.

Then check that everything is read as expected:

```bash
uv run pensionsim inspect-obr
```

Each forecast sheet should report something like "34 vintages, 23 periods", followed by the
long-run values and the EFO path by uprating year. If a later database changes the layout
(period labels on row 4, one vintage per row from row 5), adjust `header_row` and
`first_data_row`; if a later EFO renumbers its tables, adjust `efo_cpi_sheet` and
`efo_earnings_sheet`.

## Reference data (committed)

`data/reference/official_upratings.csv` holds the official State Pension upratings from
April 2012, with their basis and source. Upratings use the first estimates of earnings,
which the ONS later revises, so they do not always match a triple lock computed from today's
data; `pensionsim validate` shows where and why. Add each new year's uprating when it is
announced in November.

`data/reference/ons_pension_age_population.csv` holds the GB population of State Pension
age, in thousands at mid-year, from 2024 to 2075. It is taken from the PERSONS sheet, Table
3, of the ONS 2024-based national population projections GB summary (principal
projection), linked above. The savings table uses it to scale savings by projected
pensioner numbers.

## Licence

ONS and OBR data are published under the Open Government Licence v3.0.
