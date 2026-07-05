# Design — Finalize Structure, Tests, and Deploy

## Context

The Reflex client is feature-complete: three layers (`api.py` stateless httpx client,
`state.py` side effects, `components/`+`pages/` pure render), verified live against the
3,130-card corpus in the iA monochrome skin. What remains is engineering finish: tests,
a codified final structure, and a real deployment. The backend's `productionize-backend`
change (in `../mymind-api`) already locked the topology this client must join:
SurrealDB (private, no public port) + `mymind-api` (HTTPS via Coolify) on a Hetzner box.

User-locked decisions for this change:
- **Stack is set** — pure Reflex client, `mymind-api`, self-hosted SurrealDB on Hetzner.
- **Cheap/free hosting** — Surreal Cloud was dropped for being underpowered; do not add
  a new paid provider.
- **E2E = local scripted gate**, not cross-repo CI.

## Goals / Non-Goals

**Goals:**
- A prescriptive, spec-encoded final repo shape a contributor (or agent) can follow
  mechanically.
- Tests that prove the *product's purpose* — capture → enrich → find again — at two
  levels: offline unit and live E2E.
- The client deployed on the existing box, private data path, HTTPS/WSS public surface.
- `openspec/specs/` populated as the source of truth (archive the two done changes).

**Non-Goals:**
- No feature work, no visual changes, no `mymind-api` code changes.
- No state-class re-architecture — file moves only; the five classes keep their names,
  fields, and handlers.
- No new runtime dependencies; no k8s/CDN/multi-region anything.

## Decisions

### D1: Deploy target = the existing Coolify/Hetzner box (supersedes "Reflex Cloud")
Add the Reflex app as a third Coolify service beside `api` and `surrealdb`. **Why:** the
box is already paid for — $0 marginal cost satisfies "free-tier or cheap" better than
any new provider; and because Reflex makes all API calls from its *Python backend*, the
client can reach the API over the **private compose network** (`API_BASE=http://api:3001`)
— the entire data path (browser ⇄ Reflex ws ⇄ api ⇄ surreal) has exactly one public
surface: the Reflex HTTPS/WSS endpoint. Enrichment polling becomes loopback-fast.
*Alternatives rejected:* **Render free tier** — instances spin down on idle; a Reflex app
is a persistent websocket backend, so every visit after idle eats a ~50 s cold start and
a dropped socket. **Reflex Cloud free tier** — adds a second hosting provider off-box,
forces the public API path, contradicts the backend's self-hosting supersession.
*Capacity note:* the concern "can one box serve ~6 projects?" — yes at this scale: the
Reflex backend, Bun API, and SurrealDB are each idle-cheap (tens of MB RSS, near-zero
idle CPU); a single shared-vCPU Hetzner box comfortably runs several such stacks for a
single-digit-user product. Revisit only if real load appears.

### D2: One production container: exported frontend + Reflex backend
Build with the standard Reflex production pattern: `reflex export` the static frontend
and serve it plus the stateful backend from one container on one port (Reflex's
documented single-port Docker deployment), fronted by Coolify's proxy with websocket
upgrade enabled. **Why:** one service, one domain, no CORS, and Coolify manages TLS.
*Alternative:* split static-frontend + backend services — more moving parts for zero
benefit at this scale.

### D3: `state.py` → `state/` package, one module per existing class
`state/auth.py` (AuthState), `state/board.py` (BoardState — board, capture, lifecycle,
enrichment polling, inspector cursor stay together, as designed in the reskin change),
`state/search.py`, `state/graph.py`, `state/ui.py`, and `state/__init__.py` re-exporting
all five so `from ..state import BoardState` keeps working everywhere unchanged.
**Why:** mechanical file move = zero behavior risk; per-domain modules give tests and
future changes a precise unit boundary. **Not** splitting BoardState into more classes:
its parts share the optimistic-update card list by design (reskin D7); inventing
cross-state choreography to shrink a file is complexity, not essentialism.

### D4: Models stay in `api.py`
`Card`/`Graph*` Pydantic models and the client functions are one cohesive 216-line
contract module, exactly as the README documents. Splitting a `models.py` would be
padding. Import rule (spec'd): `api.py` never imports `reflex`; the view layer never
imports `api` or `httpx` — data flows only through state.

### D5: Test pyramid sized to a thin client
- **Unit (offline, CI-gated):** `pytest` + `pytest-asyncio` + `respx` to mock httpx.
  Cover: every `api.py` route's method/path/auth-header/payload mapping; error
  normalization (non-2xx → `ApiError`, 401 distinguishable for re-auth); and the pure
  product logic — capture type inference, unknown-card-type fallback, optimistic
  update/rollback merge, graph layout determinism. Where such logic sits inline in an
  event handler, extract a pure helper *in the same module* and test that; handlers stay
  thin wrappers.
- **E2E (live, scripted local gate):** Playwright for Python driving the real stack
  (surreal + api from the sibling repo, `reflex run` here). One golden journey: sign in →
  capture a URL → pending card appears → enrichment settles (heuristic fallback is fine —
  no NIM key required) → open inspector → search finds it → archive → restore → graph
  renders. Invoked by one script (`scripts/e2e.sh`); required before deploy, not in CI.
  **Why not CI:** the stack lives in a separate private repo; cross-repo checkout +
  secrets in Actions buys little for a solo project and couples releases.
- **CI gate becomes:** ruff check + format + **pytest (unit)** + reflex export.

### D6: Archive-first spec hygiene
Before implementing, finish the one open verify task in `add-media-inspector-and-ia-reskin`
and archive both completed changes (`openspec archive`), landing the eight feature
capabilities into `openspec/specs/`. **Why:** this change's structure spec references the
product's capabilities; the source of truth must exist before we build on it.

## Risks / Trade-offs

- **State split breaks an import** → `__init__.py` re-exports the exact five names;
  grep-verify all `from .state`/`from ..state` sites; app boot + board render is the
  smoke test.
- **Websocket behind Coolify proxy** → known-good pattern (Coolify/Traefik handles
  `Upgrade` headers); verify with a real browser session against the deployed URL, not
  just an HTTP 200.
- **E2E flake on enrichment timing** → the poll is bounded in-app; the test asserts
  "settles within the app's own bound" and runs heuristic-only, so no external AI
  dependency.
- **Playwright adds a heavy dev dep** → dev-group only, never installed in the
  production image; the browser download happens on demand in `scripts/e2e.sh`.
- **Coolify provisioning needs the user** (server access) → task is explicitly marked
  USER-assisted, same convention as the backend change.

## Migration Plan

Order: hygiene (archive) → structure move (smoke-verified) → unit harness → E2E script →
CI update → container + deploy → docs refresh. Each step leaves the app runnable;
rollback at any point is `git revert` of that step. No data is touched anywhere.

## Open Questions

- Production domain name for the client (Coolify needs one; any subdomain works —
  decide at provisioning time).
- Whether the client's service entry lives in `mymind-api/compose.yaml` (one stack) or
  as a separate Coolify app pointed at this repo (two apps, same network). Default:
  separate Coolify app joined to the shared network — keeps each repo self-deploying;
  confirm at provisioning.
