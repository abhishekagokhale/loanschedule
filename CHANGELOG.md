# Changelog

All notable changes to this project are recorded here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html) with major and minor releases only, starting at 0.1 (see [decision record 03](docs/design_decisions/03-versioning.md)).

## [Unreleased]

### Changed
- When rounding the equal repayment would repay a loan before its last repayment, the `InvalidInputError` message now says which repayment and rate set that repayment.

### Development
- The internal calculation takes a yearly rate for each repayment and recalculates the equal repayment only where the rate changes (decision record 11). Fixed-rate schedules are unchanged.
- A second known answer: a 2-year fix at 4.5% reverting to 6.99%, as a workbook and CSV, tested through the internal calculation; property tests with random step rates.

## [0.1] - 2026-12-26

The first release: fixed-rate monthly annuity schedules, with exact money and DataFrame-ready output.

### Added
- `Loan`: an immutable record of a fixed-rate, monthly annuity loan's inputs, checked when created. What-ifs use `dataclasses.replace`, which checks the copy the same way.
- `build_schedule(loan)`, returning a `Schedule`: the loan and a tuple of `Repayment` records, one per repayment period. It refuses anything that isn't a `Loan` with `InvalidInputError`.
- `to_columns(schedule)`: the schedule as 15 columns in a fixed order, with exact 2-decimal-place money and 10-decimal-place rates, ready for `pl.DataFrame(...)` or `pd.DataFrame(...)`.
- Functions that describe a loan before building (`due_dates`, `maturity_date`, `term_years`) and summarise a schedule (`total_interest`, `total_repaid`).
- `RepaymentFrequency`, with `MONTHLY`.
- Due dates keep the start date's day of the month, moving to the last day of shorter months.
- Money is `Decimal` only, in pounds sterling, rounded half up to the penny by default (any `decimal` rounding mode can be chosen), in a fixed decimal context so the caller's global `decimal` settings never change results.
- Inputs are checked when a `Loan` is created: floats, NaN, Infinity, out-of-range values and unknown rounding modes raise `InvalidInputError`, stating the value received and how to fix it.
- Each repayment and the final balance are checked, raising `CalculationError` if they don't add up.
- `build_schedule` raises `InvalidInputError` when rounding the repayment to the penny would repay the loan before its last repayment, which can happen for small loans at high rates over long terms.
- Exceptions in `loanschedule.exceptions`: `LoanScheduleError` and its subclasses `InvalidInputError` and `CalculationError`, exported from the package.
- README with a quickstart (`examples/01_quickstart.py`, run in CI). Guides: building a schedule, including the column layout for DataFrames; money and precision; exceptions.

### Known limitations
- Equal monthly repayments (annuity) only: no interest-only, straight-line, bullet or balloon loans, and no quarterly or annual repayments.
- A fixed rate for the whole term.
- Interest is the yearly rate ÷ 12 each month, whatever the month's length: no day-count conventions.
- Pounds sterling (GBP) only.
- No events during the loan: no overpayments, payment holidays or rate changes.
- Each repayment falls due on the start date's day of the month; a different repayment day can't be chosen.

### Development
- Tests: a known-answer test against a spreadsheet-calculated 25-year mortgage, property tests (Hypothesis) that any loan reconciles and ends at 0.00, architecture tests, and docstring examples run as tests. Every test has a docstring stating the scenario and why it matters.
- Continuous integration on Python 3.11–3.13, Ubuntu and Windows: ruff, `mypy --strict`, tests with at least 95% branch coverage, a pip build-and-install check, and a non-blocking ty trial.
- Releases with PyPI Trusted Publishing: manual runs rehearse on TestPyPI; `vX.Y` tags publish to TestPyPI, then PyPI after approval, once a check confirms the tag matches the package version.
- Packaging with hatchling and a `src/` layout; development dependencies managed with uv and locked in `uv.lock`; Dependabot updates; pre-commit hooks.
- Contributor guide, and decision records 01–10.

[Unreleased]: https://github.com/abhishekagokhale/loanschedule/compare/v0.1...HEAD
[0.1]: https://github.com/abhishekagokhale/loanschedule/releases/tag/v0.1
