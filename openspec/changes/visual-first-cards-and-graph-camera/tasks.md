# Tasks — Visual-First Cards + Graph Camera

## 1. Source-identity contract (api-client)

- [x] 1.1 `api.py`: `Card.domain` / `Card.favicon` properties — `metadata` first,
      URL-hostname fallback (`www.` stripped), empty-safe; pure
- [x] 1.2 `tests/unit/test_transforms.py`: cover metadata-present, URL-fallback,
      and empty cases

## 2. Media-first card (card-board)

- [x] 2.1 `card.py`: media block first + full-bleed (negative margins, top
      corners); type label only on the no-media branch; `onerror` hides the
      media block client-side
- [x] 2.2 `card.py`: source row (12px favicon + domain, monospace) replaces the
      raw URL line; favicon itself fails soft (`onerror` hides img, domain stays)
- [x] 2.3 `inspector.py`: source link adopts favicon + domain treatment
- [x] 2.4 `custom.css`: any new hover/reveal rules stay in the monochrome system

## 3. Graph camera (knowledge-graph)

- [x] 3.1 `pages/graph.py`: SVG gets `id="mm-graph-svg"`, cursor affordances,
      and a fit/reset control in the canvas corner
- [x] 3.2 Camera script in the page shell (nested `rx.script` does not execute —
      see memory): wheel = zoom at cursor (clamped), drag = pan, dblclick /
      fit-button = reset to full extent; listeners bound only when
      `#mm-graph-svg` exists
- [x] 3.3 Hover title panel still works while the camera transforms the viewBox

## 4. Verification

- [x] 4.1 `uv run ruff check . && uv run ruff format --check .` clean;
      `uv run pytest tests/unit` green (new cases included)
- [x] 4.2 Live browser (chrome-devtools): board shows real verified images
      full-bleed with favicon+domain source rows; a no-media note renders the
      typographic branch; console clean
- [x] 4.3 Live browser: graph zooms at cursor, pans by drag, resets by
      double-click and button
- [x] 4.4 `openspec validate visual-first-cards-and-graph-camera --strict` passes

## 5. User-directed additions (whiteboard + 3D)

- [x] 5.1 `state/canvas.py` + `pages/canvas.py`: draggable tile canvas; drop
      commits `id|x|y` via a hidden plain `rx.el.input` (the Radix/debounce
      wrapper swallows synthetic input events); position persisted to
      `card.metadata.canvas` (verified across reload against SurrealDB)
- [x] 5.2 mymind-api: `CardPatch` + PATCH handler accept `metadata` (was
      silently dropped — root cause of first persistence failure)
- [x] 5.3 Graph 3D: `layout_graph_3d` (Fibonacci sphere → JSON) + client
      renderer (orbit drag, auto-spin, depth cues); 2D/3D toggle; unit-tested
      determinism
- [x] 5.4 Broken-image net: React drops string `onerror` attrs (verified) —
      replaced with one delegated capture-phase error listener in the shell
- [x] 5.5 Auth durability: SurrealDB access `DURATION FOR TOKEN` 15m → 30d
      (client re-authenticates each request with the stored JWT, so the token
      duration is the sign-in lifetime); applied to the live DB
