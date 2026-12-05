"""Architecture tests: rules about the shape of the package, enforced automatically.

Later issues extend this file as new modules arrive.
"""

import ast
import importlib
import importlib.util
import pkgutil
from pathlib import Path

import loanschedule

INTERNAL_PACKAGE = "loanschedule.internal"


def test_public_api_is_declared() -> None:
    """Every name listed in ``loanschedule.__all__`` actually exists in the package.

    Why: A listed-but-missing name breaks ``from loanschedule import *`` and the API reference.
    """
    assert isinstance(loanschedule.__all__, list)
    for name in loanschedule.__all__:
        assert hasattr(loanschedule, name), f"{name} is in __all__ but not defined"


def test_public_api_has_no_duplicates() -> None:
    """No name appears twice in ``loanschedule.__all__``.

    Why: Duplicates hide copy-paste mistakes when the public API list is edited.
    """
    assert len(loanschedule.__all__) == len(set(loanschedule.__all__))


def test_nothing_internal_is_exported() -> None:
    """No public name comes from the ``loanschedule.internal`` package.

    Why: Exported internals become part of the public API, so they could no longer change freely.
    """
    for name in loanschedule.__all__:
        module = getattr(getattr(loanschedule, name), "__module__", "") or ""
        assert not module.startswith(INTERNAL_PACKAGE), f"{name} comes from {module}"


def test_every_module_imports_cleanly() -> None:
    """Every module in the package imports on its own.

    Why: Catches circular imports and import-time errors that only appear in some import orders.
    """
    for module_info in pkgutil.walk_packages(loanschedule.__path__, prefix="loanschedule."):
        importlib.import_module(module_info.name)


PUBLIC_API = [
    "CalculationError",
    "ComponentError",
    "InvalidInputError",
    "LoanScheduleError",
]
"""The documented public API. Update this list, and the docs, when adding public names."""


def test_public_api_is_exactly_as_documented() -> None:
    """The public API matches the documented ``PUBLIC_API`` list exactly.

    Why: Public names should only ever be added on purpose, with docs, never as a side effect.
    """
    assert sorted(loanschedule.__all__) == sorted(PUBLIC_API)


def test_internal_modules_only_depend_on_exceptions() -> None:
    """Internal modules import nothing from the package except ``loanschedule.exceptions``.

    Why: Keeps internal helpers at the bottom of the dependency graph, so public modules can use
    them without circular imports.
    """
    internal = importlib.import_module(INTERNAL_PACKAGE)
    for module_info in pkgutil.walk_packages(internal.__path__, prefix=f"{INTERNAL_PACKAGE}."):
        spec = importlib.util.find_spec(module_info.name)
        assert spec is not None
        assert spec.origin is not None
        tree = ast.parse(Path(spec.origin).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                imported = node.module
            elif isinstance(node, ast.Import):
                imported = node.names[0].name
            else:
                continue
            if imported.startswith("loanschedule"):
                allowed = (
                    imported.startswith(INTERNAL_PACKAGE) or imported == "loanschedule.exceptions"
                )
                assert allowed, f"{module_info.name} imports {imported}"
