# Finalize Structure, Tests, and Deploy

## Why

The product is feature-complete (both prior changes done; the live corpus renders in the
iA skin), but the repo is not *finished* as an engineering artifact:

1. **Zero tests.** No `tests/` dir, no pytest — CI gates only lint/format/export. The
   product's purpose (capture → enrich → find again) is proven only by manual browsing.
2. **`state.py` is a 613-line monolith** holding five unrelated state domains. It works,
   but it is the one spot where the final shape fights testability and SRP.
3. **The deploy story is stale.** README/`config.yaml` still say "Reflex Cloud free tier
   eventual", but the backend superseded cloud with **self-hosted SurrealDB + API on the
   Coolify/Hetzner box** (`mymind-api` `productionize-backend`). This client has no
   Dockerfile, no service definition, and has never been deployed.
4. **`openspec/specs/` is empty.** Both completed changes were never archived, so the
   product's source of truth lives only in change folders.

This change draws the finish line: a prescriptive final project structure, a test
harness that proves the product's purpose, and a production deployment joining the
existing self-hosted topology.

## What Changes

- **Final project structure (prescriptive):** split `state.py` into a `state/` package —
  one module per *existing* state class (`auth`, `board`, `search`, `graph`, `ui`), with
  `state/__init__.py` re-exporting so every current import keeps working. No new state
  classes, no behavior change. Codify the three-layer import rules (api ⇄ state ⇄ view)
  and the canonical repo tree (incl. `tests/`, deploy artifacts) as a spec.
- **Testing:** pytest + respx offline unit suite (API client route mapping, error
  normalization, pure state transforms: capture type inference, unknown-type fallback,
  optimistic rollback, graph layout determinism) and a Playwright (Python) E2E golden
  journey (sign in → capture → enrichment settles → inspect → search → archive/restore →
  graph) run as a **local scripted gate** against the live stack. CI adds a pytest gate;
  E2E stays out of CI (no cross-repo checkout/secrets).
- **Deployment:** the Reflex client joins the **same Coolify/Hetzner box** as
  `mymind-api` + SurrealDB — one container (exported frontend + Reflex backend) served
  over HTTPS/WSS by Coolify, with `API_BASE` pointed at the API **over the private
  network**, so the entire data path stays on-box. Supersedes the "Reflex Cloud" target.
- **Spec hygiene:** finish the last verify task of `add-media-inspector-and-ia-reskin`,
  then archive both completed changes so `openspec/specs/` holds the eight feature
  capabilities as the product's source of truth. Refresh README/`config.yaml` to match.

Client repo only; `mymind-api` is consumed unchanged (its compose gains one service
entry for this client, per its own deployment spec's topology).

## Capabilities

### New Capabilities
- `project-structure`: the exact final repo/package layout, the state-package split, and
  the layer import rules that keep the three-layer architecture enforceable.
- `testing`: the offline unit pyramid, the E2E golden journey, and the CI gate.
- `deployment`: the client's place in the self-hosted Coolify/Hetzner topology — HTTPS +
  websocket serving, private API path, env contract, restart survival.

### Modified Capabilities
<!-- None. Feature behavior is unchanged; existing feature specs are untouched. -->

## Impact

- **Code moved, not rewritten:** `reflex_mymind/state.py` → `reflex_mymind/state/`
  (5 modules + re-exporting `__init__`). Pure-logic helpers extracted only where a test
  needs to import them without a running Reflex app.
- **New code:** `tests/unit/`, `tests/e2e/`, `scripts/e2e.sh` (or uv task), `Dockerfile`,
  `.dockerignore`; CI `pytest` step; README/`config.yaml`/`.env.example` refresh.
- **Dependencies (dev only):** `pytest`, `pytest-asyncio`, `respx`, `playwright`.
  Runtime deps unchanged (`reflex`, `httpx`).
- **Deployment:** one new Coolify service on the existing box; SurrealDB and the API are
  untouched. `API_BASE` becomes an internal URL in production (`http://api:3001`).
- **Verification:** unit suite green offline; E2E golden journey green against the live
  stack as `itsmxzou@gmail.com`; deployed app reachable over HTTPS with a working
  websocket after container restart.
