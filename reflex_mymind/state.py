"""Reflex state — the only place side effects live.

`AuthState` owns the JWT; feature states read it via ``get_state`` and call the
stateless :mod:`reflex_mymind.api` client. All board mutations are optimistic with
rollback, matching the references' instant feel.
"""

from __future__ import annotations

import asyncio
from urllib.parse import urlparse

import reflex as rx

from . import api
from .api import Card, GraphData

POLL_INTERVAL_S = 2.0
POLL_MAX_TICKS = 15  # ~30s ceiling, per design D4

GRAPH_W = 900
GRAPH_H = 600

# domain fragment -> card type, for capture inference
_URL_TYPE_HINTS = {
    "youtube.": "video",
    "youtu.be": "video",
    "vimeo.": "video",
    "spotify.": "audio",
    "soundcloud.": "audio",
    "twitter.": "social",
    "x.com": "social",
    "instagram.": "social",
    "amazon.": "product",
    "imdb.": "movie",
    "goodreads.": "book",
}


class AuthState(rx.State):
    """JWT lifecycle + the login/signup forms."""

    token: str = rx.LocalStorage("", name="mm_token", sync=True)
    email: str = ""
    password: str = ""
    error: str = ""
    loading: bool = False

    @rx.var
    def authed(self) -> bool:
        return bool(self.token)

    @rx.event
    def set_email(self, v: str):
        self.email = v

    @rx.event
    def set_password(self, v: str):
        self.password = v

    @rx.event
    def require_auth(self):
        """`on_load` guard for protected pages."""
        if not self.token:
            return rx.redirect("/login")

    @rx.event
    def redirect_if_authed(self):
        if self.token:
            return rx.redirect("/")

    async def _submit(self, fn) -> None:
        self.error = ""
        if not self.email or not self.password:
            self.error = "Email and password are required."
            return
        self.loading = True
        try:
            self.token = await fn(self.email, self.password)
            self.password = ""
            await self._reset_session()
        except api.ApiError as exc:
            self.error = exc.message or "Authentication failed."
        finally:
            self.loading = False

    async def _reset_session(self) -> None:
        """Clear board/search state so a fresh login starts on a clean slate.

        Reflex persists backend state per client token across sign-out/in, so
        stale filters or cards would otherwise leak between accounts.
        """
        board = await self.get_state(BoardState)
        board.cards = []
        board.view = "active"
        board.type_filter = ""
        board.tag_filter = ""
        search = await self.get_state(SearchState)
        search.query = ""
        search.results = []
        search.searched = False

    @rx.event
    async def sign_in(self):
        await self._submit(api.signin)
        if self.token:
            return rx.redirect("/")

    @rx.event
    async def sign_up(self):
        await self._submit(api.signup)
        if self.token:
            return rx.redirect("/")

    @rx.event
    async def signin_on_key(self, key: str):
        if key == "Enter":
            return AuthState.sign_in

    @rx.event
    async def signup_on_key(self, key: str):
        if key == "Enter":
            return AuthState.sign_up

    @rx.event
    async def sign_out(self):
        self.token = ""
        self.email = ""
        await self._reset_session()
        return rx.redirect("/login")


class BoardState(rx.State):
    """The card collection and every mutation against it."""

    cards: list[Card] = []
    view: str = "active"
    type_filter: str = ""
    tag_filter: str = ""
    loading: bool = False
    error: str = ""

    capture_text: str = ""
    capturing: bool = False

    editing_id: str = ""
    edit_title: str = ""
    edit_content: str = ""
    edit_tags: str = ""

    # --- helpers ----------------------------------------------------------

    @rx.event
    def set_capture_text(self, v: str):
        self.capture_text = v

    @rx.event
    def set_edit_title(self, v: str):
        self.edit_title = v

    @rx.event
    def set_edit_content(self, v: str):
        self.edit_content = v

    @rx.event
    def set_edit_tags(self, v: str):
        self.edit_tags = v

    async def _token(self) -> str:
        return (await self.get_state(AuthState)).token

    async def _on_error(self, exc: api.ApiError):
        if exc.unauthorized:
            auth = await self.get_state(AuthState)
            auth.token = ""
            return rx.redirect("/login")
        self.error = exc.message

    def _replace(self, card: Card) -> None:
        self.cards = [card if c.id == card.id else c for c in self.cards]

    # --- load -------------------------------------------------------------

    @rx.event
    async def enter_board(self):
        """Board page `on_load` — always open on a clean, unfiltered active view.

        Reflex persists backend state per client token, so without this a stale
        filter would survive a reload and silently hide cards.
        """
        self.view = "active"
        self.type_filter = ""
        self.tag_filter = ""
        return BoardState.load_board

    @rx.event
    async def load_board(self):
        self.loading = True
        self.error = ""
        try:
            token = await self._token()
            self.cards, _ = await api.list_cards(
                token, view=self.view, type=self.type_filter, tag=self.tag_filter
            )
        except api.ApiError as exc:
            return await self._on_error(exc)
        finally:
            self.loading = False

    @rx.event
    async def set_view(self, view: str):
        self.view = view
        self.tag_filter = ""
        return BoardState.load_board

    @rx.event
    async def set_type_filter(self, type_: str):
        self.type_filter = "" if self.type_filter == type_ else type_
        return BoardState.load_board

    @rx.event
    async def filter_by_tag(self, tag: str):
        self.tag_filter = tag
        self.view = "active"
        return BoardState.load_board

    @rx.event
    async def clear_filters(self):
        self.type_filter = ""
        self.tag_filter = ""
        return BoardState.load_board

    # --- capture + enrichment poll ---------------------------------------

    def _infer_payload(self, text: str) -> dict:
        text = text.strip()
        if text.startswith(("http://", "https://")):
            host = (urlparse(text).hostname or "").lower()
            ctype = next((t for frag, t in _URL_TYPE_HINTS.items() if frag in host), "article")
            return {"type": ctype, "url": text}
        return {"type": "note", "content": text}

    @rx.event
    async def capture(self):
        text = self.capture_text.strip()
        if not text:
            return
        self.capturing = True
        snapshot = self.cards
        try:
            token = await self._token()
            card = await api.create_card(token, self._infer_payload(text))
            self.cards = [card, *self.cards]
            self.capture_text = ""
        except api.ApiError as exc:
            self.cards = snapshot
            return await self._on_error(exc)
        finally:
            self.capturing = False
        if card.is_pending and self.view == "active":
            return BoardState.poll_enrichment(card.id)

    @rx.event
    async def capture_on_key(self, key: str):
        if key == "Enter":
            return BoardState.capture

    @rx.event(background=True)
    async def poll_enrichment(self, card_id: str):
        async with self:
            token = await self._token()
        for _ in range(POLL_MAX_TICKS):
            await asyncio.sleep(POLL_INTERVAL_S)
            try:
                card = await api.get_card(token, card_id)
            except api.ApiError:
                return
            async with self:
                if not any(c.id == card_id for c in self.cards):
                    return  # card removed while polling
                self._replace(card)
                if not card.is_pending:
                    return

    # --- inline edit ------------------------------------------------------

    @rx.event
    def start_edit(self, card_id: str):
        card = next((c for c in self.cards if c.id == card_id), None)
        if card is None:
            return
        self.editing_id = card_id
        self.edit_title = card.title
        self.edit_content = card.content
        self.edit_tags = ", ".join(card.tags)

    @rx.event
    def cancel_edit(self):
        self.editing_id = ""

    @rx.event
    async def save_edit(self):
        card_id = self.editing_id
        card = next((c for c in self.cards if c.id == card_id), None)
        if card is None:
            self.editing_id = ""
            return
        snapshot = self.cards
        tags = [t.strip() for t in self.edit_tags.split(",") if t.strip()]
        updated = card.model_copy(
            update={"title": self.edit_title, "content": self.edit_content, "tags": tags}
        )
        self._replace(updated)
        self.editing_id = ""
        try:
            token = await self._token()
            await api.patch_card(
                token,
                card_id,
                {"title": self.edit_title, "content": self.edit_content, "tags": tags},
            )
        except api.ApiError as exc:
            self.cards = snapshot
            return await self._on_error(exc)

    # --- lifecycle --------------------------------------------------------

    async def _mutate(self, card_id: str, fn, keep: bool):
        """Optimistically remove (or keep) a card, calling `fn`; roll back on error."""
        snapshot = self.cards
        if not keep:
            self.cards = [c for c in self.cards if c.id != card_id]
        try:
            token = await self._token()
            await fn(token, card_id)
        except api.ApiError as exc:
            self.cards = snapshot
            return await self._on_error(exc)

    @rx.event
    async def archive(self, card_id: str):
        return await self._mutate(card_id, api.archive_card, keep=False)

    @rx.event
    async def restore(self, card_id: str):
        return await self._mutate(card_id, api.restore_card, keep=False)

    @rx.event
    async def delete(self, card_id: str):
        return await self._mutate(card_id, api.delete_card, keep=False)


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


class GraphState(rx.State):
    """Graph data + a deterministic, force-free Python layout (design D6)."""

    node_ids: list[str] = []
    node_titles: list[str] = []
    node_types: list[str] = []
    node_x: list[int] = []
    node_y: list[int] = []
    node_r: list[int] = []
    edge_x1: list[int] = []
    edge_y1: list[int] = []
    edge_x2: list[int] = []
    edge_y2: list[int] = []
    total_cards: int = 0
    total_edges: int = 0
    loading: bool = False
    selected_title: str = ""

    async def _token(self) -> str:
        return (await self.get_state(AuthState)).token

    def _layout(self, data: GraphData) -> None:
        import math

        n = len(data.nodes)
        cx, cy = GRAPH_W / 2, GRAPH_H / 2
        degree: dict[str, int] = {}
        for e in data.edges:
            degree[e.in_] = degree.get(e.in_, 0) + 1
            degree[e.out] = degree.get(e.out, 0) + 1

        pos: dict[str, tuple[float, float]] = {}
        ids, titles, types, xs, ys, rs = [], [], [], [], [], []
        golden = math.pi * (3 - math.sqrt(5))  # sunflower / phyllotaxis
        radius_max = min(GRAPH_W, GRAPH_H) * 0.42
        for i, node in enumerate(data.nodes):
            r = radius_max * math.sqrt((i + 0.5) / max(n, 1))
            theta = i * golden
            x = cx + r * math.cos(theta)
            y = cy + r * math.sin(theta)
            pos[node.id] = (x, y)
            ids.append(node.id)
            titles.append(node.title or "Untitled")
            types.append(node.type)
            xs.append(int(round(x)))
            ys.append(int(round(y)))
            rs.append(int(8 + min(degree.get(node.id, 0), 8) * 3))

        ex1, ey1, ex2, ey2 = [], [], [], []
        for e in data.edges:
            if e.in_ in pos and e.out in pos:
                (x1, y1), (x2, y2) = pos[e.in_], pos[e.out]
                ex1.append(int(round(x1)))
                ey1.append(int(round(y1)))
                ex2.append(int(round(x2)))
                ey2.append(int(round(y2)))

        self.node_ids, self.node_titles, self.node_types = ids, titles, types
        self.node_x, self.node_y, self.node_r = xs, ys, rs
        self.edge_x1, self.edge_y1, self.edge_x2, self.edge_y2 = ex1, ey1, ex2, ey2
        self.total_cards = n
        self.total_edges = len(ex1)

    @rx.event
    async def load_graph(self):
        self.loading = True
        try:
            data = await api.get_graph(await self._token())
            self._layout(data)
        except api.ApiError as exc:
            if exc.unauthorized:
                auth = await self.get_state(AuthState)
                auth.token = ""
                return rx.redirect("/login")
        finally:
            self.loading = False

    @rx.event
    def select_node(self, title: str):
        self.selected_title = title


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
