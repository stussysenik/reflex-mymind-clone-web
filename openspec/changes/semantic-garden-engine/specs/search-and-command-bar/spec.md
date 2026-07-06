# Spec Delta: search-and-command-bar

## MODIFIED Requirements

### Requirement: Semantic search with exact pinning
The system SHALL provide a search experience backed by `GET /v1/search/?q=` that
ranks results by semantic similarity (vector KNN) with exact substring matches
pinned to the top, folds duplicate groups to their canonical card, and renders
matching cards using the same card rendering as the board. Search SHALL run
as-you-type (debounced ≥ 300 ms, minimum 2 characters) with stale responses never
overwriting newer ones.

#### Scenario: Semantic match without shared substring
- **WHEN** the user searches a phrase that shares no substring with a relevant
  card's text
- **THEN** the semantically related card appears in the results with a similarity
  score

#### Scenario: Exact match pins to the top
- **WHEN** the query is an exact substring of a card's title, content, or url
- **THEN** that card appears above purely semantic results, visually grouped as an
  exact match

#### Scenario: Duplicates fold in results
- **WHEN** results include a duplicate group
- **THEN** only the canonical card appears, showing its ×N count

#### Scenario: Typing supersedes in-flight searches
- **WHEN** the user keeps typing while a previous search is in flight
- **THEN** only the latest query's results render (no flicker to stale results)

#### Scenario: Empty or too-short query is not sent
- **WHEN** the query is empty or a single character
- **THEN** no search request is made

#### Scenario: No results
- **WHEN** a search returns zero cards
- **THEN** a no-results state is shown

### Requirement: ⌘K command palette
The system SHALL provide a command palette opened with ⌘K (Ctrl+K) that combines
navigation/view commands with as-you-type semantic search: results grouped exact
vs semantic, navigable with arrow keys, Enter opening the selected card in the
inspector. Existing commands (switch view, open graph, focus capture) remain.

#### Scenario: Opening the palette
- **WHEN** the user presses ⌘K (or Ctrl+K)
- **THEN** the command palette opens with the input focused

#### Scenario: Searching from the palette
- **WHEN** the user types ≥ 2 characters in the palette
- **THEN** debounced semantic search results render inline, grouped exact vs
  semantic

#### Scenario: Keyboard-only flow
- **WHEN** the user arrows to a result and presses Enter
- **THEN** the palette closes and that card opens in the inspector

#### Scenario: Running a command
- **WHEN** the user selects a command in the palette
- **THEN** the corresponding action runs and the palette closes
