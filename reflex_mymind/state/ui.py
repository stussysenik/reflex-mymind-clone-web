"""UI state — the command palette (⌘K) open/close + dispatch."""

from __future__ import annotations

import reflex as rx

from .board import BoardState
from .search import SearchState


class UIState(rx.State):
    """Command palette (⌘K) open/close + dispatch."""

    command_open: bool = False
    command_query: str = ""

    @rx.event
    def set_command_query(self, v: str):
        self.command_query = v

    @rx.event
    def open_command(self):
        self.command_open = True
        self.command_query = ""

    @rx.event
    def close_command(self):
        self.command_open = False

    @rx.event
    def toggle_command(self):
        self.command_open = not self.command_open
        self.command_query = ""

    @rx.event
    def command_key(self, key: str):
        if key == "Escape":
            self.command_open = False
        elif key == "Enter":
            return UIState.run_command_search

    @rx.event
    def go(self, route: str):
        self.command_open = False
        return rx.redirect(route)

    @rx.event
    async def open_archive(self):
        self.command_open = False
        board = await self.get_state(BoardState)
        board.view = "archived"
        return [rx.redirect("/"), BoardState.load_board]

    @rx.event
    async def run_command_search(self):
        q = self.command_query.strip()
        self.command_open = False
        if not q:
            return
        search = await self.get_state(SearchState)
        search.query = q
        return [rx.redirect("/search"), SearchState.run_search]
