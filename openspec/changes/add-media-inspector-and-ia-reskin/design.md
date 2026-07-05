## Context

The Reflex client (three layers: `api.py` stateless client, `state.py` side effects,
`components/` + `pages/` render) is feature-complete against `mymind-api` and already
renders the live board. Two gaps remain, both client-only: (1) there is no way to open a
card to inspect its media/content, and (2) the visual system is the warm mymind skin, not
the wanted iA Writer minimalism. The real corpus (3,130 cards for `itsmxzou@gmail.com`)
is the verification target; it also contains a `website` type the client's nine-type set
does not know about.

User-locked decisions for this change:
- **Frontend experience only** — backend/DB are done; consume the API unchanged.
- **Full iA Writer reskin** — monochrome ink-on-paper, mono/duo type, max restraint; no
  warm cream, no yellow accent, no per-type colour.
- **Unstyled component base** — build from raw HTML primitives + our own tokens; do not
  adopt an opinionated themed kit.
- **Verify against the real corpus** by signing in as the owning account.

## Goals / Non-Goals

**Goals:**
- A focused media/detail inspector reachable by clicking any card, anywhere it renders
  (board, search, graph), with full-resolution media, full content/metadata, in-place
  lifecycle actions, keyboard nav, and accessible dismiss.
- A coherent iA Writer monochrome design system expressed as tokens + CSS, applied across
  the existing components with no structural rewrite.
- Graceful rendering of unknown card types.

**Non-Goals:**
- No `mymind-api` changes; no new endpoints (the full card is already available).
- No image-upload pipeline; the inspector views the `image_url` the API already returns.
- No layout re-architecture — masonry stays CSS `column-count`; this is a re-theme + an
  additive overlay, not a rebuild.
- No new heavy dependencies or React/JS wrapping.

## Decisions

### D1: Inspector via Radix-backed `rx.dialog`, styled by our own CSS
Mount the inspector as an `rx.dialog.root` driven by `InspectState.open`, with the visual
chrome (backdrop, panel, media area, metadata column) authored in our CSS. **Why:** we get
focus-trap, scroll-lock, `Esc`-to-close, and ARIA roles for free — the exact reason to keep
*one* Radix primitive under the "unstyled base" rule — without hand-rolling a11y. The
content inside is raw `rx.el.*` + our tokens, so the look is fully ours. *Alternative:* a
hand-built `rx.el.div` overlay — rejected (re-implements focus-trap/scroll-lock badly).

### D2: Unstyled base = `rx.el.*` + own tokens; Radix reserved for a11y behaviour
Render surfaces from raw `rx.el.div/span/img/a/...` styled by the iA tokens. Reserve
Radix-backed `rx.dialog` (inspector, ⌘K palette) and `rx.popover` (only if a real menu
needs it) for components where focus management / dismissal behaviour must be correct.
**Why:** the user's "unstyled component library" steer — maximum control over the
monochrome, type-driven look, paying for Radix only where a11y behaviour is load-bearing.

### D3: iA Writer type system + monochrome palette as tokens
Self-host the open-source iA Writer fonts (Quattro for body/UI, Mono for code/labels,
Duo as the duospaced option) under `assets/fonts/` with an `@font-face` block and a
`ui-monospace, "SF Mono", Menlo, monospace` fallback. Palette collapses to a near-monochrome
ink-on-paper ramp (paper `#fcfcfa`/`#ffffff`, ink `#16150f`→soft greys, a single hairline
border tone); **no accent colour, no per-type colour**. Type *is* the hierarchy: size,
weight, and the monospace label carry meaning. **Why:** the locked full-reskin direction.
*Trade-off:* losing colour as a type cue — replaced by an uppercase monospace type label
(D4), which is more iA-faithful.

### D4: Type conveyed by a monospace label, not colour
Replace the coloured type badge/icon with a small uppercase monospace label (e.g.
`ARTICLE`, `IMAGE`, `SOCIAL`) and, at most, a hairline rule. `atoms.type_color()` is
retired from card chrome; `type_label()` stays. **Why:** monochrome system; keeps type
legible without colour. *Alternative:* keep icons in ink — acceptable, kept minimal/optional.

### D5: Unknown-type fallback (correctness, surfaced by real data)
The corpus has a `website` type outside the known nine. Card rendering and the type label
SHALL fall back to a neutral label (the raw type string, title-cased, or `LINK`) instead of
relying on a `match` default that silently mis-renders. **Why:** "display our data" must not
break on a real type the client never enumerated. Add `website` to the known set as well.

### D6: Image zoom = CSS fit↔actual toggle, no JS
In the inspector, the image renders `object-fit: contain` within the media area by default;
clicking it toggles to actual/zoomed (`max-width:none`, scrollable container). `InspectState.zoomed`
holds the boolean. **Why:** "click it out" with zero JS/measurement; pure CSS + one state var.

### D7: Inspector navigation reuses the current board list
`InspectState` holds `card_id` and derives prev/next from `BoardState.cards` (or the active
result list). `←`/`→` step through; `open(card_id)` sets the cursor. **Why:** "click it out"
into a browsable detail view without refetching — the list is already in state.

## Risks / Trade-offs

- **iA font hosting** → self-host the OFL webfonts under `assets/`; if a weight is missing,
  the `ui-monospace`/system fallback still reads as the intended minimalist mono — no hard
  dependency on a CDN.
- **Reskin scope creep** → constrain to `theme.py` tokens + `custom.css` + per-component
  class/style swaps; no layout/structure changes, no new pages. Masonry untouched.
- **Colour removal hurting type legibility** → mitigated by the monospace type label (D4);
  verify against the real mixed-type corpus in browser.
- **Inspector over the masonry** → Radix scroll-lock + a high `z-index` panel; verify the
  board doesn't shift and the dialog traps focus.
- **State coupling** → `InspectState` reads `BoardState.cards`; keep it read-only there and
  route mutations (edit/archive/delete) through the existing `BoardState` handlers so the
  board and inspector stay consistent (optimistic update already handles rollback).

## Migration Plan

Client-only. No data migration. A re-theme (visual) plus an additive overlay + state.
Rollback = revert the change; `mymind-api` and the data are untouched. Verified live as
`itsmxzou@gmail.com` against the running stack (SurrealDB `:8000`, API `:3001`).

## Open Questions

- Keep minimal ink **icons** alongside the monospace type label, or label-only? (Lean
  label-only for maximum iA restraint; revisit in browser.)
- Inspector layout on narrow viewports: media-over-meta stack vs. media-only with a meta
  drawer. (Default to a responsive stack; confirm on a phone-width pass.)
