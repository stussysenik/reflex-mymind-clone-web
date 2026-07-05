"""Full-text search — reuses the board card component for results."""

from __future__ import annotations

import reflex as rx

from .. import theme
from ..components.layout import shell
from ..components.masonry import empty_state, masonry
from ..state import SearchState


def search_page() -> rx.Component:
    return shell(
        rx.center(
            rx.hstack(
                rx.icon("search", size=20, color=theme.INK_FAINT),
                rx.input(
                    value=SearchState.query,
                    on_change=SearchState.set_query,
                    on_key_down=SearchState.search_on_key,
                    placeholder="Search everything in your mind…",
                    auto_focus=True,
                    style={
                        "border": "none",
                        "outline": "none",
                        "background": "transparent",
                        "fontSize": theme.TEXT_BODY,
                        "color": theme.INK,
                        "width": "100%",
                    },
                ),
                rx.cond(
                    SearchState.query != "",
                    rx.icon(
                        "x",
                        size=18,
                        color=theme.INK_FAINT,
                        cursor="pointer",
                        on_click=SearchState.clear,
                    ),
                    rx.fragment(),
                ),
                align="center",
                spacing="3",
                width="100%",
                max_width="640px",
                background=theme.SURFACE,
                border=f"1px solid {theme.BORDER}",
                border_radius=theme.RADIUS,
                padding="14px 18px",
                box_shadow=theme.SHADOW,
            ),
            width="100%",
            margin_bottom="28px",
        ),
        rx.cond(
            SearchState.loading,
            rx.center(
                rx.icon("loader", size=26, color=theme.INK_FAINT, class_name="mm-spin"),
                padding_y="60px",
                width="100%",
            ),
            rx.cond(
                SearchState.results.length() > 0,
                masonry(SearchState.results),
                rx.cond(
                    SearchState.searched,
                    empty_state("search-x", "No matches", "Try a different word or phrase."),
                    empty_state(
                        "search", "Search your mind", "Find anything you've saved by keyword."
                    ),
                ),
            ),
        ),
    )
