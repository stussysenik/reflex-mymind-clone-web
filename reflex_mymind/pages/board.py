"""The board — capture bar, toolbar, and the masonry of cards."""

from __future__ import annotations

import reflex as rx

from .. import theme
from ..components.capture import capture_bar
from ..components.inspector import media_inspector
from ..components.layout import shell
from ..components.masonry import empty_state, masonry
from ..components.nav import board_toolbar
from ..state import BoardState

_EMPTY = {
    "active": ("sparkles", "Your mind is clear", "Paste a link or jot a thought above to begin."),
    "archived": ("archive", "Nothing archived", "Archived cards rest here, out of the way."),
    "deleted": ("trash-2", "Trash is empty", "Deleted cards stay here until you clear them."),
}


def board_page() -> rx.Component:
    return shell(
        rx.center(capture_bar(), width="100%", margin_bottom="28px"),
        board_toolbar(),
        rx.cond(
            BoardState.loading & (BoardState.cards.length() == 0),
            rx.center(
                rx.icon("loader", size=28, color=theme.INK_FAINT, class_name="mm-spin"),
                padding_y="80px",
                width="100%",
            ),
            rx.cond(
                BoardState.cards.length() > 0,
                masonry(BoardState.cards),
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
