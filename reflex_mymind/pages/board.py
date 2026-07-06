"""The board — capture bar, toolbar, and the masonry of cards."""

from __future__ import annotations

import reflex as rx

from .. import theme
from ..components.capture import capture_bar
from ..components.inspector import media_inspector
from ..components.layout import shell
from ..components.masonry import empty_state, masonry, skeleton_grid
from ..components.nav import board_toolbar
from ..state import BoardState

_EMPTY = {
    "active": ("sparkles", "Your mind is clear", "Paste a link or jot a thought above to begin."),
    "archived": ("archive", "Nothing archived", "Archived cards rest here, out of the way."),
    "deleted": ("trash-2", "Trash is empty", "Deleted cards stay here until you clear them."),
}


def _load_more_foot() -> rx.Component:
    """Board foot — fetches the next page while the corpus has more cards.

    Infinite scroll drives loading via `#mm-load-sentinel` (watched by the shell's
    IntersectionObserver, which clicks the hidden `#mm-load-trigger`); the visible
    button stays as a keyboard/no-JS fallback. `load_more` no-ops when exhausted.
    """
    return rx.cond(
        BoardState.has_more,
        rx.box(
            rx.box(id="mm-load-sentinel", height="1px", width="100%"),
            rx.el.button(
                on_click=BoardState.load_more, id="mm-load-trigger", style={"display": "none"}
            ),
            rx.center(
                rx.button(
                    rx.cond(
                        BoardState.loading,
                        rx.icon("loader", size=15, class_name="mm-spin"),
                        rx.hstack(
                            rx.icon("arrow-down", size=15),
                            rx.text("Load more", font_size=theme.TEXT_SM),
                            spacing="1",
                            align="center",
                        ),
                    ),
                    on_click=BoardState.load_more,
                    disabled=BoardState.loading,
                    background=theme.SURFACE,
                    color=theme.INK_SOFT,
                    border=f"1px solid {theme.BORDER}",
                    border_radius=theme.RADIUS,
                    padding="0 16px",
                    height="36px",
                    _hover={"color": theme.INK, "border_color": theme.BORDER_STRONG},
                ),
                width="100%",
                padding_y="28px",
            ),
            rx.cond(
                BoardState.loading,
                rx.box(
                    class_name="mm-skeleton",
                    height="3px",
                    width="100%",
                    max_width="180px",
                    margin="0 auto",
                ),
                rx.fragment(),
            ),
            width="100%",
        ),
        rx.fragment(),
    )


def _error_banner() -> rx.Component:
    """Surfaces the last failed mutation (weave, lifecycle, capture) — dismissible,
    hidden when there is no error."""
    return rx.cond(
        BoardState.error != "",
        rx.hstack(
            rx.icon("triangle-alert", size=15, color=theme.DANGER),
            rx.text(BoardState.error, font_size=theme.TEXT_SM, color=theme.DANGER, flex="1"),
            rx.icon(
                "x",
                size=15,
                color=theme.DANGER,
                cursor="pointer",
                on_click=BoardState.dismiss_error,
                title="Dismiss",
            ),
            align="center",
            spacing="2",
            width="100%",
            max_width="640px",
            margin="0 auto 20px",
            padding="10px 14px",
            background=theme.SURFACE_ALT,
            border=f"1px solid {theme.DANGER}",
            border_radius=theme.RADIUS,
        ),
        rx.fragment(),
    )


def board_page() -> rx.Component:
    return shell(
        rx.center(capture_bar(), width="100%", margin_bottom="28px"),
        _error_banner(),
        board_toolbar(),
        rx.cond(
            BoardState.loading & (BoardState.cards.length() == 0),
            skeleton_grid(),
            rx.cond(
                BoardState.cards.length() > 0,
                rx.box(masonry(BoardState.cards), _load_more_foot(), width="100%"),
                rx.match(
                    BoardState.view,
                    ("archived", empty_state(*_EMPTY["archived"])),
                    ("deleted", empty_state(*_EMPTY["deleted"])),
                    empty_state(*_EMPTY["active"]),
                ),
            ),
        ),
        media_inspector(),
    )
