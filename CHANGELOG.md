# Changelog

All notable changes to this project are recorded here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html) with major and minor releases only, starting at 0.1.0 (see [decision record 0003](docs/design/decisions/0003-versioning.md)).

## [Unreleased]

### Added
- Project packaging (`pyproject.toml`, hatchling build, `src/` layout, typed package marker).
- Continuous integration on Python 3.11–3.13, Ubuntu and Windows: linting, formatting, strict type checking, tests with 95% branch coverage.
- Pre-commit hooks for ruff and mypy.
- Contributor guide and documentation folders.
- Decision records 0001–0004: Python 3.11+, MIT licence, versioning, zero runtime dependencies.
