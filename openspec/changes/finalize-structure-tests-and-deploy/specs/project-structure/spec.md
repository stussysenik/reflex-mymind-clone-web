## ADDED Requirements

### Requirement: Canonical repository layout
The repository SHALL conform to the following canonical tree; every file class named
below has exactly one home, and new files SHALL be placed by these rules rather than by
convenience.

```
reflex-mymind-clone-web/
├── rxconfig.py                  # Reflex config — app_name only; no logic
├── pyproject.toml               # uv-managed; runtime deps: reflex, httpx ONLY
├── .env.example                 # documents every env var the app reads (API_BASE)
├── Dockerfile                   # production image (exported frontend + backend)
├── .dockerignore
├── README.md
├── assets/
│   ├── custom.css               # the iA design system CSS (only stylesheet)
│   └── fonts/                   # self-hosted webfonts, if/when bundled
├── reflex_mymind/
│   ├── __init__.py
│   ├── reflex_mymind.py         # app entry: rx.App + route registration ONLY
│   ├── api.py                   # layer 1 — stateless httpx client + Pydantic models
│   ├── theme.py                 # design tokens (colors, type scale, spacing)
│   ├── state/                   # layer 2 — ALL side effects live here
│   │   ├── __init__.py          # re-exports the five state classes
│   │   ├── auth.py              # AuthState
│   │   ├── board.py             # BoardState (board, capture, lifecycle, inspect)
│   │   ├── search.py            # SearchState
│   │   ├── graph.py             # GraphState
│   │   └── ui.py                # UIState (⌘K palette)
│   ├── components/              # layer 3 — pure render functions (no side effects)
│   │   ├── __init__.py
│   │   ├── atoms.py  card.py  capture.py  command_bar.py
│   │   ├── inspector.py  layout.py  masonry.py  nav.py
│   └── pages/                   # layer 3 — page compositions
│       ├── __init__.py
│       ├── auth.py  board.py  graph.py  search.py
├── tests/
│   ├── unit/                    # offline pytest suite (no network, no browser)
│   └── e2e/                     # Playwright golden-journey suite (live stack)
├── scripts/
│   └── e2e.sh                   # boots/uses the live stack, runs tests/e2e
├── openspec/                    # specs = source of truth; changes = in-flight work
└── .github/workflows/ci.yml    # ruff + format + pytest(unit) + reflex export
```

#### Scenario: A new state domain is added
- **WHEN** a contributor adds a new area of app state
- **THEN** it is a new `rx.State` subclass in its own module `reflex_mymind/state/<domain>.py`
- **AND** it is re-exported from `reflex_mymind/state/__init__.py`

#### Scenario: A new visual element is added
- **WHEN** a contributor adds a new visual element
- **THEN** a reusable element goes in `reflex_mymind/components/`, a routed screen in
  `reflex_mymind/pages/`, and neither contains an event handler body, an `httpx` call,
  or any mutation — only render functions reading state vars and dispatching events

### Requirement: State package with stable imports
`reflex_mymind/state.py` SHALL be replaced by the `reflex_mymind/state/` package with
one module per existing state class (`AuthState`, `BoardState`, `SearchState`,
`GraphState`, `UIState`), preserving class names, fields, and event handlers unchanged,
and `state/__init__.py` SHALL re-export all five classes.

#### Scenario: Existing imports keep working
- **WHEN** any module does `from reflex_mymind.state import BoardState` (or relative
  `from ..state import BoardState`)
- **THEN** the import resolves identically before and after the split

#### Scenario: Behavior is unchanged by the move
- **WHEN** the app boots after the split
- **THEN** every page renders and every event handler fires exactly as before
  (verified by the smoke run and the E2E golden journey)

### Requirement: Enforced layer import rules
The three-layer architecture SHALL be enforced by *runtime* import direction: `api.py`
MUST NOT import `reflex`; `state/` modules import `api` (never `httpx` directly for
requests); `components/` and `pages/` MUST NOT take a runtime import of `api` or `httpx`
— the view layer touches data only through state vars and events. Because the data
models live in `api.py` (design D4), a view MAY reference a model type (e.g. `Card`) in
an annotation via an `if TYPE_CHECKING:` guard; such imports are erased at runtime and
create no layer coupling.

#### Scenario: View layer stays pure
- **WHEN** the unit suite runs its import-rule check
- **THEN** no module under `components/` or `pages/` takes a runtime import of `api` or
  `httpx`, and `api.py` does not import `reflex`

#### Scenario: A model type may be referenced for typing only
- **WHEN** a view module needs the `Card` type solely for an annotation
- **THEN** it imports it under `if TYPE_CHECKING:` (never at runtime), so the import
  rule still holds

### Requirement: Single environment contract
The app SHALL read its runtime configuration exclusively from documented environment
variables; `API_BASE` (default `http://localhost:3001`) is the only required variable,
and `.env.example` SHALL document every variable the app reads.

#### Scenario: Pointing the client at a different API
- **WHEN** `API_BASE` is set in the environment
- **THEN** every API call targets that base URL with no code change

### Requirement: Pure helpers for testable logic
The project SHALL implement non-trivial data transforms used by event handlers
(capture type inference, unknown-type fallback, optimistic merge/rollback, graph
layout) as pure, importable functions in the module where they are used, with event
handlers as thin wrappers — so the unit suite can exercise them without a running
Reflex app.

#### Scenario: Logic is testable offline
- **WHEN** a unit test imports a transform helper
- **THEN** it runs and asserts against plain Python values with no Reflex app,
  network, or browser
