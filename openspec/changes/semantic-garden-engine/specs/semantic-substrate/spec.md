# Spec Delta: semantic-substrate

## ADDED Requirements

### Requirement: Every card carries a vector embedding
The system SHALL compute a 384-dim embedding for every card from a canonical text
projection (title, content, tags, site name, url), using an embedding model running
inside the API process (no external embedding provider). Embeddings SHALL be
(re)computed when enrichment settles and when title/content/tags change.

#### Scenario: New capture is embedded
- **WHEN** a card is created and its enrichment settles
- **THEN** the card's `embedding` field holds a 384-dim vector derived from its
  enriched fields

#### Scenario: Edit re-embeds
- **WHEN** a card's title, content, or tags are patched
- **THEN** its embedding is recomputed asynchronously without blocking the PATCH

#### Scenario: Backfill covers the corpus
- **WHEN** the backfill script runs against a corpus with missing embeddings
- **THEN** every non-deleted card ends with an embedding, and a second run makes
  no net change

### Requirement: Duplicate groups are maintained at write time
The system SHALL derive a `dupe_key` for every card (normalized URL for link
cards; content hash for notes) and maintain duplicate groups among ACTIVE cards
only: the newest active card is canonical (`duplicate_of` empty,
`dupe_count` = group size); other members point at it. Group membership SHALL be
re-evaluated on create, edit, archive, restore, and delete. Folding never edits or
deletes card content — it is reversible metadata.

#### Scenario: Capturing a duplicate folds it
- **WHEN** a card is created whose `dupe_key` matches an existing active card
- **THEN** the new card becomes canonical and prior members point at it, with
  `dupe_count` equal to the group size

#### Scenario: Archiving the canonical re-elects
- **WHEN** the canonical member of a group is archived
- **THEN** the newest remaining active member becomes canonical and the archived
  card leaves the group

#### Scenario: Tracking params do not split groups
- **WHEN** the same page is saved with and without `utm_*`/`fbclid` query params
- **THEN** both cards share one `dupe_key`

### Requirement: Similarity is queryable per card
The system SHALL expose `GET /v1/cards/:id/similar?k=` returning the k nearest
active canonical cards by cosine similarity (excluding the card itself and its
duplicate group), and `GET /v1/cards/:id/group` returning the card's duplicate
group with the canonical first. Both respect record-level permissions.

#### Scenario: Similar excludes self and its dupes
- **WHEN** similar cards are requested for a card that has duplicates
- **THEN** neither the card nor any member of its group appears in the results

#### Scenario: Similarity is semantic, not lexical
- **WHEN** two cards are about the same topic but share no significant substring
- **THEN** each appears among the other's similar results
