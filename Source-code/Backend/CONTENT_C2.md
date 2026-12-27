# Stage 4.5C.2 Spanish timed review

Offline editorial proposal for Ranked and Unranked Timed. Nothing is published. No change to shared Content availability, Track A, grading, database, live sessions or sampler. Keep the original C identity manifest. This projection omits cards, not words across every part of speech.

> Historical snapshot. The current generator produces [C.3](CONTENT_C3.md). Use the C.2 revision for the historical commands, digest and acceptance status below.

## Reproduce in CMD

From Source-code\Backend with the existing virtual environment active. C is the directory containing the original C identity.json (the extracted C review ZIP also works). B3 contains the original B.3 comparison.csv. Use a fresh output directory.

~~~cmd
set "DATA=%USERPROFILE%\arena-data"
set "C=%DATA%\pilot45c\mapping"
set "B3=%DATA%\pilot45b3\arena"
set "C2=%DATA%\pilot45c2"
python -m app.modules.content.spanish_timed "%C%\identity.json" "%B3%" "%C2%"
~~~

Expected SHA-256 for the new identity.json is 3849346145afd6b662aa9429cf6350bd61b2c09de48a22ab60fe03bef9050851. All IDs are provisional.

## Review order

1. Check edits.csv against C. New sense proposals for reducir, mal, mayor, importar and periodo preserve earlier IDs for their prior readings. Importar reserves verb.2 for trade. Periodo now shares the time-span prompt with período. Confirm whether these warrant separate progress before freezing. Partir stays on its split reading. Cargar uses goods and truck as context.
2. Check timed_exclusions.csv (71 direct, 13 accent-only) and refill.csv (84 screened comparison additions). Accent folding is limited to leakage detection. The guard also checks accepted answers against cue and hint tokens and four-letter beginnings against hint words. Review near cognates separately.
3. Review overlaps.csv by fragment and part of speech (143 original groups). Inspect hint_review.csv for the remaining 37 groups with different answer sets. Check the actual hints, especially room, language and to go. Different wording alone cannot prove fairness. Review the merged groups too, including boss, half, job and place. Revisit the inherited media alternative for half. The grouping rule splits commas, semicolons and slashes. It cannot identify all paraphrases.
4. Check candidate.csv and history.csv. 2,000 cards give 1,928 cue/POS/hint combinations. The history tracks 2,000 original V1 records. Two excluded C additions have no V1 record. The 79 original holds remain excluded by identity. Historical texts may contain unsuitable content. Keep these internal. The automated policy checks target, answers, cue and hint. Fluent editorial and source review remain necessary, including every refill.
5. The 100,000-batch exposure and effort gates and successive session checks remain pending. Automatic review interrupted the earlier attempt following a Visual Studio telemetry request. Its origin remains unconfirmed. Verify the environment and disable outbound telemetry first. The original evaluator pins C only. After review, explicitly authorize the final manifest digest in the evaluator and record that digest in the report. Never substitute the C report for C.2. Rerun after any selection or identity changes. Freeze only after acceptance and sign-off.

The review ZIP includes source credit and licence files. Retain those when sharing adapted data. The packaged editorial rules are adaptations under the same CC BY-SA 4.0 terms as the review data. See the project's third-party notices.
