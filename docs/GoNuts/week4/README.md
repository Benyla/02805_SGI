# Week 4 · Time, Place or Thought?

**Post:** [`posts/week4.html`](../posts/week4.html) · **Course week:** 4, *Communities and seeing networks* (modularity, Louvain, Infomap, NMI, weighted networks)

## Question

When the philosophers' Wikipedia network splits into communities, what is it splitting on: the century (time), the language (place) or the school (thought)?

This builds on the brief's suggestions to compare Louvain and Infomap with NMI and to ask "which tradition Aristotle belongs to". Here the comparison is turned into one question with three independent juries.

## What was made

| File | What |
|---|---|
| `fetch_wikidata.py` | Wikidata birth year (P569), languages (P1412), movement (P135), citizenship and influenced-by for the 1,444 philosophers → `data/wikidata_philosophers.json` |
| `build.py` | Louvain (20 seeds, unweighted and weighted) and Infomap on the giant component. AMI against each jury on all labelled nodes and on the common subset, seed ranges, jury-vs-jury agreement, a 19th-century-only test, community summaries, time travellers |
| `philosophers.json` | Everything the page reads |
| `../assets/week4.js` | Map of traditions (rows = communities, x = birth year, colour = language/movement/traveller), jury bars, one-century bars, traveller cards |

Run: `python docs/GoNuts/week4/build.py` (about 10 s, needs the `.venv` with infomap).

## Results (last build)

- Giant component: 1,374 philosophers and 9,139 links. Louvain finds 9 communities (Q = 0.51, seed stability NMI 0.73). Weighted Louvain gets Q = 0.57. Infomap finds 35 modules.
- **AMI on the 311 philosophers with all three labels (Louvain):** place 0.54, time 0.48, thought 0.27. Place is ahead in every method: clearly under Infomap's 10 seeds (0.53–0.56 vs 0.42–0.44), within seed noise under Louvain. Thought is last everywhere.
- **Null.** Louvain on 10 degree-preserving rewired networks scores at most 0.02 AMI with any jury.
- **Granularity-fair version** (every jury cut to its 7 most common labels): place 0.58, time 0.48 (0.43 with birth-year bins), thought 0.41 (n = 91). The ranking holds but thought's gap shrinks.
- **19th century only:** language 0.21, movement 0.09, subfield 0.08.
- **85 time travellers** (born at least 300 years outside the row's middle half, degree at least 3, at least 2 links inside, hub excluded):
  - Plato's row: the Platonic revival (Plethon, Bessarion, Ficino, Patricius) and Montaigne.
  - Aristotle's medieval row: the Church Fathers (Augustine, Boethius, Pseudo-Dionysius), the neo-Thomists (Maritain, Gilson, pulled by Aquinas) and the Islamic modernists (al-Afghani, Abduh).
  - Thomas More in Kant's row, pulled by Kautsky, Lenin and Engels.

## Validation done

- **Scope/soundness review (Sonnet agent).** It flagged:
  - the missing null (added: rewired networks);
  - granularity unfairness across juries (added: the 7-class comparison);
  - the loose traveller rule (replaced with the middle-half rule, minimum degree, and hub exclusion);
  - an unsupported Hu Shih story (removed, since the Chinese reformers are no longer travellers under the stricter rule);
  - "Aristotle belongs to several traditions" stated without an overlapping method (softened to an open question);
  - the missing Infomap seed range (added) and the best-seed figure (now stated).
- **Number audit (Haiku agent).** All bound numbers resolve. Fixed: "born before 1900" (the lists include Eric Hoffer, born 1902), the Russell row as the "turn of the 20th century", the Confucius row starting in the Spring and Autumn period, and the Hu Shih / Liang Qichao pull story.

## Checks done

- BC birth years: the first Wikidata parse dropped the minus sign. The parser is fixed, and BC dates are restored from the century list.
- Every traveller story on the page was checked against `pulled_by` in the JSON.
- Rendered at 1280px and 390px: no errors, no unbound numbers, no overflow.

## Final validation round (Sonnet agent: brief, soundness, UI in headless Chrome)

- **Brief and UI pass.** The earlier fixes were verified in code and JSON, and every control works.
- **Fixed after the round:**
  - The traveller list showed only 12 cards in JSON order, so the named stories (Plethon, Bessarion, Maritain…) weren't visible. Story travellers now come first, with a "show all N" button.
  - The al-Afghani/Abduh pull is now stated accurately ("each other and Al-Farabi, Al-Ghazali, Avicenna").
  - The jury-figure caption now says Infomap is a default-seed run and that the null covers Louvain only.
  - "Close to one variable" was softened to "overlap heavily", and a not-like-for-like note was added to the 19th-century comparison.
  - Phone map labels have a halo and show the row size.

## Missing / could be better

- Movement labels cover only 23% of philosophers, mostly modern Western ones.
- No overlapping-community method (link communities or k-cliques), so whether Aristotle belongs to two rows is left open.
- Language = one label chosen from a list (Latin dropped unless it is the only one).
