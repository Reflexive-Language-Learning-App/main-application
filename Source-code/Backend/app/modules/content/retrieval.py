"""Offline bilingual inventory. Only immutable source metadata is cached."""

import csv
from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files
from uuid import UUID

from .lookup import learning_words
from .sentences import Example


@dataclass(frozen=True)
class Retrieved(Example):
    frame: str
    verb_index: int
    credits: tuple[tuple[int, str], ...]

    @property
    def pattern(self):
        return self.chunks[self.verb_index].strip("¿¡.?!")

    @property
    def prompt(self):
        tokens = list(self.chunks)
        tokens[self.verb_index] = tokens[self.verb_index].replace(self.pattern, "___")
        return " ".join(tokens)

    @property
    def solution(self):
        return self.sentence


@lru_cache(maxsize=1)
def _inventory():
    with files(__package__).joinpath("retrieval_es.csv").open(
        encoding="utf-8", newline=""
    ) as f:
        return tuple(
            (
                r,
                UUID(r["focus"]),
                UUID(r["verb"]),
                tuple(map(UUID, r["support"].split())),
            )
            for r in csv.DictReader(f)
        )


async def retrieval_banks(db, language, topics, active, only=None):
    if language != "es":
        return {}
    membership = {k: set(ids) for k, (_, _, ids) in topics.items()}
    homes = {
        uid: k
        for k in reversed(list(membership))
        if k != "common"
        for uid in membership[k]
    }
    selected = []
    for row, focus, verb, support in _inventory():
        home = row["topic"]
        if only is not None and home != only:
            continue
        if (
            focus not in membership.get(home, ())
            or not {focus, verb, *support} <= active
        ):
            continue
        # Every preparation link must lead to a reachable lesson.
        links = tuple((homes.get(uid, "common"), uid) for uid in support)
        if any(uid not in membership[k] for k, uid in links):
            continue
        selected.append((row, focus, verb, links))
    if not selected:
        return {}
    verbs = await learning_words(db, {verb for _, _, verb, _ in selected})
    result = {}
    for row, focus, verb, links in selected:
        key = "tatoeba-" + row["es_id"]
        result.setdefault(row["topic"], {})[key] = Retrieved(
            key,
            focus,
            links,
            verb,
            tuple(row["spanish"].split()),
            row["english"],
            verbs[verb].target_word,
            row["frame"],
            int(row["verb_index"]),
            tuple(
                (int(row[lang + "_id"]), row[lang + "_author"]) for lang in ("es", "en")
            ),
        )
    return result
