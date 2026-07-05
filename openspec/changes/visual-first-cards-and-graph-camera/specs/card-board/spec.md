# Card Board — Delta

## ADDED Requirements

### Requirement: Media-first card anatomy
Cards with verified media SHALL render the asset first and full-bleed — flush to
the card's edges with no padding frame above or beside it — followed by a padded
body (title, clamped content, source row, tags). The uppercase type label SHALL
appear only on cards without media, so visual cards carry no chrome above the
asset.

#### Scenario: Card with a verified image
- **WHEN** a card has a non-empty `image_url`
- **THEN** the image renders as the first element, edge-to-edge within the card
- **AND** no type label or other chrome is rendered above it

#### Scenario: Card without media
- **WHEN** a card has no `image_url`
- **THEN** the type label heads the card and the typographic body renders as before

#### Scenario: Image that fails after verification
- **WHEN** a card's image URL fails to load in the browser
- **THEN** the media block hides client-side and the card falls back to its
  typographic form without a broken-image glyph

### Requirement: Source row with favicon and domain
Cards and the inspector SHALL present a card's source as a favicon (when known)
plus the bare domain, replacing raw URL strings in card chrome. The favicon
image failing to load SHALL leave the domain text intact.

#### Scenario: Link card source row
- **WHEN** a card has a `url`
- **THEN** its body shows the domain (no scheme, no `www.`, no path)
- **AND** the favicon precedes it when `metadata.favicon` or a derivable icon exists
