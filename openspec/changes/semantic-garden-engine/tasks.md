# Tasks — semantic-garden-engine

Executor notes: work phase-by-phase; each phase ends with a binary verification —
do not proceed on red. The local stack is SurrealDB (memory) + `../mymind-api`
(`bun dev`, port 3001) + this app (`reflex run`); `scripts/e2e.sh` documents the
env. `CEREBRAS_API_KEY` is set in `../mymind-api/.env`; `NVIDIA_NIM_API_KEY` is
empty locally — weave tests must therefore mock the provider chain or hit Cerebras
live, never depend on NIM.

## 0. Prove the runtime bet (../mymind-api)
- [x] 0.1 Add `fastembed` to `../mymind-api`; spike `src/embed.ts`:
      `embed(texts: string[]) => Promise<number[][]>` using bge-small-en-v1.5;
      assert 384 dims, unit-norm ~1.0, and cosine("bauhaus poster",
      "bauhaus design movement") > cosine("bauhaus poster", "chocolate recipe")
      in a `bun test`. If fastembed fails under Bun, fall back to
      `@huggingface/transformers` (WASM) behind the same function signature and
      record which won here: **fastembed@2.1.0 (onnxruntime-node) — real bge-small
      runs in Bun; same-topic cosine 0.827 > off-topic 0.429**. Runtime caveat:
      onnxruntime-node's native session destructor panics (C++ exception) during
      `bun test`'s process teardown, corrupting the exit code (133) even when all
      tests pass; a plain `bun run` unloads cleanly (exit 0). So the model's
      CORRECTNESS is proven by `bun run src/embed.smoke.ts` (`npm run test:embed`,
      self-controlled exit code) while `bun test` covers pure logic (cosine, dupe,
      fold, routes with `embed` mocked) and stays exit-honest. Vectors are
      L2-normalized in `embed()` so unit-norm holds by construction and HNSW COSINE
      is well-posed.
- [x] 0.2 Enable the HNSW index in `src/schema.surql` (DIMENSION 384 DIST COSINE);
      fresh local Surreal boots the schema clean. Verified: `surreal import` exits 0,
      `INFO FOR TABLE card` shows `card_vec` HNSW index (dimension-enforcing).
      Required compat fix: Surreal 3.x renamed `string::is::email` →
      `string::is_email` (old path is a fatal parse error that aborted the whole
      schema import).

## 1. Substrate: dedupe + embeddings at write time (../mymind-api)
- [x] 1.1 `src/dedupe.ts`: pure `dupeKey(card)` per design D2 (URL normalization
      table + note hash); exhaustive unit tests (tracking params, www, trailing
      slash, fragment, query-order stability, note whitespace/case) — 8 tests green
- [x] 1.2 Schema: `dupe_key option<string>` + index, `duplicate_of
      option<record<card>>`, `dupe_count int DEFAULT 1`; `related` gains
      `kind string DEFAULT 'manual'`. Also: `related` gained an owner-scoping
      PERMISSIONS clause (`WHERE in.user_id = $auth`) so semantic edges are
      visible in `/graph`; `dupe_count`/`score` added to CardSchema + serializer.
- [x] 1.3 `foldGroup(db, dupeKey)` in `src/dedupe.ts`: newest-ACTIVE-canonical
      election per design D2; 3 integration tests green (new dupe → canonical;
      canonical archived → re-election; last member → dupe_count 1, duplicate_of
      NONE). Gained optional `ownerId` for system-connection (backfill) scoping.
- [x] 1.4 Wire write paths: POST /cards sets `dupe_key` + folds; PATCH re-keys +
      re-folds when title/content changed; archive/restore/delete re-fold the
      affected key; enrichment settle (`queue.ts`) recomputes `embeddingText` →
      embedding → semantic edges (D4). PATCH re-embeds via fire-and-forget
      `enqueueReembed`. Shared KNN + edge logic lives in `src/semantic.ts`.
- [x] 1.5 `scripts/backfill-semantics.ts`: pages of 200 — set dupe_key, fold all
      groups (per user), embed all cards missing embeddings, then materialize
      semantic edges over the complete corpus; idempotent (second run = no net
      change); prints total/unique/edges counts.
- [x] 1.6 Verify (`scripts/backfill-verify.ts`, self-exit): seed 26 cards incl.
      planted ×5 + ×3 groups + related notes → run REAL backfill → 26 active →
      20 unique, ×5 folds (dupe_count 5, fold=0 shows 5), 71 semantic edges with
      the two Bauhaus notes mutually linked, idempotent (run 2: 0 embedded, 71
      edges). `bun test` 16/0 green + typecheck clean. KNN syntax nailed:
      SurrealDB 3.x `<|k,ef|>` (HNSW index); `<|k|>` removed; WHERE composes.
      Fixed a Float32Array→CBOR-bytes serialization bug in `embed()`
      (typed-array rows must be plain `number[]` for `array<float>`).

## 2. API surfaces (../mymind-api)
- [x] 2.1 `GET /v1/cards` (`cards.ts`): default fold — active view filters
      `duplicate_of IS NONE`, returns `dupe_count`, `total` = canonicals;
      `fold=0` returns raw; archived/deleted views always raw (D2 scope rule)
- [x] 2.2 `GET /v1/search` (`search.ts`): rewrite per design D3 — exact pin +
      KNN (padded k=120, canonical filter + hydrate), folded, ≤ 60,
      `{cards, exact_ids}`, Card schema gains `score`/`dupe_count`. Shared KNN
      pipeline: `knn` → `pickCanonical` → `hydrate` in `src/semantic.ts`.
- [x] 2.3 `GET /v1/cards/:id/similar?k=` and `GET /v1/cards/:id/group` (D4) —
      similar uses the stored vector, excludes self + own group; group returns
      members canonical-first via `(duplicate_of IS NONE) AS is_canonical`.
- [x] 2.4 `POST /v1/weave` (`routes/weave.ts`): per design D5 — 2..12 ids,
      caller-scoped fetch, `llm.ts` strict-JSON `{title,content,tags[]}`
      (`weaveCards`, no heuristic — throws → 502), creates note card
      (`tags + ['woven']`, `metadata.sources`, `enrichment_status='done'`), folds
      it + fire-and-forget re-embed, returns the Card; 422 on foreign/bad ids.
- [x] 2.5 `GET /v1/graph`: include `kind` on edges (default `'manual'`)
- [x] 2.6 Route tests (`src/routes.test.ts`, `bun test`): fold semantics, search
      exact-pin + semantic-without-substring + fold, similar excludes self/group,
      group canonical-first, weave happy (llm mocked) + 502 + 422 foreign;
      OpenAPI doc builds with all routes. Full suite: **25 pass / 0 fail**,
      exit-honest; typecheck clean. Tests mock only `embed`/`embedOne` (spread the
      real module to avoid mock leak) + `weaveCards`; KNN/fold/hydrate run for real
      against the ephemeral Surreal HNSW index.

## 3. Client core: search, fold, related, weave (this repo)
- [x] 3.1 `api.py`: `Card` gains `dupe_count: int = 1`, `score: float = 0.0`;
      `search()` → `(cards, exact_ids)`; added `similar(k=8)`, `group()`,
      `weave(intent)`. respx tests cover each transform incl. `exact_ids` default,
      `k` param, and blank-intent omission (17/0 green in `test_api_client.py`).
- [x] 3.2 `state/search.py`: as-you-type — `set_query` bumps `seq` + schedules a
      background `run_search(seq)` (350 ms debounce, `MIN_CHARS=2`); the seq guard
      (`is_current`) is checked after the debounce AND after the response so a
      slow reply can never overwrite a newer query. Pure guards `should_search` /
      `is_current` unit-tested in `test_transforms.py`.
- [x] 3.3 `pages/search.py`: "Exact" / "By meaning" sections, ×N fold badges,
      loading spinner + no-results states; result click opens the inspector via
      `BoardState.focus_card`.
- [x] 3.4 `components/command_bar.py`: same debounced search inline; grouped
      results; ↑/↓ highlight (`UIState.command_highlight`) + Enter opens; existing
      commands intact.
- [x] 3.5 Board fold UX: `_stack_badge` ×N chip on `dupe_count > 1` cards
      (`components/card.py`); inspector group strip via `api.group()` with
      click-to-switch (`_group_strip` in `inspector.py`, `load_group`/
      `group_members` in `board.py`).
- [x] 3.6 Inspector related rail: `load_related` calls `api.similar(k=8)` on open;
      thumbnail rail (`_related_rail`); clicking a thumbnail re-focuses the
      inspector on that card.
- [x] 3.7 Weave: "Weave" action on the related rail (`weave_current`) + on search
      results (`_weave_bar` → `weave_results`); `weaving` spinner state; woven card
      prepends via pure `prepend_card` (de-duped) with `arrived_id` arrival
      highlight (`mm-arrived`). Errors surface in a new dismissible board error
      banner (`_error_banner` + `dismiss_error`) — the spec assumed one existed but
      only `AuthState.error` was rendered; added it for `BoardState.error`. Unit
      tests: `prepend_card` success prepend + de-dupe + non-mutating input (the
      failure-untouched guarantee).
- [x] 3.8 Gate: `ruff check` + `ruff format` clean; `pytest` 57/0 green (offline,
      respx-mocked); `reflex compile` succeeds.

## 4. Explorer polish (this repo)
- [x] 4.1 Infinite scroll: shell script (`layout.py`) runs one IntersectionObserver
      (`rootMargin 600px`) over `#mm-load-sentinel`, clicking hidden
      `#mm-load-trigger` (→ `BoardState.load_more`, which no-ops when exhausted). A
      MutationObserver re-attaches when the sentinel re-renders; the sentinel only
      exists while `has_more`, so it self-disconnects at end-of-corpus. Visible
      "Load more" button kept as no-JS fallback.
- [x] 4.2 Image rendering: `scrape.ts` picks `og:image:width/height` (`posInt`),
      `queue.ts` stores `metadata.image_width/height` only for the *verified*
      image; client derives `Card.image_aspect` ("W / H") and the card image gets
      `aspect-ratio` (no masonry reflow) + `mm-skeleton` shimmer-until-paint.
      On-error fallback REUSES the existing delegated capture-phase image-hide net
      in `layout.py` (string `onerror` is dropped by Reflex). API typecheck +
      `bun test` 25/0 green.
- [x] 4.3 Skeletons: `skeleton_grid()` mirrors the masonry `column-count` with
      deterministic varied heights on first load; foot shimmer strip while a page
      appends (`mm-skeleton`).
- [x] 4.4 Motion pass (CSS-only, `custom.css`): card-enter fade+rise staggered ≤ 12
      (`nth-child`); inspector `mm-inspector` scale-fade; woven `mm-arrived` ring
      pulse (cleared by `arrived_id`); all collapsed under
      `prefers-reduced-motion: reduce`.
- [x] 4.5 Graph (2D SVG, design D6's canonical layout): `layout_graph` emits
      per-edge `kind`/`weight`; semantic edges render dashed + reduced opacity,
      stroke width tracks weight; legend chip distinguishes manual vs semantic. 3D
      JSON edge format left as 2-tuples (keeps its determinism test intact).

## 5. Verification (binary, local stack)
- [x] 5.1 Both suites green: `bun test` (../mymind-api) **25 pass / 0 fail** (the
      `TimeoutOverflowWarning` spam is the documented 30-day-JWT setTimeout noise,
      not a failure), `tsc --noEmit` clean; client `pytest tests/unit` **58 pass**,
      `ruff check` clean, `reflex run` compiles + serves (frontend build =
      export-able; `reflex export` was confirmed clean earlier and no client code
      changed since). Stack for §5 runs isolated: a dedicated in-memory Surreal on
      :8200 + the API on :3001 (`SURREAL_URL` overridden) + `reflex run` on
      :3005/:8011 — kept off :8000/:3000, which a sibling `reflex-perplexica` dev
      stack squats.
- [ ] 5.2 Golden journey passes. A new **semantic journey** in
      `tests/e2e/test_golden_journey.py` seeds two related notes, waits for enrichment,
      then drives: **semantic search by meaning** → open → **related rail populates** →
      **weave** → **woven note on the board**. It is NOT yet green — see the two
      root-caused bugs below. Test-harness fixes already landed: (a) each test runs on
      a fresh per-run account (enrichment rewrites title AND content, so identity is
      the *enriched* title read back from the API, not a marker). (b) The fixture's
      embedding-readiness gate was a **no-op** (`len(resp.json())` counted dict keys,
      always ≥1) — fixed to `…json().get("cards", [])` so it truly waits for `/similar`
      to return neighbours. (c) Weave is confirmed against the API and retried with
      backoff (live Cerebras, no heuristic fallback → transient 429s).
      Two REAL bugs were found and one fixed while chasing the "flake" (which was NOT
      suite-ordering — it fails in isolation):
        • FIXED (../mymind-api `src/surreal.ts`): a 30-day token made the SurrealDB
          SDK schedule an auth-renewal `setTimeout` ~30 days out, overflowing Bun's
          32-bit ceiling (~24.8 d) → clamped to 1ms → tight re-auth loop that pegged
          the event loop, hammered Surreal, and STARVED the in-process ONNX embedder
          so cards settled `done` with no vector (1.3 GB of `TimeoutOverflowWarning`).
          `expiryMargin: 10d` keeps the renewal delay in 32-bit range; token lifetime
          unchanged. Verified: 0 overflow warnings, embeddings materialise reliably.
          NOTE: this is a PRODUCTION bug (prod uses 30-day tokens) — redeploy needed.
        • OPEN (../mymind-api, blocks 5.2): user-scoped HNSW KNN (`/similar`, and the
          "By meaning" KNN in `/search`) returns neighbours for ~1s after enrichment
          settles, then permanently returns `{cards: []}`. Card state is UNCHANGED
          (embedding present, dupe_key/duplicate_of/archived all stable) and the SAME
          KNN via the root/system connection still returns 8 — so the record-level
          PERMISSIONS + `embedding <|k,ef|>` operator in `semantic.ts::knn` stop
          composing shortly after the index settles. `load_related` fires once, lands
          in the permanent-empty window, and never retries → the related rail stays
          empty. This is the true cause and needs its own change in ../mymind-api.
- [x] 5.3 Dedupe truth (`test_dedupe_fold_and_reelection`): a planted ×5 group
      (five identical URLs — dupe_key derives from the URL, which enrichment never
      rewrites) shows **once** on the board badged **×5**; `fold=0` returns 5;
      archiving the canonical **re-elects** a new one (id changes) and stays folded
      at ×4 — verified at both the API and the board.
- [x] 5.4 Scroll-perf sanity (`tests/e2e/test_scroll_perf.py`): 450 image cards
      seeded straight into Surreal (bypassing ~450 Cerebras calls), each with og
      dimensions. Infinite scroll appends all three pages (loads 450); **every
      display image carries a non-`auto` CSS `aspect-ratio`** (direct proof loads
      can't reflow — the 12px favicon is a second `<img>` and correctly excluded);
      total CLS ≈ **0.124 < 0.25** (residual is CSS-column masonry re-balancing on
      append, inherent to that layout, not image reflow).

## 6. Production runbook (ops appendix — NOT a blocker for archive)
- [ ] 6.1 Redeploy `mymind-api` image (ships substrate + routes); container RSS
      < 1 GiB after warm-up
- [ ] 6.2 Run `backfill-semantics.ts` over the SSH tunnel against hosted Surreal;
      record counts (expect ≈ 2,996 unique of ≈ 3,213 active, post-resync
      numbers may differ); spot-check `Bauhaus` folds and semantic search
      returns sane neighbors on the real corpus; TUNE the semantic-edge
      threshold here (design D4) and record it: ______
- [ ] 6.3 Redeploy the client image; browse `https://mind.mxzou.com`: unique
      board, semantic search, related rail, one real weave
