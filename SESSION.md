# Session Narrative: Reflex MyMind Clone - Completing visual-first cards, graph camera, and Cerebras assured enrichment

## Current State & Discovery
1. **Frontend Baseline**: 34 unit tests pass successfully. The application structures (`reflex_mymind`) are clean.
2. **Backend Baseline**: `mymind-api` exists as a sibling directory at `/Users/s3nik/Desktop/mymind-api`.
3. **Task List**:
   - Backend: Image verification, metadata extraction (favicon, domain, site_name), Cerebras `json_schema` provider integration.
   - Frontend: `Card.domain`/`Card.favicon` properties with tests, media-first card layout (negative margins, top corners), favicon with fallback, graph camera SVG with pan/zoom.

## Action Plan
### Phase 1: mymind-api (Backend)
1. Add `CEREBRAS_API_KEY` to `mymind-api/.env`.
2. Implement metadata extraction (favicon, domain, site_name) and image verification in `scrape.ts`.
3. Implement `llm.ts` to chain Cerebras (`gemma-4-31b` JSON schema) -> NIM -> heuristic.
4. Update `queue.ts` to verify scraped images before writing and populate metadata.
5. Verify API test/smoke runs.

### Phase 2: reflex-mymind (Frontend)
1. Update `api.py` with `Card.domain` and `Card.favicon` properties + add tests in `test_transforms.py`.
2. Update `card.py` for full-bleed first visuals, no type label on visuals, and source row (favicon + domain).
3. Update `inspector.py` to use favicon + domain.
4. Update `pages/graph.py` with the SVG camera controls and pan/zoom script.
5. Verify frontend lint/format/pytest and live behavior.
