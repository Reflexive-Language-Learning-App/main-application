import json
import logging

import httpx
import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.modules.identity import email


def config(**options):
    return Settings(_env_file=None, email_provider="resend", environment="production",
                    frontend_url="https://pilot.example", **options)


@pytest.mark.parametrize("key,sender", [("", "a@example.org"), ("test-key", "")])
def test_missing_config(key, sender):
    with pytest.raises(ValidationError):
        config(resend_api_key=key, email_from=sender)


@pytest.mark.asyncio
@pytest.mark.parametrize("send,path", [
    (email.deliver_verification_email, "/auth/verify-email"),
    (email.deliver_password_reset_email, "/auth/reset-password"),
])
@pytest.mark.parametrize("status", [200, 403, 429, 503, None])
async def test_resend(monkeypatch, caplog, send, path, status):
    caplog.set_level(logging.INFO, logger=email.logger.name)
    monkeypatch.setattr(email, "settings", config(
        resend_api_key="test-key", email_from="a@example.org"))
    requests = []

    def respond(request):
        requests.append(request)
        if status is None:
            raise httpx.ReadTimeout("private-token")
        return httpx.Response(status, json={"id": "receipt", "detail": "private-token"})

    client = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: client(
        transport=httpx.MockTransport(respond), **kw))
    await send("learner@example.org", "private-token")
    request, = requests
    assert request.method == "POST"
    assert str(request.url) == "https://api.resend.com/emails"
    assert request.headers["Authorization"] == "Bearer test-key"
    data = json.loads(request.content)
    assert data["to"] == ["learner@example.org"]
    assert data["from"] == "a@example.org"
    for key in ("text", "html"):
        assert f"https://pilot.example{path}?token=private-token" in data[key]
    assert ("Resend accepted" if status == 200 else "Resend failed") in caplog.text
    for value in ("test-key", "learner@example.org", "private-token"):
        assert value not in caplog.text
