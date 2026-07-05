"""App entry — route registration with auth guards and data loads."""

from __future__ import annotations

import reflex as rx

from . import theme
from .pages.auth import login_page, signup_page
from .pages.board import board_page
from .pages.canvas import canvas_page
from .pages.graph import graph_page
from .pages.search import search_page
from .state import AuthState, BoardState, CanvasState, GraphState

app = rx.App(
    stylesheets=["/custom.css"],
    style={"fontFamily": theme.FONT},
)

app.add_page(
    board_page,
    route="/",
    title="mind",
    on_load=[AuthState.require_auth, BoardState.enter_board],
)
app.add_page(
    search_page,
    route="/search",
    title="Search · mind",
    on_load=AuthState.require_auth,
)
app.add_page(
    graph_page,
    route="/graph",
    title="Graph · mind",
    on_load=[AuthState.require_auth, GraphState.load_graph],
)
app.add_page(
    canvas_page,
    route="/canvas",
    title="Canvas · mind",
    on_load=[AuthState.require_auth, CanvasState.load_canvas],
)
app.add_page(
    login_page, route="/login", title="Sign in · mind", on_load=AuthState.redirect_if_authed
)
app.add_page(
    signup_page, route="/signup", title="Sign up · mind", on_load=AuthState.redirect_if_authed
)
