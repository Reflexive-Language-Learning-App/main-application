"""Shared pytest fixtures for the backend test suite.

Runs against Local Docker Postgres per
`Documentation/Foundational/tech_stack.md` §3. `test_identity_stage1.py`
is the first DB-backed test, so this file now provides the schema setup
and the per-test rolled-back-transaction fixtures that doc's §3
guardrail #3 ("Fast, Isolated Test State") asks for, plus an
`async_client` fixture that rewires every FastAPI DB dependency onto
that one transaction.
"""

import sys
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "Backend"))

from app.core.config import Settings, get_settings  # noqa: E402
from app.core.db import Base, get_async_session  # noqa: E402
from app.main import app  # noqa: E402
from app.modules.identity import email as email_mod  # noqa: E402

# Resolve shell overrides and Backend/.env exactly as the application does.
# Require distinct names even if the same server is reached by different aliases.
settings = get_settings()
TEST_DATABASE_URL = settings.test_database_url
try:
    test_db = make_url(TEST_DATABASE_URL)
    app_db = make_url(settings.database_url)
except ArgumentError:
    raise pytest.UsageError("Check DATABASE_URL and TEST_DATABASE_URL in Backend/.env.") from None
if not test_db.database or test_db.database == (app_db.database or app_db.username):
    raise pytest.UsageError(
        "TEST_DATABASE_URL must name a separate database, e.g. arena_test. "
        "Check Backend/.env and any shell overrides."
    )


# `NullPool`: every test runs in its own event loop (`asyncio_default_
# fixture_loop_scope = "function"`), and asyncpg connections are bound
# to the loop that opened them. A pooled connection checked out in one
# test's loop and reused in the next test's loop errors with "attached
# to a different loop" — NullPool opens a fresh connection per checkout
# instead of reusing one across tests.
test_engine = create_async_engine(TEST_DATABASE_URL, future=True, poolclass=NullPool)


@pytest.fixture(autouse=True)
def _isolate_email_settings(monkeypatch):
    """Ensure local `.env` SMTP credentials never hijack caplog-based tests.

    Stage 4/5/6 tests extract verification and reset tokens from the
    console-log stand-in; `test_identity_email_smtp.py` explicitly
    overrides `email_mod.settings` inside its own fixtures.
    """
    monkeypatch.setattr(
        email_mod,
        "settings",
        Settings(smtp_host="", smtp_user="", smtp_pass="", email_from=""),
    )


@pytest.fixture
async def _schema():
    """Create Stage 1's tables if they aren't already there (`checkfirst`
    is `create_all`'s default, so this is a cheap catalog check once the
    tables exist). A convenience net for a bare `createdb`, not a
    substitute for `alembic upgrade head` — it won't catch the migration
    drifting from the models.

    Scoped to `db_session` (rather than `autouse=True`) so synchronous
    non-DB tests do not trigger an async fixture without an event loop.
    Function-scoped because `asyncio_default_fixture_loop_scope = "function"`
    in `pyproject.toml` requires async fixtures to share the per-test loop.
    """
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@pytest.fixture
async def db_session(_schema):
    """One real Postgres transaction per test, rolled back at teardown.

    `tech_stack.md` §3 guardrail #3: every `commit()` a request handler
    issues inside the test (`join_transaction_mode="create_savepoint"`)
    only closes a SAVEPOINT; the connection-level transaction
    underneath is rolled back unconditionally in `finally`, so nothing
    written during a test ever survives it — no fixed-email cleanup or
    uniqueness bookkeeping needed between runs.
    """
    async with test_engine.connect() as conn:
        txn = await conn.begin()
        session = AsyncSession(
            bind=conn,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )
        try:
            yield session
        finally:
            await session.close()
            await txn.rollback()


@pytest.fixture
async def async_client(db_session):
    """httpx client talking to the real app in-process (`ASGITransport`
    — no socket/port involved), with every DB-dependent route rerouted
    onto `db_session` so a whole request chain (register, login,
    logout, whatever reads `current_user`) shares the one transaction
    that gets rolled back afterwards.

    Default `Origin` header: Stage 2's `OriginAllowlistMiddleware`
    (`app/core/csrf.py`) now rejects any mutating request whose `Origin`
    isn't on `Settings.cors_allowed_origins` — this fixture stands in for
    the real frontend, which always sends one, so it needs to too, or
    every POST/PUT/DELETE test here (not just the CSRF-specific ones in
    `test_cors_csrf.py`) would 403 before reaching the route at all.
    """

    async def _override_get_async_session():
        yield db_session

    app.dependency_overrides[get_async_session] = _override_get_async_session
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(
            transport=transport,
            base_url="https://testserver",
            headers={"Origin": "http://localhost:5173"},
        ) as client:
            yield client
    finally:
        app.dependency_overrides.pop(get_async_session, None)
