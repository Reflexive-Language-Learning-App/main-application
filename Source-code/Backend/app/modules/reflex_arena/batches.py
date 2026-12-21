"""Spanish grading effort and pure, reproducible stratified sampling."""
from bisect import bisect_left
from collections import Counter
from dataclasses import dataclass
from random import Random
from unicodedata import normalize
from uuid import UUID


def effort_units(typed: str, language: str = "es") -> int:
    if language != "es":
        raise ValueError("Spanish pilot only")
    # Pilot input alphabet is Spanish letters, composed before counting.
    return sum(1 + (c in "áéíóúüÁÉÍÓÚÜ") for c in normalize("NFC", typed))


@dataclass(frozen=True)
class Item:
    word_id: UUID
    effort_units: int
    spelling: str = ""


@dataclass(frozen=True)
class Pool:
    bins: tuple[tuple[Item, ...], ...]
    edges: tuple[int, ...]

    @classmethod
    def prepare(cls, items):
        rows = sorted(items, key=lambda x: (x.effort_units, x.word_id))
        if not rows or len({x.word_id for x in rows}) != len(rows):
            raise ValueError("empty pool or duplicate IDs")
        counts = Counter(x.effort_units for x in rows)
        if min(counts) < 1:
            raise ValueError("invalid effort")
        # Closest cumulative boundaries, keeping ties together and reserving
        # at least one distinct effort for each remaining bin.
        levels = list(counts)
        n = min(3, len(levels))
        ends, total = [], 0
        for level in levels:
            total += counts[level]
            ends.append(total)
        edges, start = [], 0
        for k in range(1, n):
            i = min(range(start, len(levels) - (n - k)),
                    key=lambda j: abs(n * ends[j] - k * total))
            edges.append(levels[i])
            start = i + 1
        bins = [[] for _ in range(n)]
        for row in rows:
            bins[bisect_left(edges, row.effort_units)].append(row)
        return cls(tuple(map(tuple, bins)), tuple(edges))


def build_batch(pool: Pool, rng: Random, exclude_ids, size: int = 30) -> list[Item]:
    blocked = {x.spelling for group in pool.bins for x in group
               if x.spelling and x.word_id in exclude_ids} if exclude_ids else set()
    eligible = [tuple(x for x in group if x.word_id not in exclude_ids
                      and x.spelling not in blocked)
                if exclude_ids else group for group in pool.bins]
    if size < 1 or sum(map(len, eligible)) < size:
        raise ValueError("insufficient eligible words or invalid batch size")
    # Allocate original proportional quotas. Saturate capacity-constrained
    # bins first, then redistribute their deficit among the remaining bins.
    active = list(range(len(eligible)))
    left, result = size, []
    while active and left:
        weight = sum(len(pool.bins[i]) for i in active)
        full = [i for i in active if len(eligible[i]) * weight < left * len(pool.bins[i])]
        if full:
            for i in full:
                result.extend(eligible[i])
                left -= len(eligible[i])
                active.remove(i)
            continue
        # One shared random offset gives unbiased integer quotas summing to left.
        carry = rng.randrange(weight)
        for i in active:
            take, carry = divmod(left * len(pool.bins[i]) + carry, weight)
            result.extend(rng.sample(eligible[i], take))
        break
    rng.shuffle(result)
    # Preserve the original draw unless two senses collide. Refill in-bin first.
    used = set()
    for i, item in enumerate(result):
        key = item.spelling or item.word_id
        if key in used:
            group = eligible[bisect_left(pool.edges, item.effort_units)]
            choices = [x for x in group if (x.spelling or x.word_id) not in used]
            if not choices:
                choices = [x for g in eligible for x in g
                           if (x.spelling or x.word_id) not in used]
            if not choices:
                raise ValueError("insufficient distinct spellings")
            result[i] = item = rng.choice(choices)
        used.add(item.spelling or item.word_id)
    return result


def simulate(pool: Pool, runs=100_000, seed=20261220):
    """Independent first batches. Check every ID, including never-drawn IDs."""
    rng, seen, totals = Random(seed), Counter(), []
    for _ in range(runs):
        batch = build_batch(pool, rng, ())
        seen.update(x.word_id for x in batch)
        totals.append(sum(x.effort_units for x in batch))
    hits = [seen[x.word_id] for group in pool.bins for x in group]
    expected = runs * 30 / len(hits)
    total = sum(totals)
    within = sum(abs(t * runs - total) * 10 <= total for t in totals)
    misses = sum(abs(h * len(hits) - runs * 30) * 10 > runs * 30 for h in hits)
    return dict(seed=seed, runs=runs, expected=expected, minimum=min(hits),
                maximum=max(hits), exposure_failures=misses, mean=total / runs,
                fraction_within=within / runs,
                passed=misses == 0 and within * 100 >= runs * 95)
