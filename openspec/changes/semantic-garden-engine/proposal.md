# Semantic Garden Engine: Unique Cards, Semantic Search, Related, Weave

## Why

The corpus is live-ish (go-live-hosted-corpus phases 1/3 done) but the product still
lies about itself in two ways, and stops short in a third:

1. **"All my cards" shows duplicates.** 3,213 active cards are only 2,996 unique
   (worst group `Bauhaus ×17`). Nothing folds them — the dedupe report was shipped
   as an artifact "for future in-app folding" and that future never got specced.
2. **Search is a substring scan.** `GET /v1/search` does `CONTAINS` over
   title/content/url with a hard `LIMIT 30`, no ranking. The route comment itself
   names the intended growth path (Surreal-native vector search) — never built.
3. **The corpus is a dead end.** Cards go in; nothing comes back out. No "related",
   no semantic edges in the graph, no way to *create* from what's saved.

This change turns the app from a card viewer into a **digital-garden explorer
engine**: every card gets a vector, SurrealDB's HNSW index makes similarity a
first-class query, and one generation surface (Weave) closes the loop by writing
new cards *back into* the corpus. The API surfaces double as a substrate for any
downstream task (agents, briefs, connection mining).

Verified constraints that shaped this (see design.md): Cerebras has **no
embeddings endpoint** (`POST /v1/embeddings` → 404, chat models only), so vectors
come from a local ONNX embedding model inside `mymind-api`; SurrealDB provides
storage + HNSW KNN natively (`schema.surql` already stubs the index).

## What Changes

1. **Semantic substrate** (`semantic-substrate` NEW) — local embedding model
   (bge-small-en-v1.5, 384-dim) in `mymind-api`; `embedding` populated on
   create/enrich/edit + one backfill script; HNSW index enabled; `dupe_key` /
   `duplicate_of` / `dupe_count` dedupe fields maintained at write time;
   `GET /v1/cards/:id/similar` and `GET /v1/cards/:id/group`.
2. **Search, reborn** (`search-and-command-bar` MODIFIED) — `/v1/search` becomes
   semantic KNN with exact-substring matches pinned on top, duplicate-folded;
   client `/search` page and ⌘K palette search as-you-type (debounced), grouped
   exact vs semantic, keyboard-navigable.
3. **Unique-card board** (`card-board` MODIFIED) — list endpoint folds duplicate
   groups (newest canonical, ×N stack badge); inspector shows the group; infinite
   scroll replaces the Load-more click; image rendering polish (aspect-ratio
   placeholders, skeletons, broken-image fallback); motion pass.
4. **Semantic graph edges** (`knowledge-graph` MODIFIED) — KNN-derived edges
   materialized into the existing `related` RELATION table with `kind: 'semantic'`,
   rendered distinctly in the graph view.
5. **Weave** (`weave` NEW) — `POST /v1/weave {card_ids, intent?}`: Cerebras
   `gemma-4-31b` (strict-JSON, existing provider chain) synthesizes the selected
   cards into a new note card tagged `woven` with source ids in metadata; UI action
   from the inspector's related rail and from search results.

## Impact

- Affected specs: `semantic-substrate` (new), `weave` (new), `card-board`,
  `search-and-command-bar`, `knowledge-graph` (modified)
- Affected code — `../mymind-api`: `src/schema.surql`, `src/embed.ts` (new),
  `src/dedupe.ts` (new), `src/routes/{search,cards,graph}.ts`,
  `src/routes/weave.ts` (new), `src/enrich/queue.ts`, `src/enrich/llm.ts`,
  `scripts/backfill-semantics.ts` (new), tests
- Affected code — this repo: `reflex_mymind/api.py`,
  `state/{board,search}.py`, `components/{masonry,card,inspector,command_bar}.py`,
  `pages/{board,search,graph}.py`, `theme.py`, unit + e2e tests
- Non-goals: corpus re-sync / extension cutover / DNS (stay in
  `go-live-hosted-corpus`); chat-with-corpus UI; embedding-model self-hosting
  beyond the in-process ONNX runtime; graph-view scale redesign (node `LIMIT 500`
  stands)
- Depends on: nothing blocked — fully buildable and verifiable against the local
  stack. Production backfill is a one-command runbook appendix (tasks phase 6),
  run whenever the box corpus is next touched.
