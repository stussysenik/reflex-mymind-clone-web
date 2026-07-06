# reflex-mymind

A [mymind](https://mymind.com)-style visual memory, built in **pure [Reflex](https://reflex.dev)**
(Python 3.12) as a thin client of the shared `mymind-api` `/v1` REST surface — no
client-side DB, no React wrapping, no custom JS. The Python member of the mymind
constellation.

![stack](https://img.shields.io/badge/stack-Reflex%20%2B%20Python%203.12-1a1a1a)

---

## 📋 Quick Navigation

- **1 minute** — [What is this?](#1-minute-what-is-this)
- **10 minutes** — [How it works](#10-minutes-how-it-works)
- **Longer dives** — [Architecture](#architecture), [Deploy](#deploy--self-hosted-one-box)

---

## 🔐 Login Credentials

**Your corpus (local dev, after `./scripts/dev.sh`):**
```
Email:    itsmxzou@gmail.com
Password: devpass123
```
This is the real ~3,130-card corpus (`user:ompesh45fnskawn3w6xc`). `dev.sh` imports it
from `../mymind-api/backups/*.surql` on first boot and sets `devpass123` locally — the
production password on the hosted box is unchanged. The latest hosted DB is
`curate-your-own-network.stussysenik.com`. (Accounts matching `e2e+…` / `perf+…` /
`itsmxzou+reflexdemo` are throwaway test data, not the corpus.)

Or create a new account via **Sign up** on the login page.

---

## 1 Minute: What is this?

A visual memory board where you paste URLs or notes, they get AI-enriched automatically (images, metadata), and organize themselves in a Pinterest-style masonry grid. Search them, archive them, visualize connections as a knowledge graph, or freeform arrange them on a canvas. All served by a lightweight Python Reflex frontend talking to a REST API.

---

## 10 Minutes: How it works

### Core Flow
1. **Capture** — Paste a URL or note → type is inferred → card appears instantly
2. **Enrich** — Backend fetches image + metadata (Cerebras AI with NIM fallback)
3. **Display** — Media-first card design; boards are responsive masonry (1–5 columns)
4. **Interact** — Inline edit, archive/restore, soft delete (all optimistic with rollback)
5. **Search & Discover** — Full-text search, ⌘K command palette, knowledge graph, canvas
6. **Persist** — State lives in the API; JWT auth via `LocalStorage`

### Tech Stack
- **Frontend:** [Reflex](https://reflex.dev) (Python 3.12) + pure HTML/CSS/JS, zero React
- **Backend:** shared `mymind-api` REST `/v1` surface
- **Enrichment:** Cerebras `gemma-4-31b` (strict JSON) + NIM fallback + heuristic
- **Deployment:** Self-hosted on Coolify/Hetzner, one-port Caddy pattern

### Key UIs
- **Board** — Visual-first: verified media full-bleed at top; masonry grid
- **Search** — Same card grid, full-text backend search
- **Graph** — 2D SVG (camera: wheel-zoom, drag-pan) or 3D orbit (Fibonacci sphere)
- **Canvas** — Milanote-style whiteboard; card positions persist

---

## Features

- **Auth** — email/password sign-up & sign-in, JWT kept in `LocalStorage`, route guard, 401 → re-auth.
- **Capture** — paste a URL or jot a note; the type is inferred and the card is created instantly.
- **Live enrichment** — a bounded background poll live-replaces the pending card as the API enriches it. Enrichment is Cerebras-powered (`gemma-4-31b`, strict JSON-schema structured output, TypeBox-validated) with NIM → heuristic fallback; `image_url` is only persisted after the image verifies live (2xx, `image/*`, non-pixel), and every URL card carries `metadata.{domain, favicon, site_name}`.
- **Board** — visual-first: verified media renders full-bleed at the top of the card (Are.na/Cosmos-style content immersion); chrome (type label) appears only on cards without media; sources render as favicon + domain. CSS `column-count` masonry, responsive 1→5 columns.
- **Lifecycle** — inline edit, archive ↔ restore, soft delete — all optimistic with rollback.
- **Search** — full-text against `/v1/search`, results in the same card grid.
- **⌘K command palette** — search + jump-to commands (Mind / Archive / Graph).
- **Knowledge graph** — native Reflex SVG, deterministic Python layouts, nodes colour-coded by type and sized by degree. 2D has a full client-side camera (wheel-zoom at cursor, drag-pan, double-click/fit reset); 3D is a Fibonacci-sphere you orbit by dragging (idle auto-spin, perspective depth cues) — all zero server round-trips per frame.
- **Canvas** — a Milanote-style whiteboard: recent cards as freely draggable tiles; arrangements persist into `card.metadata.canvas` (one PATCH per drop) and survive reloads.

## Architecture

A clean three-layer split, enforced by import direction (a unit test asserts it):
`api.py` never imports `reflex`; the view never takes a runtime import of `api`/`httpx`
— data flows only through state.

| Layer | Location | Responsibility |
|-------|----------|----------------|
| API client | `reflex_mymind/api.py` | Stateless async `httpx` functions, one per route; typed `Card`/`GraphData`; raises `ApiError`. |
| State | `reflex_mymind/state/` | One module per domain (`auth`, `board`, `search`, `graph`, `ui`); the only place side effects live. Pure transforms (type inference, optimistic merge/rollback, graph layout) are importable helpers. |
| View | `reflex_mymind/components/`, `pages/` | Pure render functions. |

```
reflex_mymind/  api.py · theme.py · state/{auth,board,search,graph,ui}.py · components/ · pages/
tests/          unit/  (offline pytest+respx)   e2e/ (Playwright golden journey)
scripts/e2e.sh  live pre-deploy gate            Dockerfile · Caddyfile  production image
```

## Run

Requires [`uv`](https://docs.astral.sh/uv/), [`bun`](https://bun.sh), and
[`surreal`](https://surrealdb.com/install) on `PATH`, plus the sibling `../mymind-api`.

**One command — the whole self-hosted stack:**
```bash
./scripts/dev.sh
```
Brings up, health-gated, with one Ctrl-C tearing it all down:

| Service | Port | Notes |
|---------|------|-------|
| SurrealDB | `127.0.0.1:8200` | **Persistent** rocksdb at `../mymind-api/.surreal-data` — survives restarts. First boot imports the latest `../mymind-api/backups/*.surql` corpus (your real cards) and sets the local `devpass123`; later boots reuse the data on disk. |
| mymind-api | `127.0.0.1:3001` | `bun`, pointed at the local Surreal. |
| Reflex | `127.0.0.1:3005` (frontend) / `:8011` (backend) | `API_BASE=http://localhost:3001`. |

Ports are deliberately off `:3000`/`:8000` (a sibling `reflex-perplexica` stack squats
those). Open http://localhost:3005 and sign in with the credentials above — the board
loads all ~2,277 active canonical cards via infinite scroll.

**Frontend only, against the live hosted API:**
```bash
./scripts/dev.sh --remote     # API_BASE → curate-your-own-network.stussysenik.com
```

**Manual setup:**
```bash
uv sync                       # install deps (Reflex, httpx)
cp .env.example .env          # set API_BASE (default http://localhost:3001)
uv run reflex run             # http://localhost:3000
```

Then use the test credentials above to log in.

## Develop & test

```bash
uv run ruff check . && uv run ruff format --check .   # lint + format (CI gate)
uv run pytest tests/unit                              # offline unit suite (CI gate)
uv run reflex run                                     # dev server with hot reload
```

The **E2E golden journey** (sign in → capture → enrichment settles → inspect → search →
archive/restore → graph) runs against the live local stack as a pre-deploy gate — not in
CI (it needs SurrealDB + `mymind-api` up):

```bash
E2E_EMAIL=... E2E_PASSWORD=... ./scripts/e2e.sh
```

## Deploy — self-hosted, one box

`API_BASE` (env, default `http://localhost:3001`) is the only app config var. The client
is **not** on Reflex Cloud: it is a third service on the same Coolify/Hetzner box as
`mymind-api` + SurrealDB. Because Reflex makes all API calls from its Python backend, in
production `API_BASE=http://api:3001` keeps the whole data path on the private network —
the only public surface is the client's own HTTPS/WSS endpoint.

```
browser ──HTTPS/WSS──► Reflex client ──private──► mymind-api ──private──► SurrealDB
              (Coolify TLS)     (this repo)        (:3001)                (no public port)
```

The production image (`Dockerfile` + `Caddyfile`) is Reflex's one-port pattern: the
exported static frontend + the backend, unified by Caddy on a single port. Build with the
public origin baked in for the websocket, then run pointing at the api:

```bash
docker build --build-arg API_URL=https://<your-domain> -t mymind-web .
# Coolify: deploy this repo joined to the api/surreal network, set API_BASE=http://api:3001,
# attach a domain with HTTPS + websocket upgrade.
```
