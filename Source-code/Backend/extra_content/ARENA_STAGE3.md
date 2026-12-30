# Spanish Reflex Arena · Stage 3

This guide builds the historical V1 prerequisite. For a fresh local installation follow the [complete setup order](CONTENT_PIPELINE.md). Do not reseed an expanded installation.

This backend-only change introduces no endpoints. Use PostgreSQL 16 and the
backend's existing Python environment. From Source-code/Backend in PowerShell,
with the intended local DATABASE_URL and a separate TEST_DATABASE_URL set:

```powershell
python -m pip install -e ".[dev,seed]"
python -m alembic heads
python -m alembic upgrade head
python -m pytest -q
```

The migration follows 683f7d00035f. A downgrade drops the three new tables.
Never downgrade a database containing progress or live vocabulary.
The offline seed extra pins wordfreq. Backend startup and tests do not need
that extra. Use the English Wiktionary extraction for Spanish from
[Kaikki](https://kaikki.org/dictionary/Spanish/), decompressed UTF-8 JSONL.
Retain the actual source file, release date, corrections and reports outside
Git. The snapshot label must identify the input you used. The example uses
a local folder outside the checkout.

## Accepted pilot or new build?

For the accepted Spanish V1, extract the teammate ZIP under `$HOME/arena-data` and skip to [teammate setup](#quality-pass-and-teammate-setup). Use the candidate digest in the [acceptance record](../../../Documentation/Implementation/arena-acceptance.md#stage-3). The seed extra is needed only for regeneration. Keep attribution with the files and see the [data licence](../../../DATA_LICENSE.md).

## Build and inspect

```powershell
$dir = Join-Path $HOME 'arena-data'
$inputFile = Join-Path $dir 'kaikki.org-dictionary-Spanish.jsonl'
$release = '2026-12-20'  # Accepted snapshot label. Verify the source digest first.
$out = Join-Path $dir 'es-rebuild'
$flags = @($inputFile, '--snapshot', $release, '--pool-version', '1', '--out', $out)
$flags += @('--corrections', (Join-Path $dir 'es-v1-corrected/corrections-v2.json'))
python -m app.modules.reflex_arena.seed @flags
```

An unresolved collision intentionally stops the command before publication.
Review review.json, including the top 100 and 50 sampled outside them. Check
translations, accents, real dictionary form links, unwanted function words,
homographs, sense identity and synonyms. The first concise lexical gloss is a heuristic. Verify sense changes manually. Link resolution uses direct, same-POS links to
attested heads. Check the ambiguous and unmapped/filtered counts. The Spanish
alphabet is restricted to NFC letters including ñ, ü and accented vowels.

For a new candidate only, copy corrections-v2.json into a separate UTF-8 corrections.json keyed by actual review UUIDs. For example:

```json
{
  "<word-id>": {"hint": "finance"},
  "<other-id>": {"gloss": "to have", "answers": ["tener"]},
  "<unfair-id>": {"exclude": true}
}
```

A hint is at most two words and 20 characters. For true synonyms supply the
same complete answer set to each affected prompt, or exclude the weaker one.
Exclusions backfill from the next ranked entries. Rebuild and review the new
candidate after corrections. Do not edit generated reports.

```powershell
$flags[-1] = Join-Path $dir 'corrections.json'  # Only for a new candidate
python -m app.modules.reflex_arena.seed @flags
```

## Publish to the configured database

Keep the accepted corrections file for an exact rebuild. Verify validation.json
reports zero unresolved rows and a passing simulation. Record the reviewer,
date, findings and review_sha256. Only after manual acceptance, run:

```powershell
$token = (Get-Content (Join-Path $out 'review.json') -Raw | ConvertFrom-Json).review_sha256
python -m app.modules.reflex_arena.seed @flags --apply-reviewed $token
```

This recomputes the candidate. A stale token or failed simulation prevents a
write. The token identifies content, not reviewer identity. Reapplying verifies
the existing snapshot. Rebuilds with different inputs require a new positive
pool version and a separate report folder. Archive candidate.json and the
source files. Do not publish bulk data. Verify redistribution, attribution
and credits before launch.

## Integration

Track A imports make_word_id from app.modules.content. Spanish readings are
NULL in PostgreSQL and empty in the UUID input. Never rotate the namespace
or silently change the meaning of an existing sense tag. A changed existing
gloss stops a new seed for manual review. Correct the override to preserve the
original meaning or handle the change in a separately reviewed migration.
Shared entries are insert-only here. Seed runs never remove previous words.

The original simulation uses 100,000 independent initial batches and seed 20261220. Live sessions use server-controlled randomness and read prompts and answers from frozen members. The default batch needs 30 eligible words. See [Arena V2](ARENA_V2.md) for the current selection rules.
Synthetic tests do not certify the actual Spanish distribution.

## Quality pass and teammate setup

Use a fresh output directory (for example es-v1-corrected) and a fresh database
for an unpublished replacement pilot. Leave the original pool untouched.
Supply the reconciled corrections file in place of the first one. To compare,
add --compare followed by the original candidate.json path to the seed command.
Review quality-report.json for POS counts, excluded frequency, manual exclusions,
per-form contributions, prompts over 40 characters or six words, duplicate prompts,
and changed rankings. Resolve stale corrections and collisions before approval.
A dominant inflection is flagged when it contributes at least 80 percent.

A reviewer should independently communicate the approved candidate_sha256 after
checking the review and simulation. It is a canonical JSON digest, not a raw file
hash. Never use a digest supplied only by an untrusted snapshot. Keep the
dictionary, corrections, reports and generated rows outside Git. Verify licence
terms before sharing. A teammate who has the approved pipeline 2 candidate.json
and validation.json can use the normal backend installation without the seed
extra. Point DATABASE_URL at their own fresh local database and run:

```powershell
python -m alembic upgrade head
$folder = Join-Path $HOME 'arena-data/es-v1-corrected'
$digest = Read-Host 'Approved candidate digest from reviewer'
$opts = @('--file', (Join-Path $folder 'candidate.json'), '--validation', (Join-Path $folder 'validation.json'), '--approved-sha256', $digest)
python -m app.modules.reflex_arena.import_snapshot @opts
python -m app.modules.reflex_arena.import_snapshot @opts --apply
```

The first command after setup is read-only. The second rechecks the 2,000
IDs, prompts, effort, frozen membership and 100,000 batches before a transactional
write. A repeated import verifies the existing pool. Use the shared ID function
for TA-2 fixtures. No learner data belongs in the exchange files.
