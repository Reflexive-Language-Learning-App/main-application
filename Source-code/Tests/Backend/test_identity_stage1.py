"""Stage 1 identity round trip: register -> login -> whoami -> logout ->
revoked-token rejection, against the real ASGI app and a real local
Postgres instance (see `conftest.py`'s `async_client` / `db_session`).

Promoted from the author's own `verify_stage1_scratch.py` manual check
— same five assertions, same throwaway `/_debug/whoami` route. That
script's own docstring explains why the route is attached here instead
of mounted for real: no protected route exists yet at Stage 1, and this
is the same `fastapi_users.current_user` dependency Stage 6 will mount
for the real `users/me` endpoint. It's added once, at import time,
directly to the shared `app` object — never written to routes.py.
"""

from uuid import uuid4

from fastapi import Depends

from app.main import app
from app.modules.identity.routes import fastapi_users

_current_user = fastapi_users.current_user(active=True)


@app.get("/_debug/whoami")
async def _whoami(user=Depends(_current_user)) -> dict[str, str]:
    return {"id": str(user.id), "email": user.email}


async def test_register_login_whoami_logout_revokes_session(async_client) -> None:
    # Random per run rather than the scratch script's fixed address:
    # `db_session`'s rollback already isolates this test from others,
    # but a random email also means a re-run against a DB an earlier
    # failed run didn't get to roll back won't collide on `UNIQUE(email)`.
    email = f"stage1-{uuid4().hex}@example.com"
    password = "a-reasonably-long-passphrase-123"

    response = await async_client.post(
        "/api/identity/register", json={"email": email, "password": password}
    )
    assert response.status_code == 201, response.text
    assert response.json()["email"] == email

    response = await async_client.post(
        "/api/identity/login", data={"username": email, "password": password}
    )
    assert response.status_code == 204, response.text
    cookie_flags = {
        flag.strip().lower() for flag in response.headers.get("set-cookie", "").split(";")
    }
    assert {"httponly", "secure", "samesite=none"} <= cookie_flags
    assert "reflexive_session" in async_client.cookies

    response = await async_client.get("/_debug/whoami")
    assert response.status_code == 200
    assert response.json()["email"] == email

    response = await async_client.post("/api/identity/logout")
    assert response.status_code == 204, response.text

    # The client still sends the (now-revoked) cookie — the session row
    # behind it is gone, so this must be 401, not a stale 200.
    response = await async_client.get("/_debug/whoami")
    assert response.status_code == 401, response.text
