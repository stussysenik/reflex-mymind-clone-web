# auth Specification

## Purpose
TBD - created by archiving change build-reflex-mymind-clone. Update Purpose after archive.
## Requirements
### Requirement: Email/password sign-in and sign-up
The system SHALL provide `/login` and `/signup` pages with email and password fields that
call `POST /v1/auth/signin` and `POST /v1/auth/signup` respectively, and on success store
the returned JWT and redirect to the board.

#### Scenario: Successful sign-in
- **WHEN** a user submits valid credentials on `/login`
- **THEN** the app calls `signin`, stores the returned token, and redirects to `/`

#### Scenario: Successful sign-up
- **WHEN** a user submits an email and password on `/signup`
- **THEN** the app calls `signup`, stores the returned token, and redirects to `/`

#### Scenario: Failed auth shows an error
- **WHEN** the API returns 401 (bad credentials) or 409 (email already exists)
- **THEN** the page displays a human-readable error and does not redirect

### Requirement: JWT persisted in browser local storage
The system SHALL persist the JWT in `rx.LocalStorage` so the session survives page reloads,
and SHALL clear it on sign-out.

#### Scenario: Session survives reload
- **WHEN** an authenticated user reloads the page
- **THEN** the token is rehydrated from local storage and the user remains signed in

#### Scenario: Sign-out clears the token
- **WHEN** the user signs out
- **THEN** the token is removed from local storage and the user is redirected to `/login`

### Requirement: Authenticated-route guard
Every protected page SHALL run an `on_load` guard that redirects unauthenticated visitors
to `/login`, and any `/v1` call returning 401 SHALL clear the token and redirect to `/login`.

#### Scenario: Unauthenticated access is redirected
- **WHEN** a visitor with no token loads a protected route
- **THEN** the guard redirects them to `/login`

#### Scenario: Expired token mid-session triggers re-auth
- **WHEN** a protected API call returns 401 during a session
- **THEN** the app clears the stored token and redirects to `/login`

