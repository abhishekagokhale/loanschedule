# 0005. Manage development dependencies with uv

- **Status:** Accepted
- **Date:** 2026-12-05
- **Issue:** #1

## Context
- The library has no runtime dependencies (decision record 0004), but development relies on several tools: pytest, pytest-cov, Hypothesis, ruff, mypy, ty and pre-commit.
- Declaring only minimum versions (`ruff>=0.8`) means each install gets whatever is newest, so CI can break without any code change, and there is no record of which versions last passed.
- Contributors work on Windows and Linux, with different Python versions installed.

## Decision
- Use **uv** to manage the development environment.
- Declare dev tools in a **`[dependency-groups] dev`** group (PEP 735), not as a published optional extra.
- Commit **`uv.lock`**, and run CI with `uv sync --locked` so it fails if the lockfile is out of date.
- Run ruff and mypy in pre-commit through `uv run`, so hook versions come from the lockfile too.
- Let **Dependabot** propose weekly updates for the lockfile and for GitHub Actions versions.
- Keep the build backend as **hatchling**; the published package installs with plain `pip`, and users never need uv.
- Run **ty** (Astral's type checker) as a non-blocking CI trial alongside mypy, and decide at v0.2 whether to switch.

## Alternatives considered
- **pip with `requirements-dev.txt` pins:** works, but pins have to be generated and refreshed by hand, and there's no built-in environment management.
- **Poetry or PDM:** capable, but slower, with their own conventions; uv follows the standard `pyproject.toml` layout and is becoming the common default.
- **Optional `dev` extra (the previous setup):** shows dev tools in the published metadata and gives no lockfile.

## Consequences
- `uv sync` gives every contributor, and CI, an identical environment in seconds, installing Python if needed.
- Tool upgrades arrive as small, reviewable pull requests instead of surprise CI failures.
- Contributors need uv installed (one command on each platform).
- The generic file checks in pre-commit (`pre-commit-hooks`) stay pinned in `.pre-commit-config.yaml` and are refreshed with `uv run pre-commit autoupdate`.
