"""The ⌘K command palette — search + quick navigation commands."""

from __future__ import annotations

import reflex as rx

from .. import theme
from ..state import UIState
from .atoms import type_icon


def _result_row(card, highlighted) -> rx.Component:
    """One inline search result — highlighted by keyboard, clickable to open."""
    return rx.hstack(
        type_icon(card.type, size=15, color=theme.INK_FAINT),
        rx.text(
            rx.cond(card.title != "", card.title, card.content),
            font_size=theme.TEXT_SM,
            color=theme.INK,
            overflow="hidden",
            text_overflow="ellipsis",
            white_space="nowrap",
            flex="1",
        ),
        rx.cond(
            card.dupe_count > 1,
            rx.text(
                "×",
                card.dupe_count,
                font_family=theme.MONO,
                font_size=theme.TEXT_META,
                color=theme.INK_FAINT,
            ),
            rx.fragment(),
        ),
        on_click=UIState.open_card(card),
        align="center",
        spacing="3",
        padding="9px 12px",
        border_radius=theme.RADIUS,
        cursor="pointer",
        width="100%",
        background=rx.cond(highlighted, theme.SURFACE_ALT, "transparent"),
        _hover={"background": theme.SURFACE_ALT},
    )


def _result_group(label: str, cards, offset) -> rx.Component:
    return rx.cond(
        cards.length() > 0,
        rx.box(
            rx.text(label, style=theme.LABEL_STYLE, color=theme.INK_FAINT, padding="8px 12px 4px"),
            rx.foreach(
                cards,
                lambda card, i: _result_row(card, UIState.command_highlight == (offset + i)),
            ),
        ),
        rx.fragment(),
    )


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
                        _result_group("Exact", UIState.command_exact, 0),
                        _result_group(
                            "By meaning", UIState.command_semantic, UIState.command_exact.length()
                        ),
                        rx.cond(
                            UIState.command_query != "",
                            _command_row(
                                f'Search everything for "{UIState.command_query}"',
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
                        max_height="56vh",
                        overflow_y="auto",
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
