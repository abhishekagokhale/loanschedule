# Contributing to loanschedule

Thanks for your interest. This guide covers how to set up, how work is organised, and the conventions the code follows.

## Setting up

- **Requirements:** Python 3.11 or later, and git.
- **Clone and install** in a virtual environment:
  ```bash
  git clone https://github.com/abhishekagokhale/loanschedule
  cd loanschedule
  python -m venv .venv
  # Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
  python -m pip install -e ".[dev]"
  pre-commit install
  ```
- **Check everything works:**
  ```bash
  ruff check .
  ruff format --check .
  mypy
  pytest --cov
  ```

## How work is organised

### Issues and milestones
- Each release has a GitHub **milestone** (for example `v0.1.0`).
- Each issue is a **thin slice**: a small piece of functionality delivered with its code, tests and docs together.
- Each issue lists what it depends on, its scope, and acceptance criteria.

### Slice by slice
- **Expected figures first.** Where a slice produces numbers, its known-answer test data is written and reviewed before the code.
- **Code, tests and docs in the same pull request.** A slice isn't done until all three are.
- **`main` stays releasable.** Every merge leaves the package installable, tested and documented.

### Branches and pull requests
1. Create a branch named after the issue, for example `issue-4-first-schedule`.
2. Open a pull request that says `Closes #<issue number>`.
3. Tick off the acceptance criteria and the definition of done in the description.
4. CI must be green before merging.

### Definition of done
- [ ] Known-answer data written and reviewed first, where figures are involved
- [ ] Unit tests for every new public name; property and architecture tests extended
- [ ] Docstrings, with an example, on every new public class, method and function
- [ ] User docs updated: README and/or the relevant page in `docs/guides/`
- [ ] A decision record in `docs/design/decisions/` if the slice makes a design decision
- [ ] `__all__` updated if public names were added
- [ ] `CHANGELOG.md` updated under *Unreleased*
- [ ] CI green: ruff, `mypy --strict`, tests with branch coverage of at least 95%

## Code conventions

- **Keyword-only arguments everywhere.** Every public function, method and constructor uses `*` so arguments must be named.
- **Frozen dataclasses** for inputs, components and results: `@dataclass(frozen=True, kw_only=True, slots=True)`.
- **Explicit protocol inheritance.** A custom component names the protocol it implements, for example `class MyRate(InterestRatePath):`.
- **No underscore on standalone functions.** Module-level and nested helper functions have plain names. Underscore-prefixed private methods inside classes are fine. Internal code lives in `loanschedule/internal/` instead.
- **Money is `Decimal`, never `float`.**
- **Spelling:** US spelling in code (`amortization`), UK spelling in prose and docs (`amortisation`).
- **Docstrings** use the Google style.

## Documentation layout

| Folder | Contents |
|---|---|
| `docs/guides/` | How to use the library |
| `docs/design/` | Architecture, naming and conventions |
| `docs/design/decisions/` | Decision records: one short file per significant decision |
| `docs/product/` | Product brief, user groups, roadmap, development process |

## Reporting problems

Open an issue with what you ran, what you expected, and what happened. For calculation questions, include the loan inputs so the figures can be reproduced.
