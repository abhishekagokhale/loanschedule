"""Check that a release tag matches the package version before anything is published.

Releases are major or minor only (decision record 0003): tags look like ``v0.1`` and the
package version string looks like ``0.1.0``.

Usage::

    python .github/scripts/check_release_version.py v0.1
"""

import re
import sys
from pathlib import Path

VERSION_FILE = Path(__file__).resolve().parents[2] / "src" / "loanschedule" / "__init__.py"

TAG_PATTERN = re.compile(r"v(\d+)\.(\d+)")
VERSION_PATTERN = re.compile(r'^__version__ = "(\d+)\.(\d+)\.0"$', re.MULTILINE)


def release_from_tag(*, tag: str) -> tuple[int, int]:
    """Return the (major, minor) release named by a tag such as ``v0.1``.

    Raises:
        ValueError: If the tag isn't of the form ``vX.Y``.
    """
    match = TAG_PATTERN.fullmatch(tag)
    if match is None:
        raise ValueError(f"Release tags must look like vX.Y (for example v0.1), not {tag!r}.")
    return int(match.group(1)), int(match.group(2))


def release_from_version_file(*, text: str) -> tuple[int, int]:
    """Return the (major, minor) release declared by ``__version__ = "X.Y.0"``.

    Raises:
        ValueError: If no version of the form ``X.Y.0`` is found.
    """
    match = VERSION_PATTERN.search(text)
    if match is None:
        raise ValueError('Expected a line __version__ = "X.Y.0" (no patch releases).')
    return int(match.group(1)), int(match.group(2))


def main(*, argv: list[str]) -> int:
    """Compare the tag in ``argv`` with the package version; return a process exit code."""
    if len(argv) != 1:
        print("Usage: check_release_version.py vX.Y", file=sys.stderr)
        return 2
    try:
        tag_release = release_from_tag(tag=argv[0])
        package_release = release_from_version_file(text=VERSION_FILE.read_text(encoding="utf-8"))
    except ValueError as error:
        print(f"Release check failed: {error}", file=sys.stderr)
        return 1
    if tag_release != package_release:
        print(
            f"Release check failed: tag {argv[0]} does not match package version "
            f"{package_release[0]}.{package_release[1]}.0 in {VERSION_FILE.name}.",
            file=sys.stderr,
        )
        return 1
    print(f"Release check passed: {argv[0]} matches the package version.")
    return 0


if __name__ == "__main__":
    sys.exit(main(argv=sys.argv[1:]))
