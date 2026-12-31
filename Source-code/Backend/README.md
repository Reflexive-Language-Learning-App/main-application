# Backend Readme

<div align="center" >

![Python](https://img.shields.io/badge/Python_3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy_2.0-D71F00?style=for-the-badge&logo=sqlalchemy&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![Alembic](https://img.shields.io/badge/Alembic-6BA81E?style=for-the-badge&logo=alembic&logoColor=white)

</div>

FastAPI modular monolith. One process, one deploy; internally split by domain module (`Identity`, `Immersion`, `ReflexArena`, `Social`, `Content`), each organized as function-oriented vertical slices. See [`Documentation/Foundational/architecture.md`](../../Documentation/Foundational/architecture.md) for the full rationale and [`Documentation/Foundational/tech_stack.md`](../../Documentation/Foundational/tech_stack.md) for the concrete dependency choices.

```
app/
  core/           settings and other cross-cutting, non-domain code
  modules/
    identity/       accounts, auth, guest-mode, profiles
    immersion/       vocabulary, FSRS queue, Lyric/Text Lab, cloze reader
    reflex_arena/    frozen pools, batches, sprint sessions and independent scoring
    social/          leaderboards, public decks, upvotes
    content/         shared vocab/sentence/media data, async GenAI jobs
  main.py          wires the module routers together
```

Identity provides the account, authentication and profile routes. Immersion provides study sessions and answers. Content owns `vocabulary` and `make_word_id`. Reflex Arena owns the versioned pool, importer and batch builder. Follow the [Spanish setup order](extra_content/CONTENT_PIPELINE.md), [V2 verification](extra_content/ARENA_V2.md) and [data terms](../../DATA_LICENSE.md).

### Arena sessions

Revision `7e19b27dc401` follows `d41f7a9c2b10` and adds `sprint_sessions` and `sprint_runs`. Migrations do not seed data. New starts prefer the approved V2 manifest unless V1 is forced. Confirm the actual session version. Existing sessions keep their frozen pool. Never overwrite an older snapshot.

All four POST routes under `/api/reflex-arena/sprints` require an active account. Only Ranked start requires verified email. Start issues batch zero, begin sets the clock once, next-batch replays an issued index, and submit verifies ownership before replaying or saving the independently scored result.

Use separate development and test databases. Verify direct migrations and pooled runtime compatibility during [deployment acceptance](../../Documentation/Implementation/arena-deployment.md#deployment-checklist).

Before adding a slice: confirm `Tests/Backend` passes (`pytest`), per [Axiom 6](../../Documentation/Foundational/project_axioms.md). Several decisions that shape this layer are still open — see [`Documentation/Proposal/pre_implementation_decisions.md`](../../Documentation/Proposal/pre_implementation_decisions.md) (scoring wire contract, anti-cheat timing, connection pooling, job idempotency) — resolve the relevant item before building the slice that depends on it.

## Arena module boundaries

Arena reads account status through Identity and adds missing words through Content’s public API. Existing vocabulary stays intact. Arena starts use a separate PostgreSQL advisory lock namespace from Track A. No migration is required.

### Track A release

TA-4 in PR #57 advances `a35f20261228` to `a42026123101`. It adds nullable
JSON `user_language_state.sentence_practice`. Verify the [head and column](../../Documentation/Implementation/arena-deployment.md#check-staging-before-rollout)
separately. The release script only probes the earlier lesson and receipt fields.
Keep the additive column on application rollback. A downgrade deletes its data.

From `Source-code/Backend` with a direct, migration-compatible DATABASE_URL, run
`python migrate.py` once as the release command before starting workers.
Stop deployment if it fails. This upgrades Alembic to head and checks the
lesson_progress table and review_logs.receipt column even when the database is already stamped. Do not
run migrations concurrently in individual workers.

Seeded languages support frequency-based Learn and due-only Review without
the private ZIP. The [optional local Spanish pilot](extra_content/TA35.md)
adds reviewed definitions and topic lessons. Existing seed definitions may
still contain errors. No content is bundled with the migration.

TA-3.5E adds nullable review receipts at revision `a35f20261228`. Stop
workers, back up the database, run the release command and deploy the backend
before the frontend. No ZIP reimport is required. Pre-migration reviews have
no original receipt, so their retry still reports the current schedule.
For an application rollback keep the additive schema. Restore a matching
backup to undo a content rollout. Downgrade guards reject destructive drops.
