"""Page shell: nav, centred content container, command palette, ⌘K keybinding."""

from __future__ import annotations

import reflex as rx

from .. import theme
from .command_bar import command_palette
from .nav import nav

# Global keys (no backend round-trip): ⌘K/Ctrl+K → open search; while the media
# inspector dialog is open, ←/→ step through cards via its hidden nav buttons.
# Also the broken-image net: React drops string `onerror` attributes, so failed
# card/tile/favicon images are hidden by one delegated capture-phase listener
# (error events don't bubble, but they DO capture).
_HOTKEY = """
document.addEventListener('error', function(e) {
  var t = e.target;
  if (t && t.tagName === 'IMG' && t.closest('.mm-card, [data-canvas-id], [role="dialog"]')) {
    t.style.display = 'none';
  }
}, true);
document.addEventListener('keydown', function(e) {
  if ((e.metaKey || e.ctrlKey) && e.key && e.key.toLowerCase() === 'k') {
    e.preventDefault();
    var b = document.getElementById('mm-search-btn');
    if (b) b.click();
    return;
  }
  if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
    if (!document.querySelector('[role="dialog"][data-state="open"]')) return;
    var nav = document.getElementById(e.key === 'ArrowLeft' ? 'mm-insp-prev' : 'mm-insp-next');
    if (nav) { e.preventDefault(); nav.click(); }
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
