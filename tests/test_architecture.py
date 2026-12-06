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


def test_nothing_internal_is_exported() -> None:
    """No public name comes from the ``loanschedule.internal`` package.

    Why: Exported internals become part of the public API, so they could no longer change freely.
    """
    for name in loanschedule.__all__:
        module = getattr(getattr(loanschedule, name), "__module__", "") or ""
        assert not module.startswith(INTERNAL_PACKAGE), f"{name} comes from {module}"


PUBLIC_API = [
    "CalculationError",
    "ComponentError",
    "InvalidInputError",
    "LoanScheduleError",
]
"""The documented public API. Update this list, and the docs, when adding public names."""


def test_public_api_is_exactly_as_documented() -> None:
    """The public API is exactly the documented list, and every listed name exists.

    Why: Public names should only ever be added on purpose, with docs, never as a side effect.
    A listed-but-missing name would break ``from loanschedule import *``.
    """
    assert sorted(loanschedule.__all__) == sorted(PUBLIC_API)
    for name in PUBLIC_API:
        assert hasattr(loanschedule, name), f"{name} is in __all__ but not defined"


def test_internal_modules_only_depend_on_exceptions() -> None:
    """Internal modules import nothing from the package except ``loanschedule.exceptions``.

    Why: Keeps internal helpers at the bottom of the dependency graph, so public modules can use
    them without circular imports, and keeps helpers such as ``round_money`` free of
    schedule-building logic. ``exceptions`` is allowed because the validators raise
    ``InvalidInputError`` and ``exceptions.py`` imports nothing from the package itself.

    How it works:
        1. Lists every module in ``loanschedule.internal`` (new modules are checked
           automatically) and finds each one's file.
        2. Parses the source with :mod:`ast` without running it, so imports inside functions
           or ``if TYPE_CHECKING:`` blocks are checked too.
        3. For every ``import X`` / ``from X import y`` naming a ``loanschedule`` module, fails
           unless ``X`` is another internal module or ``loanschedule.exceptions``, e.g.
           ``loanschedule.internal.money imports loanschedule.schedule``.

    Limits: only the first name in ``import a, b`` is checked, and relative imports
    (``from . import money``) are skipped. The codebase uses one absolute import per line;
    extend this test if that changes.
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
