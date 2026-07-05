"""Search state — the full-text search page over the card corpus."""

from __future__ import annotations

import reflex as rx

from .. import api
from ..api import Card
from .auth import AuthState


class SearchState(rx.State):
    query: str = ""
    results: list[Card] = []
    loading: bool = False
    searched: bool = False

    async def _token(self) -> str:
        return (await self.get_state(AuthState)).token

    @rx.event
    def set_query(self, v: str):
        self.query = v

    @rx.event
    async def run_search(self):
        q = self.query.strip()
        if not q:
            self.results = []
            self.searched = False
            return
        self.loading = True
        self.searched = True
        try:
            self.results = await api.search(await self._token(), q)
        except api.ApiError as exc:
            if exc.unauthorized:
                auth = await self.get_state(AuthState)
                auth.token = ""
                return rx.redirect("/login")
        finally:
            self.loading = False

    @rx.event
    async def search_on_key(self, key: str):
        if key == "Enter":
            return SearchState.run_search

    @rx.event
    def clear(self):
        self.query = ""
        self.results = []
        self.searched = False
