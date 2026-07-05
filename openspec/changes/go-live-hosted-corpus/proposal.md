# Go Live: Hosted Corpus, Cutover, and Full-Corpus Board

## Why

The migration to the self-hosted stack is **90% done and stalled at the last mile** —
verified live on 2026-07-05:

| Where | State (verified) |
|---|---|
| Hetzner box `byoa` (178.105.136.131) | Coolify + Traefik up; `mymind-api` + `mymind-surreal` (RocksDB, file-backed) running since **Jul 1** |
| Hosted SurrealDB | **3,250 cards / 16 users** — a clean Jul-1 import; 3,130 cards already claimed by `user:ompesh45fnskawn3w6xc` (`itsmxzou@gmail.com`) |
| Supabase (`quxaamiuzdzpzrccohbu`) | **Still the live store**: 3,274 rows (3,213 active), newest card **Jul 4** — the browser extension still writes here daily |
| DNS / routing | **Nothing public**: no Traefik route to the api, no subdomain points at the box, Reflex client never deployed |
| Reflex board | Fetches only the **first 100 cards** — no load-more; the corpus is 3,161 |

So: data forks daily (Supabase +~31 cards since the snapshot), the hosted stack is
unreachable, and even pointed at the full corpus the client would show 3% of it.

## What Changes

1. **Corpus refresh** — re-sync hosted Surreal from live Supabase (truncate + full
   re-import + re-claim to the owner user), with count verification. Supabase freezes
   during the window (user stops capturing; ~15 min).
2. **Production cutover** — DNS A records via Spaceship API (`mind.mxzou.com` client,
   `api.mxzou.com` api) → Coolify/Traefik routes with HTTPS → deploy this repo's
   production image to Coolify (`API_BASE=http://mymind-api:3000` private) → repoint the
   browser extension from Supabase to `api.mxzou.com` → nightly cold-backup mirror
   (`backup-to-supabase.ts`) as a scheduled job on the box.
3. **Full-corpus board** (`card-board` MODIFIED) — incremental loading (load-more /
   infinite scroll) so all ~3.2k cards are browsable with the visual quality of the
   existing masonry; scroll performance stays smooth on an image-heavy corpus.

## Impact

- Affected specs: `hosted-corpus` (new), `production-cutover` (new), `card-board` (modified)
- Affected code: `reflex_mymind/state/board.py`, `reflex_mymind/api.py`,
  `reflex_mymind/components/masonry.py` (load-more); no other client code
- Cross-repo/infra (tracked as tasks here, executed on the box / `../mymind-api`):
  import + claim scripts, Coolify services, Spaceship DNS, extension config
- After cutover: Surreal is the single source of truth; Supabase is a cold nightly
  mirror only (matches `mymind-api` `productionize-backend` intent)
- Depends on: `finalize-structure-tests-and-deploy` built the production image
  (Dockerfile/Caddyfile — done); its open task 5.2 (Coolify provisioning) is subsumed
  by this change's cutover tasks
