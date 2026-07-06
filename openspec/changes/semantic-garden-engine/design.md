# Design — semantic-garden-engine

Written as an executor spec: every decision below is locked (grilled 2026-07-05);
the executing session implements, it does not re-litigate. Where a threshold says
TUNE, tune it empirically and record the chosen value in tasks.md.

## Context (verified 2026-07-05)

- Client paging/glue is DONE and unit-tested (`state/board.py` `apply_page`,
  200/page, dedupe-on-merge; 450-card Playwright walk green). The gap is product
  behavior, not glue.
- Dedupe reality: 2,996 unique of 3,213 active; worst group `Bauhaus ×17`. No
  `dupe_key` exists anywhere — the key definition below is the first commit of it.
- `mymind-api/src/routes/search.ts`: substring scan, `LIMIT 30`, comment names
  vector search as the growth path. `schema.surql:43` already defines
  `embedding option<array<float>>`; line 80 has the HNSW index commented out
  awaiting a dimension.
- **Cerebras cannot embed** — empirically probed: `POST /v1/embeddings` → HTTP 404;
  `/v1/models` lists chat models only (`gemma-4-31b`, `zai-glm-4.7`,
  `gpt-oss-120b`). Cerebras remains the *generation* engine (fastest inference);
  vectors must come from elsewhere.
- `NVIDIA_NIM_API_KEY` is EMPTY in the local `../mymind-api/.env` (the real key
  lives only on the box at `/data/mymind-api.env`). A NIM-based embedder would
  block local dev — another reason to embed locally.
- `related` is a native SurrealDB RELATION table (`src/routes/graph.ts`) — semantic
  edges materialize into existing infrastructure.
- User scoping is the DB's job (record permissions on a caller-authenticated
  connection) — new routes MUST use the per-request `db` from the auth plugin and
  never a root connection.

## Decision 1 — Vectors: in-process ONNX model; Surreal does the search half

`fastembed` (bge-small-en-v1.5, **384-dim**, cosine) runs inside the Bun process of
`mymind-api` (`src/embed.ts`). SurrealDB stores vectors and serves KNN via HNSW:

```surql
DEFINE INDEX OVERWRITE card_vec ON card FIELDS embedding HNSW DIMENSION 384 DIST COSINE;
```

Why: zero external providers/keys/billing; identical code path for backfill,
per-capture, and per-query embedding; ~100–200 MB RAM fits the box's ~2.1 GiB
headroom. Rejected: NIM embeddings (key absent locally, network dependency for
every keystroke-search), new paid provider (unjustified for a personal corpus),
"Cerebras for embeddings" (impossible, see Context).

Risk: onnxruntime inside Bun/oven image. Mitigation order: `fastembed` →
`@huggingface/transformers` WASM backend → (last resort, documented not built) NIM.
Prove the runtime in phase 1 before anything depends on it.

Embedding source text is one pure function `embeddingText(card)`:
`title · content · tags · metadata.site_name · url host+path` (lowercased, joined,
truncated ~1,500 chars). Recompute when enrichment settles (`queue.ts`) and on
PATCH when title/content/tags change (fire-and-forget, non-blocking).

## Decision 2 — Dedupe: write-time fold, newest canonical, active-view only

One pure function `dupeKey(card)` in `src/dedupe.ts`:

- URL cards: host lowercased, `www.` stripped, protocol dropped, trailing slash
  dropped, fragment dropped, tracking params removed (`utm_*`, `ref`, `fbclid`,
  `gclid`, `igshid`), remaining query kept sorted.
- No-URL cards (notes): `note:` + sha256 of whitespace-collapsed lowercased
  `content` (fallback `title` when content empty).

Fields on `card`: `dupe_key option<string>` (indexed), `duplicate_of
option<record<card>>`, `dupe_count int DEFAULT 1`. Maintained by one helper
`foldGroup(db, dupe_key)` — elects the **newest active** card canonical
(`duplicate_of = NONE`, `dupe_count = group size`), points the rest at it. Called
from: card create, card PATCH (key can change), archive/restore/delete (canonical
may leave the group → re-election), and the backfill.

Scope rule: groups are computed among ACTIVE cards only (`deleted_at IS NONE AND
archived_at IS NONE`). Archived/deleted views show raw cards, unfolded — folding is
a lens on the living board, not a data merge. Migration doctrine holds: no card is
edited or deleted by folding; `duplicate_of` is reversible metadata.

`GET /v1/cards?view=active` filters `duplicate_of IS NONE` and returns `dupe_count`
per card; `total` counts canonicals — so paging honestly walks the ~2,996 unique
cards. A `fold=0` escape hatch returns the raw list (used by tests and the group
strip).

## Decision 3 — Search: KNN primary, exact pin, folded, no paging

`GET /v1/search?q=` runs two queries and merges in the route:

1. Exact: existing substring scan (kept, `LIMIT 20`) — matches pin to the top,
   flagged `exact: true`.
2. Semantic: embed `q` (one local model call), KNN over HNSW with k padded
   (fetch ~3× the target, filter `deleted_at IS NONE AND duplicate_of IS NONE`
   in route code if the KNN operator resists combined WHERE), return top 40 with
   `score` (1 − cosine distance).

Merged, deduped by id, folded (canonicals only), capped at 60. No offset paging —
ranked retrieval on a 3k corpus doesn't need it; "more" means "refine the query".
Response shape: `{ cards: [...], exact_ids: [...] }` (Card gains `score?`,
`dupe_count`).

Client: `/search` page and ⌘K palette both search as-you-type — 350 ms debounce,
min 2 chars, in-flight request superseded by the latest keystroke (guard with a
request sequence number in state; Reflex events are async). Results grouped
"Exact" / "Semantic" (subtle section labels, not two grids). ⌘K keeps its commands;
arrow keys move a highlight; Enter opens the card in the inspector on the board.

## Decision 4 — Related + graph edges from the same KNN

- `GET /v1/cards/:id/similar?k=8` — KNN neighbors of the card's stored embedding,
  filtered like search (active canonicals, self and own group excluded).
- `GET /v1/cards/:id/group` — the card's duplicate group (canonical first), for the
  inspector's stack strip.
- Graph: when a card's embedding is (re)computed, refresh its semantic edges —
  delete its `kind='semantic'` `related` edges, re-create top-3 neighbors with
  similarity ≥ threshold (TUNE, start 0.62), `weight = similarity`. The `related`
  table gains a `kind` field (`'semantic'` default `'manual'` for pre-existing
  rows); `/v1/graph` returns it; the client renders semantic edges dashed +
  lower-opacity. Backfill materializes edges for the whole corpus.

## Decision 5 — Weave: synchronous generation into the corpus

`POST /v1/weave {card_ids: string[2..12], intent?: string}`:
fetch the cards on the caller's `db` (permissions enforce ownership) → prompt
Cerebras `gemma-4-31b` via the existing `llm.ts` strict-JSON provider chain
(Cerebras → NIM; **no heuristic fallback — fail honestly with 502**) → schema
`{title, content, tags[]}` → create a real note card: tags = model tags +
`'woven'`, `metadata.sources = [...card ids]`, embedded + folded like any card →
return the created Card. Synchronous (Cerebras p95 well under 5 s); the client
shows a weaving state and prepends the returned card with an arrival highlight.

UI surfaces (exactly two): inspector related-rail "Weave" (current card + selected
related), search results "Weave results" (top N of current query). Both are one
event handler on BoardState/SearchState calling `api.weave`.

## Decision 6 — Explorer polish (the awwwards pass, all in scope)

- **Infinite scroll**: IntersectionObserver sentinel `#mm-load-sentinel` clicking
  the existing hidden Load-more trigger — same pattern as the global-keys script in
  `layout.py` (precedent: `#mm-search-btn`). Load-more button remains as the
  no-JS/manual fallback.
- **Image rendering**: scrape stores `metadata.image_width/height` when og tags
  provide them; card media gets CSS `aspect-ratio` when known (kills masonry
  layout shift), shimmer skeleton while loading, and the existing favicon-style
  graceful fallback on error. NOTE the known Reflex gotcha: string `onerror` props
  are dropped — use the established pattern from the favicon fallback (see memory:
  rx.el image + on_error event), don't invent a new one.
- **Skeletons**: first board load renders a column-count-matched skeleton grid;
  page-append shows a foot shimmer row.
- **Motion pass**: CSS-only. Card enter = fade + 4 px rise, staggered ≤ 12 items;
  inspector open/close scale-fade; woven-card arrival pulse ring; all wrapped in
  `@media (prefers-reduced-motion: no-preference)`.

## Risks

- **ONNX-in-Bun** is the single novel runtime bet — phase 1 proves it first, with
  the WASM fallback ready. Everything else is established SurrealQL/Reflex ground.
- **HNSW + WHERE interaction**: Surreal's KNN operator has version-dependent
  filtering behavior — the padded-k + route-side filter design absorbs it either way.
- **Board RAM** (~2.1 GiB free): model ~150 MB + HNSW for 3.2k × 384 floats
  (~5 MB) fits; the backfill streams in pages of 200. Verify RSS in phase 6 runbook.
- **Search-as-you-type over WebSocket**: every debounce tick is a Reflex event
  round-trip + model call (~10 ms embed). Fine at one user; the sequence-number
  guard prevents stale-result flicker.
