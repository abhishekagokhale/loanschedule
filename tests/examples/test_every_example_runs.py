"""Tests that every script in ``examples/`` runs.

Each example also has its own ``test_<example>.py`` in this folder, named after it.
"""

import runpy
from pathlib import Path

import pytest

EXAMPLES = sorted((Path(__file__).parents[2] / "examples").glob("*.py"))


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda path: path.name)
def test_every_example_runs(example: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Each script in ``examples/`` runs to the end and prints something.

    Why: Examples are often the first code a new user copies. A broken one costs their trust.
    """
    runpy.run_path(str(example), run_name="__main__")
    assert capsys.readouterr().out


def test_every_example_has_its_own_test_file() -> None:
    """Each ``examples/<name>.py`` has a ``tests/examples/test_<name>.py``.

    Why: Keeps each example's own checks next to a file named after it, so it's clear which
    test covers which example.
    """
    tests = Path(__file__).parent
    assert [
        example.name for example in EXAMPLES if not (tests / f"test_{example.name}").exists()
    ] == []
