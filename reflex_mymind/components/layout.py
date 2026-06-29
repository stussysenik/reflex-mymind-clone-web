"""Page shell: nav, centred content container, command palette, ⌘K keybinding."""

from __future__ import annotations

import reflex as rx

from .. import theme
from .command_bar import command_palette
from .nav import nav

# Global ⌘K / Ctrl+K → click the nav search button (no backend round-trip needed).
_HOTKEY = """
document.addEventListener('keydown', function(e) {
  if ((e.metaKey || e.ctrlKey) && e.key && e.key.toLowerCase() === 'k') {
    e.preventDefault();
    var b = document.getElementById('mm-search-btn');
    if (b) b.click();
  }
});
"""


def shell(*content: rx.Component) -> rx.Component:
    return rx.box(
        rx.script(_HOTKEY),
        nav(),
        rx.box(
            *content,
            width="100%",
            max_width="1280px",
            margin="0 auto",
            padding="28px 24px 96px",
        ),
        command_palette(),
        background=theme.BG,
        min_height="100vh",
        width="100%",
        font_family=theme.FONT,
        color=theme.INK,
    )
