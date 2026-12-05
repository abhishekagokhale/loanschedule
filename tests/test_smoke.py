"""Smoke tests: the package installs, imports and reports its version."""

import re
from importlib import metadata

import loanschedule


def test_package_imports() -> None:
    """The package can be imported and exposes a public API list."""
    assert isinstance(loanschedule.__all__, list)


def test_version_is_a_three_part_version() -> None:
    """The version follows MAJOR.MINOR.PATCH, as decided in the versioning decision record."""
    assert re.fullmatch(r"\d+\.\d+\.\d+", loanschedule.__version__)


def test_installed_metadata_matches_package_version() -> None:
    """The installed distribution reports the same version as the package itself."""
    assert metadata.version("loanschedule") == loanschedule.__version__


def test_package_has_no_runtime_dependencies() -> None:
    """The core library depends on the standard library only.

    Optional extras (such as ``dev``) are allowed; anything required at runtime is not.
    """
    requirements = metadata.requires("loanschedule") or []
    runtime = [req for req in requirements if "extra ==" not in req]
    assert runtime == []


def test_licence_is_mit() -> None:
    """The installed package declares the MIT licence (decision record 0002)."""
    assert metadata.metadata("loanschedule")["License-Expression"] == "MIT"


def test_description_matches_package_docstring() -> None:
    """PyPI's one-line description and the package docstring say the same thing."""
    description = metadata.metadata("loanschedule")["Summary"]
    docstring = " ".join((loanschedule.__doc__ or "").split("\n\n")[:2]).replace("\n", " ")
    assert docstring.rstrip(".").replace("generator. With", "generator with") == description
