# api-client Specification

## Purpose
TBD - created by archiving change build-reflex-mymind-clone. Update Purpose after archive.
## Requirements
### Requirement: Typed async client for the full /v1 surface
The system SHALL provide an async `httpx`-based client module exposing one function per
`mymind-api` `/v1` route (auth signup/signin; cards list/create/get/patch/delete/archive/
restore; search; graph), returning typed results parsed into the `Card` model where
applicable. The client SHALL read its base URL from an `API_BASE` setting (default
`http://localhost:3001`).

#### Scenario: Card list parsed into typed models
- **WHEN** `list_cards` is called with a valid token
- **THEN** the client issues `GET /v1/cards/` with the bearer token
- **AND** returns the parsed `cards` as `Card` instances and the integer `total`

#### Scenario: Base URL is configurable
- **WHEN** the `API_BASE` environment variable is set
- **THEN** all client requests target that base URL instead of the default

### Requirement: Bearer token on every protected request
The client SHALL attach `Authorization: Bearer <token>` to every `/v1` request except
the two auth routes, using the token passed by the caller (sourced from state).

#### Scenario: Protected call carries the token
- **WHEN** any cards/search/graph function is called with a token
- **THEN** the outgoing request includes the `Authorization: Bearer <token>` header

#### Scenario: Auth routes carry no token
- **WHEN** `signin` or `signup` is called
- **THEN** the request body is `{email, password}` and no Authorization header is sent

### Requirement: Normalized error handling with 401 signalling
The client SHALL raise a typed `ApiError` carrying the HTTP status and a message for any
non-2xx response, and SHALL surface 401 distinctly so callers can trigger re-authentication.

#### Scenario: Unauthorized response is distinguishable
- **WHEN** a protected request returns HTTP 401
- **THEN** the client raises an `ApiError` whose status is 401

#### Scenario: Conflict on signup is surfaced
- **WHEN** `signup` returns HTTP 409
- **THEN** the client raises an `ApiError` exposing the server `error` message

### Requirement: Card creation and lifecycle calls
The client SHALL support creating a card (`POST /v1/cards/` with `{type, url?, title?,
content?, image_url?, metadata?}`), fetching one (`GET /v1/cards/{id}`), patching
(`PATCH` with `{title?, content?, tags?}`), deleting, archiving, and restoring.

#### Scenario: Create returns a pending card
- **WHEN** `create_card` posts a new note or URL card
- **THEN** the returned `Card` includes the server-assigned `id` and `enrichment_status`

#### Scenario: Lifecycle calls target the correct routes
- **WHEN** archive/restore/delete are called for a card id
- **THEN** the client issues `POST /v1/cards/{id}/archive`, `POST /v1/cards/{id}/restore`,
  or `DELETE /v1/cards/{id}` respectively

