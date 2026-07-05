"""The whiteboard — arrange your mind spatially (Milanote-style, iA monochrome).

Dragging is pure client-side (no round-trip per frame); the drop writes an
``id|x|y`` payload into a hidden input, whose change event commits one PATCH.
"""

from __future__ import annotations

import reflex as rx

from .. import theme
from ..components.layout import shell
from ..components.masonry import empty_state
from ..state.canvas import CanvasState

_DRAG_SCRIPT = """
(function() {
  var drag = null;
  function down(e) {
    var el = e.target.closest('[data-canvas-id]');
    if (!el || e.button !== 0) return;
    e.preventDefault();
    drag = { el: el, dx: e.clientX - el.offsetLeft, dy: e.clientY - el.offsetTop };
    el.style.zIndex = '1000';
  }
  function move(e) {
    if (!drag) return;
    drag.el.style.left = Math.max(0, e.clientX - drag.dx) + 'px';
    drag.el.style.top = Math.max(0, e.clientY - drag.dy) + 'px';
  }
  function up() {
    if (!drag) return;
    var el = drag.el;
    el.style.zIndex = '';
    drag = null;
    var input = document.getElementById('mm-canvas-pos');
    if (!input) return;
    var payload = el.getAttribute('data-canvas-id') + '|' + parseInt(el.style.left || 0) + '|' + parseInt(el.style.top || 0);
    var set = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
    set.call(input, payload);
    input.dispatchEvent(new Event('input', { bubbles: true }));
  }
  document.addEventListener('pointerdown', down);
  document.addEventListener('pointermove', move);
  document.addEventListener('pointerup', up);
})();
"""


def _tile(p) -> rx.Component:
    return rx.box(
        rx.cond(
            p.image_url != "",
            rx.image(
                src=p.image_url,
                width="100%",
                border_radius=f"{theme.RADIUS_SM} {theme.RADIUS_SM} 0 0",
                custom_attrs={"draggable": "false"},
                pointer_events="none",
            ),
            rx.fragment(),
        ),
        rx.box(
            rx.text(
                p.title,
                font_size=theme.TEXT_SM,
                font_weight=theme.WEIGHT_SEMI,
                color=theme.INK,
                line_height="1.4",
                style={
                    "display": "-webkit-box",
                    "WebkitLineClamp": "3",
                    "WebkitBoxOrient": "vertical",
                    "overflow": "hidden",
                },
            ),
            rx.cond(
                p.domain != "",
                rx.text(
                    p.domain,
                    font_family=theme.MONO,
                    font_size=theme.TEXT_META,
                    color=theme.INK_FAINT,
                    margin_top="4px",
                ),
                rx.fragment(),
            ),
            padding="10px 12px",
        ),
        custom_attrs={"data-canvas-id": p.id},
        position="absolute",
        left=f"{p.x}px",
        top=f"{p.y}px",
        width="220px",
        background=theme.SURFACE,
        border=f"1px solid {theme.BORDER}",
        border_radius=theme.RADIUS_SM,
        box_shadow=theme.SHADOW,
        cursor="grab",
        user_select="none",
        _hover={"border_color": theme.BORDER_STRONG, "box_shadow": theme.SHADOW_HOVER},
    )


def canvas_page() -> rx.Component:
    surface = rx.box(
        rx.box(
            rx.foreach(CanvasState.placed, _tile),
            id="mm-canvas",
            position="relative",
            width="2400px",
            height="1600px",
            background=(
                f"radial-gradient(circle, {theme.BORDER} 1px, transparent 1px) 0 0 / 24px 24px"
            ),
        ),
        width="100%",
        height="72vh",
        overflow="auto",
        background=theme.SURFACE,
        border=f"1px solid {theme.BORDER}",
        border_radius=theme.RADIUS,
        box_shadow=theme.SHADOW,
    )

    return rx.fragment(
        rx.script(_DRAG_SCRIPT),
        shell(
            rx.hstack(
                rx.vstack(
                    rx.text(
                        "Canvas",
                        font_size=theme.TEXT_XL,
                        font_weight=theme.WEIGHT_BOLD,
                        color=theme.INK,
                    ),
                    rx.text(
                        "Arrange your mind. Drag cards; the layout is saved.",
                        font_size=theme.TEXT_SM,
                        color=theme.INK_SOFT,
                    ),
                    spacing="0",
                    align="start",
                ),
                width="100%",
                margin_bottom="20px",
            ),
            # hidden drop-commit channel for the drag script (plain uncontrolled
            # input — the Radix/debounce wrapper swallows synthetic input events)
            rx.el.input(
                on_change=CanvasState.commit_drop,
                id="mm-canvas-pos",
                type="text",
                style={"display": "none"},
            ),
            rx.cond(
                CanvasState.loading,
                rx.center(
                    rx.icon("loader", size=26, color=theme.INK_FAINT, class_name="mm-spin"),
                    padding_y="80px",
                    width="100%",
                ),
                rx.cond(
                    CanvasState.placed.length() > 0,
                    surface,
                    empty_state("frame", "Nothing to arrange yet", "Save a few cards first."),
                ),
            ),
        ),
    )
