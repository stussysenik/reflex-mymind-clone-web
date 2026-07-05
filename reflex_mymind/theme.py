"""Design tokens and per-type card metadata.

Aesthetic: iA-Writer-style minimalism — ink on paper, a monospace-forward type
system, hairline rules, and no accent colour. Type is conveyed by an uppercase
monospace label, not by colour. A small, central palette keeps components dumb.
"""

# Canvas / surface — near-monochrome paper
BG = "#fbfbf9"
SURFACE = "#ffffff"
SURFACE_ALT = "#f3f3f0"
BORDER = "#e6e6e1"
BORDER_STRONG = "#d2d2cb"

# Ink — the whole hierarchy lives here
INK = "#1a1a17"
INK_SOFT = "#6e6e68"
INK_FAINT = "#a3a39c"

# The one non-ink signal: a muted, paper-appropriate red for errors only.
DANGER = "#a4443b"

# "Accent" collapses to ink — the system is monochrome on purpose.
ACCENT = "#1a1a17"
ACCENT_SOFT = "#ececE8"

# Flat by default; the faintest lift on hover only.
SHADOW = "none"
SHADOW_HOVER = "0 2px 14px rgba(20,20,15,0.06)"

# Hairline, near-square corners — the iA-Writer signature. No pills.
RADIUS = "4px"
RADIUS_SM = "3px"

# --- Type scale -----------------------------------------------------------
# A restrained mono scale: six steps, tuned quiet at the small end (labels and
# meta cluster) and opening up at the display end. Components reference these
# tokens only — never a raw px value — so hierarchy stays consistent everywhere.
TEXT_LABEL = "10px"  # uppercase mono micro-labels (type tag, "enriching")
TEXT_META = "12px"  # tags, urls, keyboard hints, secondary meta
TEXT_SM = "13px"  # card content, small body
TEXT_BODY = "15px"  # titles, inputs, primary body
TEXT_LG = "18px"  # subsection headings, the brand mark
TEXT_XL = "22px"  # page titles, headline stats

# Weights — one soft, one medium, two for emphasis.
WEIGHT_NORMAL = "400"
WEIGHT_MEDIUM = "500"
WEIGHT_SEMI = "600"
WEIGHT_BOLD = "700"

# Monospace-forward — uses bundled iA Writer Mono if present, else the system
# monospace stack (which already reads as the iA aesthetic). No hard dependency.
FONT = (
    '"iA Writer Mono", "iA Writer MonoV", ui-monospace, "SF Mono", '
    '"SFMono-Regular", Menlo, "Cascadia Mono", "Roboto Mono", monospace'
)
MONO = FONT

# Uppercase mono micro-label — reused verbatim across cards, nav, and inspector.
LABEL_STYLE: dict[str, str] = {
    "font_family": MONO,
    "font_size": TEXT_LABEL,
    "font_weight": WEIGHT_SEMI,
    "letter_spacing": "0.12em",
    "text_transform": "uppercase",
}

# The nine card types the API enumerates, in a stable display order — drives the
# type-filter chips in the board toolbar. Lives here (display layer) so the view
# never has to reach into the api client for it.
CARD_TYPES = (
    "article",
    "image",
    "note",
    "product",
    "book",
    "video",
    "social",
    "movie",
    "audio",
)

# type -> (lucide icon, colour, human label). Colour is retained only for the
# knowledge-graph view; card chrome is monochrome and uses the label alone.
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
    "website": {"icon": "globe", "color": "#64748b", "label": "Website"},
}

DEFAULT_META = {"icon": "file", "color": INK_SOFT, "label": "Item"}
