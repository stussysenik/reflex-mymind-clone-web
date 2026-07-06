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
        rx.text(value, font_size=theme.TEXT_XL, font_weight=theme.WEIGHT_BOLD, color=theme.INK),
        rx.text(
            label,
            font_size=theme.TEXT_META,
            color=theme.INK_FAINT,
            text_transform="uppercase",
            letter_spacing="0.05em",
        ),
        spacing="0",
        align="center",
    )


def _edges() -> rx.Component:
    # Manual links read as solid hairlines; semantic (KNN-materialized) links are
    # dashed and faint so meaning-based connections stay legible but recede. Stroke
    # width tracks edge weight (similarity / strength).
    return rx.foreach(
        GraphState.edge_x1,
        lambda x1, i: rx.el.svg.line(
            x1=x1,
            y1=GraphState.edge_y1[i],
            x2=GraphState.edge_x2[i],
            y2=GraphState.edge_y2[i],
            stroke=theme.BORDER_STRONG,
            custom_attrs={
                "strokeWidth": 0.75 + GraphState.edge_weight[i] * 1.75,
                "strokeDasharray": rx.cond(GraphState.edge_kind[i] == "semantic", "4 3", "none"),
                "strokeOpacity": rx.cond(GraphState.edge_kind[i] == "semantic", 0.4, 0.85),
            },
        ),
    )


def _legend() -> rx.Component:
    def row(dash: str, label: str) -> rx.Component:
        return rx.hstack(
            rx.el.svg(
                rx.el.svg.line(
                    x1="0",
                    y1="5",
                    x2="22",
                    y2="5",
                    stroke=theme.BORDER_STRONG,
                    custom_attrs={"strokeWidth": "1.5", "strokeDasharray": dash},
                ),
                width="22",
                height="10",
            ),
            rx.text(label, font_family=theme.MONO, font_size=theme.TEXT_META, color=theme.INK_SOFT),
            spacing="2",
            align="center",
        )

    return rx.vstack(
        row("none", "manual"),
        row("4 3", "semantic"),
        spacing="1",
        position="absolute",
        bottom="16px",
        left="16px",
        background=theme.SURFACE,
        border=f"1px solid {theme.BORDER}",
        border_radius=theme.RADIUS_SM,
        padding="8px 12px",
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
            custom_attrs={"strokeWidth": "2.5"},
            style={"cursor": "pointer", "transition": "r 0.15s"},
            on_mouse_enter=GraphState.select_node(GraphState.node_titles[i]),
        ),
    )


CAMERA_SCRIPT = r"""
(function() {
  var svg = null;
  var isPanning = false;
  var startX, startY;
  var viewX = 0, viewY = 0, viewW = 900, viewH = 600;

  function init() {
    svg = document.getElementById('mm-graph-svg');
    if (!svg) return;
    
    var vb = svg.getAttribute('viewBox');
    if (vb) {
      var parts = vb.split(/\s+/).map(Number);
      if (parts.length === 4 && !parts.some(isNaN)) {
        viewX = parts[0];
        viewY = parts[1];
        viewW = parts[2];
        viewH = parts[3];
      }
    }

    svg.addEventListener('mousedown', onMouseDown);
    svg.addEventListener('wheel', onWheel, { passive: false });
    svg.addEventListener('dblclick', onDblClick);
    
    var btn = document.getElementById('mm-graph-reset');
    if (btn) {
      btn.addEventListener('click', resetView);
    }
  }

  function resetView() {
    if (!svg) return;
    viewX = 0;
    viewY = 0;
    viewW = 900;
    viewH = 600;
    svg.setAttribute('viewBox', '0 0 900 600');
  }

  function onMouseDown(e) {
    if (e.button !== 0) return;
    if (e.target.tagName.toLowerCase() === 'circle') return;
    isPanning = true;
    startX = e.clientX;
    startY = e.clientY;
    svg.style.cursor = 'grabbing';
    window.addEventListener('mousemove', onMouseMove);
    window.addEventListener('mouseup', onMouseUp);
  }

  function onMouseMove(e) {
    if (!isPanning || !svg) return;
    var dx = e.clientX - startX;
    var dy = e.clientY - startY;
    var rect = svg.getBoundingClientRect();
    var vDx = dx * (viewW / rect.width);
    var vDy = dy * (viewH / rect.height);
    
    viewX -= vDx;
    viewY -= vDy;
    svg.setAttribute('viewBox', viewX + ' ' + viewY + ' ' + viewW + ' ' + viewH);
    
    startX = e.clientX;
    startY = e.clientY;
  }

  function onMouseUp() {
    isPanning = false;
    if (svg) svg.style.cursor = 'grab';
    window.removeEventListener('mousemove', onMouseMove);
    window.removeEventListener('mouseup', onMouseUp);
  }

  function onWheel(e) {
    if (!svg) return;
    e.preventDefault();
    var rect = svg.getBoundingClientRect();
    var mouseX = e.clientX - rect.left;
    var mouseY = e.clientY - rect.top;
    
    var svgX = viewX + mouseX * (viewW / rect.width);
    var svgY = viewY + mouseY * (viewH / rect.height);
    
    var zoomFactor = e.deltaY < 0 ? 0.9 : 1.1;
    var nextW = viewW * zoomFactor;
    
    if (nextW < 150) nextW = 150;
    if (nextW > 3000) nextW = 3000;
    var nextH = nextW * (600 / 900);
    
    viewX = svgX - mouseX * (nextW / rect.width);
    viewY = svgY - mouseY * (nextH / rect.height);
    viewW = nextW;
    viewH = nextH;
    
    svg.setAttribute('viewBox', viewX + ' ' + viewY + ' ' + viewW + ' ' + viewH);
  }

  function onDblClick(e) {
    if (e.target.tagName.toLowerCase() === 'circle') return;
    resetView();
  }

  setInterval(function() {
    var currentSvg = document.getElementById('mm-graph-svg');
    if (currentSvg && currentSvg !== svg) {
      init();
    }
  }, 1000);
})();
"""


# Client-side 3D renderer: reads the Fibonacci-sphere JSON from #mm-graph-data,
# projects with perspective + depth cues, drag = orbit, idle = slow auto-spin.
# All motion is client-side — zero server round-trips per frame.
_3D_SCRIPT = r"""
(function() {
  var state = { data: null, raw: '', yaw: 0, pitch: -0.35, drag: null, spin: true };

  function project(svg) {
    var d = state.data;
    if (!d) return;
    var W = 900, H = 600, R = 235, F = 3.2;
    var cy = Math.cos(state.yaw), sy = Math.sin(state.yaw);
    var cp = Math.cos(state.pitch), sp = Math.sin(state.pitch);
    var pts = d.nodes.map(function(n) {
      var x = n.x * cy + n.z * sy;
      var z1 = -n.x * sy + n.z * cy;
      var y = n.y * cp - z1 * sp;
      var z = n.y * sp + z1 * cp;
      var s = F / (F + z);
      return { sx: W/2 + x * R * s, sy: H/2 + y * R * s, s: s, n: n };
    });
    var parts = [];
    d.edges.forEach(function(e) {
      var a = pts[e[0]], b = pts[e[1]];
      if (!a || !b) return;
      var o = (0.08 + 0.3 * ((a.s + b.s) / 2 - 0.76)).toFixed(3);
      parts.push('<line x1="' + a.sx.toFixed(1) + '" y1="' + a.sy.toFixed(1) +
        '" x2="' + b.sx.toFixed(1) + '" y2="' + b.sy.toFixed(1) +
        '" stroke="#8a877e" stroke-width="1" opacity="' + o + '"/>');
    });
    pts.slice().sort(function(a, b) { return a.s - b.s; })  // far first, near on top
      .forEach(function(p) {
        var t = p.n.t.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
        parts.push('<circle cx="' + p.sx.toFixed(1) + '" cy="' + p.sy.toFixed(1) +
          '" r="' + (p.n.r * p.s).toFixed(1) + '" fill="' + p.n.c +
          '" opacity="' + (0.25 + 0.75 * Math.max(0, Math.min(1, (p.s - 0.72) * 3))).toFixed(3) +
          '" stroke="#fdfdfc" stroke-width="1.5"><title>' + t + '</title></circle>');
      });
    svg.innerHTML = parts.join('');
  }

  function tick() {
    var svg = document.getElementById('mm-graph-3d');
    if (svg) {
      var dataEl = document.getElementById('mm-graph-data');
      var raw = dataEl ? dataEl.textContent : '';
      if (raw && raw !== state.raw) {
        state.raw = raw;
        try { state.data = JSON.parse(raw); } catch (e) { state.data = null; }
        bind(svg);
      }
      if (state.spin && !state.drag) state.yaw += 0.0035;
      project(svg);
    }
    requestAnimationFrame(tick);
  }

  function bind(svg) {
    if (svg.__mmBound) return;
    svg.__mmBound = true;
    svg.addEventListener('pointerdown', function(e) {
      state.drag = { x: e.clientX, y: e.clientY };
      state.spin = false;
      svg.style.cursor = 'grabbing';
    });
    window.addEventListener('pointermove', function(e) {
      if (!state.drag) return;
      state.yaw += (e.clientX - state.drag.x) * 0.006;
      state.pitch = Math.max(-1.4, Math.min(1.4, state.pitch + (e.clientY - state.drag.y) * 0.006));
      state.drag = { x: e.clientX, y: e.clientY };
    });
    window.addEventListener('pointerup', function() {
      state.drag = null;
      svg.style.cursor = 'grab';
    });
    svg.addEventListener('dblclick', function() { state.spin = !state.spin; });
  }

  requestAnimationFrame(tick);
})();
"""


def _dim_toggle() -> rx.Component:
    def btn(dim: str, label: str) -> rx.Component:
        active = GraphState.dimension == dim
        return rx.button(
            label,
            on_click=GraphState.set_dimension(dim),
            background=rx.cond(active, theme.INK, "transparent"),
            color=rx.cond(active, theme.SURFACE, theme.INK_SOFT),
            border_radius=theme.RADIUS_SM,
            font_family=theme.MONO,
            font_size=theme.TEXT_META,
            padding="0 12px",
            height="30px",
            cursor="pointer",
        )

    return rx.hstack(
        btn("2d", "2D"),
        btn("3d", "3D"),
        spacing="1",
        padding="2px",
        border=f"1px solid {theme.BORDER}",
        border_radius=theme.RADIUS_SM,
    )


def graph_page() -> rx.Component:
    canvas3d = rx.box(
        rx.el.div(
            GraphState.graph3d_json,
            id="mm-graph-data",
            display="none",
        ),
        rx.el.svg(
            id="mm-graph-3d",
            width="100%",
            height="600",
            view_box=f"0 0 {GRAPH_W} {GRAPH_H}",
            custom_attrs={"preserveAspectRatio": "xMidYMid meet"},
            style={"cursor": "grab", "userSelect": "none", "touchAction": "none"},
        ),
        rx.text(
            "drag to orbit · double-click to pause the spin",
            position="absolute",
            bottom="14px",
            left="16px",
            font_family=theme.MONO,
            font_size=theme.TEXT_META,
            color=theme.INK_FAINT,
        ),
        position="relative",
        background=theme.SURFACE,
        border=f"1px solid {theme.BORDER}",
        border_radius=theme.RADIUS,
        box_shadow=theme.SHADOW,
        width="100%",
        overflow="hidden",
    )

    canvas = rx.box(
        rx.el.svg(
            _edges(),
            _nodes(),
            id="mm-graph-svg",
            width="100%",
            height="600",
            view_box=f"0 0 {GRAPH_W} {GRAPH_H}",
            custom_attrs={"preserveAspectRatio": "xMidYMid meet"},
            style={"cursor": "grab", "userSelect": "none"},
        ),
        _legend(),
        rx.cond(
            GraphState.selected_title != "",
            rx.box(
                rx.text(
                    GraphState.selected_title,
                    font_size=theme.TEXT_SM,
                    font_weight=theme.WEIGHT_SEMI,
                    color=theme.INK,
                ),
                position="absolute",
                top="16px",
                left="16px",
                background=theme.SURFACE,
                border=f"1px solid {theme.BORDER}",
                border_radius=theme.RADIUS,
                padding="8px 14px",
                box_shadow=theme.SHADOW,
                max_width="60%",
            ),
            rx.fragment(),
        ),
        rx.button(
            rx.icon("maximize-2", size=14),
            id="mm-graph-reset",
            position="absolute",
            bottom="16px",
            right="16px",
            background=theme.SURFACE,
            border=f"1px solid {theme.BORDER}",
            border_radius=theme.RADIUS_SM,
            padding="6px 10px",
            cursor="pointer",
            color=theme.INK_SOFT,
            _hover={"color": theme.INK, "border_color": theme.BORDER_STRONG},
        ),
        position="relative",
        background=theme.SURFACE,
        border=f"1px solid {theme.BORDER}",
        border_radius=theme.RADIUS,
        box_shadow=theme.SHADOW,
        width="100%",
        overflow="hidden",
    )

    return rx.fragment(
        rx.script(CAMERA_SCRIPT),
        rx.script(_3D_SCRIPT),
        shell(
            rx.hstack(
                rx.vstack(
                    rx.text(
                        "Knowledge graph",
                        font_size=theme.TEXT_XL,
                        font_weight=theme.WEIGHT_BOLD,
                        color=theme.INK,
                    ),
                    rx.text(
                        "How everything in your mind connects.",
                        font_size=theme.TEXT_SM,
                        color=theme.INK_SOFT,
                    ),
                    spacing="0",
                    align="start",
                ),
                rx.spacer(),
                rx.hstack(
                    _dim_toggle(),
                    _stat(GraphState.total_cards, "Cards"),
                    _stat(GraphState.total_edges, "Links"),
                    spacing="6",
                    align="center",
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
                    rx.cond(GraphState.dimension == "2d", canvas, canvas3d),
                    empty_state(
                        "share-2",
                        "No graph yet",
                        "Save a few cards and connections will appear here.",
                    ),
                ),
            ),
        ),
    )
