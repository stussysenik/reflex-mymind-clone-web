"""The ⌘K command palette — search + quick navigation commands."""

from __future__ import annotations

import reflex as rx

from .. import theme
from ..state import UIState


def _command_row(label: str, icon: str, on_click) -> rx.Component:
    return rx.hstack(
        rx.icon(icon, size=16, color=theme.INK_SOFT),
        rx.text(label, font_size=theme.TEXT_SM, color=theme.INK),
        on_click=on_click,
        align="center",
        spacing="3",
        padding="10px 12px",
        border_radius=theme.RADIUS,
        cursor="pointer",
        width="100%",
        _hover={"background": theme.SURFACE_ALT},
    )


def command_palette() -> rx.Component:
    return rx.cond(
        UIState.command_open,
        rx.box(
            rx.box(  # backdrop (sibling, not ancestor of the panel)
                on_click=UIState.close_command,
                position="absolute",
                inset="0",
                background="rgba(43,43,39,0.28)",
                backdrop_filter="blur(3px)",
            ),
            rx.box(
                rx.vstack(
                    rx.hstack(
                        rx.icon("search", size=18, color=theme.INK_FAINT),
                        rx.input(
                            value=UIState.command_query,
                            on_change=UIState.set_command_query,
                            on_key_down=UIState.command_key,
                            placeholder="Search your mind, or jump to…",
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
                        rx.text(
                            "esc",
                            font_size=theme.TEXT_META,
                            color=theme.INK_FAINT,
                            background=theme.SURFACE_ALT,
                            padding="2px 6px",
                            border_radius=theme.RADIUS_SM,
                        ),
                        align="center",
                        spacing="3",
                        width="100%",
                        padding="16px 18px",
                        border_bottom=f"1px solid {theme.BORDER}",
                    ),
                    rx.vstack(
                        rx.cond(
                            UIState.command_query != "",
                            _command_row(
                                f'Search for "{UIState.command_query}"',
                                "corner-down-left",
                                UIState.run_command_search,
                            ),
                            rx.fragment(),
                        ),
                        _command_row("Go to Mind", "brain", UIState.go("/")),
                        _command_row("Open Archive", "archive", UIState.open_archive),
                        _command_row("Open Graph", "share-2", UIState.go("/graph")),
                        spacing="0",
                        width="100%",
                        padding="8px",
                    ),
                    spacing="0",
                    width="100%",
                ),
                background=theme.SURFACE,
                border=f"1px solid {theme.BORDER}",
                border_radius=theme.RADIUS,
                box_shadow="0 20px 60px rgba(43,43,39,0.25)",
                width="90%",
                max_width="560px",
                margin="12vh auto 0",
                position="relative",
            ),
            position="fixed",
            inset="0",
            z_index="100",
        ),
        rx.fragment(),
    )
