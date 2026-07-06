"""UI state — the command palette (⌘K): open/close, as-you-type search, dispatch."""

from __future__ import annotations

import asyncio

import reflex as rx

from .. import api
from ..api import Card
from .auth import AuthState
from .board import BoardState
from .search import SearchState, is_current, should_search


class UIState(rx.State):
    """Command palette (⌘K): open/close, inline semantic search, dispatch."""

    command_open: bool = False
    command_query: str = ""
    command_results: list[Card] = []
    command_exact_ids: list[str] = []
    command_seq: int = 0
    command_highlight: int = 0

    async def _token(self) -> str:
        return (await self.get_state(AuthState)).token

    @rx.var
    def command_exact(self) -> list[Card]:
        ids = set(self.command_exact_ids)
        return [c for c in self.command_results if c.id in ids]

    @rx.var
    def command_semantic(self) -> list[Card]:
        ids = set(self.command_exact_ids)
        return [c for c in self.command_results if c.id not in ids]

    @rx.var
    def command_has_results(self) -> bool:
        return len(self.command_results) > 0

    @rx.event
    def set_command_query(self, v: str):
        self.command_query = v
        self.command_seq += 1
        self.command_highlight = 0
        if not should_search(v):
            self.command_results = []
            self.command_exact_ids = []
            return
        return UIState.run_command_search_live(self.command_seq)

    @rx.event(background=True)
    async def run_command_search_live(self, seq: int):
        await asyncio.sleep(0.35)
        async with self:
            if not is_current(seq, self.command_seq) or not should_search(self.command_query):
                return
            token = await self._token()
            q = self.command_query.strip()
        try:
            cards, exact_ids = await api.search(token, q)
        except api.ApiError:
            return
        async with self:
            if not is_current(seq, self.command_seq):
                return
            self.command_results = cards
            self.command_exact_ids = exact_ids
            self.command_highlight = 0

    @rx.event
    def open_command(self):
        self.command_open = True
        self.command_query = ""
        self.command_results = []
        self.command_exact_ids = []
        self.command_highlight = 0

    @rx.event
    def close_command(self):
        self.command_open = False

    @rx.event
    def toggle_command(self):
        self.command_open = not self.command_open
        self.command_query = ""
        self.command_results = []

    async def _open_in_inspector(self, card: Card):
        """Close the palette and open ``card`` in the board inspector (on /)."""
        self.command_open = False
        board = await self.get_state(BoardState)
        board.inspect_external = card
        board.related = []
        board.group_members = []
        board.inspect_id = card.id
        board.inspect_open = True
        board.zoomed = False
        return [BoardState.load_related(card.id), BoardState.load_group(card.id), rx.redirect("/")]

    @rx.event
    async def open_card(self, card: Card):
        """Click a result → open it in the board inspector."""
        return await self._open_in_inspector(card)

    @rx.event
    async def open_highlighted(self):
        """Enter on a highlighted result → open it in the board inspector."""
        if not self.command_results:
            return UIState.run_command_search
        idx = max(0, min(self.command_highlight, len(self.command_results) - 1))
        return await self._open_in_inspector(self.command_results[idx])

    @rx.event
    def command_key(self, key: str):
        if key == "Escape":
            self.command_open = False
        elif key == "ArrowDown" and self.command_results:
            self.command_highlight = min(self.command_highlight + 1, len(self.command_results) - 1)
        elif key == "ArrowUp" and self.command_results:
            self.command_highlight = max(self.command_highlight - 1, 0)
        elif key == "Enter":
            if self.command_results:
                return UIState.open_highlighted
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
