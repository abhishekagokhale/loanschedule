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
