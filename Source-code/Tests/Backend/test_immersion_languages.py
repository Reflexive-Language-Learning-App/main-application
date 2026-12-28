"""Study sessions work for any language that has vocabulary, not just Spanish."""

from uuid import uuid4

import pytest

from app.main import app
from app.modules.content import make_word_id
from app.modules.content.models import Vocabulary
from app.modules.identity import current_user
from app.modules.identity.models import User

ORIGIN = {"Origin": "http://localhost:5173"}


@pytest.fixture
async def two_languages(db_session):
    user = User(email=f"{uuid4()}@example.com", hashed_password="x",
                is_active=True, is_verified=True)
    db_session.add(user)
    ids = {}
    for code, word, gloss in [("es", "casa", "house"), ("fr", "maison", "house"),
                              ("fr", "chien", "dog")]:
        row = Vocabulary(
            id=make_word_id(code, word, None, "t"), language_code=code, target_word=word,
            sense_tag="t", pos="noun", primary_english_gloss=gloss, accepted_answers=[word],
            grapheme_count=len(word), effort_units=len(word),
            frequency_rank=1 if word != "chien" else 2, source={"test": True})
        db_session.add(row)
        ids[word] = row.id
    await db_session.commit()
    user_id = user.id
    app.dependency_overrides[current_user] = lambda: User(
        id=user_id, email="t@example.com", is_verified=True)
    yield ids
    app.dependency_overrides.pop(current_user, None)


async def test_language_is_chosen_by_the_request(async_client, two_languages):
    fr = (await async_client.get("/api/immersion/session?language=fr")).json()["items"]
    assert [(i["language_code"], i["answer"]) for i in fr] == [("fr", "maison"), ("fr", "chien")]
    es = (await async_client.get("/api/immersion/session?language=es")).json()["items"]
    assert [i["language_code"] for i in es] == ["es"]


async def test_default_language_comes_from_the_data(async_client, two_languages):
    items = (await async_client.get("/api/immersion/session")).json()["items"]
    assert {i["language_code"] for i in items} == {"es"}  # first alphabetically


async def test_unsupported_language_is_rejected(async_client, two_languages):
    response = await async_client.get("/api/immersion/session?language=xx")
    assert response.status_code == 404
    assert response.json()["detail"] == {"error": "unsupported_language"}


async def test_answering_in_another_language(async_client, two_languages):
    body = {"answer_id": str(uuid4()), "word_id": str(two_languages["maison"]),
            "typed": "maison", "response_ms": 900}
    result = (await async_client.post("/api/immersion/answers", json=body, headers=ORIGIN)).json()
    assert result["correct"] is True and result["answer"] == "maison"
    fr = (await async_client.get("/api/immersion/session?language=fr")).json()["items"]
    assert [i["answer"] for i in fr] == ["chien"]  # maison is scheduled, not new


async def test_catalogue_selects_a_seeded_language_and_handles_empty_db(async_client, two_languages, db_session):
    from sqlalchemy import delete

    async def catalogue(params=None):
        response = await async_client.get("/api/immersion/learn", params=params)
        assert response.status_code == 200
        return response.json()

    french = await catalogue({"language": "fr"})
    assert french["languages"] == ["es", "fr"] and french["language"] == "fr"
    await db_session.execute(delete(Vocabulary).where(Vocabulary.language_code == "es"))
    await db_session.commit()
    assert (await catalogue())["language"] == "fr"
    await db_session.execute(delete(Vocabulary))
    await db_session.commit()
    assert (await catalogue())["languages"] == []
