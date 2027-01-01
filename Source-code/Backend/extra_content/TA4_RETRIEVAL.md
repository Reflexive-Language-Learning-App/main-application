# Experimental Spanish sentence engine

Enable Settings → Language → Experimental sentence engine. Restart the updated backend and reload the updated frontend before testing. No database migration is needed. The default is off. Each engine keeps its own attempts and recent history in the existing sentence practice state.

The pilot retrieves from 295 screened Spanish and English pairs, five per populated topic in the reference catalogue including Common. The server checks live vocabulary identities and topic membership before selection. Vocabulary locks still apply. A smaller installation can have fewer examples or none. Switch off to resume standard practice.

The shuffle prefers unseen examples and varies verbs, focus words and frames. Cloze masks the marked verb. Jumbler expects the source order and punctuation. Other valid word orders can be rejected. The sample still needs independent language review. No model or corpus download runs during practice.

## Credits

The bilingual texts in `app/modules/content/retrieval_es.csv` come from [Tatoeba](https://tatoeba.org/) under [CC BY 2.0 FR](https://creativecommons.org/licenses/by/2.0/fr/). Each row records the respective contributors and sentence IDs in the Spanish and English author and ID columns. Append each ID to https://tatoeba.org/en/sentences/show/ to open its source. Retain attribution when redistributing the texts. Exercise transformations include masking and reordering tokens. Topic, frame and vocabulary annotations are local additions.
