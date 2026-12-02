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
- **AMI on the 311 philosophers with all three labels (Louvain):** place 0.54, time 0.48, thought 0.27. Every method gives the same ranking. Place and time overlap within the seed ranges, so we call them a tie. Thought is clearly last.
- Place and time agree with each other at AMI 0.41. In the West, language changed with the century.
- **19th century only:** language 0.21, movement 0.09, subfield 0.08.
- **Communities = traditions.** Western rows are slices of time (Plato / medieval Aristotle / early-modern Leibniz / German Kant / analytic Russell). The Chinese (Confucius) and Indian (Madhvacharya) rows are threads through time.
- **190 time travellers** (at least 500 years from their row's median). Renaissance humanists sit with the ancients, 20th-century Chinese reformers with Confucius, and Aristotle with the medieval schoolmen (pulled by Al-Farabi, Aquinas, Al-Kindi, Boethius). 174 of his 300 links still go outside that row.

## Checks done

- BC birth years: the first Wikidata parse dropped the minus sign. The parser is fixed, and BC dates are restored from the century list.
- The pull-neighbours of each traveller group were read and match the stated story. The row labels in italics are our interpretation, and the page says so.
- Rendered at 1280px and 390px: no errors, no unbound numbers, no overflow.

## Missing / could be better

- Movement labels cover only 23% of philosophers, mostly modern Western ones.
- No overlapping-community method (link communities or k-cliques) to let Aristotle belong to two rows.
- Language = one label chosen from a list (Latin dropped unless it is the only one).
