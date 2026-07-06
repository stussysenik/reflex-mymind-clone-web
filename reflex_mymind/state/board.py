"""Board state — the card collection and every mutation against it.

Board, capture, enrichment polling, inline edit, lifecycle, and the media
inspector cursor all share the one optimistic-update card list, so they stay in a
single state class (reskin design D7). All mutations are optimistic with rollback.
"""

from __future__ import annotations

import asyncio
from urllib.parse import urlparse

import reflex as rx

from .. import api
from ..api import Card
from .auth import AuthState

POLL_INTERVAL_S = 2.0
POLL_MAX_TICKS = 15  # ~30s ceiling, per design D4
PAGE_SIZE = 200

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


# --- pure transforms (importable without a running Reflex app) -------------


def infer_payload(text: str) -> dict:
    """Infer the create-payload from raw capture text: a URL becomes a typed card
    via domain hints (default ``article``); anything else becomes a note."""
    text = text.strip()
    if text.startswith(("http://", "https://")):
        host = (urlparse(text).hostname or "").lower()
        ctype = next((t for frag, t in _URL_TYPE_HINTS.items() if frag in host), "article")
        return {"type": ctype, "url": text}
    return {"type": "note", "content": text}


def replace_card(cards: list[Card], card: Card) -> list[Card]:
    """Return a new list with the card matching ``card.id`` swapped for ``card``."""
    return [card if c.id == card.id else c for c in cards]


def remove_card(cards: list[Card], card_id: str) -> list[Card]:
    """Return a new list with the card matching ``card_id`` removed."""
    return [c for c in cards if c.id != card_id]


def prepend_card(cards: list[Card], card: Card) -> list[Card]:
    """Return a new list with ``card`` at the front, de-duplicated by id — the
    woven-card arrival: it lands on top exactly once even if it already existed."""
    return [card, *remove_card(cards, card.id)]


def apply_page(
    cards: list[Card], page: list[Card], offset: int, total: int
) -> tuple[list[Card], int, bool]:
    """Merge one fetched page into ``cards``; return (cards, next_offset, has_more).

    Ids already present are dropped: an optimistic capture prepends locally and
    shifts server offsets, so page boundaries can overlap. ``next_offset`` advances
    by the raw page length (server-side position, not merged length), and an empty
    page always exhausts paging even if ``total`` claims otherwise.
    """
    seen = {c.id for c in cards}
    merged = [*cards, *(c for c in page if c.id not in seen)]
    next_offset = offset + len(page)
    return merged, next_offset, bool(page) and next_offset < total


class BoardState(rx.State):
    """The card collection and every mutation against it."""

    cards: list[Card] = []
    view: str = "active"
    type_filter: str = ""
    tag_filter: str = ""
    offset: int = 0
    has_more: bool = False
    loading: bool = False
    error: str = ""

    capture_text: str = ""
    capturing: bool = False

    editing_id: str = ""
    edit_title: str = ""
    edit_content: str = ""
    edit_tags: str = ""

    # media inspector (detail overlay over the board)
    inspect_id: str = ""
    inspect_open: bool = False
    zoomed: bool = False
    # A card opened in the inspector that isn't in `cards` (a search or related hit).
    inspect_external: Card = Card()
    related: list[Card] = []  # semantic neighbours of the inspected card
    group_members: list[Card] = []  # the inspected card's duplicate group

    # weave: synthesizing selected cards into a new woven note
    weaving: bool = False
    arrived_id: str = ""  # a freshly-woven card, briefly highlighted on arrival

    # --- helpers ----------------------------------------------------------

    @rx.event
    def dismiss_error(self):
        self.error = ""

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
        self.cards = replace_card(self.cards, card)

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
            page, total = await api.list_cards(
                token, view=self.view, type=self.type_filter, tag=self.tag_filter, limit=PAGE_SIZE
            )
            self.cards, self.offset, self.has_more = apply_page([], page, 0, total)
        except api.ApiError as exc:
            return await self._on_error(exc)
        finally:
            self.loading = False

    @rx.event
    async def load_more(self):
        if self.loading or not self.has_more:
            return
        self.loading = True
        try:
            token = await self._token()
            page, total = await api.list_cards(
                token,
                view=self.view,
                type=self.type_filter,
                tag=self.tag_filter,
                limit=PAGE_SIZE,
                offset=self.offset,
            )
            self.cards, self.offset, self.has_more = apply_page(
                self.cards, page, self.offset, total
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

    @rx.event
    async def capture(self):
        text = self.capture_text.strip()
        if not text:
            return
        self.capturing = True
        snapshot = self.cards
        try:
            token = await self._token()
            card = await api.create_card(token, infer_payload(text))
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
            self.cards = remove_card(self.cards, card_id)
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

    # --- media inspector --------------------------------------------------

    @rx.var
    def inspected(self) -> Card:
        """The card currently open in the inspector (empty when none). An external
        card (search / related hit not in ``cards``) takes precedence."""
        if self.inspect_external.id:
            return self.inspect_external
        return next((c for c in self.cards if c.id == self.inspect_id), Card())

    @rx.var
    def inspect_pos(self) -> int:
        """1-based position of the inspected card in the list, 0 when none."""
        for i, c in enumerate(self.cards):
            if c.id == self.inspect_id:
                return i + 1
        return 0

    @rx.var
    def has_group(self) -> bool:
        return len(self.group_members) > 1

    def _open_meta(self, card_id: str) -> list:
        """Side events fired whenever a card opens: load its neighbours + group."""
        return [BoardState.load_related(card_id), BoardState.load_group(card_id)]

    @rx.event
    def open_inspect(self, card_id: str):
        self.inspect_external = Card()
        self.related = []
        self.group_members = []
        self.inspect_id = card_id
        self.zoomed = False
        self.inspect_open = True
        return self._open_meta(card_id)

    @rx.event
    def focus_card(self, card: Card):
        """Open an arbitrary card in the inspector — a search or related-rail hit
        that need not be in ``cards``."""
        self.inspect_external = card
        self.related = []
        self.group_members = []
        self.inspect_id = card.id
        self.zoomed = False
        self.inspect_open = True
        return self._open_meta(card.id)

    @rx.event(background=True)
    async def load_related(self, card_id: str):
        async with self:
            token = await self._token()
        try:
            cards = await api.similar(token, card_id, k=8)
        except api.ApiError:
            return
        async with self:
            if self.inspect_id == card_id:  # still the open card
                self.related = cards

    @rx.event(background=True)
    async def load_group(self, card_id: str):
        async with self:
            token = await self._token()
        try:
            members = await api.group(token, card_id)
        except api.ApiError:
            return
        async with self:
            if self.inspect_id == card_id:
                self.group_members = members

    @rx.event(background=True)
    async def weave_cards(self, card_ids: list[str]):
        """Synthesize the given cards into a new woven note; prepend it with an
        arrival highlight. Failure surfaces in the error banner, board unchanged."""
        async with self:
            if self.weaving:
                return
            self.weaving = True
            self.error = ""
            token = await self._token()
        try:
            card = await api.weave(token, card_ids)
        except api.ApiError as exc:
            async with self:
                self.weaving = False
                self.error = exc.message
            return
        async with self:
            self.weaving = False
            self.inspect_open = False
            self.cards = prepend_card(self.cards, card)
            self.arrived_id = card.id
        await asyncio.sleep(2.4)
        async with self:
            if self.arrived_id == card.id:
                self.arrived_id = ""

    @rx.event
    def weave_current(self):
        """Weave the inspected card together with its related rail."""
        ids = [self.inspect_id, *[c.id for c in self.related]]
        ids = list(dict.fromkeys(ids))[:12]  # dedupe, cap 12
        if len(ids) < 2:
            self.error = "Need at least two cards to weave."
            return
        return BoardState.weave_cards(ids)

    @rx.event
    def set_inspect_open(self, value: bool):
        """`on_open_change` sink for the dialog (Esc / backdrop close)."""
        self.inspect_open = value
        if not value:
            self.zoomed = False

    @rx.event
    def close_inspect(self):
        self.inspect_open = False
        self.zoomed = False

    @rx.event
    def toggle_zoom(self):
        self.zoomed = not self.zoomed

    def _step_inspect(self, delta: int) -> str:
        idx = next((i for i, c in enumerate(self.cards) if c.id == self.inspect_id), -1)
        nxt = idx + delta
        if idx != -1 and 0 <= nxt < len(self.cards):
            self.inspect_external = Card()
            self.inspect_id = self.cards[nxt].id
            self.zoomed = False
            return self.inspect_id
        return ""

    @rx.event
    def inspect_next(self):
        cid = self._step_inspect(1)
        if cid:
            return self._open_meta(cid)

    @rx.event
    def inspect_prev(self):
        cid = self._step_inspect(-1)
        if cid:
            return self._open_meta(cid)

    async def _inspect_mutate(self, fn):
        """Close the inspector, then run a lifecycle mutation on its card."""
        card_id = self.inspect_id
        self.inspect_open = False
        self.zoomed = False
        return await self._mutate(card_id, fn, keep=False)

    @rx.event
    async def inspect_archive(self):
        return await self._inspect_mutate(api.archive_card)

    @rx.event
    async def inspect_restore(self):
        return await self._inspect_mutate(api.restore_card)

    @rx.event
    async def inspect_delete(self):
        return await self._inspect_mutate(api.delete_card)

    @rx.event
    def inspect_edit(self):
        card_id = self.inspect_id
        self.inspect_open = False
        self.zoomed = False
        return BoardState.start_edit(card_id)
