"""Release pins and the equivalent-prompt policy for the accepted Spanish pool."""
from collections import defaultdict

from .batches import build_batch
from .spanish_reports import norm

IDENTITY = "04a5e7e9a8479612547c679a3037157f291c718e2c33a532ac2c1ead161ed596"
REPORT = "78083d802d10714a72c848aceb5a71ce332e1d56fba0dba4c3d446762b3b64c2"
SNAPSHOT = "dd423ac12698c22af21168798a58d9fd6bbfa3886881b11ca163da8bad48a2e0"
SOURCE = {"identity_digest": IDENTITY, "acceptance_digest": REPORT, "release": "es-C.3"}


def is_release(manifest):
    return (all(manifest.get(k) == v for k, v in SOURCE.items())
            and manifest.get("count") == 2000 and manifest.get("snapshot_sha256") == SNAPSHOT)


def draw_grouped(pool, rng, issued, members):
    """Mirror the accepted grouped preview, including its bounded redraws."""
    keys = {}
    groups = defaultdict(set)
    for m in members:
        key = (norm(m.primary_english_gloss), m.pos, norm(m.context_hint or ""))
        keys[m.word_id] = key
        groups[key].add(m.word_id)
    if not issued.issubset(keys):
        raise ValueError("Issued ID missing from snapshot")
    blocked = {other for uid in issued for other in groups[keys[uid]]}
    for _ in range(100):
        batch = build_batch(pool, rng, blocked)
        if len({keys[item.word_id] for item in batch}) == len(batch):
            return batch
    raise ValueError("Too many equivalent prompt collisions")
