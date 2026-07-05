# Design — go-live-hosted-corpus

## Context (all verified live, 2026-07-05)

- Supabase is still written to daily by the browser extension
  (`mymind-clone-web/extension/` → Supabase REST). Newest card Jul 4.
- Hosted Surreal (`mymind-surreal`, RocksDB volume) holds the Jul-1 snapshot with the
  ownership claim already applied once: `88d6746f-…` (Supabase UUID) →
  `user:ompesh45fnskawn3w6xc` (`itsmxzou@gmail.com`).
- Hosted stack has had **zero user traffic** since Jul 1 (no public route exists), so
  it contains no writes worth preserving beyond the snapshot itself.
- Existing tooling in `../mymind-api`: `scripts/import-from-supabase.ts`
  (`--truncate`, pages of 1000, marks `enrichment_status: 'done'`),
  `scripts/backup-to-supabase.ts` (incremental mirror), `src/schema.surql`.
- Card permissions are the auth layer: `FOR select … WHERE user_id = $auth` — imported
  string UUIDs are invisible until claimed to a `user:` record id.

## Decision 1 — Sync strategy: truncate + full re-import (not incremental delta)

Because the hosted instance has no post-snapshot writes, an incremental delta buys
nothing and costs a diff protocol. Full re-import from live Supabase is idempotent,
takes minutes at 3.3k rows, and structurally captures creates, updates, *and* deletes.

Sequence (run from `../mymind-api` checkout against the box over an SSH tunnel):
1. User stops capturing (extension freeze, ~15 min window).
2. `import-from-supabase.ts --truncate` with `SURREAL_URL` pointed at hosted Surreal.
3. Re-claim: `UPDATE card SET user_id = user:ompesh45fnskawn3w6xc WHERE user_id = '88d6746f-08b4-48e4-930b-b05beab2b7f2'`.
4. Verify: hosted counts equal Supabase counts captured at freeze (3,274 total /
   3,213 active as of Jul 4 — re-measured at freeze time); owner's active card count
   matches; spot-check newest card renders.

Junk stays put: demo-user and stray test-user rows import but remain invisible to the
signed-in owner (permissions filter). Migration moves data; it does not edit it. A
dedupe report (2,996 unique of 3,213 active; worst group `Bauhaus ×17`) ships as an
artifact for later in-app folding — out of scope here.

## Decision 2 — Expose the api publicly (`api.mxzou.com`)

The one-box design kept the api private (browser → Reflex client only). The browser
extension breaks that: it captures from arbitrary pages and needs a public endpoint.
Alternatives considered:

- **(chosen)** Traefik route `api.mxzou.com` → `mymind-api:3000`, HTTPS via Coolify.
  The api already authenticates every route with Surreal-minted JWTs; exposure adds
  no new auth surface. Client keeps using the private address.
- Proxy captures through the Reflex client backend — adds a capture route this client
  doesn't have, couples extension lifetime to client deploys. Rejected.
- Keep extension on Supabase + continuous reverse-sync — permanent fork machinery to
  avoid one DNS record. Rejected.

## Decision 3 — DNS via Spaceship API, subdomains of `mxzou.com`

`mind.mxzou.com` (client) + `api.mxzou.com` (api), A records → 178.105.136.131,
created through the Spaceship API (key already in `.env`). Apex stays on Vercel —
untouched. Coolify attaches the domains and provisions certificates.

## Decision 4 — Extension cutover, then Supabase demotion

The extension currently POSTs to Supabase REST with the anon key. Cutover = point it
at `POST https://api.mxzou.com/v1/cards` with a bearer token for the owner user
(30-day JWT per existing api behaviour). After cutover, nightly
`backup-to-supabase.ts` runs on the box (system cron in the `mymind-api` container's
host, simplest that works) — Surreal canonical, Supabase cold mirror, satisfying the
existing `productionize-backend` backup-mirror spec.

## Decision 5 — Full-corpus board: cursor-less offset paging, load-more first

The api already takes `limit`/`offset`; the client already types them
(`api.py:187`). The board simply never asks past 100. Minimal shape that meets
"show all my cards":

- Board state grows `offset` + `has_more`; a **Load more** sentinel at the grid foot
  fetches the next page (200/page) and appends — one new event handler, no new deps.
- Infinite scroll = the same handler fired by an intersection-observed sentinel; ship
  load-more first, wire the observer after it proves out (progressive enhancement,
  same state shape).
- Masonry stays CSS `column-count` (proven with the visual-first change). Images are
  already lazy (`loading="lazy"`); appending pages keeps DOM growth linear and
  scroll-driven — no virtualization until a measured problem appears (~3.2k cards of
  mostly-image tiles is within comfortable DOM range).

## Risks

- **Freeze discipline**: a capture during the import window lands in Supabase after
  the page walk passes it — mitigated by re-checking Supabase count at verify step;
  re-run import if drifted (idempotent).
- **cpx22 memory (3.7 GiB, ~2.1 available)**: import is streamed (pages of 1000) and
  Surreal is file-backed; headroom is adequate. Client container adds ~200 MB.
- **Extension token expiry (30 d)**: acceptable for now; re-login refreshes. Durable
  token is a `mymind-api` concern, out of scope.
