## Why

The Reflex client renders cards but you cannot *open* one. Images appear inline on the
masonry tile only — there is no way to inspect full-resolution media, read the full
content, follow the source, or see metadata. And the current skin is the faithful warm
mymind look (cream `#f4f1ea`, yellow accent, colour-coded type badges), which is not the
minimalist, type-driven aesthetic we want.

The backend is done: `mymind-api` (Elysia + SurrealDB) is complete and live on
`http://localhost:3001` with **3,130 real cards** for `itsmxzou@gmail.com`, every card
`enrichment_status: done`. SurrealDB is not unresolved — it is the source of truth and is
working. There is no Temporal/queue change and no DSPy/Pydantic/LangChain work: extraction
already lives in the (TypeScript) API and is the right size. So the remaining work is
purely **client experience** against data that already exists.

## What Changes

- **Media inspector (new):** clicking any card opens a focused detail overlay showing the
  full media (image at full resolution, click to toggle fit↔actual size), full title and
  content, the source URL, tags, type, and timestamps — with the existing lifecycle
  actions (edit, archive, restore, delete) available in place. `Esc` / backdrop dismiss;
  `←`/`→` step through the current board list.
- **iA Writer reskin (modified `card-board`):** replace the warm-yellow theme with a
  monochrome, ink-on-paper system — iA-style mono/duo typography, hairline rules, no
  accent colour, generous whitespace; type is conveyed by a small uppercase monospace
  label, not colour. Cards become clickable surfaces that open the inspector.
- **Unstyled-primitives base:** build the views from raw `rx.el.*` HTML primitives styled
  entirely by our own iA design tokens (a headless/unstyled base), reserving the
  Radix-backed `rx.dialog`/`rx.popover` only where built-in focus-trap / scroll-lock /
  a11y behaviour is needed (the inspector and the ⌘K palette), with their default styling
  overridden.
- **Unknown-type resilience (modified `card-board`):** the real corpus contains a
  `website` type outside the original nine; the board SHALL render any unknown type
  gracefully instead of falling through a `match` default.

This is a client-only, non-breaking change. `mymind-api` is consumed as-is and is **not**
modified.

## Capabilities

### New Capabilities
- `media-inspect`: a card-detail / media inspector overlay with full-resolution media view,
  full metadata, in-place lifecycle actions, keyboard navigation, and accessible dismiss.

### Modified Capabilities
- `card-board`: re-themed to the iA Writer monochrome/type-driven system, cards made
  clickable to open the inspector, and unknown card types rendered gracefully.

## Impact

- **Code:** `theme.py` (token rewrite), `assets/custom.css` (iA type + monochrome system,
  inspector + zoom styles), new `components/inspector.py`, `components/card.py` (click
  target + monochrome restyle + unknown-type fallback), `components/atoms.py`
  (type label, drop colour), `state.py` (`InspectState`: open/close, current card,
  next/prev, zoom), `pages/board.py` (mount inspector). Graph/search reuse the inspector.
- **Dependencies:** none new. iA Writer webfonts (Quattro/Mono/Duo — open source, SIL OFL)
  self-hosted under `assets/fonts/`, with a `ui-monospace`/system fallback stack.
- **APIs consumed (unchanged):** `GET /v1/cards/{id}` already returns the full card; no new
  endpoint is required.
- **Verification:** live browser end-to-end as `itsmxzou@gmail.com` against the real
  corpus — board renders real cards → click opens the inspector → image zoom → lifecycle
  action reflects on the board.
