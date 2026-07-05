# Tasks — Finalize Structure, Tests, and Deploy

## 0. Spec hygiene (prerequisite — populate the source of truth)

- [ ] 0.1 (USER) Complete the last open task of `add-media-inspector-and-ia-reskin`
      (5.1: sign in as `itsmxzou@gmail.com`, board renders the real corpus in the iA skin)
- [x] 0.2 Archive `build-reflex-mymind-clone` (`openspec archive`) — its seven capability
      deltas land in `openspec/specs/`
- [ ] 0.3 Archive `add-media-inspector-and-ia-reskin` — `media-inspect` lands and
      `card-board` is updated; verify `openspec list --specs` shows all eight capabilities

## 1. Final structure — state package split (mechanical, no behavior change)

- [x] 1.1 Create `reflex_mymind/state/` and move each class into its module:
      `auth.py` (AuthState), `board.py` (BoardState), `search.py` (SearchState),
      `graph.py` (GraphState), `ui.py` (UIState); shared constants/helpers move with
      their owning module
- [x] 1.2 `state/__init__.py` re-exports the five classes; delete `state.py`
- [x] 1.3 Grep-verify every `from .state`/`from ..state` import site still resolves;
      `uv run ruff check .` clean
- [x] 1.4 Smoke-verify: production compile boots clean (every page compiled, build OK);
      board, search, graph, auth pages render. Interactive capture + inspector covered
      by the E2E golden journey (§3) and the deploy verify (5.3)

## 2. Unit test harness (offline)

- [x] 2.1 Add dev deps: `pytest`, `pytest-asyncio`, `respx`; configure pytest in
      `pyproject.toml` (`tests/unit` as default testpath, asyncio mode auto)
- [x] 2.2 `tests/unit/test_api_client.py`: respx-mocked coverage of every `api.py`
      function — method, `/v1` path, Bearer header, payload, model parsing
- [x] 2.3 `tests/unit/test_api_errors.py`: non-2xx → `ApiError`; 401 distinguishable
      for the re-auth path
- [x] 2.4 Extract pure helpers where logic is inline in handlers (type inference,
      unknown-type fallback, optimistic merge/rollback, graph layout) — same module,
      handlers become thin wrappers; no behavior change
- [x] 2.5 `tests/unit/test_transforms.py`: cover the four transforms (incl. graph
      layout determinism and unknown-type fallback)
- [x] 2.6 `tests/unit/test_import_rules.py`: assert the layer import rules
      (view never imports api/httpx; api never imports reflex). Revealed + fixed two
      real violations (nav→CARD_TYPES moved to theme; card/masonry Card under
      TYPE_CHECKING); spec clarified to a runtime-coupling rule
- [x] 2.7 `uv run pytest tests/unit` green offline (network disabled) — 34 passed

## 3. E2E golden journey (live stack, scripted local gate)

- [x] 3.1 Add dev dep `playwright` (+ `pytest-playwright`); browser install handled
      inside the script, not at `uv sync`
- [x] 3.2 `scripts/e2e.sh`: checks the stack is up (api `/health`), starts `reflex run`
      if needed, runs `pytest tests/e2e`, tears down what it started
- [x] 3.3 `tests/e2e/test_golden_journey.py`: sign in → capture URL → pending card
      appears → enrichment settles within the app's polling bound (heuristic-only, no
      NIM key) → open inspector → search finds the card → archive → restore → graph
      renders nodes; use a dedicated test account, clean up the created card
      (collects clean; selectors track the live DOM)
- [ ] 3.4 (USER / live-stack) Run the gate green: `scripts/e2e.sh` needs SurrealDB +
      mymind-api up and a test account (`E2E_EMAIL`/`E2E_PASSWORD`)

## 4. CI gate

- [x] 4.1 Add the `pytest tests/unit` step to `.github/workflows/ci.yml` between
      format-check and export. Full CI sequence verified locally (ruff check + format
      + pytest 34✓ + reflex export all green)
- [ ] 4.2 (USER) Push and verify the workflow passes on GitHub (outward-facing; local
      dry-run of the exact CI steps is green)

## 5. Production container + deploy (Coolify/Hetzner)

- [~] 5.1 `Dockerfile` (runtime-only: `uv sync --no-dev`, `reflex export`, single-port
      serve via Caddy) + `.dockerignore` + `Caddyfile` written to Reflex's production
      one-port pattern (static path `.web/build/client` confirmed). **Local build/run
      verification pending** — no docker daemon in this environment (USER-run):
      `docker build --build-arg API_URL=http://localhost:8080 -t mymind-web .` then
      `docker run -p 8080:8080 -e API_BASE=http://host.docker.internal:3001 mymind-web`
- [ ] 5.2 (USER-assisted) Provision the Coolify service on the Hetzner box from this
      repo, joined to the api/surreal network; set `API_BASE=http://api:3001`; attach
      a domain with HTTPS + websocket upgrade
- [ ] 5.3 Verify in a real browser against the production URL: sign in, board renders
      the corpus, capture + enrichment work; restart the container and confirm
      recovery with the stored JWT (deployment spec scenarios)

## 6. Docs + config refresh

- [x] 6.1 README: replace the Reflex Cloud deploy section with the self-hosted
      topology (diagram: browser ⇄ Reflex ⇄ api ⇄ surreal), document `tests/`,
      `scripts/e2e.sh`, and the canonical tree
- [x] 6.2 `openspec/config.yaml` context: drop "Reflex Cloud eventual", record the
      Hetzner/Coolify target and the test gates
- [x] 6.3 `.env.example` confirmed complete (still `API_BASE` only) — final
      `ruff` + `pytest` green (E2E is the live gate). Change ready to archive once the
      USER/live tasks (0.1, 3.4, 4.2, 5.1 build, 5.2, 5.3) are done
