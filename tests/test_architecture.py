"""Architecture tests: rules about the shape of the package, enforced automatically.

Later issues extend this file as new modules arrive.
"""

import importlib
import pkgutil

import loanschedule

INTERNAL_PACKAGE = "loanschedule.internal"


def test_public_api_is_declared() -> None:
    """``__all__`` lists the public API explicitly, and every listed name exists."""
    assert isinstance(loanschedule.__all__, list)
    for name in loanschedule.__all__:
        assert hasattr(loanschedule, name), f"{name} is in __all__ but not defined"


def test_public_api_has_no_duplicates() -> None:
    """Each public name appears in ``__all__`` only once."""
    assert len(loanschedule.__all__) == len(set(loanschedule.__all__))


def test_nothing_internal_is_exported() -> None:
    """Names defined under ``loanschedule.internal`` are never part of the public API."""
    for name in loanschedule.__all__:
        module = getattr(getattr(loanschedule, name), "__module__", "") or ""
        assert not module.startswith(INTERNAL_PACKAGE), f"{name} comes from {module}"


def test_every_module_imports_cleanly() -> None:
    """Every module in the package can be imported on its own (no circular imports)."""
    for module_info in pkgutil.walk_packages(loanschedule.__path__, prefix="loanschedule."):
        importlib.import_module(module_info.name)
