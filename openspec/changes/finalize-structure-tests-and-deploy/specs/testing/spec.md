## ADDED Requirements

### Requirement: Offline unit suite for the API client
The project SHALL have a pytest unit suite under `tests/unit/` that runs with no
network, no browser, and no running Reflex app, covering every function in `api.py`
via mocked httpx transport (respx): HTTP method, path, auth header, request payload,
and response parsing into the Pydantic models.

#### Scenario: Route mapping is verified
- **WHEN** the unit suite runs
- **THEN** each `api.py` function is asserted to issue the correct method and `/v1`
  path with `Authorization: Bearer <token>` (auth routes excepted) and to return the
  parsed model

#### Scenario: Errors are normalized
- **WHEN** the mocked API returns a non-2xx response
- **THEN** the client raises `ApiError`, and a 401 is distinguishable by the caller so
  state can route to re-auth

### Requirement: Unit coverage of product-critical transforms
The unit suite SHALL cover the pure transforms the product depends on: capture type
inference from user input, unknown card-type fallback rendering data, the optimistic
update/rollback merge, and the deterministic graph layout.

#### Scenario: Unknown type never breaks rendering data
- **WHEN** a card whose `type` is outside the known set is passed through the type
  label/fallback helpers
- **THEN** they return a usable neutral label rather than raising or mis-rendering

#### Scenario: Graph layout is deterministic
- **WHEN** the layout function is applied twice to the same graph data
- **THEN** it yields identical node positions

### Requirement: E2E golden journey against the live stack
The project SHALL have a Playwright (Python) E2E suite under `tests/e2e/`, invoked by a
single script (`scripts/e2e.sh`), that drives a real browser against the live local
stack (SurrealDB + mymind-api + this app) through the product's golden journey: sign in
→ capture a URL → the pending card appears instantly → enrichment settles within the
app's own polling bound (heuristic enrichment acceptable; no AI key required) → open
the card in the inspector → find the card via search → archive → restore → the graph
page renders nodes.

#### Scenario: The golden journey passes
- **WHEN** `scripts/e2e.sh` runs against the live stack
- **THEN** every step of the journey is asserted in the browser and the suite exits 0

#### Scenario: E2E is a pre-deploy gate
- **WHEN** a production deploy is prepared
- **THEN** the E2E suite has passed against the current code before the image is shipped

### Requirement: CI quality gate
CI SHALL gate every push and pull request on: `ruff check`, `ruff format --check`, the
offline unit suite (`pytest tests/unit`), and a successful `reflex export` frontend
build. The E2E suite SHALL NOT run in CI.

#### Scenario: A failing unit test blocks the change
- **WHEN** a pushed commit breaks a unit test
- **THEN** the CI run fails
