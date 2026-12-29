# SWoC Season 7 issue backlog

These are issue briefs from the 28 December 2026 code review. Each issue should receive `swoc`, `help wanted`, the indicated type, and one proposed difficulty label. A maintainer should confirm difficulty on the completed PR.

## 1. Fix cloud scan confidence displayed at 100 times its value

**Labels:** `swoc`, `bug`, `help wanted`, `level: base-camp`

**Context:** `backend/main.py` builds `scan.confidence` as a percentage (for example, 90.0), while `src/pages/ScannerPage.tsx` multiplies that value by 100 again in the online scan path. The result can display as 9000%.

**Expected:** Cloud and edge modes show confidence on the same 0–100% scale. The API type or conversion function should make the unit explicit.

**Acceptance criteria:**
- A cloud response with `confidence: 90` displays `90%`.
- Boundary values 0 and 100 display correctly.
- The change does not alter edge inference confidence formatting.
- Include a short manual verification path or automated test if the frontend test harness has landed.

## 2. Preserve the edge inference result when saving a scan

**Labels:** `swoc`, `bug`, `help wanted`, `level: ascent`

**Context:** `src/lib/api.ts` sends `freshness_label`, `fused_score`, and `source` in `submitScan`, but `backend/main.py`'s `/api/v1/scan-auto` handler accepts only the image and runs a fresh prediction. A saved scan can disagree with the score just shown by the edge path in `src/pages/ScannerPage.tsx`.

**Expected:** A saved result and the on-screen result agree. The maintainer must choose a safe trust model for client-provided inference before implementation. Do not treat client scores as authoritative evidence for vendor trust or public reports without validation.

**Acceptance criteria:**
- Define and document how edge results are validated or distinguished from server predictions.
- Show the same score in the scanner, analysis page, and stored history for a successful save.
- Keep the offline path usable when saving fails.
- Add backend tests for malformed metadata, boundary scores, and the chosen persistence behavior.

## 3. Make scan history totals independent of pagination

**Labels:** `swoc`, `bug`, `help wanted`, `level: ascent`

**Context:** `backend/main.py` computes `total_scans`, average freshness, and fresh rate from only the current `limit`/`offset` page. This is separate from the UI pagination work in [#125](https://github.com/jpdevhub/FreshScanAi/issues/125).

**Expected:** The API response clearly distinguishes page count from overall count and defines whether summary statistics cover the full history.

**Acceptance criteria:**
- API tests cover more scans than one page and a nonzero offset.
- Aggregate statistics represent the documented scope.
- Keep the response compatible with the existing analytics page or update its use of the stats fields.
- Empty history still displays correctly.

## 4. Add a runnable frontend test harness and first behavior tests

**Labels:** `swoc`, `enhancement`, `help wanted`, `level: ascent`

**Context:** `CONTRIBUTING.md` previously required Vitest tests, but `package.json` has no Vitest dependency, test command, or test configuration. CI currently runs only lint and build for the frontend.

**Acceptance criteria:**
- Add a test command that works with `npm ci` and in CI.
- Cover at least one pure formatting or API behavior test and one meaningful UI or hook behavior.
- Document how to run tests locally and how contributors should add tests.
- Keep tests deterministic and independent of live Supabase or Hugging Face services.

## 5. Reconcile database schema and setup instructions

**Labels:** `swoc`, `enhancement`, `help wanted`, `level: summit-push`

**Context:** `backend/migrations/master_schema.sql` contains columns absent from the Supabase migrations, while the setup script runs `supabase db reset`. This makes a fresh local database hard to verify against the app's queries. This is separate from the Windows shell fixes in [#181](https://github.com/jpdevhub/FreshScanAi/issues/181).

**Acceptance criteria:**
- Document one source of truth for a fresh local database and the order of migrations.
- Verify a clean `supabase db reset` against the app's scan, market, and vendor queries.
- Correct the local database setup instructions based on verified behavior.
- Add migrations for missing schema changes instead of editing applied migrations.

## Duplicate watch

The existing issue list already includes work on offline sync, model weights, species detection, PDF export, rate limiting, and Windows setup. Do not repost those topics until the related issues and open PRs have been reviewed.
