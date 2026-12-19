# 10. A column-oriented layout with a fixed schema for DataFrames

## Context
- Many users analyse schedules in DataFrames (Polars, pandas) or load them into databases and spreadsheets.
- Schedules for many loans, or a loan and its what-ifs, often need to sit in one table.
- DataFrame libraries read a column's type from its values: mixed types, or decimals with varying places, become floats or general objects, losing exactness.
- loanschedule has no runtime dependencies (decision record 04), and users choose different DataFrame libraries.

## Decision
- `to_columns(schedule)` returns a plain `dict` with one list per column, in a fixed, documented order of 15 columns.
- Each column holds one Python type. Money has exactly 2 decimal places and rates exactly 10, so each column has one fixed scale.
- The loan's identity (`loan_id`, `scenario_label`, `original_principal`, `currency`) repeats on every row.
- The library doesn't create DataFrames itself. A test converts the columns with Polars, a development dependency only, and checks the resulting types.

## Alternatives considered
- **A `to_dataframe()` function returning a Polars or pandas DataFrame:** makes one library a runtime dependency, and suits only that library's users. A dedicated, optional `to_polars` remains possible later, built on these columns.
- **A list of row dicts (records):** accepted by DataFrame libraries too, but they must then work out each column from every row, which is slower for large schedules, and repeats every column name on every row.
- **Rows without the loan's details:** smaller, but stacked schedules could no longer be told apart without extra work by every user.

## Consequences
- `pl.DataFrame(to_columns(schedule))` and `pd.DataFrame(to_columns(schedule))` work with no conversion, and Polars types money as exact decimals.
- The column names and order are a contract: changing them needs a deliberate, documented decision.
- Exports to other formats, such as CSV, can be built from these columns, so every format agrees.
- The loan's details are repeated per row, which costs memory for large schedules; a dedicated batch path can avoid that later.
