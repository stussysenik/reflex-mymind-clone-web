"""The board card — render one :class:`Card`, with inline edit and hover actions."""

from __future__ import annotations

import reflex as rx

from .. import theme
from ..api import Card
from ..state import BoardState
from .atoms import icon_button, type_color, type_icon, type_label


def _status_chip(card: Card) -> rx.Component:
    return rx.cond(
        card.is_pending,
        rx.hstack(
            rx.icon("loader", size=12, class_name="mm-spin"),
            rx.text("enriching", font_size="11px"),
            spacing="1",
            align="center",
            color=theme.INK_FAINT,
            background=theme.SURFACE_ALT,
            padding="3px 8px",
            border_radius="999px",
        ),
        rx.fragment(),
    )


def _tag_pills(card: Card) -> rx.Component:
    return rx.cond(
        card.tags.length() > 0,
        rx.hstack(
            rx.foreach(
                card.tags,
                lambda t: rx.text(
                    "#" + t,
                    on_click=BoardState.filter_by_tag(t),
                    font_size="11px",
                    color=theme.INK_SOFT,
                    background=theme.SURFACE_ALT,
                    padding="2px 8px",
                    border_radius="999px",
                    cursor="pointer",
                    white_space="nowrap",
                    _hover={"color": theme.INK, "background": theme.ACCENT_SOFT},
                ),
            ),
            wrap="wrap",
            spacing="1",
            margin_top="10px",
        ),
        rx.fragment(),
    )


def _actions(card: Card) -> rx.Component:
    return rx.hstack(
        icon_button("pencil", BoardState.start_edit(card.id), "Edit"),
        rx.cond(
            BoardState.view == "active",
            icon_button("archive", BoardState.archive(card.id), "Archive"),
            icon_button("archive-restore", BoardState.restore(card.id), "Restore"),
        ),
        icon_button("trash-2", BoardState.delete(card.id), "Delete", color="#d05a5a"),
        class_name="mm-actions",
        spacing="1",
        position="absolute",
        top="10px",
        right="10px",
        background=theme.SURFACE,
        border=f"1px solid {theme.BORDER}",
        border_radius="11px",
        padding="2px",
        box_shadow=theme.SHADOW,
        opacity="0",
        transition="opacity 0.16s ease",
    )


def _edit_form(card: Card) -> rx.Component:
    field = {
        "background": theme.SURFACE_ALT,
        "border": f"1px solid {theme.BORDER}",
        "border_radius": "8px",
        "padding": "8px 10px",
        "font_size": "14px",
        "color": theme.INK,
        "width": "100%",
        "outline": "none",
    }
    return rx.vstack(
        rx.input(
            value=BoardState.edit_title,
            on_change=BoardState.set_edit_title,
            placeholder="Title",
            style=field,
        ),
        rx.text_area(
            value=BoardState.edit_content,
            on_change=BoardState.set_edit_content,
            placeholder="Note…",
            rows="3",
            style=field,
        ),
        rx.input(
            value=BoardState.edit_tags,
            on_change=BoardState.set_edit_tags,
            placeholder="tags, comma, separated",
            style=field,
        ),
        rx.hstack(
            rx.spacer(),
            rx.button(
                "Cancel",
                on_click=BoardState.cancel_edit,
                variant="ghost",
                color=theme.INK_SOFT,
                size="1",
            ),
            rx.button(
                "Save",
                on_click=BoardState.save_edit,
                background=theme.INK,
                color=theme.SURFACE,
                size="1",
            ),
            width="100%",
            spacing="2",
        ),
        spacing="2",
        width="100%",
    )


def _display(card: Card) -> rx.Component:
    return rx.box(
        rx.hstack(
            rx.box(
                type_icon(card.type, size=14, color=type_color(card.type)),
                background=rx.color_mode_cond("#fff", theme.SURFACE_ALT),
                border=f"1px solid {theme.BORDER}",
                border_radius="8px",
                padding="6px",
                display="flex",
            ),
            rx.text(
                type_label(card.type),
                font_size="11px",
                font_weight="600",
                letter_spacing="0.04em",
                text_transform="uppercase",
                color=theme.INK_FAINT,
            ),
            rx.spacer(),
            _status_chip(card),
            align="center",
            width="100%",
            spacing="2",
            margin_bottom="10px",
        ),
        rx.cond(
            card.image_url != "",
            rx.image(
                src=card.image_url,
                width="100%",
                border_radius=theme.RADIUS_SM,
                margin_bottom="10px",
                loading="lazy",
            ),
            rx.fragment(),
        ),
        rx.cond(
            card.title != "",
            rx.text(
                card.title,
                font_size="16px",
                font_weight="600",
                color=theme.INK,
                line_height="1.35",
                margin_bottom="4px",
            ),
            rx.fragment(),
        ),
        rx.cond(
            card.content != "",
            rx.text(
                card.content,
                font_size="14px",
                color=theme.INK_SOFT,
                line_height="1.5",
                style={
                    "display": "-webkit-box",
                    "WebkitLineClamp": "6",
                    "WebkitBoxOrient": "vertical",
                    "overflow": "hidden",
                },
            ),
            rx.fragment(),
        ),
        rx.cond(
            card.url != "",
            rx.link(
                rx.hstack(
                    rx.icon("link", size=12),
                    rx.text(card.url, font_size="12px", style={"wordBreak": "break-all"}),
                    spacing="1",
                    align="center",
                ),
                href=card.url,
                is_external=True,
                color=theme.INK_FAINT,
                margin_top="8px",
                _hover={"color": type_color(card.type)},
            ),
            rx.fragment(),
        ),
        _tag_pills(card),
    )


def card_view(card: Card) -> rx.Component:
    return rx.box(
        rx.cond(BoardState.editing_id == card.id, _edit_form(card), _display(card)),
        _actions(card),
        class_name="mm-card",
        position="relative",
        background=theme.SURFACE,
        border=f"1px solid {theme.BORDER}",
        border_radius=theme.RADIUS,
        padding="16px",
        margin_bottom="16px",
        box_shadow=theme.SHADOW,
        style={"breakInside": "avoid", "WebkitColumnBreakInside": "avoid"},
        transition="transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease",
        _hover={
            "transform": "translateY(-2px)",
            "box_shadow": theme.SHADOW_HOVER,
            "border_color": theme.BORDER_STRONG,
        },
    )
