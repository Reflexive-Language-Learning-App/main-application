"""Track A TA-1 — the shared answer-grading rule (`app.core.answer_rules`).

Falsifiable question (Implementation doc §2, TA-1 row): does
`is_correct`/`normalize_answer` agree, case by case, with the frontend's
`grading.ts` — NFC + lowercase, accents and ñ strict, nothing trimmed?

No database: `conftest.py`'s async fixtures only activate for tests
that request `db_session`, so this file needs none of them.
"""

import json
import sys
import unicodedata
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "Backend"))

from app.core.answer_rules import is_correct, normalize_answer  # noqa: E402

# The representative cases from the Implementation doc §3.2 table.
DOC_TABLE_CASES = [
    ("Café", ["café"], True),
    ("cafe", ["café"], False),  # accent strict
    ("CAFÉ", ["café"], True),
    ("cafe\u0301", ["café"], True),  # decomposed input, NFC-normalized
    ("año", ["año"], True),
    ("anos", ["años"], False),
    ("carro", ["coche", "carro", "auto"], True),
    ("", ["a"], False),
]

# `Source-code/Tests/Frontend/arena-oracle/grading-cases.json` — the
# Reflex Arena's own oracle for `grading.ts`. Doc §3.2: "when that file
# is in the repo, add a test that reads it too." It is.
GRADING_CASES_PATH = (
    Path(__file__).resolve().parents[1] / "Frontend" / "arena-oracle" / "grading-cases.json"
)


@pytest.mark.parametrize("typed,accepted,expected", DOC_TABLE_CASES)
def test_is_correct_doc_table(typed: str, accepted: list[str], expected: bool) -> None:
    assert is_correct(typed, accepted) is expected


def test_normalize_answer_uses_nfc_then_lower_not_casefold() -> None:
    # NFC: a precomposed and a decomposed form of the same string normalize
    # to the same (precomposed) result.
    decomposed = "cafe\u0301"
    precomposed = "café"
    assert normalize_answer(decomposed) == normalize_answer(precomposed) == precomposed

    # str.lower(), not str.casefold(): the German ß must NOT expand to
    # "ss" (casefold does this; lower does not, matching
    # `toLocaleLowerCase`).
    assert normalize_answer("STRASSE") == "strasse"
    assert normalize_answer("straße") == "straße"
    assert "straße".casefold() != normalize_answer("straße")  # casefold would give "strasse"


def test_normalize_answer_does_not_trim() -> None:
    assert normalize_answer(" café ") == " café "


def test_is_correct_empty_accepted_list_is_false() -> None:
    assert is_correct("a", []) is False


def test_is_correct_matches_any_accepted_answer() -> None:
    assert is_correct("AUTO", ["automóvil", "auto"]) is True
    assert is_correct("camion", ["camión"]) is False


@pytest.mark.skipif(not GRADING_CASES_PATH.exists(), reason="grading-cases.json not present")
def test_is_correct_matches_frontend_oracle() -> None:
    cases = json.loads(GRADING_CASES_PATH.read_text(encoding="utf-8"))
    for case in cases["isCorrect"]:
        assert is_correct(case["typed"], case["accepted"]) is case["expected"], case


@pytest.mark.skipif(not GRADING_CASES_PATH.exists(), reason="grading-cases.json not present")
def test_normalize_answer_matches_frontend_oracle() -> None:
    cases = json.loads(GRADING_CASES_PATH.read_text(encoding="utf-8"))
    for case in cases["normalizeAnswer"]:
        # The oracle's inputs/outputs are already NFC; normalize the
        # expectation the same way to make the comparison robust to the
        # JSON source encoding, not to change the rule under test.
        expected = unicodedata.normalize("NFC", case["output"])
        assert normalize_answer(case["input"]) == expected
