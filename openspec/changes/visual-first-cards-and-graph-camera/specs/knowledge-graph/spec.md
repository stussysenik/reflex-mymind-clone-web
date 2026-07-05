# Knowledge Graph — Delta

## ADDED Requirements

### Requirement: Graph camera
The graph canvas SHALL support a client-side camera over the SVG viewBox: wheel
zoom centered on the cursor position (clamped between full extent and a legible
maximum), drag panning, and reset to the full extent via double-click and a
visible fit control. Camera motion SHALL happen entirely client-side (no server
round-trip per frame) and camera listeners SHALL be inert on pages without the
graph canvas.

#### Scenario: Zoom at cursor
- **WHEN** the user scrolls the wheel over a node cluster
- **THEN** the view zooms toward the cursor position, keeping it fixed on screen

#### Scenario: Pan by drag
- **WHEN** the user drags the canvas background
- **THEN** the visible region follows the drag

#### Scenario: Reset to full extent
- **WHEN** the user double-clicks the canvas or activates the fit control
- **THEN** the camera returns to the full graph extent

#### Scenario: Hover identity survives the camera
- **WHEN** the user hovers a node at any zoom level
- **THEN** the node's title panel appears as before
