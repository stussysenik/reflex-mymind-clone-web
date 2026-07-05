## ADDED Requirements

### Requirement: Open a card detail inspector
The system SHALL let the user open any card into a focused detail inspector overlay by
clicking the card, mounted as an accessible dialog (focus-trapped, scroll-locked) over the
current view.

#### Scenario: Click opens the inspector
- **WHEN** the user clicks a card on the board
- **THEN** an inspector overlay opens showing that card's full detail
- **AND** the underlying view is scroll-locked and focus is trapped within the overlay

#### Scenario: Dismiss the inspector
- **WHEN** the inspector is open and the user presses `Esc` or clicks the backdrop
- **THEN** the inspector closes and focus returns to the page

### Requirement: Full-resolution media view with zoom
For a card that has an image, the inspector SHALL display the media at full resolution,
fit to the media area by default, and toggle to actual/zoomed size on click.

#### Scenario: Image fits by default
- **WHEN** the inspector opens for a card with an `image_url`
- **THEN** the image is shown fit to the media area (not cropped to a tile)

#### Scenario: Click toggles zoom
- **WHEN** the user clicks the fitted image
- **THEN** the image toggles to actual/zoomed size
- **AND** clicking again returns it to the fitted size

### Requirement: Full metadata in the inspector
The inspector SHALL show the card's full content — title, full text content, source URL
(as a link when present), tags, the type, and created/updated timestamps.

#### Scenario: Source link present
- **WHEN** the card has a `url`
- **THEN** the inspector shows it as a clickable link to the source

#### Scenario: Note card without media
- **WHEN** a note card has content but no image
- **THEN** the inspector shows the full text content (not clamped)

### Requirement: Lifecycle actions from the inspector
The inspector SHALL expose the card's lifecycle actions (edit, archive, restore, delete)
in place, routed through the same handlers as the board so the board stays consistent.

#### Scenario: Archive from the inspector
- **WHEN** the user archives the card from the inspector
- **THEN** the card is archived via the API and the board reflects the change

### Requirement: Keyboard navigation between cards
The inspector SHALL let the user step to the previous/next card in the current list with
the `←` and `→` keys without leaving the inspector.

#### Scenario: Step to the next card
- **WHEN** the inspector is open and the user presses `→`
- **THEN** the inspector shows the next card in the current list

#### Scenario: Boundaries
- **WHEN** the current card is the last in the list and the user presses `→`
- **THEN** the inspector stays on the last card (no wrap, no error)
