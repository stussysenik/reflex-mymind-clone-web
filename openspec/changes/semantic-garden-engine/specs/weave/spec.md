# Spec Delta: weave

## ADDED Requirements

### Requirement: Weave generates new cards from existing ones
The system SHALL expose `POST /v1/weave {card_ids: 2..12, intent?}` which fetches
the referenced cards under the caller's permissions, synthesizes them with the
fast chat model via the existing strict-JSON provider chain into
`{title, content, tags[]}`, and creates a REAL note card in the corpus — tagged
`woven` plus model tags, with source card ids recorded in `metadata.sources` —
returning the created card. The woven card is embedded and folded like any other
card. On provider failure the request SHALL fail explicitly (502) with no card
created; there is no heuristic fallback.

#### Scenario: Weave creates a corpus card
- **WHEN** a weave request with valid owned card ids succeeds
- **THEN** a new note card exists on the board tagged `woven`, its
  `metadata.sources` lists the input ids, and it participates in search, similar,
  and the graph

#### Scenario: Provider failure creates nothing
- **WHEN** all generation providers fail
- **THEN** the API returns an error and no card is created

#### Scenario: Foreign cards are rejected
- **WHEN** the request includes a card id the caller cannot read
- **THEN** the request fails without generating

### Requirement: Weave is reachable from exploration surfaces
The client SHALL offer Weave from the inspector's related rail (current card +
its related selection) and from search results (top results of the current
query). While weaving, a progress state SHALL show; on success the new card
arrives on the board with a visible arrival treatment; on failure the existing
error surface reports it and the board is unchanged.

#### Scenario: Weave from related rail
- **WHEN** the user triggers Weave in the inspector
- **THEN** the inspected card and its related cards are woven and the resulting
  card appears at the top of the board with an arrival highlight

#### Scenario: Weave failure is honest
- **WHEN** weaving fails
- **THEN** an error message surfaces and no placeholder card remains on the board
