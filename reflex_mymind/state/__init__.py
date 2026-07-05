"""State package — the only place side effects live.

Split from the former ``state.py`` monolith into one module per domain (auth,
board, search, graph, ui). This package re-exports the five state classes and the
two graph-canvas constants, so every existing ``from ..state import X`` /
``from reflex_mymind.state import X`` import resolves identically to before.

Import order matters: ``auth`` first (it imports no siblings at module level),
then the feature states that import ``AuthState``, then ``ui`` which composes the
board and search states.
"""

from __future__ import annotations

from .auth import AuthState
from .board import BoardState
from .canvas import CanvasState
from .graph import GRAPH_H, GRAPH_W, GraphState
from .search import SearchState
from .ui import UIState

__all__ = [
    "AuthState",
    "BoardState",
    "CanvasState",
    "SearchState",
    "GraphState",
    "UIState",
    "GRAPH_W",
    "GRAPH_H",
]
