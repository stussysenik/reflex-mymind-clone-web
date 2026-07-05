## 1. Project scaffold & tooling

- [x] 1.1 Initialize `uv` project (`pyproject.toml`, Python 3.12); add `reflex`, `httpx` deps
- [x] 1.2 `reflex init` the `reflex_mymind` app; set `rxconfig.py` (app name, API_BASE env)
- [x] 1.3 Add `ruff` config + `lint`/`format` scripts; add `.env.example` with `API_BASE`
- [x] 1.4 Add GitHub Actions CI (ruff check + format + reflex export). _Semantic-release deferred — not essential to MVP._
- [x] 1.5 Verify `reflex run` boots the app in the browser

## 2. API client layer (`reflex_mymind/api.py`)

- [x] 2.1 Define `Card` (pydantic `BaseModel`, replacing removed `rx.Base`) and `ApiError`
- [x] 2.2 Implement async `signin`/`signup` (no token) returning the JWT
- [x] 2.3 Implement `list_cards(view,type,tag,limit,offset)` and `get_card(id)`
- [x] 2.4 Implement `create_card`, `patch_card`, `delete_card`, `archive_card`, `restore_card`
- [x] 2.5 Implement `search(q)` and `get_graph()`
- [x] 2.6 Centralize bearer-token injection + non-2xx → `ApiError` (401 distinguishable)
- [x] 2.7 Unit-test the client against the live API (signup→list→create→patch→archive→delete) — all green

## 3. Auth (state, pages, guard)

- [x] 3.1 `AuthState`: `token` as `rx.LocalStorage`, `sign_in`/`sign_up`/`sign_out` handlers
- [x] 3.2 `/login` and `/signup` pages (email/password, error display)
- [x] 3.3 `require_auth` `on_load` guard redirecting to `/login` when token empty
- [x] 3.4 Global 401 handling: clear token + redirect to `/login`
- [x] 3.5 Verified in browser: signup→board, reload persists, sign-out clears (token = "")

## 4. Card board (state, masonry, cards)

- [x] 4.1 `BoardState`: `cards: list[Card]`, `view`, `type_filter`, `tag_filter`, `loading`
- [x] 4.2 `load_board` event calling `list_cards` with current view/filters
- [x] 4.3 CSS `column-count` masonry container with responsive breakpoints (1/2/3/4/5)
- [x] 4.4 `card()` component: type icon/badge, image-or-content, title, tag pills, hover actions
- [x] 4.5 Per-type styling/icons for all nine types
- [x] 4.6 View switcher (active/archived/deleted) + type/tag filters wired to refetch
- [x] 4.7 Loading + empty states (per-view empty copy)
- [x] 4.8 Verified in browser against live API (multi-column masonry, all types)

## 5. Capture & enrichment polling

- [x] 5.1 Capture input component (persistent) with URL-vs-note + platform type inference
- [x] 5.2 `capture` handler: `create_card`, optimistic prepend, clear input, rollback on error
- [x] 5.3 Background polling loop (`@rx.event(background=True)`) on `get_card(id)`, bounded (~30s)
- [x] 5.4 Live-replace board card each tick; stop when status leaves pending/processing
- [x] 5.5 Status indicator chip (enriching → settled)
- [x] 5.6 Verified in browser: captured URL → pending card → live enrichment update (image+tags)

## 6. Card lifecycle

- [x] 6.1 Inline edit (title/content/tags) → `patch_card`, optimistic with rollback — verified persisting
- [x] 6.2 Archive / restore actions with optimistic board updates across views — verified
- [x] 6.3 Soft delete with optimistic removal + rollback on failure
- [x] 6.4 Verified in browser: edit, archive→archive view (Restore action), delete

## 7. Search & ⌘K command bar

- [x] 7.1 `SearchState` + search view rendering results via the board card component
- [x] 7.2 Guard against empty `q`; no-results / pre-search states
- [x] 7.3 ⌘K / Ctrl+K command palette (DOM keybinding clicks nav button; esc to close)
- [x] 7.4 Palette commands: switch view (Mind/Archive), open graph, run search
- [x] 7.5 Verified in browser: palette opens, search returns matches, commands navigate

## 8. Knowledge graph

- [x] 8.1 `GraphState` calling `get_graph()`; deterministic sunflower (phyllotaxis) layout in Python
- [x] 8.2 Reflex SVG render: nodes colour-coded by type, sized by degree; edges as lines
- [x] 8.3 Stats (total cards, connections) + hover node detail
- [x] 8.4 Empty state; verified in browser against live `/v1/graph` (7 nodes, layout legible)

## 9. Polish, verify, ship

- [x] 9.1 Theme tokens (colors/typography/spacing/shadows) — warm paper-like mymind parity
- [x] 9.2 Responsive primitives (masonry 1→5, wrapping toolbar, centred auth) in place
- [x] 9.3 Full end-to-end browser run: auth → capture → enrichment → board → lifecycle → search → graph
- [x] 9.4 `ruff check` + `ruff format --check` clean; `reflex run` compiles & runs
- [x] 9.5 README (run instructions, API_BASE, architecture); `.env.example`
