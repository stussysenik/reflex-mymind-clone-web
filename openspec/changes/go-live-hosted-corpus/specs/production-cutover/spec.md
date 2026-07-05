# Spec Delta: production-cutover

## ADDED Requirements

### Requirement: Public HTTPS endpoints route to the hosted stack
The production box SHALL serve the Reflex client at `https://mind.mxzou.com` and the
api at `https://api.mxzou.com`, both TLS-terminated by the box's proxy, with DNS A
records managed at the registrar pointing at the box. The client SHALL reach the api
over the private container network, never the public route.

#### Scenario: Client is publicly reachable
- **WHEN** a browser opens `https://mind.mxzou.com`
- **THEN** the login page renders over HTTPS and the websocket connects (no
  mixed-content or origin errors)

#### Scenario: API is publicly reachable for captures
- **WHEN** an authenticated `POST /v1/cards` hits `https://api.mxzou.com`
- **THEN** the card is created in hosted Surreal and a `2xx` returns

#### Scenario: Data path stays private
- **WHEN** the deployed client calls the api
- **THEN** the call uses the private on-box address (`API_BASE`), not the public
  domain

### Requirement: Browser extension captures into the hosted api
The capture extension SHALL write new cards to the hosted api (authenticated as the
production user) and SHALL NOT write to Supabase after cutover.

#### Scenario: Extension capture lands in Surreal
- **WHEN** the extension captures a page after cutover
- **THEN** the card appears in hosted Surreal owned by the production user, and no
  new row appears in Supabase

### Requirement: Golden journey gates the cutover declaration
The cutover SHALL NOT be declared complete until the e2e golden journey (sign in →
capture → enrichment settles → search → archive/restore → graph) passes against
`https://mind.mxzou.com`.

#### Scenario: Pre-declaration gate
- **WHEN** `scripts/e2e.sh` runs against the production URL with the owner account
- **THEN** every step passes
