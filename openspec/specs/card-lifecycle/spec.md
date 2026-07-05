# card-lifecycle Specification

## Purpose
TBD - created by archiving change build-reflex-mymind-clone. Update Purpose after archive.
## Requirements
### Requirement: Inline edit of title, content, and tags
The system SHALL allow editing a card's `title`, `content`, and `tags` from the card UI,
persisting changes via `PATCH /v1/cards/{id}`.

#### Scenario: Editing a card persists
- **WHEN** the user edits a card's title or tags and confirms
- **THEN** the app calls `PATCH /v1/cards/{id}` with the changed fields and the card shows
  the new values

#### Scenario: Edit failure rolls back
- **WHEN** a PATCH fails
- **THEN** the card reverts to its prior values and an error is shown

### Requirement: Archive and restore
The system SHALL let the user archive an active card (`POST /v1/cards/{id}/archive`) and
restore an archived or deleted card (`POST /v1/cards/{id}/restore`), updating the board
optimistically.

#### Scenario: Archiving removes from the active view
- **WHEN** the user archives a card in the active view
- **THEN** the card is removed from the active board immediately and appears in the archived view

#### Scenario: Restoring returns a card to active
- **WHEN** the user restores a card from the archived or deleted view
- **THEN** the card is removed from that view and reappears in the active view

### Requirement: Soft delete
The system SHALL let the user delete a card (`DELETE /v1/cards/{id}`), removing it from the
current view optimistically; deleted cards remain visible in the deleted view.

#### Scenario: Deleting a card
- **WHEN** the user deletes a card
- **THEN** it is removed from the current board immediately and appears in the deleted view

#### Scenario: Delete failure rolls back
- **WHEN** a delete call fails
- **THEN** the card is restored to the board and an error is shown

