"""Knowledge graph — deterministic Python layout drawn as native Reflex SVG (design D6)."""

from __future__ import annotations

import reflex as rx

from .. import theme
from ..components.atoms import type_color
from ..components.layout import shell
from ..components.masonry import empty_state
from ..state import GRAPH_H, GRAPH_W, GraphState


def _stat(value, label: str) -> rx.Component:
    return rx.vstack(
        rx.text(value, font_size="22px", font_weight="700", color=theme.INK),
        rx.text(
            label,
            font_size="12px",
            color=theme.INK_FAINT,
            text_transform="uppercase",
            letter_spacing="0.05em",
        ),
        spacing="0",
        align="center",
    )


def _edges() -> rx.Component:
    return rx.foreach(
        GraphState.edge_x1,
        lambda x1, i: rx.el.svg.line(
            x1=x1,
            y1=GraphState.edge_y1[i],
            x2=GraphState.edge_x2[i],
            y2=GraphState.edge_y2[i],
            stroke=theme.BORDER_STRONG,
            custom_attrs={"stroke-width": "1.5"},
        ),
    )


def _nodes() -> rx.Component:
    return rx.foreach(
        GraphState.node_ids,
        lambda nid, i: rx.el.svg.circle(
            cx=GraphState.node_x[i],
            cy=GraphState.node_y[i],
            r=GraphState.node_r[i],
            fill=type_color(GraphState.node_types[i]),
            stroke=theme.SURFACE,
            custom_attrs={"stroke-width": "2.5"},
            style={"cursor": "pointer", "transition": "r 0.15s"},
            on_mouse_enter=GraphState.select_node(GraphState.node_titles[i]),
        ),
    )


def graph_page() -> rx.Component:
    canvas = rx.box(
        rx.el.svg(
            _edges(),
            _nodes(),
            width="100%",
            height="600",
            view_box=f"0 0 {GRAPH_W} {GRAPH_H}",
            custom_attrs={"preserveAspectRatio": "xMidYMid meet"},
        ),
        rx.cond(
            GraphState.selected_title != "",
            rx.box(
                rx.text(
                    GraphState.selected_title, font_size="14px", font_weight="600", color=theme.INK
                ),
                position="absolute",
                top="16px",
                left="16px",
                background=theme.SURFACE,
                border=f"1px solid {theme.BORDER}",
                border_radius="10px",
                padding="8px 14px",
                box_shadow=theme.SHADOW,
                max_width="60%",
            ),
            rx.fragment(),
        ),
        position="relative",
        background=theme.SURFACE,
        border=f"1px solid {theme.BORDER}",
        border_radius=theme.RADIUS,
        box_shadow=theme.SHADOW,
        width="100%",
        overflow="hidden",
    )

    return shell(
        rx.hstack(
            rx.vstack(
                rx.text("Knowledge graph", font_size="22px", font_weight="700", color=theme.INK),
                rx.text(
                    "How everything in your mind connects.", font_size="14px", color=theme.INK_SOFT
                ),
                spacing="0",
                align="start",
            ),
            rx.spacer(),
            rx.hstack(
                _stat(GraphState.total_cards, "Cards"),
                _stat(GraphState.total_edges, "Links"),
                spacing="6",
            ),
            width="100%",
            align="center",
            margin_bottom="20px",
        ),
        rx.cond(
            GraphState.loading,
            rx.center(
                rx.icon("loader", size=26, color=theme.INK_FAINT, class_name="mm-spin"),
                padding_y="80px",
                width="100%",
            ),
            rx.cond(
                GraphState.total_cards > 0,
                canvas,
                empty_state(
                    "share-2", "No graph yet", "Save a few cards and connections will appear here."
                ),
            ),
        ),
    )
