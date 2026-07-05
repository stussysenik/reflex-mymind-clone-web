# Spec Delta: hosted-corpus

## ADDED Requirements

### Requirement: Hosted Surreal holds the complete live corpus
The hosted SurrealDB on the production box SHALL contain every card present in
Supabase at freeze time — active, archived, and soft-deleted — with counts verified
against the source before cutover is declared.

#### Scenario: Full re-import matches source counts
- **WHEN** the corpus sync runs (truncate + full re-import from live Supabase)
- **THEN** the hosted total, active, and soft-deleted card counts equal the counts
  measured in Supabase at the moment the capture freeze began

#### Scenario: Sync is idempotent
- **WHEN** the sync is re-run after a verified drift (e.g. a capture slipped in
  during the window)
- **THEN** the re-run converges the hosted store to the source with no duplicates

### Requirement: Corpus ownership maps to the production account
All cards imported with the legacy Supabase owner UUID SHALL be claimed by the
Surreal record of the production user (`itsmxzou@gmail.com`), so that record-level
permissions (`user_id = $auth`) expose the full corpus to that signed-in account.

#### Scenario: Signed-in owner sees the whole corpus
- **WHEN** the owner signs into the client after sync and claim
- **THEN** their active card count equals the source's active count for the legacy
  UUID, and the newest Supabase capture is visible

#### Scenario: Test residue stays invisible
- **WHEN** the owner browses the board
- **THEN** demo-user and stray test-user cards never appear (filtered by record
  permissions, not deleted by the migration)

### Requirement: Nightly cold backup mirror
After cutover, a scheduled nightly job SHALL mirror changed cards from hosted
Surreal back to Supabase by idempotent upsert. Supabase SHALL NOT be on any request
path.

#### Scenario: Nightly mirror runs incrementally
- **WHEN** the scheduled backup executes
- **THEN** only cards changed since the previous run are upserted to Supabase, and a
  second run with no intervening changes makes no net change
