## Context

`mymind-api` (Elysia + SurrealDB, `http://localhost:3001`) is the shared spine for a
constellation of mymind clones (Next, Nuxt, Redwood, Swift, Laravel). There is no
Python member. This change adds one built in **pure Reflex** (Python 3.12) as a thin
client of the API's `/v1` REST surface — zero DB/query logic lives here.

The contract is verified live (signup → JWT; authed `GET /v1/cards/` → `{cards,total}`;
unauthed → 401; `POST /v1/cards/` → card with `enrichment_status:"pending"`; PATCH /
archive / restore / delete → 200; `GET /v1/search/?q=` → `{cards}`; `GET /v1/graph/` →
`{nodes,edges}`). OpenAPI lives at `/openapi/json`. The `Card` shape is:
`id, user_id, type(enum 9), title?, content?, url?, image_url?, tags[], metadata{},`
`embedding?, created_at, updated_at, deleted_at?, archived_at?, enrichment_status`.

Reference apps for design/UX parity (recon complete): `/Desktop/redwood-mymind-clone-web`
(most polished feed+enrichment+graph; CSS-column masonry; no auth UI) and
`/Desktop/mymind-clone-web` (Next; full auth/archive/trash/search; CSS-grid masonry;
realtime). We take Redwood's card/animation polish and the Next app's full feature set.

The open question this answers: **how far does pure Reflex carry a visually rich,
AI-enriched product** with no React wrapping?

## Goals / Non-Goals

**Goals:**
- A complete, production-feeling mymind clone in pure Reflex against the live API.
- Auth (sign-in/up, JWT in `rx.LocalStorage`, route guard), masonry board with per-type
  cards for all 9 types, capture with enrichment polling, lifecycle (edit/archive/
  restore/delete) with optimistic UI, search + ⌘K palette, and a graph view.
- A clean, testable separation: dumb components render state; an async `httpx` client +
  a Reflex `State` hold all logic and side effects.

**Non-Goals:**
- No changes to `mymind-api` (consumed as-is).
- No client-side DB, vector math, or enrichment — the API owns all of it.
- No React component wrapping / custom JS — CSS `column-count` masonry only, to honour
  the "how far does Reflex go" question. (Graph rendering: see Decisions.)
- No image-file upload pipeline beyond what the API accepts (`image` cards via URL/metadata).

## Decisions

### D1: Architecture — thin client, three layers
`reflex_mymind/api.py` (stateless async `httpx` functions, one per `/v1` route, raising
a typed `ApiError`), `reflex_mymind/state.py` (Reflex `State` subclasses holding token,
cards, view/filter, capture, search, graph), and `reflex_mymind/components/` + `pages/`
(pure render functions). **Why:** matches §2 UI/logic segregation; the client is unit-
testable without Reflex; state is the only place side effects live. *Alternative:* calling
`httpx` inline in event handlers — rejected (untestable, duplicated auth/error handling).

### D2: Cards as a typed, immutable dict model
Model `Card` with `rx.Base` (Pydantic) carrying every field above. The board holds
`list[Card]`; updates replace items immutably (`[c if c.id != id else new for c ...]`).
**Why:** DOP — generic immutable data, no hidden state; Reflex needs declared field types
for its reactive vars. *Alternative:* raw dicts — rejected (no type safety, brittle `.get`).

### D3: Auth — JWT in `rx.LocalStorage` + `on_load` guard
Token stored as `rx.LocalStorage` var; every protected page's `on_load` runs a guard
event that redirects to `/login` when the token is empty. The API client reads the token
from state and sends `Authorization: Bearer`. A 401 from any call clears the token and
redirects to `/login`. **Why:** matches the locked decision and the Next reference.
*Alternative:* cookie/session — rejected (API is JWT-bearer, SPA has no server session).

### D4: Enrichment — background polling loop
After `POST /v1/cards/`, optimistically prepend the returned `pending` card, then run an
async polling task (`rx.background`/yielding loop) that calls `GET /v1/cards/{id}` every
~2s until `enrichment_status` leaves `pending`/`processing` (settles to `complete` or
`failed`), live-replacing the card each tick; cap at ~30s then stop. **Why:** the API
enriches async and exposes no socket; polling is the contract. A StepBadge-style status
chip mirrors the references. *Alternative:* one delayed refetch (Redwood's 4s) — rejected
(misses variable latency; fails the "live-update" requirement).

### D5: Masonry — CSS `column-count`, responsive
A container with `column_count` stepped by breakpoint (2/3/4/5 across <640 / <1024 /
<1440 / ≥1440) and `column_gap`; cards `break-inside: avoid` + `inline-block` width 100%.
**Why:** pure CSS, no JS measurement, honours the locked decision. *Trade-off:* column
order is top-to-bottom-per-column, not strict newest-first-left — acceptable and matches
the Redwood reference's own CSS-column behaviour.

### D6: Graph — Reflex-native SVG/canvas, no React lib
Render `/v1/graph` nodes/edges with a static force-free layout computed in Python
(deterministic circular/sunflower placement seeded by node index) drawn as Reflex SVG
elements, colour-coded by type, sized by degree, with hover labels. **Why:** keeps it
pure Reflex (no d3/three wrapping), and the API graph is small. *Alternative:* embed a JS
force lib — rejected (violates the no-React-wrapping constraint). *Open:* if layout reads
poorly, revisit a one-shot Python force-relaxation (still pure Python) — see Open Questions.

### D7: Tooling — uv, ruff, conventional commits + semantic-release, GH Actions CI
`uv` for env/deps; `ruff` as the Python lint/format gate (oxlint has no Python target —
ruff is the essentialist equivalent); CI runs `ruff check` + `reflex export`/compile as
the build gate. **Why:** matches global pipeline intent adapted to Python.

## Risks / Trade-offs

- **Reflex masonry visual fidelity** → CSS columns can't perfectly match a JS masonry;
  mitigate with tuned breakpoints + `break-inside: avoid`; accept per-column ordering.
- **Polling load** → cap interval (2s), total duration (30s), and stop on settle; only
  poll cards the user just created, never the whole board.
- **Token expiry mid-session** (JWT exp ~15min observed) → treat any 401 as re-auth:
  clear token, redirect to `/login`; no silent refresh (API exposes none).
- **Graph layout quality in pure Python** → start deterministic; escalate to Python force
  relaxation only if needed (Open Questions), never a JS dependency.
- **Enrichment "failed" locally** (no NIM/GLM backend wired) → UI must render `failed`
  gracefully (card stays with user-provided fields), not hang on `pending`.

## Migration Plan

Greenfield frontend — no data migration. Deploy = run `reflex run` against a reachable
`mymind-api` (`API_BASE` env, default `http://localhost:3001`). Rollback = revert the
change; the API is untouched. Eventual target: Reflex Cloud free tier.

## Open Questions

- Graph: is deterministic placement legible enough, or do we need a Python force pass?
  (Resolve during implementation against real `/v1/graph` data.)
- ⌘K palette scope: search-only, or also command actions (new note, switch view)? Spec
  covers both; MVP may ship search + view-switch and defer richer commands.
