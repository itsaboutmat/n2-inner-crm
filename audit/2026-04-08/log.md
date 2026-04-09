# Audit Log — N2 Inner CRM
**Date:** 2026-04-08
**Auditor:** Claude (code-auditor skill)

---

## test_01_models.py — Data Models & Status Validation
**Status:** PASSED (10/10)
**Category:** Data models & validation

All model-level assertions passed on first run:
- `STATUS_VALUES` has exactly 6 statuses in correct order
- `TERMINAL_STATUSES` = `{finalizado, descartado}`
- `TERMINAL_REACTIONS` maps `finalizado` → `white_check_mark`, `descartado` → `x`
- Unique constraint on `(slack_channel_id, slack_message_ts)` enforced
- `StatusLog` stores correct fields (event_type, from_status, to_status, response_sent)

---

## test_02_business_rules.py — Business Rule Enforcement
**Status:** PASSED (10/10)
**Category:** Business rules

All business rule enforcement tests passed on first run:
- Invalid status → 400
- `finalizado` without text → 422
- `finalizado` with whitespace-only text → 422
- `descartado` without text → 422
- Terminal statuses force `send_slack=True` internally
- Terminal move without Slack token → 400 (not 422)
- Silent moves between non-terminal statuses work
- Every move appends a `StatusLog` entry
- `descartado` is reversible (can return to `aberto`)
- Slack token masked (`***`) in `GET /settings`
- Non-existent ticket → 404

---

## test_03_api_tickets.py — Ticket CRUD Endpoints
**Status:** PASSED in isolation (7/7); FAILED (2/7) when run together with test_03_api_endpoints.py
**Category:** API endpoints

### Failure
```
sqlalchemy.exc.IntegrityError: (sqlite3.IntegrityError) UNIQUE constraint failed:
tickets.slack_channel_id, tickets.slack_message_ts
[SQL: INSERT INTO tickets (...) VALUES ('manual', 'ch', '1775694121.396131', ...)]
```

Two tickets created back-to-back in the same test received the same `slack_message_ts`
(`str(datetime.now(timezone.utc).timestamp())`), violating the unique constraint.

### Root Cause
`create_manual_ticket` generated `slack_message_ts` from `datetime.now(timezone.utc).timestamp()`.
Python's `datetime` precision is microseconds but `timestamp()` returns a float that,
when converted to string, can collide across two calls made within the same microsecond
(common in async tests where the event loop runs without I/O between the two inserts).

### Fix Applied
**File:** `backend/routers/tickets.py`
**Change:** Replace timestamp-based `slack_message_ts` with `uuid4` for manual tickets.

```diff
- import os
+ import os
+ import uuid
  from datetime import datetime, timezone

  async def create_manual_ticket(...):
-     ts = str(datetime.now(timezone.utc).timestamp())
+     ts = f"manual-{uuid.uuid4().hex}"
```

### Result
Test now passes. Full suite: 71/71.

---

## test_03_api_endpoints.py — Pre-existing API Endpoint Tests (carried over)
**Status:** PASSED (14/14 — after bug fix)
**Category:** API endpoints

Pre-existing file from a prior iteration. All 14 tests pass after the uuid4 fix above.

---

## test_04_api_settings.py — Settings & Channels API
**Status:** PASSED (9/9)
**Category:** API endpoints / configuration

All settings and channel management tests passed on first run.

---

## test_04_sync_service.py — Pre-existing Sync Service Tests (carried over)
**Status:** PASSED (6/6)
**Category:** Service logic

Pre-existing file from a prior iteration. All 6 tests pass.

---

## test_05_slack_integration.py — Slack Integration (mocked)
**Status:** FAILED (4 tests) → FIXED → PASSED (9/9)
**Category:** External integrations

### Failure (discovered during full suite run)
```
AttributeError: 'MoveRequest' object has no attribute 'media_filename'. Did you mean: 'media_filenames'?
```

The schema `MoveRequest` was updated by the developer from `media_filename: str | None` to
`media_filenames: list[str]` (plural, a list), but the router `tickets.py` was not updated
to match. References to `body.media_filename` in the router caused AttributeError at runtime.

### Root Cause
Schema evolution mismatch: `schemas.py` was updated to support multiple file uploads
(`media_filenames: list[str]`) but `routers/tickets.py` still used the old singular field
`media_filename` in four places (MoveRequest reconstruction, upload loop, StatusLog creation).

### Fix Applied
**File:** `backend/routers/tickets.py`
**Change:** Updated all four references from `media_filename` to `media_filenames`:
1. `MoveRequest` reconstruction in terminal status block: `media_filename=` → `media_filenames=`
2. Upload loop: `if body.media_filename:` → `for filename in body.media_filenames:`
3. Path traversal check: adapted to iterate over the list
4. `StatusLog` creation: `media_filename=body.media_filename` → `media_filename=", ".join(body.media_filenames) if body.media_filenames else None`

### Result
All 9 Slack integration tests pass. Full suite: 71/71.

---

## test_06_sync_service.py — Sync Service Logic
**Status:** PASSED (5/5)
**Category:** Service logic

All sync filtering and deduplication tests passed on first run:
- Thread replies skipped (thread_ts != ts)
- Bot/system messages skipped (subtype != null)
- Duplicate messages not inserted twice
- Cursor advances to newest message ts after sync
- Missing token sets error status without crashing

---

## Final Run
**Total:** 71 tests — 71 passed, 0 failed
**Bugs fixed:** 2 (BUG-1: slack_message_ts collision, BUG-2: media_filename→media_filenames schema mismatch)
