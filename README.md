# reflex-mymind

A [mymind](https://mymind.com)-style visual memory, built in **pure [Reflex](https://reflex.dev)**
(Python 3.12) as a thin client of the shared `mymind-api` `/v1` REST surface — no
client-side DB, no React wrapping, no custom JS. The Python member of the mymind
constellation.

![stack](https://img.shields.io/badge/stack-Reflex%20%2B%20Python%203.12-1a1a1a)

## Features

- **Auth** — email/password sign-up & sign-in, JWT kept in `LocalStorage`, route guard, 401 → re-auth.
- **Capture** — paste a URL or jot a note; the type is inferred and the card is created instantly.
- **Live enrichment** — a bounded background poll live-replaces the pending card as the API enriches it (title, image, tags).
- **Board** — CSS `column-count` masonry, responsive 1→5 columns, distinct styling for all nine card types.
- **Lifecycle** — inline edit, archive ↔ restore, soft delete — all optimistic with rollback.
- **Search** — full-text against `/v1/search`, results in the same card grid.
- **⌘K command palette** — search + jump-to commands (Mind / Archive / Graph).
- **Knowledge graph** — native Reflex SVG, deterministic Python layout, nodes colour-coded by type and sized by degree.

## Architecture

A clean three-layer split (logic is never in components):

| Layer | File | Responsibility |
|-------|------|----------------|
| API client | `reflex_mymind/api.py` | Stateless async `httpx` functions, one per route; typed `Card`/`GraphData`; raises `ApiError`. |
| State | `reflex_mymind/state.py` | Reflex `State` subclasses — the only place side effects live. |
| View | `reflex_mymind/components/`, `pages/` | Pure render functions. |

## Run

Requires [`uv`](https://docs.astral.sh/uv/) and a reachable `mymind-api`.

```bash
uv sync                       # install deps (Reflex, httpx)
cp .env.example .env          # set API_BASE (default http://localhost:3001)
uv run reflex run             # http://localhost:3000
```

## Develop

```bash
uv run ruff check .           # lint
uv run ruff format .          # format
uv run reflex run             # dev server with hot reload
```

`API_BASE` (env, default `http://localhost:3001`) points the client at the API.
Deploy target: [Reflex Cloud](https://reflex.dev/docs/hosting/deploy-quick-start/).
