"""CSS `column-count` masonry — pure CSS, responsive, no JS measurement (design D5)."""

from __future__ import annotations

from typing import TYPE_CHECKING

import reflex as rx

from .. import theme
from .card import card_view

if TYPE_CHECKING:
    # Type-only reference to the data model — erased at runtime (see card.py).
    from ..api import Card


def masonry(cards: rx.Var[list[Card]]) -> rx.Component:
    return rx.box(
        rx.foreach(cards, card_view),
        width="100%",
        style={
            "columnGap": "16px",
            "columnCount": rx.breakpoints(initial="1", xs="2", md="3", lg="4", xl="5"),
        },
    )


# Varied heights so the placeholder grid reads as cards, not bars. Deterministic
# (no randomness) — the same soft rhythm every load.
_SKELETON_HEIGHTS = ["150px", "210px", "120px", "180px", "240px", "140px", "190px", "160px"]


def _skeleton_card(height: str) -> rx.Component:
    return rx.box(
        rx.box(class_name="mm-skeleton", height=height, width="100%", margin_bottom="14px"),
        style={"breakInside": "avoid", "WebkitColumnBreakInside": "avoid"},
    )


def skeleton_grid(count: int = 12) -> rx.Component:
    """First-load placeholder — mirrors the masonry `column-count` so the real cards
    slot into the same rhythm when they arrive."""
    return rx.box(
        *[_skeleton_card(_SKELETON_HEIGHTS[i % len(_SKELETON_HEIGHTS)]) for i in range(count)],
        width="100%",
        style={
            "columnGap": "16px",
            "columnCount": rx.breakpoints(initial="1", xs="2", md="3", lg="4", xl="5"),
        },
    )


def empty_state(icon: str, title: str, hint: str) -> rx.Component:
    return rx.vstack(
        rx.icon(icon, size=40, color=theme.INK_FAINT, stroke_width=1.4),
        rx.text(
            title, font_size=theme.TEXT_LG, font_weight=theme.WEIGHT_SEMI, color=theme.INK_SOFT
        ),
        rx.text(hint, font_size=theme.TEXT_SM, color=theme.INK_FAINT),
        spacing="2",
        align="center",
        padding_y="80px",
        width="100%",
    )
