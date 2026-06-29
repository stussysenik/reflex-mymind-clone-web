"""Small shared building blocks: type-aware icon/colour resolved from a runtime Var."""

from __future__ import annotations

import reflex as rx

from .. import theme


def type_color(type_var) -> rx.Var:
    """Accent colour for a (possibly dynamic) card type."""
    return rx.match(
        type_var,
        *[(k, v["color"]) for k, v in theme.TYPE_META.items()],
        theme.DEFAULT_META["color"],
    )


def type_label(type_var) -> rx.Var:
    return rx.match(
        type_var,
        *[(k, v["label"]) for k, v in theme.TYPE_META.items()],
        theme.DEFAULT_META["label"],
    )


def type_icon(type_var, **props) -> rx.Component:
    """An ``rx.icon`` chosen by card type (returns the component, not a tag string)."""
    return rx.match(
        type_var,
        *[(k, rx.icon(v["icon"], **props)) for k, v in theme.TYPE_META.items()],
        rx.icon(theme.DEFAULT_META["icon"], **props),
    )


def icon_button(icon: str, on_click, label: str, color: str = theme.INK_SOFT) -> rx.Component:
    return rx.box(
        rx.icon(icon, size=15),
        on_click=on_click,
        title=label,
        aria_label=label,
        role="button",
        cursor="pointer",
        color=color,
        padding="7px",
        border_radius="9px",
        display="flex",
        transition="background 0.15s, color 0.15s",
        _hover={"background": theme.SURFACE_ALT, "color": theme.INK},
    )
