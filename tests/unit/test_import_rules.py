"""Enforce the three-layer architecture by import direction (statically, no app):

- ``api.py`` MUST NOT import ``reflex`` (it is a pure httpx/pydantic client).
- ``components/`` and ``pages/`` MUST NOT import ``api`` or ``httpx`` — the view
  layer touches data only through state vars and events.

The scan covers module-level *and* function-local imports (nav.py imports lazily
inside functions), so a lazy ``from ..api import X`` is caught just the same. It is
about *runtime* coupling: imports guarded by ``if TYPE_CHECKING:`` are erased at
runtime and are exempt, so a view may still reference the ``Card`` model type in an
annotation without taking a runtime dependency on the api layer.
"""

from __future__ import annotations

import ast
import pathlib

PKG = pathlib.Path(__file__).resolve().parents[2] / "reflex_mymind"


def _is_type_checking_guard(node: ast.stmt) -> bool:
    """True for an ``if TYPE_CHECKING:`` block (imports inside it never run)."""
    return (
        isinstance(node, ast.If)
        and isinstance(node.test, ast.Name)
        and node.test.id == "TYPE_CHECKING"
    )


def _collect(node: ast.AST, names: set[str]) -> None:
    """Recurse, adding imported tokens but skipping ``if TYPE_CHECKING:`` subtrees."""
    for child in ast.iter_child_nodes(node):
        if _is_type_checking_guard(child):
            continue  # guarded imports never run — no runtime coupling
        if isinstance(child, ast.Import):
            for alias in child.names:
                names.add(alias.name.split(".")[0])
                names.add(alias.name.split(".")[-1])
        elif isinstance(child, ast.ImportFrom):
            if child.module:  # e.g. `from ..api import Card` -> "api"
                names.add(child.module.split(".")[-1])
            for alias in child.names:  # e.g. `from .. import api` -> "api"
                names.add(alias.name)
        else:
            _collect(child, names)


def _imported_names(path: pathlib.Path) -> set[str]:
    """All runtime module tokens a file imports, relative or absolute, including the
    tail of ``from ..pkg import name`` and the names in ``from .. import pkg``.
    Imports inside ``if TYPE_CHECKING:`` blocks are skipped (erased at runtime)."""
    names: set[str] = set()
    _collect(ast.parse(path.read_text(), filename=str(path)), names)
    return names


def _view_files() -> list[pathlib.Path]:
    return sorted((PKG / "components").glob("*.py")) + sorted((PKG / "pages").glob("*.py"))


def test_api_client_does_not_import_reflex():
    names = _imported_names(PKG / "api.py")
    assert "reflex" not in names, "api.py must stay free of Reflex (pure client layer)"


def test_view_layer_does_not_import_api_or_httpx():
    offenders = {
        path.name: forbidden
        for path in _view_files()
        if (forbidden := _imported_names(path) & {"api", "httpx"})
    }
    assert not offenders, f"view modules must not import api/httpx: {offenders}"
