# Changelog

All notable changes to this project are recorded here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html) with major and minor releases only, starting at 0.1 (see [decision record 03](docs/design_decisions/03-versioning.md)).

## [Unreleased]

### Added
- Exceptions in `loanschedule.exceptions`: `LoanScheduleError` and its subclasses `InvalidInputError` (also a `ValueError`), `ComponentError` and `CalculationError`, exported from the package.
- Internal money handling: `Decimal`-only amounts, GBP, rounding half up to the penny, and a fixed decimal context so global `decimal` settings never change results.
- Internal input validators (`validate_decimal`, `validate_rounding_mode`) that reject floats, ints, strings, NaN, Infinity and unknown rounding modes with messages stating the value received and the fix.
- Docstring examples now run as tests (`--doctest-modules`).
- Every test has a docstring stating the scenario and why it matters, enforced by ruff.
- Property-based tests (Hypothesis) for rounding.
- Guides: money and precision; exceptions. Decision records 07 and 08.
- Release workflow using PyPI Trusted Publishing: manual runs rehearse on TestPyPI; `vX.Y` tags publish to TestPyPI, then PyPI after approval.
- Release check that refuses tags not matching the package version, with tests.
- Pre-commit validation of the Dependabot and GitHub workflow files.
- Tests that the installed package declares the MIT licence and that its description matches the package docstring.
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
