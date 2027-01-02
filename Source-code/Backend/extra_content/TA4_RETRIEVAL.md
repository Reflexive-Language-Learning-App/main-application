# Experimental Spanish sentence engine

**Paused through V1 as of 2027-01-02.** The implementation baseline is `5a90d13`. [TA-4](../../../Documentation/Proposal/track-a-v1/ta-4.md) is complete for development. G2 ownership, linguistic review and learner validation remain open. [TA-5](../../../Documentation/Implementation/Track%20A%20%E2%80%94%20Initial%20Implementation%2C%20Core%20Loop.md) planning is in progress.

Enable Settings → Language → Experimental sentence engine. Restart the updated backend and reload the updated frontend before testing. No database migration is needed. The default is off. Each engine keeps its own attempts and recent history in the existing sentence practice state.

The pilot retrieves from 295 screened Spanish and English pairs, five per populated topic in the reference catalogue including Common. The server checks live vocabulary identities and topic membership before selection. Vocabulary locks still apply. A smaller installation can have fewer examples or none. Switch off to resume standard practice.

The shuffle prefers unseen examples and varies verbs, focus words and frames. Cloze masks the marked verb. Jumbler expects the source order and punctuation. Other valid word orders can be rejected. The sample still needs independent language review. No model or corpus download runs during practice.

## Credits

The bilingual texts in `app/modules/content/retrieval_es.csv` come from [Tatoeba](https://tatoeba.org/) under [CC BY 2.0 FR](https://creativecommons.org/licenses/by/2.0/fr/). Each row records the respective contributors and sentence IDs in the Spanish and English author and ID columns. Append each ID to https://tatoeba.org/en/sentences/show/ to open its source. Retain attribution when redistributing the texts. Exercise transformations include masking and reordering tokens. Topic, frame and vocabulary annotations are local additions.

## Where to resume

Start with the checked-in [CSV](../app/modules/content/retrieval_es.csv). The application retrieves complete sentences. The experiment tested whether a constrained shuffle can vary the practice a learner sees. It did not establish that freely combining a possessive, subject, conjugated verb and object produces natural Spanish. For example, *Mi madre cocina arroz* needs agreement, a plausible subject and object, a correct translation and an unambiguous exercise. Keep any future template expansion or small Spanish model as a separate comparison arm.

| Responsibility | Entry point |
| --- | --- |
| Standard composition and shared example properties | [content/sentences.py](../app/modules/content/sentences.py) |
| CSV parsing, active UUIDs, topic assignment and verb mask | [content/retrieval.py](../app/modules/content/retrieval.py) |
| Counts and placement | [immersion/lessons.py](../app/modules/immersion/lessons.py) |
| Preferences, eligibility, selection, attempts and grading | [immersion/sentences.py](../app/modules/immersion/sentences.py) |
| Guest import and account preference | [client](../../Frontend/src/lib/api/sentences.ts), [login](../../Frontend/src/views/identity/LoginView.vue), [settings](../../Frontend/src/views/settings/LanguageView.vue) |
| Exercise display, preparation and source links | [SentencePractice.vue](../../Frontend/src/views/immersion/SentencePractice.vue) |

### Runtime contract

1. Install [TA-3.5 content](TA35.md) and apply the base TA-4 migration. The package data declaration in [pyproject.toml](../pyproject.toml) must include the CSV. Deploy both app halves together. Verify the guest and signed-in switches against the deployed version. A merge alone cannot verify deployment.
2. The language preferences endpoint reads without starting a lesson. The practice endpoint accepts `save` and `import`. Existing account preferences win over guest import. Older clients omitting `experimental` preserve its saved value. The flags `quiet` and `unrestricted` control preparation and eligibility separately.
3. Only the parsed Spanish inventory is cached per process. The server checks current focus membership, active focus, verb and support IDs, and reachable support lessons. Named lessons take precedence over Common. Placement can narrow Common. An empty bank can yield a 404 on direct practice requests. Check counts and installed IDs before debugging the selector. There is no automatic fallback.
4. A focus qualifies with a progress record whose due date is strictly in the future. Unrestricted practice bypasses this lock. Unlearned support drives preparation and Do You Know. A verb used as the mask is separate from support. Grammar strings in the source do not confer vocabulary mastery. An eligible issued exercise can survive its focus becoming due. Sentence grades never update vocabulary scheduling.
5. Within the language state, `sentence_practice.topics` and `sentence_practice.retrieval_topics` keep separate topic attempts, recent keys and retries. Resume by token. A stale token must fail. Never reuse a key for a changed exercise while attempts reference it. Removing an example can invalidate a saved attempt. Plan retirement before replacing rows.
6. Selection prefers unseen keys. Sample up to 24 unused rows. Prefer a change of frame, verb UUID and focus, relaxing first to verb plus focus, then verb plus frame. Weight candidates by 2 raised to the negative repetition penalty. Over the last four rows, add 2 for a matching verb, 2 for a matching focus and 1.5 for a matching frame, divided by squared distance. On exhaustion retain the last key when possible. A missed surface form requests a different context after two intervening items if one is available. Small eligible pools constrain diversity.

### Inventory and grading

Use UTF-8 CSV with the existing header. Keep Spanish and English IDs, contributors and original text together. `topic` is the home key. `focus` is the unlocking vocabulary UUID. `verb` is the lemma UUID. `support` contains space-separated additional UUIDs. `frame` is a coarse diversity hint. `verb_index` is zero-based over whitespace chunks, including attached punctuation. The key is `tatoeba-<es_id>`. Never key by English text.

For Spanish ID 4482654, *Me gusta el pan.* has focus *pan*, lemma *gustar* and index 1. Cloze shows *Me ___ el pan.* and accepts *gusta*. Jumbler expects the full original including the period. Grading normalizes Unicode NFC, whitespace and case. Accents and punctuation still matter. Alternative orders, paraphrases and multiword masks require explicit design and tests.

The frozen file has 295 Spanish IDs, 294 distinct English IDs, 269 focus UUIDs, 92 verb UUIDs and six frames. Of 59 pools, 53 have five distinct focuses. Change, Digital, News and Personality have four, Problems has three and Instructions has one. A learner can study several words and still unlock nothing. 183 rows have empty support, so the absence of a preparation note can be expected.

Run from `Source-code/Backend` with backend dependencies installed. This read-only check uses the runtime parser and the repository topic definitions. It cannot verify translation, live availability or progress.

```bash
python - <<'PY'
from collections import Counter, defaultdict
from app.modules import content
from app.modules.content.retrieval import _inventory

topics = content.topics("es", include_refills=True)
counts, focuses, verbs, ids, texts = Counter(), defaultdict(set), set(), set(), set()
for row, focus, verb, support in _inventory():
    t, key = row["topic"], int(row["es_id"])
    text = row["spanish"].strip()
    tokens = text.split()
    assert key > 0 and key not in ids and text.casefold() not in texts, key
    assert int(row["en_id"]) > 0 and row["english"].strip(), key
    assert all(row[k].strip() for k in ("es_author", "en_author", "frame")), key
    assert 4 <= len(tokens) <= 8 and len(text) <= 160, key
    assert 0 <= int(row["verb_index"]) < len(tokens), key
    assert t in topics and (t == "common" or focus in topics[t][2]), key
    assert not {focus, verb}.intersection(support), key
    ids.add(key)
    texts.add(text.casefold())
    counts[t] += 1
    focuses[t].add(focus)
    verbs.add(verb)
print(len(ids), len(counts), len(set.union(*focuses.values())), len(verbs))
print({t: (counts[t], len(f)) for t, f in focuses.items() if len(f) < 5})
PY
```

## Offline experiment record

The repository preserves the screened selection. The research scripts, form index, original exports and manual exclusions are outside the runtime repository. The procedure below supports a new trial. Exact historical regeneration requires archived inputs and editorial decisions. To restore the shipped sample, use the CSV at `5a90d13`. Never overwrite the active file with a fresh crawl.

### Inputs and provenance

Use the [Spanish](https://downloads.tatoeba.org/exports/per_language/spa/) and [English](https://downloads.tatoeba.org/exports/per_language/eng/) Tatoeba exports. Collect sentence TSVs, direct Spanish–English links and detailed rows for contributor lookup in the same snapshot. Verify IDs and text before crediting authors. The live downloads rotate. Record new hashes and rerun all comparisons if an input differs.

| Original input | SHA-256 |
| --- | --- |
| Spanish sentences | `ece2a7440a72143f0e123552fe7d6f7a75900ab7f282b9461b0fcec6a7a8b08b` |
| English sentences | `97eeb4cdb9ea60c4c90501fbf50b39896e2effa99bf44690da876e5b74f83ebf` |
| Spanish–English links | `afc07a0df7cc716ed8e1a3fb2a15c5622a956700381982d838ef203a017fe147` |
| Spanish detailed | `00d60002d7885a77d2d1ff042c8188384e7e6d7b65b80c07e62e917de0804fbf` |
| English detailed | `5f86db739866d0b2950a3fe91bf8d1070843f5c1f9eaf8378eeb84c8877782f4` |
| Spanish-team-reference.zip | `b1e5228aee1afb4c1086c5680809c76d8743e8c62a5645106ca3c2edc6c3247c` |
| retrieval_es.csv | `c775518d05ecb29daf95b785905aee5d3816c4b0e3c75d1eaed2e0ddc6be22d4` |

### Candidate pipeline

1. Read `reference/track-a-2084.csv` and `review/foundations-50.csv` from the team archive. Preserve sense UUIDs, part of speech, cue and topic membership. Index present indicative and plural candidates from [Kaikki Spanish](https://kaikki.org/dictionary/Spanish/) and retain the source attribution and team license notices. Keep inflections attached to their base senses. Do not add draft grammar forms or the ten proposed nouns as active vocabulary here.
2. Offline configuration was Linux, Python 3.12, spaCy 3.8.7 and `es_core_news_md` 3.8.0 without NER, six workers with BLAS and OpenMP limited to one thread each. Of 444,657 Spanish records, 276,921 distinct case-folded strings passed a 4–8 word filter. Direct links left 171,860. Parser token checks left 171,852.
3. Match lemma and part of speech, allow supported surface forms and require one finite verb plus simple punctuation checks. A lemma matching the surface does not prove agreement or meaning. The catalogue alone left 66 candidates. Simulating 35 foundational forms yielded 7,366. Adding *a, al, del, se, me, te, nos, sus, quién* yielded 11,391. These counts represent alternative runs. The nine extra grammar candidates are separate from the original Food pilot’s nine surface mappings.
4. Assign scarce named topics first, then Common, keeping one home per Spanish text. This gave 57 pools with at least twenty candidates versus 51 when all competed equally. Digital had 12 and Instructions 13. Only 432 of 469 named senses received a focus assignment. A stricter English cue filter left 10,471 candidates and 407 senses. Use cue alignment to prioritize review because valid paraphrases can fail literal matching.
5. Prefer aligned direct translations, then the wider pool. Exclude flagged IDs, missing owners, mismatched text, repeated tiles, ambiguous token boundaries and masks without a matching verb identity. Greedily favor new focuses, then verbs, then frames, then fewer dependencies and shorter text. Screen both languages and record manual replacements by ID. The previous screening caught *mayo* used for mayonnaise in Months and *mensajes* translated as “massages”. Independent review remains outstanding.

### Performance baseline

The offline named-first trial ran 20 seeds per topic across 59 pools, or 1,180 sessions per length. Five-item sessions on the 11,391 candidates gave the following results. These measurements exclude API requests, database queries, rendering and parser work.

| Measure | Random baseline | Weighted shuffle |
| --- | ---: | ---: |
| Adjacent frame repeats | 20.91% | 0.06% |
| Adjacent finite verb repeats | 12.18% | 0% |
| Adjacent focus repeats | 26.06% | 1.69% |
| Median selector CPU per five | 0.004 ms | 0.141 ms |
| p95 selector CPU per five | 0.011 ms | 0.366 ms |

Peak process RSS was about 27 MiB. Five-item sessions had no repeated strings. At twenty items, 300 of 23,600 slots recycled strings. The shipped five-row pools necessarily repeat sooner. A selector can improve ordering without increasing coverage. No production latency or learning benefit follows from these numbers.

## Restart checklist after V1

1. Recheck [TA-4 acceptance criteria](../../../Documentation/Proposal/track-a-v1/ta-4.md#before-wider-release). Assign a bilingual reviewer and content owner. Review sense fit, tense, agreement, appropriate language, translation, alternate valid answers, credits and grammar prerequisites. Separate focus, mask and support explicitly.
2. Measure zero-unlock rates and distinct eligible examples after one and five studied senses per topic. Include sparse topics, placement above rank one, due words and missing refills. Prioritize Instructions. Compare retrieval against standard composition on identical learner states before adding a model.
3. Run the [backend setup](../README.md) against a disposable PostgreSQL test database. From Backend run `python -m pytest -c pyproject.toml ../Tests/Backend/test_ta4*.py ../Tests/Backend/test_immersion*.py`. From Frontend run `npx vitest run ta4` and `npm run build`. Add new behavior tests separately. Existing entry points include [retrieval](../../Tests/Backend/test_ta4_retrieval.py) and [settings](../../Tests/Frontend/ta4-experimental.spec.ts).
4. In a verified test account start a standard exercise, enable the engine, grade both modes, reload, then switch back. Check independent tokens, stale submissions, tiny pools, popup suppression, preparation return, credits, unchanged review dates and guest import precedence. Confirm course and lesson counts agree. Prior local testing exercised Food and Family. The deployed guest panel showed only two preferences in one session. Verify the deployed build before assuming parity. Signed-in cloud testing remains open.
5. Benchmark cold and warm catalogue, start, grade and next requests under representative concurrency. Record p50/p95/p99 wall time, query counts, CPU and peak memory per worker, versions, hardware, seed and inventory hash. Set latency and quality targets before comparing variants. Keep parsing offline unless a measured benefit justifies changing the request path.
6. Reserve unseen examples and run delayed transfer checks with matched vocabulary. Record hints and separate meaning from word-order errors. Freeze reviewed rows with an ID-level change log. Preserve vocabulary UUIDs, learner state and frozen Arena releases. For a single learner, turning off the switch returns to standard practice. For a deployment rollback restore the previous compatible frontend, backend and inventory together. Retain both cursors.
