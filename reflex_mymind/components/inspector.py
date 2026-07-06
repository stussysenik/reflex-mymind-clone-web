"""The media inspector — open a card into a focused detail overlay.

Built on Reflex's Radix-backed ``rx.dialog`` purely for its a11y behaviour
(focus-trap, scroll-lock, Esc); all chrome is our own monochrome iA styling.
``←``/``→`` step through the board, the image toggles fit↔actual on click, and
lifecycle actions route through the existing :class:`BoardState` handlers.
"""

from __future__ import annotations

import reflex as rx

from .. import theme
from ..state import BoardState
from .atoms import icon_button, type_label


def _action(icon: str, label: str, on_click) -> rx.Component:
    return rx.hstack(
        rx.icon(icon, size=14),
        rx.text(label, font_family=theme.MONO, font_size=theme.TEXT_META),
        on_click=on_click,
        align="center",
        spacing="2",
        padding="7px 12px",
        border=f"1px solid {theme.BORDER}",
        border_radius=theme.RADIUS_SM,
        cursor="pointer",
        color=theme.INK_SOFT,
        transition="color 0.15s, border-color 0.15s",
        _hover={"color": theme.INK, "border_color": theme.BORDER_STRONG},
    )


def _media(card) -> rx.Component:
    return rx.cond(
        card.image_url != "",
        rx.box(
            rx.cond(
                BoardState.zoomed,
                rx.image(src=card.image_url, style={"maxWidth": "none", "cursor": "zoom-out"}),
                rx.image(
                    src=card.image_url,
                    style={
                        "maxWidth": "100%",
                        "maxHeight": "62vh",
                        "objectFit": "contain",
                        "cursor": "zoom-in",
                        "margin": "0 auto",
                        "display": "block",
                    },
                ),
            ),
            on_click=BoardState.toggle_zoom,
            width="100%",
            max_height="62vh",
            overflow=rx.cond(BoardState.zoomed, "auto", "hidden"),
            background=theme.SURFACE_ALT,
            border=f"1px solid {theme.BORDER}",
            border_radius=theme.RADIUS_SM,
            margin_bottom="18px",
            padding="2px",
        ),
        rx.fragment(),
    )


def _mini(card) -> rx.Component:
    """A small clickable card thumbnail for the related rail / group strip."""
    return rx.box(
        rx.cond(
            card.image_url != "",
            rx.image(
                src=card.image_url,
                style={"width": "100%", "height": "72px", "objectFit": "cover", "display": "block"},
            ),
            rx.text(
                rx.cond(card.title != "", card.title, type_label(card.type)),
                font_size=theme.TEXT_META,
                color=theme.INK_SOFT,
                padding="8px",
                style={
                    "display": "-webkit-box",
                    "WebkitLineClamp": "3",
                    "WebkitBoxOrient": "vertical",
                    "overflow": "hidden",
                },
            ),
        ),
        on_click=BoardState.focus_card(card),
        flex="0 0 128px",
        width="128px",
        min_height="72px",
        background=theme.SURFACE_ALT,
        border=f"1px solid {theme.BORDER}",
        border_radius=theme.RADIUS_SM,
        overflow="hidden",
        cursor="pointer",
        transition="border-color 0.15s",
        _hover={"border_color": theme.BORDER_STRONG},
    )


def _rail(cards, overflow_key: str) -> rx.Component:
    return rx.hstack(
        rx.foreach(cards, _mini),
        spacing="2",
        width="100%",
        overflow_x="auto",
        padding_bottom="4px",
        style={"scrollbarWidth": "thin"},
        key=overflow_key,
    )


def _group_strip() -> rx.Component:
    """The inspected card's duplicate group (design D2 stack view)."""
    return rx.cond(
        BoardState.has_group,
        rx.box(
            rx.hstack(
                rx.icon("layers", size=13, color=theme.INK_FAINT),
                rx.text(
                    BoardState.group_members.length(),
                    " copies of this card",
                    style=theme.LABEL_STYLE,
                    color=theme.INK_FAINT,
                ),
                align="center",
                spacing="2",
                margin_bottom="10px",
            ),
            _rail(BoardState.group_members, "group"),
            margin_top="6px",
            margin_bottom="16px",
            padding_top="14px",
            border_top=f"1px solid {theme.BORDER}",
        ),
        rx.fragment(),
    )


def _related_rail() -> rx.Component:
    """Semantic neighbours of the inspected card + the Weave action (design D4/D5)."""
    return rx.cond(
        BoardState.related.length() > 0,
        rx.box(
            rx.hstack(
                rx.text("Related", style=theme.LABEL_STYLE, color=theme.INK_FAINT),
                rx.spacer(),
                rx.button(
                    rx.cond(
                        BoardState.weaving,
                        rx.icon("loader", size=13, class_name="mm-spin"),
                        rx.hstack(
                            rx.icon("sparkles", size=13),
                            rx.text("Weave"),
                            spacing="1",
                            align="center",
                        ),
                    ),
                    on_click=BoardState.weave_current,
                    disabled=BoardState.weaving,
                    background=theme.INK,
                    color=theme.SURFACE,
                    size="1",
                    title="Synthesize this card and its related into a new note",
                ),
                align="center",
                width="100%",
                margin_bottom="10px",
            ),
            _rail(BoardState.related, "related"),
            margin_top="6px",
            padding_top="14px",
            border_top=f"1px solid {theme.BORDER}",
        ),
        rx.fragment(),
    )


def media_inspector() -> rx.Component:
    c = BoardState.inspected
    return rx.dialog.root(
        rx.dialog.content(
            # header: type label · counter · prev/next · close
            rx.hstack(
                rx.text(type_label(c.type), style=theme.LABEL_STYLE, color=theme.INK_FAINT),
                rx.spacer(),
                rx.text(
                    BoardState.inspect_pos,
                    " / ",
                    BoardState.cards.length(),
                    font_family=theme.MONO,
                    font_size=theme.TEXT_META,
                    color=theme.INK_FAINT,
                ),
                icon_button("chevron-left", BoardState.inspect_prev, "Previous", id="mm-insp-prev"),
                icon_button("chevron-right", BoardState.inspect_next, "Next", id="mm-insp-next"),
                icon_button("x", BoardState.close_inspect, "Close"),
                align="center",
                spacing="2",
                width="100%",
                margin_bottom="14px",
                padding_bottom="12px",
                border_bottom=f"1px solid {theme.BORDER}",
            ),
            _media(c),
            rx.dialog.title(
                rx.cond(c.title != "", c.title, type_label(c.type)),
                font_size=theme.TEXT_XL,
                font_weight=theme.WEIGHT_SEMI,
                color=theme.INK,
                line_height="1.4",
                margin="0 0 10px",
            ),
            rx.cond(
                c.content != "",
                rx.dialog.description(
                    c.content,
                    font_family=theme.MONO,
                    font_size=theme.TEXT_SM,
                    color=theme.INK_SOFT,
                    line_height="1.7",
                    white_space="pre-wrap",
                    margin_bottom="14px",
                ),
                rx.fragment(),
            ),
            rx.cond(
                c.url != "",
                rx.link(
                    rx.hstack(
                        rx.cond(
                            c.favicon != "",
                            rx.image(
                                src=c.favicon,
                                width="12px",
                                height="12px",
                                style={"objectFit": "contain", "flexShrink": 0},
                            ),
                            rx.icon("external-link", size=13),
                        ),
                        rx.text(c.domain, font_family=theme.MONO, font_size=theme.TEXT_META),
                        rx.text(
                            c.url,
                            position="absolute",
                            opacity="0",
                            pointer_events="none",
                        ),
                        spacing="2",
                        align="center",
                    ),
                    href=c.url,
                    is_external=True,
                    color=theme.INK_SOFT,
                    word_break="break-all",
                    margin_bottom="14px",
                    display="block",
                    _hover={"color": theme.INK},
                ),
                rx.fragment(),
            ),
            rx.cond(
                c.tags.length() > 0,
                rx.hstack(
                    rx.foreach(
                        c.tags,
                        lambda t: rx.text(
                            t,
                            on_click=[BoardState.filter_by_tag(t), BoardState.close_inspect],
                            font_family=theme.MONO,
                            font_size=theme.TEXT_META,
                            color=theme.INK_FAINT,
                            cursor="pointer",
                            _hover={"color": theme.INK},
                            _before={"content": '"#"', "color": theme.BORDER_STRONG},
                        ),
                    ),
                    wrap="wrap",
                    spacing="3",
                    margin_bottom="16px",
                ),
                rx.fragment(),
            ),
            rx.text(
                "saved ",
                c.created_at,
                font_family=theme.MONO,
                font_size=theme.TEXT_LABEL,
                color=theme.INK_FAINT,
                margin_bottom="16px",
            ),
            _group_strip(),
            _related_rail(),
            # lifecycle actions
            rx.hstack(
                _action("pencil", "Edit", BoardState.inspect_edit),
                rx.cond(
                    BoardState.view == "active",
                    _action("archive", "Archive", BoardState.inspect_archive),
                    _action("archive-restore", "Restore", BoardState.inspect_restore),
                ),
                _action("trash-2", "Delete", BoardState.inspect_delete),
                spacing="2",
                wrap="wrap",
                padding_top="14px",
                border_top=f"1px solid {theme.BORDER}",
            ),
            class_name="mm-inspector",
            style={
                "fontFamily": theme.MONO,
                "background": theme.SURFACE,
                "color": theme.INK,
                "borderRadius": theme.RADIUS,
                "border": f"1px solid {theme.BORDER}",
                "width": "92%",
                "maxWidth": "860px",
                "maxHeight": "92vh",
                "overflowY": "auto",
                "padding": "22px",
                "boxShadow": "0 24px 70px rgba(20,20,15,0.22)",
            },
        ),
        open=BoardState.inspect_open,
        on_open_change=BoardState.set_inspect_open,
    )
