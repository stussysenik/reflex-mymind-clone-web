## Why

The mymind "constellation" re-implements one app across many stacks (Next, Nuxt, Redwood, Swift, Laravel) on top of a single shared backend, `mymind-api`. There is no **Python/Reflex** member yet. Building one proves the API is genuinely client-agnostic from a language with no Eden/TS tooling, and answers an open question — *how far can pure Reflex carry a real, visually rich, AI-enriched product?* This change delivers that frontend end-to-end against the live API.

## What Changes

- New standalone Reflex (Python 3.12) app that is a **thin client** of `mymind-api` (`http://localhost:3001`). Zero DB/query logic lives here.
- An async `httpx` API client layer mapping every `/v1` route, carrying the Surreal JWT as `Bearer`.
- **Auth**: email/password sign-in & sign-up screens; JWT persisted in `rx.LocalStorage`; an `on_load` route guard redirecting unauthenticated users to `/login`.
- **Board**: a masonry canvas (CSS `column-count`, pure Reflex) rendering cards with per-type layouts for all nine `Card.type`s; switchable `active | archived | deleted` views and tag/type filters.
- **Capture**: an "add anything" flow (paste URL, write a note, add an image/product) that `POST`s a card, then **polls `GET /v1/cards/{id}`** until `enrichment_status` settles, live-updating the card as the API's background enrichment fills `title`/`tags`/`image_url`.
- **Lifecycle**: inline edit (`PATCH` title/content/tags), archive, restore, and soft-delete from the card UI, with optimistic board updates.
- **Search & command bar**: a ⌘K command palette and a search view backed by `GET /v1/search?q=`.
- **Knowledge graph**: a view visualizing `GET /v1/graph` nodes and `related` edges.
- **Engineering**: conventional commits + `semantic-release`, a GitHub Actions CI gate (lint + typecheck + build), and config for a free/low-usage deploy (local-first; Reflex Cloud free tier as the eventual target).

This is a greenfield frontend. No breaking changes — the `mymind-api` contract is consumed as-is and is **not** modified.

## Capabilities

### New Capabilities
- `api-client`: typed async `httpx` client + session/token handling that maps the full `/v1` surface and normalizes errors (401 → re-auth).
- `auth`: sign-in / sign-up, JWT persistence in `rx.LocalStorage`, and the authenticated-route guard.
- `card-board`: the masonry board — responsive CSS-column layout, per-type card rendering for all nine card types, and `active|archived|deleted` view + tag/type filtering.
- `card-capture`: the capture flow and the enrichment-status polling loop that live-updates a card after creation.
- `card-lifecycle`: inline edit, archive, restore, and soft-delete with optimistic UI.
- `search-and-command-bar`: ⌘K command palette and keyword search results.
- `knowledge-graph`: visualization of the `/v1/graph` nodes and related edges.

### Modified Capabilities
<!-- None. This repo has no existing specs; mymind-api is consumed unchanged. -->

## Impact

- **New code**: an entire Reflex app (`rxconfig.py`, `reflex_mymind/` package: state, API client, pages, components, theme).
- **APIs consumed (unchanged)**: `mymind-api` `/v1/auth/*`, `/v1/cards*`, `/v1/search`, `/v1/graph`; OpenAPI doc at `/openapi/json`.
- **Dependencies**: `reflex`, `httpx`; dev: `ruff`/`oxlint`-equivalent, `semantic-release` (npm), `husky`. Managed with `uv`.
- **Runtime assumption**: `mymind-api` reachable at `http://localhost:3001` (configurable via env). Requires a valid SurrealDB + (optional) NIM enrichment behind it.
- **Verification**: real browser end-to-end against the live API (auth → capture → enrichment → board → search → graph).
