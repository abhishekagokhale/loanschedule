"""Smoke tests: the installed package's metadata is what we expect."""

from importlib import metadata

import loanschedule


def test_installed_metadata_matches_package_version() -> None:
    """The installed distribution reports the same version as ``__version__``.

    Why: A mismatch means PyPI would show a different version from the one users import.
    """
    assert metadata.version("loanschedule") == loanschedule.__version__


def test_package_has_no_runtime_dependencies() -> None:
    """Installing the package pulls in no other packages; optional extras are allowed.

    Why: Zero runtime dependencies is a promise to users in locked-down environments
    (decision record 04); this stops one being added by accident.
    """
    requirements = metadata.requires("loanschedule") or []
    runtime = [req for req in requirements if "extra ==" not in req]
    assert runtime == []
