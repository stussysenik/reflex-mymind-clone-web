# Tasks — go-live-hosted-corpus

## 1. Full-corpus board (client code — start here, testable offline)
- [x] 1.1 `state/board.py`: add `offset`/`has_more`; `load_more` event appends the
      next page (200/page) using the existing `api.list_cards(limit, offset)`;
      view/filter changes reset paging
- [x] 1.2 Board foot: **Load more** control rendered only while `has_more`; wire to
      the masonry so appended cards join the columns without layout reset
- [x] 1.3 Unit tests (pytest + respx): append merges without duplicates, exhaustion
      clears `has_more`, view switch resets pages (`tests/unit/test_paging.py`)
- [ ] 1.4 Verify against local api seeded >2 pages; then (post-cutover) against the
      full corpus: rendered total equals api total
      — local half DONE (450-card seed: 200 → 400 → 450 via Playwright, control
      gone at exhaustion); production half blocked on phase 3.
      Found + fixed en route: `../mymind-api` cards route ordered by `created_at`
      alone, so offset pages skip/duplicate rows on timestamp ties — added
      `id DESC` tiebreak (`src/routes/cards.ts`); must ship with the api redeploy
      in 3.2

## 2. Corpus sync (from `../mymind-api`, over SSH tunnel to the box)
- [ ] 2.1 (USER) Freeze captures — stop using the extension for the window
- [ ] 2.2 Measure Supabase counts at freeze (total / active / deleted / owner-active)
      and record them in the change
- [ ] 2.3 Tunnel hosted Surreal (`ssh hetzner -L 8001:mymind-surreal-ip:8000`), run
      `import-from-supabase.ts --truncate` against it
- [ ] 2.4 Re-claim ownership: `UPDATE card SET user_id = user:ompesh45fnskawn3w6xc
      WHERE user_id = '88d6746f-08b4-48e4-930b-b05beab2b7f2'`
- [ ] 2.5 Verify counts match 2.2 exactly; spot-check newest capture; re-run 2.3 if
      drifted (idempotent)

## 3. DNS + routing
- [x] 3.1 Spaceship API: A records `mind.mxzou.com` + `api.mxzou.com` →
      178.105.136.131; confirm propagation (zone snapshot taken first; 6 existing
      records untouched, both new records resolving publicly)
- [x] 3.2 ~~Coolify~~ Traefik route + HTTPS for `api.mxzou.com`; `GET /health` 200
      over the public domain with a valid Let's Encrypt cert.
      Reality deviation: `mymind-api` is hand-run docker (not a Coolify service),
      so routing is a Traefik dynamic file
      (`/data/coolify/proxy/dynamic/mymind-api.yaml`) and `coolify-proxy` was
      joined to `mymind-net` (re-join needed if the proxy container is ever
      recreated). Also redeployed the api image from the current checkout —
      ships the ORDER BY tiebreak fix (1.4) + Cerebras/NIM enrichment keys
      (env at `/data/mymind-api.env`, chmod 600); corpus verified intact after.
- [x] 3.3 Client deployed: image `reflex-mymind:prod` built ON the box (no git
      remote → no Coolify git flow; context at `/data/reflex-mymind-build`) with
      build arg `API_URL=https://mind.mxzou.com`, run as `mymind-client` on
      `mymind-net` with `API_BASE=http://mymind-api:3000`; routed via
      `/data/coolify/proxy/dynamic/mymind-client.yaml`. Two Dockerfile bugs fixed
      en route: `/app` root-owned (backend can't mkdir `.web`) and `mv` into
      pre-existing `/srv` nesting the site at `/srv/client`
- [ ] 3.4 Browser check on `https://mind.mxzou.com`: sign in as owner, full board
      renders, load-more walks the corpus
      — smoke half DONE with a disposable account (signup → board over
      `wss://mind.mxzou.com/_event`, capture renders, zero console errors);
      owner sign-in + full-corpus walk needs the owner password and fresh data,
      so it lands with phase 2

## 4. Extension cutover + backup
- [ ] 4.1 Repoint `mymind-clone-web/extension/` to `POST https://api.mxzou.com/v1/cards`
      with an owner bearer token; capture a test page; confirm it lands in Surreal
      and NOT in Supabase
- [ ] 4.2 Nightly cron on the box: `backup-to-supabase.ts` (Surreal → Supabase
      mirror); run once manually and verify upsert count
- [ ] 4.3 (USER) Resume normal capturing

## 5. Declare
- [ ] 5.1 Run `scripts/e2e.sh` against `https://mind.mxzou.com` — golden journey green
- [ ] 5.2 Update README deploy section with the live domains; mark
      `finalize-structure-tests-and-deploy` task 5.2/5.3 superseded-by-this-change
- [ ] 5.3 Ship the dedupe report (2,996 unique / 3,213 active; group listing) as an
      artifact for future in-app folding
