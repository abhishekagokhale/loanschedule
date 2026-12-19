# Changelog

All notable changes to this project are recorded here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html) with major and minor releases only, starting at 0.1 (see [decision record 03](docs/design_decisions/03-versioning.md)).

## [Unreleased]

### Added
- `Loan`: an immutable record of a fixed-rate, monthly annuity loan's inputs, checked when created. What-ifs use `dataclasses.replace`, which checks the copy the same way.
- `build_schedule(loan)`, returning a `Schedule`: the loan and a tuple of `Repayment` records, one per repayment period.
- `to_columns(schedule)`: the schedule as 15 columns in a fixed order, with exact 2-decimal-place money and 10-decimal-place rates, ready for `pl.DataFrame(...)` or `pd.DataFrame(...)`.
- Every public function refuses an argument of the wrong type with `InvalidInputError`, naming the value received and how to make the right record.
- Functions that describe a loan before building (`due_dates`, `maturity_date`, `term_years`) and summarise a schedule (`total_interest`, `total_repaid`).
- `RepaymentFrequency`, with `MONTHLY`.
- Due dates keep the start date's day of the month, moving to the last day of shorter months.
- Each row and the final balance are checked, raising `CalculationError` if they don't add up.
- `build_schedule` raises `InvalidInputError` when rounding the repayment to the penny would repay the loan before its last repayment, which can happen for small loans at high rates over long terms.
- A known-answer test against a spreadsheet-calculated 25-year mortgage, and property tests that any loan reconciles and ends at 0.00.
- README Quickstart, from `examples/01_quickstart.py`, which runs in CI.
- Guide: building a schedule, including the column layout for DataFrames. Decision records 09 (immutable records and functions as the public interface) and 10 (a column-oriented layout with a fixed schema).
- Exceptions in `loanschedule.exceptions`: `LoanScheduleError` and its subclasses `InvalidInputError` and `CalculationError`, exported from the package.
- Internal money handling: `Decimal`-only amounts, GBP, rounding half up to the penny, and a fixed decimal context so global `decimal` settings never change results.
- Internal input validators (`validate_decimal`, `validate_rounding_mode`) that reject floats, ints, strings, NaN, Infinity and unknown rounding modes with messages stating the value received and the fix.
- Docstring examples now run as tests (`--doctest-modules`).
- Every test has a docstring stating the scenario and why it matters, enforced by ruff.
- Property-based tests (Hypothesis) for rounding.
- Guides: money and precision; exceptions. Decision records 07 and 08.
- Release workflow using PyPI Trusted Publishing: manual runs rehearse on TestPyPI; `vX.Y` tags publish to TestPyPI, then PyPI after approval.
- Release check that refuses tags not matching the package version, with tests.
- Pre-commit validation of the Dependabot and GitHub workflow files.
- Decision record 06: publishing with Trusted Publishing.
- Project packaging (`pyproject.toml`, hatchling build, `src/` layout, typed package marker).
- Continuous integration on Python 3.11–3.13, Ubuntu and Windows: linting, formatting, strict type checking, tests with 95% branch coverage.
- Development dependencies managed with uv: a `dev` dependency group, a committed `uv.lock`, and `uv sync --locked` in CI.
- Dependabot updates for the lockfile and GitHub Actions.
- Pre-commit hooks for ruff and mypy, run through uv.
- A non-blocking ty type-check job, trialled alongside mypy.
- A CI job that builds the package and installs it with plain pip.
- `.gitattributes` and `.editorconfig` so every checkout uses LF line endings.
- Contributor guide and documentation folders.
- Decision records 01–05: Python 3.11+, MIT licence, versioning, adding runtime dependencies deliberately, dependency management with uv.
