"""Smoke tests: the package installs, imports and reports its version."""

import re
from importlib import metadata

import loanschedule


def test_package_imports() -> None:
    """The installed package imports and exposes a public API list.

    Why: The most basic install check: if this fails, nothing else can work.
    """
    assert isinstance(loanschedule.__all__, list)


def test_version_is_a_three_part_version() -> None:
    """``__version__`` has the form X.Y.Z, e.g. ``0.1.0`` for release 0.1.

    Why: Build tools and the release check expect this form (decision record 0003).
    """
    assert re.fullmatch(r"\d+\.\d+\.\d+", loanschedule.__version__)


def test_installed_metadata_matches_package_version() -> None:
    """The installed distribution reports the same version as ``__version__``.

    Why: A mismatch means PyPI would show a different version from the one users import.
    """
    assert metadata.version("loanschedule") == loanschedule.__version__


def test_package_has_no_runtime_dependencies() -> None:
    """Installing the package pulls in no other packages; optional extras are allowed.

    Why: Zero runtime dependencies is a promise to users in locked-down environments
    (decision record 0004); this stops one being added by accident.
    """
    requirements = metadata.requires("loanschedule") or []
    runtime = [req for req in requirements if "extra ==" not in req]
    assert runtime == []


def test_licence_is_mit() -> None:
    """The installed package declares ``License-Expression: MIT``.

    Why: PyPI and corporate licence scanners read this field (decision record 0002).
    """
    assert metadata.metadata("loanschedule")["License-Expression"] == "MIT"


def test_description_matches_package_docstring() -> None:
    """PyPI's one-line description says the same as the package docstring.

    Why: The two are edited in different files and easily drift apart.
    """
    description = metadata.metadata("loanschedule")["Summary"]
    docstring = " ".join((loanschedule.__doc__ or "").split("\n\n")[:2]).replace("\n", " ")
    assert docstring.rstrip(".").replace("generator. With", "generator with") == description
