"""The board card — render one :class:`Card`, monochrome and clickable.

The card body opens the media inspector on click; inline actions and tag filters
stop propagation so they never trigger the inspector.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import reflex as rx

from .. import theme
from ..state import BoardState
from .atoms import icon_button, type_label

if TYPE_CHECKING:
    # Type-only reference to the data model — erased at runtime, so the view keeps
    # zero runtime dependency on the api layer (annotations are strings here).
    from ..api import Card


def _stack_badge(card: Card) -> rx.Component:
    """×N indicator on a card that folds a duplicate group (design D2)."""
    return rx.cond(
        card.dupe_count > 1,
        rx.hstack(
            rx.icon("layers", size=11, color=theme.INK_FAINT),
            rx.text("×", card.dupe_count, font_family=theme.MONO, font_size=theme.TEXT_META),
            spacing="1",
            align="center",
            position="absolute",
            top="8px",
            left="8px",
            z_index="2",
            color=theme.INK_SOFT,
            background=theme.SURFACE,
            border=f"1px solid {theme.BORDER}",
            border_radius=theme.RADIUS_SM,
            padding="2px 6px",
            title=f"{card.dupe_count} copies folded",
        ),
        rx.fragment(),
    )


def _status_chip(card: Card) -> rx.Component:
    return rx.cond(
        card.is_pending,
        rx.hstack(
            rx.icon("loader", size=11, class_name="mm-spin"),
            rx.text("enriching", style=theme.LABEL_STYLE),
            spacing="1",
            align="center",
            color=theme.INK_FAINT,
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
                    t,
                    on_click=BoardState.filter_by_tag(t).stop_propagation,
                    font_family=theme.MONO,
                    font_size=theme.TEXT_META,
                    color=theme.INK_FAINT,
                    cursor="pointer",
                    white_space="nowrap",
                    _hover={"color": theme.INK},
                    _before={"content": '"#"', "color": theme.BORDER_STRONG},
                ),
            ),
            wrap="wrap",
            spacing="3",
            margin_top="12px",
            class_name="mm-reveal",
        ),
        rx.fragment(),
    )


def _actions(card: Card) -> rx.Component:
    return rx.hstack(
        icon_button("pencil", BoardState.start_edit(card.id).stop_propagation, "Edit"),
        rx.cond(
            BoardState.view == "active",
            icon_button("archive", BoardState.archive(card.id).stop_propagation, "Archive"),
            icon_button("archive-restore", BoardState.restore(card.id).stop_propagation, "Restore"),
        ),
        icon_button("trash-2", BoardState.delete(card.id).stop_propagation, "Delete"),
        class_name="mm-actions",
        spacing="0",
        position="absolute",
        top="8px",
        right="8px",
        background=theme.SURFACE,
        border=f"1px solid {theme.BORDER}",
        border_radius=theme.RADIUS_SM,
        padding="2px",
        opacity="0",
        transition="opacity 0.16s ease",
    )


def _edit_form(card: Card) -> rx.Component:
    field = {
        "background": theme.SURFACE_ALT,
        "border": f"1px solid {theme.BORDER}",
        "border_radius": theme.RADIUS_SM,
        "padding": "8px 10px",
        "font_family": theme.MONO,
        "font_size": theme.TEXT_SM,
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
        rx.cond(
            card.image_url != "",
            rx.image(
                src=card.image_url,
                width="calc(100% + 32px)",
                margin="-16px -16px 12px -16px",
                border_top_left_radius="inherit",
                border_top_right_radius="inherit",
                border_bottom_left_radius="0px",
                border_bottom_right_radius="0px",
                loading="lazy",
                # `mm-skeleton` shimmers behind the image until it paints; a known
                # aspect-ratio reserves the space so the masonry never reflows on load.
                class_name="mm-reveal mm-skeleton",
                style={
                    "objectFit": "cover",
                    "display": "block",
                    "aspectRatio": rx.cond(card.image_aspect != "", card.image_aspect, "auto"),
                },
            ),
            rx.hstack(
                rx.text(type_label(card.type), style=theme.LABEL_STYLE, color=theme.INK_FAINT),
                rx.spacer(),
                _status_chip(card),
                align="center",
                width="100%",
                spacing="2",
                margin_bottom="10px",
            ),
        ),
        rx.cond(
            card.title != "",
            rx.text(
                card.title,
                font_size=theme.TEXT_BODY,
                font_weight=theme.WEIGHT_SEMI,
                color=theme.INK,
                line_height="1.45",
                margin_bottom="4px",
                class_name="mm-reveal",
            ),
            rx.fragment(),
        ),
        rx.cond(
            card.content != "",
            rx.text(
                card.content,
                font_size=theme.TEXT_SM,
                color=theme.INK_SOFT,
                line_height="1.6",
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
            rx.hstack(
                rx.cond(
                    card.favicon != "",
                    rx.image(
                        src=card.favicon,
                        width="12px",
                        height="12px",
                        style={"objectFit": "contain", "flexShrink": 0},
                    ),
                    rx.fragment(),
                ),
                rx.text(
                    card.domain,
                    font_family=theme.MONO,
                    font_size=theme.TEXT_META,
                    color=theme.INK_FAINT,
                    overflow="hidden",
                    text_overflow="ellipsis",
                    white_space="nowrap",
                ),
                align="center",
                spacing="2",
                margin_top="8px",
                class_name="mm-reveal",
            ),
            rx.fragment(),
        ),
        _tag_pills(card),
        # focus_card (not open_inspect) so the same card works on the board AND as a
        # search / related hit that isn't in the board's `cards` list.
        on_click=BoardState.focus_card(card),
        cursor="pointer",
    )


def card_view(card: Card) -> rx.Component:
    return rx.box(
        _stack_badge(card),
        rx.cond(BoardState.editing_id == card.id, _edit_form(card), _display(card)),
        _actions(card),
        class_name=rx.cond(
            card.id == BoardState.arrived_id,
            "mm-card mm-arrived",
            rx.cond(card.is_pending, "mm-card mm-pending", "mm-card"),
        ),
        position="relative",
        background=theme.SURFACE,
        border=f"1px solid {theme.BORDER}",
        border_radius=theme.RADIUS,
        padding="16px",
        overflow="hidden",
        margin_bottom="14px",
        style={"breakInside": "avoid", "WebkitColumnBreakInside": "avoid"},
        transition="border-color 0.16s ease, box-shadow 0.16s ease",
        _hover={"box_shadow": theme.SHADOW_HOVER, "border_color": theme.BORDER_STRONG},
    )
