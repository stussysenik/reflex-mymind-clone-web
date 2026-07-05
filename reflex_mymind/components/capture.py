"""The persistent capture bar — paste a URL or jot a note; Enter to save."""

from __future__ import annotations

import reflex as rx

from .. import theme
from ..state import BoardState


def capture_bar() -> rx.Component:
    return rx.box(
        rx.hstack(
            rx.icon("plus", size=18, color=theme.INK_FAINT),
            rx.input(
                value=BoardState.capture_text,
                on_change=BoardState.set_capture_text,
                on_key_down=BoardState.capture_on_key,
                placeholder="Paste a link or write a thought…",
                disabled=BoardState.capturing,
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
                BoardState.capturing,
                rx.icon("loader", size=16, color=theme.INK_FAINT, class_name="mm-spin"),
                rx.cond(
                    BoardState.capture_text != "",
                    rx.button(
                        "Save",
                        on_click=BoardState.capture,
                        background=theme.INK,
                        color=theme.SURFACE,
                        size="1",
                        border_radius=theme.RADIUS,
                    ),
                    rx.text("⏎", color=theme.INK_FAINT, font_size=theme.TEXT_SM),
                ),
            ),
            align="center",
            spacing="3",
            width="100%",
        ),
        background=theme.SURFACE,
        border=f"1px solid {theme.BORDER}",
        border_radius=theme.RADIUS,
        padding="12px 16px",
        box_shadow=theme.SHADOW,
        width="100%",
        max_width="640px",
    )
