# Spec Delta: knowledge-graph

## ADDED Requirements

### Requirement: Semantic edges
The system SHALL materialize semantic similarity as edges in the existing
`related` relation (kind `semantic`, weight = cosine similarity, top-3 neighbors
above a tuned threshold per card), refreshed whenever a card's embedding is
recomputed. `GET /v1/graph` SHALL return the edge kind, and the graph view SHALL
render semantic edges visually distinct from manual edges (dashed, reduced
opacity, weight-scaled stroke) with a legend distinguishing the two.

#### Scenario: Similar cards are linked in the graph
- **WHEN** two cards are semantically similar above the threshold
- **THEN** a `semantic` edge connects them in the graph view, styled distinctly
  from manual edges

#### Scenario: Edges follow content changes
- **WHEN** a card is edited such that its embedding changes materially
- **THEN** its semantic edges are recomputed (stale neighbors dropped, new ones
  added)

#### Scenario: Manual edges are preserved
- **WHEN** semantic edges are backfilled or refreshed
- **THEN** pre-existing manual `related` edges are untouched
