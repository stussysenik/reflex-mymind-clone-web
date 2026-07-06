# Spec Delta: card-board

## ADDED Requirements

### Requirement: The active board shows unique cards
The active board SHALL list only canonical cards (duplicate groups folded), with
the reported total equal to the number of unique cards, so paging to exhaustion
renders every unique card exactly once. Cards with duplicates SHALL show a ×N
stack indicator, and the inspector SHALL reveal the group's members with the
ability to view each. Archived and deleted views remain unfolded.

#### Scenario: Folded board walks unique cards
- **WHEN** the user pages the active board to exhaustion
- **THEN** the rendered card count equals the unique (canonical) total, each group
  appearing once

#### Scenario: Stack indicator and group view
- **WHEN** a card with `dupe_count` > 1 is opened in the inspector
- **THEN** a group strip shows all members (canonical first) and clicking a member
  shows that card

#### Scenario: Archived view is raw
- **WHEN** the user switches to the archived view
- **THEN** cards render unfolded with no stack indicators

### Requirement: Infinite scroll
The board SHALL load subsequent pages automatically as the user approaches the end
of the grid (intersection-observed sentinel firing the existing page-append), with
a manual load-more control remaining as fallback. Appending pages SHALL NOT reset
scroll position or existing card layout.

#### Scenario: Hands-free corpus walk
- **WHEN** the user scrolls to the bottom of the loaded grid and more cards exist
- **THEN** the next page loads and appends without a click, until the corpus is
  exhausted

#### Scenario: Exhaustion stops observation
- **WHEN** the final page has loaded
- **THEN** no further requests fire on scroll and the load-more control disappears

### Requirement: Stable, polished media rendering
Card media SHALL reserve layout space before the image loads (aspect-ratio from
enrichment metadata when known, skeleton shimmer otherwise), fall back gracefully
on broken images, and the first board load SHALL render a skeleton grid instead of
a blank viewport. Card entry, inspector open/close, and new-card arrival SHALL be
animated with CSS-only motion that is disabled under `prefers-reduced-motion`.

#### Scenario: No layout shift from image loads
- **WHEN** a page of image cards loads on a slow connection
- **THEN** tiles reserve their final aspect ratio before pixels arrive (no masonry
  reflow as images decode)

#### Scenario: Broken image degrades gracefully
- **WHEN** a card's image URL fails to load
- **THEN** the card renders its non-media fallback without a broken-image glyph

#### Scenario: Reduced motion respected
- **WHEN** the OS requests reduced motion
- **THEN** entry/arrival animations are disabled while all functionality remains
