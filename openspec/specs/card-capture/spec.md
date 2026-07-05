# card-capture Specification

## Purpose
TBD - created by archiving change build-reflex-mymind-clone. Update Purpose after archive.
## Requirements
### Requirement: Add-anything capture input
The system SHALL provide a persistent capture input that accepts a URL or free text, infers
the card type (URL → article or platform-specific type by domain; plain text → note), and
on submit calls `POST /v1/cards/` with the appropriate payload.

#### Scenario: Capturing a URL
- **WHEN** the user submits text beginning with `http://` or `https://`
- **THEN** a card is created with that `url` and an inferred type

#### Scenario: Capturing a note
- **WHEN** the user submits plain text with no URL
- **THEN** a note card is created with that `content`

#### Scenario: Platform-aware type inference
- **WHEN** the submitted URL is a known platform (e.g. a video, social, product, book, or
  audio domain)
- **THEN** the created card's type reflects that platform

### Requirement: Optimistic insertion of the new card
On submit the board SHALL immediately prepend the newly created (pending) card so the user
sees it without waiting for enrichment, and SHALL clear the input.

#### Scenario: Instant feedback
- **WHEN** a capture succeeds
- **THEN** the new card appears at the top of the board immediately with `enrichment_status`
  `pending`

#### Scenario: Capture failure is surfaced
- **WHEN** the create call fails
- **THEN** an error is shown and no phantom card remains on the board

### Requirement: Enrichment polling loop
After creating a card the system SHALL poll `GET /v1/cards/{id}` on an interval until
`enrichment_status` leaves `pending`/`processing`, live-replacing the board card on each
update, and SHALL stop polling when enrichment settles (`complete` or `failed`) or after a
bounded timeout.

#### Scenario: Card live-updates as enrichment completes
- **WHEN** the API fills `title`/`tags`/`image_url` and sets `enrichment_status` to `complete`
- **THEN** the polling loop replaces the board card with the enriched version and stops

#### Scenario: Failed enrichment does not hang
- **WHEN** `enrichment_status` becomes `failed`
- **THEN** polling stops and the card remains with the user-provided fields

#### Scenario: Polling is bounded
- **WHEN** enrichment has not settled within the timeout
- **THEN** polling stops and does not run indefinitely

### Requirement: Capture status indicator
The system SHALL show a status indicator reflecting the current enrichment phase
(working → done/error) while a capture is being enriched.

#### Scenario: Status chip reflects phase
- **WHEN** a card is being enriched
- **THEN** a status chip shows a working state, then a done or error state when it settles

