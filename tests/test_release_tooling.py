"""Tests for the release check that runs before publishing to PyPI."""

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

import loanschedule

SCRIPT = Path(__file__).resolve().parents[1] / ".github" / "scripts" / "check_release_version.py"


@pytest.fixture(scope="module")
def release_check() -> ModuleType:
    """The release-check script, loaded as a module so its functions can be tested."""
    spec = importlib.util.spec_from_file_location("check_release_version", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    ("tag", "expected"), [("v0.1", (0, 1)), ("v1.0", (1, 0)), ("v2.13", (2, 13))]
)
def test_valid_tags_are_read(
    release_check: ModuleType, tag: str, expected: tuple[int, int]
) -> None:
    """Tags of the form ``vX.Y`` are read as the release (X, Y)."""
    assert release_check.release_from_tag(tag=tag) == expected


@pytest.mark.parametrize("tag", ["v0.1.0", "0.1", "v0", "v0.1-rc1", "release-0.1"])
def test_tags_other_than_vX_Y_are_rejected(release_check: ModuleType, tag: str) -> None:
    """Patch-style (``v0.1.0``), unprefixed and malformed tags are refused.

    Why: Releases are major or minor only (decision record 0003); a wrong tag must not publish.
    """
    with pytest.raises(ValueError, match=r"vX\.Y"):
        release_check.release_from_tag(tag=tag)


def test_version_file_is_read(release_check: ModuleType) -> None:
    """``__version__ = "X.Y.0"`` is read as the release (X, Y)."""
    assert release_check.release_from_version_file(text='__version__ = "0.1.0"\n') == (0, 1)


@pytest.mark.parametrize("text", ['__version__ = "0.1.1"', '__version__ = "0.1"', "no version"])
def test_versions_other_than_X_Y_0_are_rejected(release_check: ModuleType, text: str) -> None:
    """Package versions other than X.Y.0 (patch versions, two parts, missing) are refused.

    Why: Stops a patch release, or a broken version line, reaching PyPI.
    """
    with pytest.raises(ValueError, match=r"X\.Y\.0"):
        release_check.release_from_version_file(text=text)


def test_matching_tag_passes(release_check: ModuleType) -> None:
    """The tag for the current package version passes the release check.

    Why: If this failed, a correct release could never be published.
    """
    major, minor, _ = loanschedule.__version__.split(".")
    assert release_check.main(argv=[f"v{major}.{minor}"]) == 0


def test_mismatched_tag_fails(
    release_check: ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    """A tag for a different release (``v99.0``) fails, with a message saying why.

    Why: Prevents publishing the code under the wrong version number.
    """
    assert release_check.main(argv=["v99.0"]) == 1
    assert "does not match" in capsys.readouterr().err


def test_malformed_tag_fails(release_check: ModuleType) -> None:
    """A patch-style tag (``v0.1.0``) fails the release check with exit code 1."""
    assert release_check.main(argv=["v0.1.0"]) == 1


def test_wrong_number_of_arguments_fails(release_check: ModuleType) -> None:
    """Running the check without a tag fails with exit code 2 (usage error)."""
    assert release_check.main(argv=[]) == 2
