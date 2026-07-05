"""Canvas state — the whiteboard: recent cards as freely arrangeable tiles.

Positions live in ``card.metadata.canvas`` (``{"x": int, "y": int}``) so an
arrangement survives reloads and belongs to the data, not the client. Dragging
is client-side (see ``pages/canvas.py``); only the drop commits, as one PATCH.
"""

from __future__ import annotations

import reflex as rx
from pydantic import BaseModel

from .. import api
from ..api import Card
from .auth import AuthState

CANVAS_LIMIT = 60  # most recent cards; a v1 bound, not a product ceiling

# default-scatter grid geometry (px)
_TILE_W, _COL_GAP, _ROW_H, _MARGIN, _COLS = 220, 24, 200, 40, 6


class PlacedCard(BaseModel):
    """Flat tile view-model — only what the tile renders, plus its position."""

    id: str = ""
    type: str = "note"
    title: str = ""
    image_url: str = ""
    domain: str = ""
    x: int = 0
    y: int = 0


def default_position(index: int) -> tuple[int, int]:
    """Deterministic grid scatter for cards that were never arranged."""
    col, row = index % _COLS, index // _COLS
    return (_MARGIN + col * (_TILE_W + _COL_GAP), _MARGIN + row * _ROW_H)


def place_cards(cards: list[Card]) -> list[PlacedCard]:
    """Project cards onto the canvas: stored position first, grid fallback."""
    placed = []
    for i, c in enumerate(cards):
        pos = c.metadata.get("canvas") if isinstance(c.metadata, dict) else None
        if isinstance(pos, dict) and isinstance(pos.get("x"), int | float):
            x, y = int(pos["x"]), int(pos.get("y", 0))
        else:
            x, y = default_position(i)
        placed.append(
            PlacedCard(
                id=c.id,
                type=c.type,
                title=c.title or c.domain or "Untitled",
                image_url=c.image_url,
                domain=c.domain,
                x=x,
                y=y,
            )
        )
    return placed


def parse_drop(payload: str) -> tuple[str, int, int] | None:
    """Parse the drag script's ``id|x|y`` drop payload; None if malformed."""
    parts = payload.split("|")
    if len(parts) != 3:
        return None
    try:
        return parts[0], max(0, int(float(parts[1]))), max(0, int(float(parts[2])))
    except ValueError:
        return None


class CanvasState(rx.State):
    """Whiteboard tiles + the position-commit path."""

    placed: list[PlacedCard] = []
    loading: bool = False
    # card id -> full metadata, kept backend-side for the PATCH merge
    _metadata: dict[str, dict] = {}

    async def _token(self) -> str:
        return (await self.get_state(AuthState)).token

    @rx.event
    async def load_canvas(self):
        self.loading = True
        try:
            cards, _total = await api.list_cards(await self._token(), limit=CANVAS_LIMIT)
            self.placed = place_cards(cards)
            self._metadata = {c.id: dict(c.metadata) for c in cards}
        except api.ApiError as exc:
            if exc.unauthorized:
                auth = await self.get_state(AuthState)
                auth.token = ""
                return rx.redirect("/login")
        finally:
            self.loading = False

    @rx.event
    async def commit_drop(self, payload: str):
        drop = parse_drop(payload)
        if drop is None:
            return
        card_id, x, y = drop
        self.placed = [
            p.model_copy(update={"x": x, "y": y}) if p.id == card_id else p for p in self.placed
        ]
        metadata = {**self._metadata.get(card_id, {}), "canvas": {"x": x, "y": y}}
        self._metadata[card_id] = metadata
        try:
            await api.patch_card(await self._token(), card_id, {"metadata": metadata})
        except api.ApiError as exc:
            if exc.unauthorized:
                auth = await self.get_state(AuthState)
                auth.token = ""
                return rx.redirect("/login")
            # other failures: position is cosmetic; the next drop re-persists it
