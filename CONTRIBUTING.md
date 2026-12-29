# Contributing to loanschedule

Thanks for your interest. This guide covers how to set up, how work is organised, and the conventions the code follows.

## Setting up

- **Requirements:** git and [uv](https://docs.astral.sh/uv/getting-started/installation/). uv installs a suitable Python for you if needed.
  ```powershell
  # Windows
  winget install --id=astral-sh.uv -e
  ```
  ```bash
  # macOS / Linux
  curl -LsSf https://astral.sh/uv/install.sh | sh
  ```
- **Clone and create the environment:**
  ```bash
  git clone https://github.com/abhishekagokhale/loanschedule
  cd loanschedule
  uv sync                      # creates .venv with the package and the locked dev tools
  uv run pre-commit install    # runs the checks on every commit
  ```
- **Check everything works:**
  ```bash
  uv run ruff check .
  uv run ruff format --check .
  uv run mypy
  uv run pytest --cov
  ```
- **Using PyCharm:** set the project interpreter to `.venv` (Settings → Python Interpreter → Add → Existing).
- **Line endings:** the repository uses LF (Unix) line endings everywhere, enforced by `.gitattributes` and `.editorconfig`, so Windows and Linux checkouts are identical. PyCharm follows `.editorconfig` automatically.

## How the code fits together

Immutable records (`Loan`, `Schedule`, `Repayment`) are passed to plain functions, which return new records ([decision record 09](docs/design_decisions/09-records-and-functions.md)). Solid arrows mean "imports"; dashed arrows mean "raises errors defined in". Public modules may import internal ones, never the other way round.

```mermaid
flowchart TD
    subgraph public["Public: loanschedule"]
        schedule["schedule.py<br/>builds the schedule"]
        columns["columns.py<br/>schedule as columns"]
        loan["loan.py<br/>inputs and checks"]
        exceptions["exceptions.py<br/>error types"]
    end
    subgraph internal["Internal: loanschedule.internal"]
        calculation["calculation.py<br/>the repayment loop"]
        validators["validators.py<br/>checks each input"]
        dates["dates.py<br/>due dates, month-end rule"]
        money["money.py<br/>Decimal rounding and context"]
        column_schema["column_schema.py<br/>column names and kinds"]
    end
    schedule --> loan
    schedule --> calculation
    schedule --> money
    schedule --> validators
    columns --> schedule
    columns --> column_schema
    columns --> money
    loan --> validators
    loan --> dates
    loan --> money
    calculation --> money
    validators --> money
    calculation -.-> exceptions
    validators -.-> exceptions
```

## Managing dependencies

- **Runtime dependencies are added deliberately** (decision record [04](docs/design_decisions/04-runtime-dependencies.md)): each needs a clear benefit and its own decision record.
- **Development tools** live in the `dev` dependency group in `pyproject.toml`, and their exact versions are locked in **`uv.lock`**, which is committed. Everyone, and CI, uses the same versions.
- **Common tasks:**

  | Task | Command |
  |---|---|
  | Add a dev tool | `uv add --dev <package>` |
  | Remove a dev tool | `uv remove --dev <package>` |
  | Upgrade one tool | `uv lock --upgrade-package <package>` then `uv sync` |
  | Upgrade everything | `uv lock --upgrade` then `uv sync` |
  | Get back in step after pulling | `uv sync` |

- **Always commit `pyproject.toml` and `uv.lock` together.** CI runs `uv sync --locked`, which fails if they disagree.
- **Automatic updates:** Dependabot opens a weekly pull request for newer dev tools and GitHub Actions versions. Merge it when CI is green.
- See decision record [05](docs/design_decisions/05-dependency-management-with-uv.md) for the reasoning.

## How work is organised

### Issues and milestones
- Each release has a GitHub **milestone** (for example `v0.1`).
- Each issue is a **thin slice**: a small piece of functionality delivered with its code, tests and docs together.
- Each issue lists what it depends on, its scope, and acceptance criteria.

### Slice by slice
- **Expected figures first.** Where a slice produces numbers, its known-answer test data is written and reviewed before the code. Build it in a spreadsheet using formulas (such as PMT, EDATE and ROUND), not values typed in, so it's independent of the library. Commit the workbook to `tests/data/known_answers/`, recalculated, next to a CSV export with one column per row field, money at 2 decimal places and rates at 10. Start the CSV with `#` comment lines giving the inputs, the rules and the source.
- **Code, tests and docs in the same pull request.** A slice isn't done until all three are.
- **`main` stays releasable.** Every merge leaves the package installable, tested and documented.

### Branches and pull requests
1. Create a branch named after the issue, for example `issue-4-first-schedule`.
2. Open a pull request that says `Closes #<issue number>`.
3. Tick off the acceptance criteria and the definition of done in the description.
4. CI must be green before merging.

### Definition of done
- [ ] Known-answer data written and reviewed first, where figures are involved
- [ ] Unit tests for every new public name, each with a docstring stating the scenario and why it matters; property and architecture tests extended
- [ ] Every error message states the expected value, the received value and the fix, tested with `pytest.raises(..., match=...)`
- [ ] Docstrings, with an example, on every new public class, method and function
- [ ] User docs updated: README and/or the relevant page in `docs/guides/`
- [ ] A decision record in `docs/design_decisions/` if the slice makes a design decision
- [ ] `__all__` updated if public names were added
- [ ] `CHANGELOG.md` updated under *Unreleased*
- [ ] CI green: ruff, `mypy --strict`, tests with branch coverage of at least 95%
- [ ] `uv.lock` committed if dependencies changed

## Releasing

Releases are **major or minor only** (0.1, 0.2 … 1.0; no patch releases), published with PyPI **Trusted Publishing**, so no API tokens are stored anywhere. See decision records [03](docs/design_decisions/03-versioning.md) and [06](docs/design_decisions/06-publishing-with-trusted-publishing.md).

### Rehearse (any time)
1. **Actions → Release → Run workflow** on `main`.
2. The workflow builds a development version (for example `0.1.0.dev7`) and publishes it to **TestPyPI only**.
3. Check it installs:
   ```powershell
   uv run --isolated --no-project --index https://test.pypi.org/simple/ --with "loanschedule==0.1.0.dev7" python -c "import loanschedule; print(loanschedule.__version__)"
   ```

### Release X.Y
1. Close or move every open issue in the `vX.Y` milestone.
2. Check `__version__` in `src/loanschedule/__init__.py` is `"X.Y.0"`, and that the `CHANGELOG.md` entry has the release date. If the tag goes out on a later day, update the date first.
3. Tag and push:
   ```bash
   git tag vX.Y
   git push origin vX.Y
   ```
4. The workflow checks the tag matches the package version, then publishes to TestPyPI.
5. **Approve** the `pypi` deployment in the workflow run to publish to PyPI.
6. Create a GitHub Release from the tag, with notes comparing what was planned with what shipped.

### One-off setup (already done)
- Pending Trusted Publishers on PyPI (environment `pypi`) and TestPyPI (environment `testpypi`) for `release.yml`.
- GitHub environments `testpypi`, and `pypi` with a required reviewer and only `v*` tags allowed.

## Code conventions

- **Keyword-only arguments.** Records and every function with more than one argument use `*` (or `kw_only=True`), so arguments must be named. Functions that take a single record take it by position, such as `build_schedule(loan)`.
- **Records and functions** (see [decision record 09](docs/design_decisions/09-records-and-functions.md)). Data lives in frozen dataclasses: `@dataclass(frozen=True, kw_only=True, slots=True)`. Behaviour lives in plain functions that take a record and return a new value, such as `build_schedule(loan)`, rather than in methods. Plug-in points take plain functions.
- **No underscore on standalone functions.** Module-level and nested helper functions have plain names. Underscore-prefixed private methods inside classes are fine. Internal code lives in `loanschedule/internal/` instead.
- **Money is `Decimal`, never `float`.**
- **Large numbers use underscores as thousands separators** in code, docstrings and tests: `Decimal("200_000.00")`, `200_000.0`. Python accepts them in number literals and in `Decimal("…")` text. Two places can't show them: Python's own output (`repr` prints `Decimal('200000.00')`), and messages that repeat a value back to the user exactly as they gave it.
- **Spelling:** US spelling in code (`amortization`), UK spelling in prose and docs (`amortisation`).
- **Keep the test suite lean, but readable as a reference.** Doctests count as tests, so don't repeat a docstring example in a standalone unit test. Parametrised tests are welcome: their table of inputs and expected results shows how the code behaves at a glance, so list the cases a reader would want to see. Don't test Python's own features or the values of constants. Use property tests (Hypothesis) and architecture tests for broad rules. Property tests live in the same test file as the example tests for the module they cover, e.g. rounding properties in `tests/test_money.py`.
- **Every test has a docstring** saying what it checks, in one plain sentence (the scenario), followed where useful by `Why:` and what would go wrong if it weren't tested. Ruff enforces that the docstring exists; reviewers check it's clear. For example:
  ```python
  def test_round_money_ignores_global_decimal_settings() -> None:
      """Rounding gives the same result when the caller's global decimal context is unusual.

      Why: Other code in the user's program can change ``decimal`` settings; schedules mustn't change.
      """
  ```
- **Fixtures** describe the scenario they represent, the expected outcome and the source of any figures. Test data used by more than one test module lives in fixtures in `tests/conftest.py`, such as `mortgage_with`, which builds the known-answer loan with any inputs changed.
- **Examples** in `examples/` all run in CI (`tests/examples/test_every_example_runs.py`), and each one has its own tests in a file named after it: `examples/01_quickstart.py` → `tests/examples/test_01_quickstart.py`. The README Quickstart is copied from `examples/01_quickstart.py`, and a test fails if the two differ, so update both together.
- **Column names are defined once in the library,** in `internal/column_schema.py`, which `to_columns` (in `columns.py`) builds from. The tests keep their own hand-written copy (the `expected_columns` fixture) rather than importing it, because the columns are a promise to users: a test reading them from the code would agree with any mistake there. Changing a column means editing both.
- **End-to-end tests** compare whole schedules with known answers, in `tests/test_end_to_end_integration.py`, with one test per known-answer file.
- **Ad-hoc `print()` calls show while tests run,** in the terminal and in PyCharm, because pytest is configured with `--capture=tee-sys`. Remove them before committing.
- **Docstrings** use the Google style, with an `Example:` section. Examples are run as tests (`--doctest-modules`), so they must be correct.
- **Error messages** state what was expected, **the value actually received**, and how to fix it, e.g. `annual_rate must be a Decimal, but received 0.045 (float). … Use Decimal("0.045") instead.` Every test of an error checks the message with `pytest.raises(SomeError, match=…)` (use `re.escape` for exact text), not just the exception type.
- **Input checks** are `validate_…` functions in `loanschedule/internal/validators.py`. Each returns `None` if the value is valid, and otherwise raises `InvalidInputError` naming the argument, what's wrong, and the fix. They never convert or round a value. Yes/no questions are `is_…` functions instead, and transformations use verbs such as `round_money`.
- **Checks of the library's own results** are `check_…` functions next to the calculation they check, such as `check_repayment_adds_up`. Like validators, each returns `None` or raises, but they raise `CalculationError`, because a failure means a bug in the library rather than a bad input.
- **Internal code** lives in `loanschedule/internal/`. It may import `loanschedule.exceptions` and other internal modules, but nothing else from the package (enforced by an architecture test).
- **Internal code that needs a public type gets it passed in.** When internal code must build a public object, the caller passes a factory that builds it. For example, the calculation takes a `row_factory`, which `build_schedule` sets to `Repayment` (tests pass `dict`). Type each factory with a `Protocol` naming its arguments, such as `RowFactory`, so mypy checks that the public type fits. Factories aren't checked at runtime, because only the library's own code passes them; inputs from users are.
- **Adding a field to `Repayment`** means updating the `RowFactory` protocol and the calculation (mypy flags both), the column schema in `internal/column_schema.py`, and the `expected_columns` fixture.

## Documentation layout

- **Docs describe only what is implemented.** Add or update them in the same change as the code they describe. No placeholders, future plans or links to GitHub issues and milestones: those are for planning, not for readers of the docs.


| Folder | Contents |
|---|---|
| `docs/guides/` | How to use the library |
| `docs/design_decisions/` | Decision records: one short file per significant decision |

## Reporting problems

Open an issue with what you ran, what you expected, and what happened. For calculation questions, include the loan inputs so the figures can be reproduced.
