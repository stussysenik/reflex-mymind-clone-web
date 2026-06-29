"""Design tokens and per-type card metadata.

A small, central palette so components stay dumb. Aesthetic: warm off-white
canvas, soft cards, restrained colour used only to distinguish the nine types —
mirroring mymind's calm, paper-like feel.
"""

# Canvas / surface
BG = "#f4f1ea"
SURFACE = "#fffefb"
SURFACE_ALT = "#faf8f2"
BORDER = "#e7e2d6"
BORDER_STRONG = "#d8d2c2"

# Ink
INK = "#2b2b27"
INK_SOFT = "#6b6658"
INK_FAINT = "#9a9486"

# Accent (mymind warm yellow)
ACCENT = "#f0c000"
ACCENT_SOFT = "#fbeeb0"

SHADOW = "0 1px 2px rgba(43,43,39,0.04), 0 6px 20px rgba(43,43,39,0.06)"
SHADOW_HOVER = "0 2px 6px rgba(43,43,39,0.08), 0 14px 36px rgba(43,43,39,0.12)"

RADIUS = "16px"
RADIUS_SM = "10px"

FONT = (
    '-apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Roboto, '
    '"Helvetica Neue", Arial, sans-serif'
)

# type -> (lucide icon, accent colour, human label)
TYPE_META: dict[str, dict[str, str]] = {
    "article": {"icon": "newspaper", "color": "#3b82f6", "label": "Article"},
    "image": {"icon": "image", "color": "#ec4899", "label": "Image"},
    "note": {"icon": "sticky-note", "color": "#eab308", "label": "Note"},
    "product": {"icon": "shopping-bag", "color": "#10b981", "label": "Product"},
    "book": {"icon": "book", "color": "#8b5cf6", "label": "Book"},
    "video": {"icon": "video", "color": "#ef4444", "label": "Video"},
    "social": {"icon": "at-sign", "color": "#06b6d4", "label": "Social"},
    "movie": {"icon": "clapperboard", "color": "#f97316", "label": "Movie"},
    "audio": {"icon": "music", "color": "#a855f7", "label": "Audio"},
}

DEFAULT_META = {"icon": "file", "color": INK_SOFT, "label": "Item"}
