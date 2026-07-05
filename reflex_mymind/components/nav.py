"""Top navigation + the board toolbar (view switch, type filters)."""

from __future__ import annotations

import reflex as rx

from .. import theme
from ..state import AuthState, BoardState, UIState
from .atoms import type_icon

_VIEWS = [
    ("active", "Mind", "brain"),
    ("archived", "Archive", "archive"),
    ("deleted", "Trash", "trash-2"),
]


def _nav_link(label: str, route: str, icon: str) -> rx.Component:
    return rx.link(
        rx.hstack(
            rx.icon(icon, size=16),
            rx.text(label, font_size=theme.TEXT_SM),
            spacing="1",
            align="center",
        ),
        href=route,
        color=theme.INK_SOFT,
        padding="6px 10px",
        border_radius=theme.RADIUS,
        text_decoration="none",
        _hover={"color": theme.INK, "background": theme.SURFACE_ALT},
    )


def nav() -> rx.Component:
    return rx.box(
        rx.hstack(
            rx.link(
                rx.hstack(
                    rx.box(
                        width="22px",
                        height="22px",
                        border_radius=theme.RADIUS_SM,
                        background=theme.ACCENT,
                    ),
                    rx.text(
                        "mind",
                        font_size=theme.TEXT_LG,
                        font_weight=theme.WEIGHT_BOLD,
                        color=theme.INK,
                        letter_spacing="-0.02em",
                    ),
                    spacing="2",
                    align="center",
                ),
                href="/",
                text_decoration="none",
            ),
            rx.spacer(),
            rx.button(
                rx.hstack(
                    rx.icon("search", size=15),
                    rx.text("Search", font_size=theme.TEXT_SM),
                    rx.text("⌘K", font_size=theme.TEXT_META, color=theme.INK_FAINT),
                    spacing="2",
                    align="center",
                ),
                on_click=UIState.open_command,
                id="mm-search-btn",
                background=theme.SURFACE_ALT,
                color=theme.INK_SOFT,
                border=f"1px solid {theme.BORDER}",
                border_radius=theme.RADIUS,
                padding="0 12px",
                height="36px",
            ),
            _nav_link("Canvas", "/canvas", "frame"),
            _nav_link("Graph", "/graph", "share-2"),
            rx.box(
                rx.icon("log-out", size=16),
                on_click=AuthState.sign_out,
                title="Sign out",
                cursor="pointer",
                color=theme.INK_SOFT,
                padding="8px",
                border_radius=theme.RADIUS,
                _hover={"color": theme.INK, "background": theme.SURFACE_ALT},
            ),
            align="center",
            spacing="2",
            width="100%",
            max_width="1280px",
            margin="0 auto",
            padding="0 24px",
            height="64px",
        ),
        position="sticky",
        top="0",
        z_index="50",
        background=f"{theme.BG}cc",
        backdrop_filter="saturate(180%) blur(12px)",
        border_bottom=f"1px solid {theme.BORDER}",
        width="100%",
    )


def _view_tab(view: str, label: str, icon: str) -> rx.Component:
    active = BoardState.view == view
    return rx.button(
        rx.hstack(
            rx.icon(icon, size=15),
            rx.text(label, font_size=theme.TEXT_SM),
            spacing="1",
            align="center",
        ),
        on_click=BoardState.set_view(view),
        background=rx.cond(active, theme.INK, "transparent"),
        color=rx.cond(active, theme.SURFACE, theme.INK_SOFT),
        border_radius=theme.RADIUS,
        padding="0 14px",
        height="34px",
        _hover={"background": rx.cond(active, theme.INK, theme.SURFACE_ALT)},
    )


def _type_chip(type_: str) -> rx.Component:
    active = BoardState.type_filter == type_
    return rx.box(
        type_icon(type_, size=14, color=rx.cond(active, theme.SURFACE, theme.INK_SOFT)),
        on_click=BoardState.set_type_filter(type_),
        title=type_,
        cursor="pointer",
        background=rx.cond(active, theme.INK, theme.SURFACE),
        border=f"1px solid {theme.BORDER}",
        border_radius=theme.RADIUS,
        padding="7px",
        display="flex",
        transition="all 0.14s",
        _hover={"border_color": theme.BORDER_STRONG},
    )


def board_toolbar() -> rx.Component:
    from .. import theme as _t
    from ..theme import CARD_TYPES

    return rx.hstack(
        rx.hstack(*[_view_tab(v, lbl, ic) for v, lbl, ic in _VIEWS], spacing="1"),
        rx.spacer(),
        rx.cond(
            BoardState.tag_filter != "",
            rx.button(
                rx.hstack(
                    rx.text("#" + BoardState.tag_filter, font_size=theme.TEXT_SM),
                    rx.icon("x", size=13),
                    spacing="1",
                    align="center",
                ),
                on_click=BoardState.clear_filters,
                background=_t.ACCENT_SOFT,
                color=_t.INK,
                border_radius=theme.RADIUS,
                height="32px",
            ),
            rx.fragment(),
        ),
        rx.hstack(*[_type_chip(t) for t in CARD_TYPES], spacing="1", wrap="wrap"),
        align="center",
        width="100%",
        spacing="3",
        wrap="wrap",
        margin_bottom="20px",
    )
