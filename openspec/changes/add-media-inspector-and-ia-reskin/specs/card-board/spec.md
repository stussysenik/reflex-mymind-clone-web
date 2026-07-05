## MODIFIED Requirements

### Requirement: Per-type card rendering for all nine types
The board SHALL render a card for each known `Card.type` value using a monochrome,
type-driven system: a small uppercase monospace **type label** (no per-type colour), an
optional image, a title, content (shown when there is no image), and up to a few tag pills.
Type is conveyed by the label, not by colour.

#### Scenario: Monospace type label
- **WHEN** a card of any known type is rendered
- **THEN** its type is shown as an uppercase monospace label
- **AND** no per-type accent colour is applied to the card

#### Scenario: Image vs content rendering
- **WHEN** a card has an `image_url`
- **THEN** the image is shown and long content is suppressed
- **WHEN** a card has no `image_url`
- **THEN** its text content is shown (clamped to a few lines)

## ADDED Requirements

### Requirement: Cards open the inspector on click
The board SHALL make each card a click target that opens the media inspector for that card,
without triggering when the user activates an inline action (edit, archive, delete) on the
card.

#### Scenario: Clicking the card body
- **WHEN** the user clicks a card's body (not an action control)
- **THEN** the inspector opens for that card

#### Scenario: Clicking an inline action
- **WHEN** the user clicks an inline action control on the card
- **THEN** that action runs and the inspector does NOT open

### Requirement: Graceful rendering of unknown card types
The board SHALL render any card whose `type` is outside the known set without breaking,
showing a neutral type label derived from the raw type string.

#### Scenario: Unknown type from the real corpus
- **WHEN** a card has a type not in the enumerated set (e.g. `website`)
- **THEN** the card renders with a neutral uppercase label derived from the type string
- **AND** no rendering error or blank card occurs
