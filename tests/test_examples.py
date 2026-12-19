"""Tests that every example runs, and that the README's Quickstart matches its example exactly."""

import runpy
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
EXAMPLES = sorted((ROOT / "examples").glob("*.py"))
QUICKSTART = ROOT / "examples" / "01_quickstart.py"

QUICKSTART_OUTPUT = """\
Monthly repayment: £1,111.66
First repayment:   £750.00 interest, £361.66 principal
Last repayment:    £1,114.35, due 2052-01-01
Total interest:    £133,500.69
Total repaid:      £333,500.69
As columns:        15 columns of 300 rows
"""
"""What the quickstart prints: the known-answer mortgage's figures."""


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda path: path.name)
def test_every_example_runs(example: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Each script in ``examples/`` runs to the end and prints something.

    Why: Examples are often the first code a new user copies. A broken one costs their trust.
    """
    runpy.run_path(str(example), run_name="__main__")
    assert capsys.readouterr().out


def test_quickstart_prints_the_known_answer_figures(capsys: pytest.CaptureFixture[str]) -> None:
    """The quickstart prints the known-answer mortgage's repayments and totals.

    Why: The README shows this output, so it must stay exactly what the code prints.
    """
    runpy.run_path(str(QUICKSTART), run_name="__main__")
    assert capsys.readouterr().out == QUICKSTART_OUTPUT


def test_readme_quickstart_matches_the_example() -> None:
    """The README's Quickstart shows the example's code and output, word for word.

    Why: The README is copied from ``examples/01_quickstart.py``. Without this check the two
    would drift apart, and the README would show code nobody runs.
    """
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    code = QUICKSTART.read_text(encoding="utf-8").split('"""', 2)[2].strip()
    assert f"```python\n{code}\n```" in readme
    assert f"```\n{QUICKSTART_OUTPUT}```" in readme
