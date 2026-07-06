"""Semantic search — as-you-type, exact matches pinned above semantic ones.

Results reuse the board card component (so the ×N fold badge shows) and open in
the same media inspector, overlaid on this page.
"""

from __future__ import annotations

import reflex as rx

from .. import theme
from ..components.inspector import media_inspector
from ..components.layout import shell
from ..components.masonry import empty_state, masonry
from ..state import BoardState, SearchState


def _section(label: str, count, cards) -> rx.Component:
    return rx.box(
        rx.hstack(
            rx.text(label, style=theme.LABEL_STYLE, color=theme.INK_FAINT),
            rx.text(
                count, font_family=theme.MONO, font_size=theme.TEXT_META, color=theme.INK_FAINT
            ),
            spacing="2",
            align="center",
            margin_bottom="12px",
        ),
        masonry(cards),
        width="100%",
        margin_bottom="24px",
    )


def _weave_bar() -> rx.Component:
    return rx.cond(
        SearchState.results.length() > 1,
        rx.hstack(
            rx.spacer(),
            rx.button(
                rx.cond(
                    BoardState.weaving,
                    rx.icon("loader", size=14, class_name="mm-spin"),
                    rx.hstack(
                        rx.icon("sparkles", size=14),
                        rx.text("Weave results"),
                        spacing="1",
                        align="center",
                    ),
                ),
                on_click=SearchState.weave_results,
                disabled=BoardState.weaving,
                background=theme.INK,
                color=theme.SURFACE,
                size="1",
                title="Synthesize the top results into a new note on your board",
            ),
            width="100%",
            margin_bottom="18px",
        ),
        rx.fragment(),
    )


def search_page() -> rx.Component:
    return shell(
        rx.center(
            rx.hstack(
                rx.icon("search", size=20, color=theme.INK_FAINT),
                rx.input(
                    value=SearchState.query,
                    on_change=SearchState.set_query,
                    on_key_down=SearchState.search_on_key,
                    placeholder="Search your mind by meaning…",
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
                    SearchState.loading,
                    rx.icon("loader", size=16, color=theme.INK_FAINT, class_name="mm-spin"),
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
            SearchState.has_results,
            rx.box(
                _weave_bar(),
                rx.cond(
                    SearchState.exact_results.length() > 0,
                    _section(
                        "Exact", SearchState.exact_results.length(), SearchState.exact_results
                    ),
                    rx.fragment(),
                ),
                rx.cond(
                    SearchState.semantic_results.length() > 0,
                    _section(
                        "By meaning",
                        SearchState.semantic_results.length(),
                        SearchState.semantic_results,
                    ),
                    rx.fragment(),
                ),
                width="100%",
            ),
            rx.cond(
                SearchState.searched & ~SearchState.loading,
                empty_state("search-x", "No matches", "Try a different word or phrase."),
                rx.cond(
                    SearchState.loading,
                    rx.fragment(),
                    empty_state(
                        "search",
                        "Search your mind",
                        "Find anything you've saved — by keyword or by meaning.",
                    ),
                ),
            ),
        ),
        media_inspector(),
    )
