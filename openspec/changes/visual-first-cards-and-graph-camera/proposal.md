# Visual-First Cards + Graph Camera

## Why

The board reads text-first: a type label sits above the media, the raw URL string
runs under the title, and an image is just another row inside the padded card.
Are.na / Cosmos / mymind got the core interaction right — **the asset IS the
card**; chrome earns its place only where there is no asset. Meanwhile the
knowledge graph is a fixed 900×600 viewport: with a real corpus (~3k nodes)
there is no way to move through it — no zoom, no pan, no way to reach "all
perspectives" of the structure.

The companion change `cerebras-assured-enrichment` (mymind-api) makes
`image_url` mean *verified image* and adds `metadata.{domain, favicon,
site_name}`. This change is the client half: spend that assured metadata on a
media-first card anatomy and give the graph a real camera.

## What Changes

- **Media-first card (modified `card-board`):** verified media renders first and
  edge-to-edge (full-bleed to the card border, no padding frame); the body below
  keeps title → clamped content → **source row** (favicon + domain, replacing
  the raw URL string) → tags. The uppercase type label appears only on cards
  without media — visual cards carry zero chrome above the asset. A client-side
  `onerror` hides a media block whose image fails after verification
  (belt-and-braces, no server round-trip).
- **Source-identity contract (modified `api-client`):** the pydantic `Card`
  gains pure `domain`/`favicon` derivations — `metadata` first, URL-hostname
  fallback — so every view renders provenance the same way (unit-tested).
- **Graph camera (modified `knowledge-graph`):** wheel zoom centered on the
  cursor, drag panning, double-click reset, and a fit/reset control — a
  client-side SVG `viewBox` camera (page-shell script pattern; zero server
  round-trips per frame), inert on non-graph pages. The inspector source row
  adopts the same favicon + domain treatment.

- **Whiteboard canvas (new `canvas-board`, user-directed):** a `/canvas` page
  where recent cards are freely arrangeable tiles (Milanote-style). Dragging is
  client-side; the drop commits one PATCH persisting the position into
  `card.metadata.canvas`, so arrangements survive reloads and belong to the
  data. Requires `CardPatch` in mymind-api to accept `metadata` (companion
  change, additive).
- **3D graph mode (extends `knowledge-graph`, user-directed):** a 2D/3D toggle;
  3D is a deterministic Fibonacci-sphere layout serialized to JSON and
  rendered/rotated entirely client-side (drag to orbit, idle auto-spin,
  double-click toggles the spin) with perspective depth cues.

## Impact

- Affected specs: `card-board`, `api-client`, `knowledge-graph`
- Affected code: `reflex_mymind/api.py`, `components/card.py`,
  `components/inspector.py`, `components/layout.py`, `pages/graph.py`,
  `assets/custom.css`, `tests/unit/`
- Depends on: `cerebras-assured-enrichment` in `mymind-api` for the new
  `metadata` keys (renders fine without them — URL fallback)
