# API Client — Delta

## ADDED Requirements

### Requirement: Source-identity derivation on Card
The `Card` model SHALL expose pure `domain` and `favicon` derivations: `domain`
prefers `metadata.domain` and falls back to the hostname of `url` with a leading
`www.` stripped; `favicon` prefers `metadata.favicon` and is empty when unknown.
Both SHALL return empty strings (never raise) for cards without a URL.

#### Scenario: Metadata present
- **WHEN** a card's `metadata` contains `domain` and `favicon`
- **THEN** `card.domain` and `card.favicon` return those values verbatim

#### Scenario: URL fallback
- **WHEN** `metadata` lacks `domain` but `url` is `https://www.example.com/a/b`
- **THEN** `card.domain` returns `example.com`

#### Scenario: No source
- **WHEN** a card has neither metadata provenance nor a `url`
- **THEN** both derivations return the empty string
