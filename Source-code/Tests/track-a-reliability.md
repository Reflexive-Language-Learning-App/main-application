# Track A regression matrix

A regression fix ships with a repeatable case in the owning suite. Keep
manual testing for operating-system behaviour. Record device, OS, browser,
build and result for each release check. A skipped check is not a pass.

## Automated checks

| Case | Expected result | Owner layer | Run |
|---|---|---|---|
| Duplicate review, concurrent tabs | One progress row and one log. Both requests return the same result. | pytest · PostgreSQL | Every PR |
| Lost acknowledgement, later review | Retrying the original ID returns its original grade and due date. No third log. | pytest · PostgreSQL | Every PR |
| Changed answer or skip under a used ID | HTTP 409 and no second schedule for a recorded receipt. | pytest · PostgreSQL | Every PR |
| Recap retry, concurrent graduation | Both tabs reach done, one schedule and one log. A conflicting replay of the last token returns 409. | pytest · PostgreSQL | Every PR |
| Lesson miss, resume and graduation | Retry the missed phase. No progress row until successful recap. | pytest · PostgreSQL | Every PR |
| First session opened twice | Both tabs get the same initial placement without a uniqueness error. | pytest · PostgreSQL | Every PR |
| Accepted answer edited while paused | The original issued answer remains valid on resumption. | pytest · PostgreSQL | Every PR |
| Word suspended while paused | A suspended last card cannot be shown or graded even on stale replay. No graduation. | pytest · PostgreSQL | Every PR |
| Old client with new API | Legacy mixed sessions still work. Overlong timing is ignored and correctness is saved. | pytest · PostgreSQL | Every PR |
| Empty database, partial seed, wrong revision or missing receipt column | Import stops before writes. Empty catalogue reports no available languages. | pytest · PostgreSQL | Every PR |
| Wrong manifest or failed import commit | Reject altered input. A failed insert rolls back both metadata and additions on that target. | pytest · importer and PostgreSQL | Every PR |
| Upgrade and rollback | Empty tables round-trip. The downgrade refuses to drop lesson state while pilot content exists. | pytest · Alembic and PostgreSQL | Every PR |
| Logout and draft ownership | Logout clears drafts. Expiry hides them until the same account returns. | Vitest · continuity | Every PR |
| Focus, delayed response | Back focuses the original topic. A late lesson result cannot reopen it. | Vitest · router | Every PR |
| Lost review response | Retry keeps its ID. Skip is unavailable until resolved. Set aside reports incomplete. | Vitest · StudyView | Every PR |
| Validation error | A rejected answer is editable and resubmits with a new ID. | Vitest · StudyView | Every PR |
| Hidden window, long wait or paste | Invalid timing is omitted. Paste sets the edited flag. | Vitest · input | Every PR |
| Concurrent expiry and refresh keys | One token refresh per overlapping pair. Installed reload shortcuts are guarded and browser shortcuts remain usable. | Vitest · client and shell | Every PR |
| Production manifest | Home remains the start URL. Four named routes have distinct PNGs with matching sizes. The worker includes offline recovery. | Node · built PWA | Every PR |
| Resume, Back, Forward, reload, logo and landscape | Draft survives reload and Forward. Back opens the library. Logo returns to the original Home entry. No horizontal overflow at 667 × 375. | Playwright · router | Every PR |
| Shortcut destinations | No lesson opens the library. Empty Review shows next due. Arena reaches the lobby without a start request. | Playwright · app shell | Every PR |
| Lost connectivity then expiry | After reconnection and reauthentication the same account returns to the saved step with matching draft. Another account sees no draft. | Playwright · session | Every PR |
| Spanish input | Acute dead key composes correctly, IME keydown passes through, inserted text and an on-screen letter append correctly. | Playwright · input | Every PR |
| Language switching | Not applicable yet for Spanish topic lessons. When a second topic language ships, Learn and Review must preserve it without sharing progress. | Track A · router | Enable on first multilingual topic PR |

## Release checks

| Case | Expected result | Owner layer | Run |
|---|---|---|---|
| Install and long-press or right-click | Supporting launchers expose shortcut destinations. Normal launch opens Home. At Home, platform Back can leave the app. | Release QA · Android and desktop | Before release |
| Update with old window open | Deploy the new backend first. Old window can complete a review. No mid-lesson reload. After closing all windows the new worker takes over. | Release QA · installed PWA | Before release |
| Sleep, app switching and lost signal | Background time earns no speed credit. Reconnect restores the saved cursor. Offline launch offers retry. | Release QA · physical phone | Before release |
| Zoom, focus and input methods | At 200% zoom and with the virtual keyboard open, prompts and controls stay reachable. Try native IME, dead keys, paste and touch letters. | Release QA · physical phone and desktop | Before release |
| Rollback rehearsal | Restore a matching backup in isolation. Compare vocabulary, lesson cursors, logs and due dates before switching traffic. | Release engineering · PostgreSQL | Before a schema or content release |

## Run locally

Use the test database safeguards in [the test guide](README.md). From
`Source-code/Backend` run `python -m pytest -q`. From
`Source-code/Frontend` run `npm run test:unit` and
`npm run build && node ../Tests/check-pwa.mjs`. From `Source-code/Tests/E2E`
install the locked dependencies and Playwright browsers, then run
`npm run test:e2e:mobile -- track-a.spec.ts`. Browser tests stub API responses.
Real transactions run in pytest. Each import target commits independently.
