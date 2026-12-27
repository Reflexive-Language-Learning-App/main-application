# Stage 4.5C.3 Spanish Arena handoff

27 December 2026 · Base 3544e65 plus the C and C.2 patches · Internal review only

**Current status** — The team accepts the wording for V1 development. The revised timed pool has passed structural screening. Real-pool fairness remains **unverified**. No database write, migration, publication, live sampler change or deployment occurred. The existing Stage 4 application still uses its imported snapshot.

## What we set out to verify

Can the revised 2,000 cards pass both 100,000-batch exposure and effort checks, then complete 100 sessions of eight 30-card batches without repeating a spelling or equivalent prompt within a session? **Unanswered.** No acceptance report was produced. Never use an older or synthetic report to answer this question.

## Work completed

| Phase | Outcome |
|---|---|
| Stage 4 and cleanup | Local timed sessions, ranked start verification, exact issued-prefix scoring and submission recovery. Existing acceptance notes cover local evidence and remaining deployment checks. Active-only Identity access, vocabulary preservation and separate Arena locking are part of the baseline. |
| 4.5A and B.1 | Audited weak senses and frequency contamination. The 117 decisions were 40 corrections, 60 exclusions, 12 investigations and 5 retained. Seven additional exclusions brought the input to 124 decisions. All 79 held identities remain out. The first review indexed 91,137 heads and proposed 35,522 catalogue entries. These are historical counts, not approved cards. |
| B.2 | Compared hybrid lemma ranking and independent dictionary cues. Ambiguous forms still carry uncertainty. Preserved source, topic and usage evidence. The 100 stratified controls and blind comparison are review materials, with no completed human study claimed. |
| B.3 | Screened targets, answers, hints, cues and available sense labels. Separated the controlled refill from a full rerank. Screening reduces risk but cannot establish universal suitability. |
| C | Proposed stable Spanish sense identities and retained a V1 history. Preserved the original mapping as the input to later projections. |
| C.2 | Withheld 71 literal and 13 accent-only giveaways from both timed modes. Kept shared Content available. Refilled 84 cards and reviewed 143 same-POS cue fragment groups. Corrected reducir, mal, mayor and importar. Kept partir as to split (divide) and changed cargar to goods, truck. |
| C.3 | Applied the six edits below, refreshed identity proposals, pinned the new digest and separated report helpers from application imports. The offline evaluator can now report zero direct matches without indexing an empty list. |

## Current candidate

| Word | Cue | Hint |
|---|---|---|
| actitud | stance | mindset |
| cámara | chamber | of officials |
| asistente | assistant / attendee | — |
| lágrima | tear | from crying |
| determinar | to determine | establish a fact |
| dar | to give | general sense |

Establecer already occupies “to establish”. Regalar keeps the gift hint. Cámara changes from a room to an institutional chamber. Asistente broadens an attendee-only refill. Reserve noun.2 for both proposals and retain the earlier IDs for their earlier readings. Asistente remains an addition relative to V1. Revisit separate assistant and attendee senses for future sentence exercises.

- 2,000 cards, 1,928 distinct cue/POS/hint combinations, 195 retained cards edited since C, 84 replacements. The 37 remaining groups with differing answer sets have hints. Semantic ambiguity can still exist.
- 1,749 V1 IDs reused, 206 additions, 44 changed senses and one changed lemma. No duplicate IDs or word/POS pairs. No excluded or investigated V1 word/POS pair returned. Other parts of speech may remain.
- Exact spelling and accent-folded token leakage checks cover accepted answers. Hints also receive a four-letter prefix check. Accent folding never changes gameplay grading.
- Proposed identity.json SHA-256 is 04a5e7e9a8479612547c679a3037157f291c718e2c33a532ac2c1ead161ed596. The acceptance module recognizes original C and C.3 only. Match the report digest to this candidate before relying on it.

## Reproduce the candidate

Apply the incremental patch over C.2 from the repository root. Use the existing virtual environment in Source-code\Backend for the following CMD commands. Point C at the folder containing the original C identity.json and B3 at the folder with the unmodified comparison.csv. Use a new destination each time.

~~~cmd
set "DATA=%USERPROFILE%\arena-data"
set "C=%DATA%\pilot45c\mapping"
set "B3=%DATA%\pilot45b3\arena"
set "C3=%DATA%\pilot45c3"
python -m app.modules.content.spanish_timed "%C%\identity.json" "%B3%" "%C3%"
certutil -hashfile "%C3%\identity.json" SHA256
~~~

Review candidate.csv, changes_since_C2.csv (ZIP supplement), edits.csv, history.csv, timed_exclusions.csv, refill.csv, overlaps.csv and hint_review.csv. Keep historical and restricted texts internal. Retain the supplied notices, attribution and data licence. Review source alignment before distribution. No review CSV is a seed file.

## Verification and blocker

- Generation and structural validation completed. No new automated tests or changes to test oracles.
- The existing Arena quality and module-interface suites passed 25 tests in the previous candidate. The expanded C.3 run covered those suites plus Stage 3 and seed-command fixtures. It reported 33 passed, one failed because the temporary checkout omitted the original frontend effort-vectors.json, and one database reseed test deliberately deselected. The fixture was restored unchanged. The rerun was interrupted before a final result. No full backend, database or browser pass is claimed.
- Automatic approval review stopped real acceptance and the regression rerun following unsolicited HTTPS telemetry directed at a Visual Studio endpoint with an unknown payload. The request was denied. No acceptance summary was saved. Attribution to a particular executable is unconfirmed. The evaluator used standard-library imports, disabled site loading and Python environment overrides, telemetry opt-out variables and an audit hook for Python socket and process events. These do not control other processes. Windows event log access was denied.
- **First next step** — Have the environment owner correlate the blocked request with process, parent and destination records. Disable the identified emitter and verify that outbound telemetry is off before further testing. Do not approve an unknown payload. Once cleared, finish the regression suite with the frontend fixture and run the pinned spanish_acceptance module on C.3 identity.json with a fresh report directory. Retain summary.json, exposures, seed and environment details.
- Both independent simulations use seed 20261220, 100,000 batches each, 30 items, expected 1,500 appearances per ID. Every ID must be within 1,350–1,650. At least 95% of batch effort totals must fall within 10% of their respective mean. The grouped preview redraws repeated tasks and checks 100 consecutive-session simulations of eight batches each. It does not enable that behaviour in production.

## Decisions and follow-up

1. Keep legitimate cognates eligible for now. The external estimate of 432 near matches lacks a reproducible similarity rule. If confirmed, uniform exposure implies 6.48 per batch on average. A cap of six could never preserve that average. Define the rule and measure per-batch frequency and player difficulty before comparing cap options against both fairness gates. No cap was applied.
2. Once acceptance succeeds, confirm the final identity mapping, source credits and version. Prepare a reversible import that preserves existing progress, tests reseeding and rollback, and keeps sessions on their issued version. Verify equivalent answers and repeated-prompt exclusion in live play. Do not overwrite V1 in place.
3. Finish the Arena lobby mode selector, contrast, consistent multi-meaning display and keyboard checks. Verify recovery, lost acknowledgements and duplicate retries. Reconcile scores and logs against the stored run.
4. Fluent review is deferred by the owner for V1 development. Revisit the 84 refills, ambiguous cues, regional usage, restricted senses and 100 controls. Keep Track A topics, sentence-level sense selection, quiz locale tags and detailed dialect work separate from timed selection.
5. After Stage 4.5, provision Neon testing, rehearse migrations, deploy and finish the cross-site checks in Documentation/Implementation/arena-stage4-acceptance.md. Stage 5 speed enforcement and leaderboards remain pending.
