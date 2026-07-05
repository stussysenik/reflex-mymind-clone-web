## ADDED Requirements

### Requirement: Client served from the self-hosted box over HTTPS with websockets
The Reflex client SHALL be deployed as a single container (exported static frontend +
Reflex backend on one port) on the existing Coolify/Hetzner box, served over HTTPS on a
Coolify-managed domain with websocket upgrade working end-to-end.

#### Scenario: App is reachable and interactive in production
- **WHEN** a browser opens the production URL
- **THEN** the page is served over HTTPS, the Reflex websocket connects, and an
  authenticated user's board renders live data

### Requirement: Private data path
In production the Reflex backend SHALL reach `mymind-api` over the box's private
network (`API_BASE` set to the internal service URL), so the only public surface added
by this client is its own HTTPS/WSS endpoint; SurrealDB remains without any public
port, per the backend deployment spec.

#### Scenario: API traffic stays on-box
- **WHEN** the deployed client performs any card/search/graph operation
- **THEN** the request travels over the internal network to the API, not over the
  public internet

### Requirement: Production image excludes dev tooling
The production image SHALL contain only runtime dependencies (`reflex`, `httpx`) —
no pytest, respx, Playwright, or browsers.

#### Scenario: Image is runtime-only
- **WHEN** the production image is built
- **THEN** dev-group dependencies are absent from it

### Requirement: Restart survival
The client service SHALL come back healthy after a container restart with no manual
intervention, and users re-authenticate at most (JWT lives in browser LocalStorage;
the client holds no server-side persistence).

#### Scenario: Service restarts cleanly
- **WHEN** the client container is restarted
- **THEN** the production URL serves the app again, the websocket reconnects, and a
  user with a stored valid JWT lands on their board without signing in again
