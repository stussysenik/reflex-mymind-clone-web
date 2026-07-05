# search-and-command-bar Specification

## Purpose
TBD - created by archiving change build-reflex-mymind-clone. Update Purpose after archive.
## Requirements
### Requirement: Keyword search
The system SHALL provide a search experience backed by `GET /v1/search/?q=` that renders
matching cards using the same card rendering as the board.

#### Scenario: Searching returns matches
- **WHEN** the user enters a query
- **THEN** the app calls `GET /v1/search/?q=<query>` and renders the returned cards

#### Scenario: Empty query is not sent
- **WHEN** the query is empty
- **THEN** no search request is made (the API requires a non-empty `q`)

#### Scenario: No results
- **WHEN** a search returns zero cards
- **THEN** a no-results state is shown

### Requirement: ⌘K command palette
The system SHALL provide a command palette opened with ⌘K (Ctrl+K) that lets the user search
and run navigation/view commands (e.g. switch active/archived/deleted view, open graph,
focus capture) from the keyboard.

#### Scenario: Opening the palette
- **WHEN** the user presses ⌘K (or Ctrl+K)
- **THEN** the command palette opens with the input focused

#### Scenario: Running a command
- **WHEN** the user selects a command in the palette
- **THEN** the corresponding action runs and the palette closes

#### Scenario: Searching from the palette
- **WHEN** the user types a query in the palette and submits
- **THEN** the app performs a search and shows results

