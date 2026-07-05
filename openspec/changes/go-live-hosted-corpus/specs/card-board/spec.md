# Spec Delta: card-board

## ADDED Requirements

### Requirement: Board browses the full corpus incrementally
The board SHALL load cards in pages and let the user continue past the first page
until every card in the current view (active or archived) has been seen. Appended
pages SHALL render in the same masonry with no layout reset or scroll jump.

#### Scenario: Load more appends the next page
- **WHEN** the board has more cards than currently rendered and the user activates
  the load-more control (or scrolls to the sentinel once auto-load is enabled)
- **THEN** the next page is fetched and appended below the existing cards, and the
  control disappears when the corpus is exhausted

#### Scenario: Full corpus is reachable
- **WHEN** the owner keeps loading on an unfiltered active view of ~3.2k cards
- **THEN** the total rendered equals the api's reported total for that view

#### Scenario: Scroll stays smooth on an image-heavy corpus
- **WHEN** several pages of media cards are appended
- **THEN** images below the fold load lazily and interaction (scroll, hover, open
  inspector) remains responsive
