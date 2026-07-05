# card-board Specification

## Purpose
TBD - created by archiving change build-reflex-mymind-clone. Update Purpose after archive.
## Requirements
### Requirement: Responsive CSS-column masonry board
The system SHALL render the user's cards in a masonry layout built with CSS
`column-count` (pure Reflex, no React wrapping), with responsive column counts of 2, 3, 4,
and 5 at viewport widths below 640px, below 1024px, below 1440px, and 1440px or wider.

#### Scenario: Columns adapt to viewport
- **WHEN** the viewport is at least 1440px wide
- **THEN** the board renders 5 columns
- **AND** at widths below 640px it renders 2 columns

#### Scenario: Cards are not split across columns
- **WHEN** cards of varying heights are rendered
- **THEN** each card stays within a single column (`break-inside: avoid`)

### Requirement: Per-type card rendering for all nine types
The board SHALL render a card for each of the nine `Card.type` values (article, image,
note, product, book, video, social, movie, audio) with a type icon/badge, optional image,
title, content (shown when there is no image), and up to a few tag pills.

#### Scenario: Type badge and icon
- **WHEN** a card of any of the nine types is rendered
- **THEN** its type icon and label are shown

#### Scenario: Image vs content rendering
- **WHEN** a card has an `image_url`
- **THEN** the image is shown and long content is suppressed
- **WHEN** a card has no `image_url`
- **THEN** its text content is shown (clamped to a few lines)

### Requirement: View switching and filtering
The board SHALL let the user switch between `active`, `archived`, and `deleted` views
(passed as `?view=` to `GET /v1/cards/`) and filter by `type` and `tag`.

#### Scenario: Switching views refetches
- **WHEN** the user selects the archived view
- **THEN** the board calls `GET /v1/cards/?view=archived` and renders those cards

#### Scenario: Filtering by type
- **WHEN** the user selects a type filter
- **THEN** the board requests cards of that type and renders the filtered set

### Requirement: Empty and loading states
The board SHALL show a loading indicator while fetching and a friendly empty state when a
view has no cards.

#### Scenario: Empty view
- **WHEN** a fetched view returns zero cards
- **THEN** the board shows an empty-state message instead of a blank screen

