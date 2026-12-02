# Week 7 · The Shadow Network

**Post:** [`posts/week7.html`](../posts/week7.html) · **Course week:** 7, *From meaning to measurement* (contextual embeddings, NER, entity resolution, co-occurrence networks, retrieval)

## Question

Erase every hyperlink and keep only the words: how much of the Marvel network can three week-7 readers (an alias dictionary, spaCy NER and MiniLM sentence embeddings) rebuild? And did the August text "see" the links Wikipedia's editors added after the snapshot?

This builds on the brief's opener (e), "can text build a useful network: compare an entity co-occurrence network to the hyperlink network and investigate edges present in only one". The prediction test uses week 1's re-derivation of today's links.

## What was made

| File | What |
|---|---|
| `extract.py` | spaCy NER over all paragraphs; all-MiniLM-L6-v2 embeddings of 4,383 ~180-word passages averaged per page → `cache/` (git-ignored) |
| `build.py` | Alias table (titles → Wikipedia redirects → infobox aliases, ambiguous mantles excluded), dictionary and NER mention networks, co-mentions on third pages, embedding 5-NN, AUC and precision@1,434 per signal, shadow-only and link-only pairs, and the 14 post-snapshot links ranked by each signal |
| `shadow.json` | Everything the page reads |
| `../assets/week7.js` | Recovery bars, force-directed overlay of real vs shadow network, shadow table, future-link strip |

Run: `python docs/GoNuts/week7/extract.py`, then `python docs/GoNuts/week7/build.py`.

If the Hugging Face download fails with a 401, an expired token on the machine is being sent automatically. Run with `HF_HUB_DISABLE_IMPLICIT_TOKEN=1`, since the model is public.

## Results (last build)

- **Names rebuild the network.**
  - Dictionary mentions: AUC 0.90. As a network it recovers 81% of real linked pairs at 74% precision.
  - NER: AUC 0.84, recall 69%, precision 78%.
  - Embeddings: AUC 0.81 but only 29% precision@1,434.
  - Co-mentions on third pages: AUC 0.59.
- **NER can't see superheroes.** When it finds one of the characters it labels it PERSON 47% of the time and ORG 34% (Hulk, Wolverine, Cyclops, Spider-Man…). Only 19% of PERSON spans resolve to one of the 303; the most common unresolved ones are first names (Peter, Jean, Betsy, Wanda).
- **The future.** 14 links were added between Aug and Dec 2026. In the August text, 10 of them joined characters whose pages already named each other, and 4 were invisible to names. The median percentile is about 99% under dictionary mentions, but one mention already reaches the top 1%. It is 84% under embeddings and 50% under third-page co-mentions.
- **Shadow-only pairs.** Some are genuinely unlinked relationships (Phil Urich ↔ Spider-Man), some were linked later (Hellion → Wolverine), and some are credits or titles.

## Checks done

- The first alias table gave nonsense top "missing links", which were mantle confusions ("Hawkeye" → the mantle page while Mockingbird's husband is Clint Barton, and "Iron Man" → the Ultimate version). Fixed with a source-priority alias table and an explicit ambiguous-mantle list.
- Names inside titles ("Web of Spider-Man #125") were removed: 879 matches. Some still slip through ("Captain Britain and MI13 #1–15"), and the page says so.
- Embedding neighbours match the course's examples (Storm → Emma Frost, Jean Grey; Doctor Strange → Doctor Druid, Jericho Drumm).
- Rendered at 1280px and 390px: no errors, no unbound numbers, no overflow.

## Final validation round (Sonnet agent: brief, soundness, UI in headless Chrome)

- **Brief and UI pass.** The percentile maths, AUC and network precision/recall were confirmed. The overlay, dragging and tooltips work.
- **Fixed after the round:**
  - **Alias bug:** "Phoenix Force" was never matched, because the node file labels the page "Phoenix (Guardians of the Galaxy)". Each page's own title is now a top-priority alias. Results were rebuilt: dictionary AUC 0.90, recall 81%, precision 75%. 10 of the 14 post-snapshot links were already named in August.
  - The future claim now leads with that count instead of the inflated median (one mention puts a pair in the top 1%).
  - The Rockslide note was corrected, and the redirect/infobox date leak is stated.
  - The overlay defaults to "only the differences" so it's no longer an amber hairball. Tooltips are per signal, and the median bar no longer blocks the dots.

## Missing / could be better

- The dictionary uses Wikipedia's own names, so it isn't independent of the links it rebuilds.
- No coreference resolution.
- The future test has only 14 links.
