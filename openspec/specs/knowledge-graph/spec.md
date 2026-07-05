# knowledge-graph Specification

## Purpose
TBD - created by archiving change build-reflex-mymind-clone. Update Purpose after archive.
## Requirements
### Requirement: Graph visualization of cards and relationships
The system SHALL provide a graph view backed by `GET /v1/graph/` that renders each node
(card) and each edge (`in`, `out`, `weight`) using pure Reflex (SVG/canvas, no React graph
library), colour-coded by card type and sized by connection degree.

#### Scenario: Rendering nodes and edges
- **WHEN** the graph view loads
- **THEN** it calls `GET /v1/graph/` and draws a node per `nodes[]` entry and a line per
  `edges[]` entry

#### Scenario: Nodes are colour-coded by type
- **WHEN** nodes of different types are drawn
- **THEN** each node's colour reflects its card type

#### Scenario: Node size reflects degree
- **WHEN** a node has more connections than another
- **THEN** it is drawn larger

### Requirement: Graph stats and interaction
The graph view SHALL show summary stats (total cards, connections, type counts) and reveal
a node's label/type on hover or selection.

#### Scenario: Stats are shown
- **WHEN** the graph data loads
- **THEN** the view shows the total node count and edge count

#### Scenario: Node detail on interaction
- **WHEN** the user hovers or selects a node
- **THEN** the node's title and type are shown

#### Scenario: Empty graph
- **WHEN** the graph has no nodes
- **THEN** an empty state is shown instead of a blank canvas

