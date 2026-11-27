# reflex-mymind

A pure-Python Reflex memory board renders a 3,130-card corpus without React.

**Reviewed 2026-11-27** · 2026-06-29 → 2026-07-07 · 7 commits

- **What it is** — A MyMind-style visual memory app with masonry board, search, knowledge graph and canvas, built only in Reflex and Python 3.12.
- **Focus** — Matching a JavaScript memory app without client-side DB, React wrapping or custom JS.
- **Learning outcome** — Bring up SurrealDB, mymind-api and Reflex with one command and work against real imported cards.
- **Innovation** — Python computes deterministic graph layouts and Reflex renders native SVG, so zoom and orbit cost no server round-trip per frame.
- **Build** — 8 days, 7 commits

## Screenshots / evidence

![Knowledge graph](.superdesign/graph3d.png)
Orbitable 3D graph of the card corpus, laid out in Python and drawn in Reflex SVG.

## Run

```bash
./scripts/dev.sh
./scripts/dev.sh --remote
uv sync
cp .env.example .env
uv run reflex run
uv run ruff check . && uv run ruff format --check .
uv run pytest tests/unit
```

## Details

- Ports sit at 3005/8011 for Reflex instead of 3000/8000, which a sibling stack occupies.
- API calls originate in the Python backend; production sets `API_BASE=http://api:3001` to keep the whole data path private.
- Enrichment uses Cerebras `gemma-4-31b` with NIM and heuristic fallbacks; `image_url` persists only after the image verifies live.
