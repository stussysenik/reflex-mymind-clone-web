"""Small shared building blocks: type-aware icon/colour resolved from a runtime Var."""

from __future__ import annotations

import reflex as rx

from .. import theme


def label_for(type_str: str) -> str:
    """Pure resolver behind :func:`type_label`: a known type maps to its label; an
    unknown type falls back to the raw string — a usable neutral label that never
    raises or renders blank. Shares ``theme.TYPE_META`` with the reactive helper, so
    the known set cannot drift between them."""
    meta = theme.TYPE_META.get(type_str)
    return meta["label"] if meta else type_str


def meta_for(type_str: str) -> dict[str, str]:
    """Pure resolver behind :func:`type_color`/:func:`type_icon`: a known type maps to
    its meta; an unknown type falls back to ``theme.DEFAULT_META``."""
    return theme.TYPE_META.get(type_str, theme.DEFAULT_META)


def type_color(type_var) -> rx.Var:
    """Accent colour for a (possibly dynamic) card type."""
    return rx.match(
        type_var,
        *[(k, v["color"]) for k, v in theme.TYPE_META.items()],
        theme.DEFAULT_META["color"],
    )


def type_label(type_var) -> rx.Var:
    """Human label for a card type; unknown types fall back to the raw string
    (rendered uppercase by the card), so real data like ``website`` never breaks."""
    return rx.match(
        type_var,
        *[(k, v["label"]) for k, v in theme.TYPE_META.items()],
        type_var,
    )


def type_icon(type_var, **props) -> rx.Component:
    """An ``rx.icon`` chosen by card type (returns the component, not a tag string)."""
    return rx.match(
        type_var,
        *[(k, rx.icon(v["icon"], **props)) for k, v in theme.TYPE_META.items()],
        rx.icon(theme.DEFAULT_META["icon"], **props),
    )


def icon_button(
    icon: str, on_click, label: str, color: str = theme.INK_SOFT, **props
) -> rx.Component:
    return rx.box(
        rx.icon(icon, size=15),
        on_click=on_click,
        title=label,
        aria_label=label,
        role="button",
        cursor="pointer",
        color=color,
        padding="7px",
        border_radius=theme.RADIUS,
        display="flex",
        transition="background 0.15s, color 0.15s",
        _hover={"background": theme.SURFACE_ALT, "color": theme.INK},
        **props,
    )
