"""Stage 4.5D. Compare pinned Spanish releases without connecting to a DB."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

from app.modules.content import make_word_id, topics


C = "2969bf90e867cdf5e1766feaa2e4b20438fe7ee5aba80e8bf0d3dc26a0eabd58"
C3 = "04a5e7e9a8479612547c679a3037157f291c718e2c33a532ac2c1ead161ed596"
FIELDS = ("cue", "hint", "answers")


def read(path, expected):
    with ZipFile(path) as archive:
        if archive.namelist().count("identity.json") != 1:
            raise ValueError("Expected one identity manifest")
        raw = archive.read("identity.json")
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected release in {path.name}")
    data = json.loads(raw)
    if len(data["rows"]) != 2000 or len(data["history"]) != 2000:
        raise ValueError("Incomplete Spanish release")
    return data


def index(rows):
    result = {}
    for row in rows:
        uid = row["proposed_id"]
        expected = make_word_id("es", row["word"], None, row["sense_tag"])
        if uid in result or str(expected) != uid or row["word"] not in row["answers"]:
            raise ValueError("Invalid or duplicate identity " + uid)
        result[uid] = row
    return result


def plan(lessons, timed, catalogue):
    base, arena = index(lessons["rows"]), index(timed["rows"])
    v1 = {h["original_id"]: h["decision"] for h in lessons["history"]}
    if len(v1) != len(lessons["history"]) or v1 != {
        h["original_id"]: h["decision"] for h in timed["history"]
    }:
        raise ValueError("Inconsistent V1 decisions")
    held = {uid for uid, decision in v1.items() if decision in {"Exclude", "Investigate"}}
    for row in [*base.values(), *arena.values()]:
        if row["proposed_id"] in held or row["original_id"] in held:
            raise ValueError("Held identity")
    for uid in base.keys() & arena.keys():
        if any(base[uid][k] != arena[uid][k] for k in ("word", "pos", "sense_tag", "family")):
            raise ValueError("Shared identity conflict " + uid)

    # Never infer a replacement from a spelling alone. Only append fresh families.
    families = {r["family"]: uid for uid, r in base.items()}
    existing = {r["word"] for r in base.values()}
    additions, separate = [], {}
    for uid, row in arena.items():
        if uid in base:
            continue
        previous = families.get(row["family"])
        if previous and row["mapping"] == "new sense":
            separate[uid] = previous
        elif (not previous and row["mapping"] == "addition" and not row["original_id"]
              and uid not in v1 and row["word"] not in existing):
            additions.append(uid)
        else:
            raise ValueError("Unresolved family " + row["family"])
    additions.sort(key=lambda uid: (arena[uid]["rank"], uid))
    learning = list(base) + additions
    membership = defaultdict(list)
    topic_ids = {}
    for key, (_, _, ids) in catalogue.items():
        topic_ids[key] = [str(uid) for uid in ids]
        for uid in topic_ids[key]:
            if uid not in base:
                raise ValueError("Missing original topic sense " + key)
            membership[uid].append(key)
    differences = {}
    for uid in sorted(base.keys() & arena.keys()):
        changes = [k for k in FIELDS if base[uid][k] != arena[uid][k]]
        if changes:
            differences[uid] = dict(fields=changes, topics=membership.get(uid, []),
                                    learning={k: base[uid][k] for k in FIELDS},
                                    timed={k: arena[uid][k] for k in FIELDS})
    # List membership only. Do not infer placement ranks from catalogue order.
    summary = dict(
        track_a_before=len(base), track_a_proposed=len(learning), timed=len(arena),
        shared_before=len(base.keys() & arena.keys()), changed_presentations=len(differences),
        original_topic_senses=len(membership), populated_topics=sum(map(bool, topic_ids.values())),
        topic_senses_outside_arena=len(membership.keys() - arena.keys()),
        affected_topics=len({key for uid in membership.keys() - arena.keys() for key in membership[uid]}),
        general_additions=len(additions), separate_senses=len(separate),
        combined_including_history=len(v1.keys() | base.keys() | arena.keys()),
    )
    return dict(status="OFFLINE PROPOSAL ONLY", summary=summary,
                track_a_ids=learning, arena_ids=list(arena), topic_ids=topic_ids,
                general_additions=additions, separate_senses=separate,
                retained_learning_only=sorted(base.keys() - arena.keys()),
                presentation_differences=differences)


def build(c, c3, output):
    result = plan(read(c, C), read(c3, C3), topics("es"))
    result["inputs"] = {"learning": C, "timed": C3}
    with output.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, sort_keys=True)
        stream.write("\n")
    print(result["summary"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("c", "c3", "output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    build(args.c, args.c3, args.output)
