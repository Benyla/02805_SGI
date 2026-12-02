# Week 1 · Return to Sender

**Post:** [`posts/week1.html`](../posts/week1.html) · **Course week:** 1, *Networks* (directed/undirected, in/out degree, reciprocity of directed links, the snapshot itself)

## Question

Every wiki-link is a letter from one page to another, and only 39% get an answer (the link goes back). Does *where on the page* the link is written decide whether it is returned? This also does the course's stretch goal: re-derive the snapshot from the Wikipedia API and check it.

## What was made

| File | What |
|---|---|
| `crawl.py` | Rendered-HTML crawl of the snapshot revisions (rate-limited; 112 pages cached, used for the navbox check) |
| `../tools/fetch_wikitext.py` | Batched API fetch: today's wikitext, templates per page, navbox wikitext, redirects, snapshot-revision wikitext for 42 pages |
| `build.py` | Classifies every snapshot link by location (lead / body / infobox / see also / gone), reciprocity by location with a configuration-model expectation and a namesake control, the lead "address book", hubs with and without template links, snapshot re-derivation, drift and merged pages |
| `sender.json` | Everything the page reads |
| `../assets/week1.js` | Location bar, answered-by-location chart, lead table, merged-pages table, mailbag explorable |

Run: `python docs/GoNuts/week1/build.py` (a few seconds; needs the fetched files in `data/`).

## Results (last build)

- **Where links are written:** 1,784 links: lead 172, body 1,423, infobox 16, see also 8, gone 165.
- **Lead links are returned 81% of the time, body links 35%.** Degrees alone predict 9% and 6%. With namesake pairs removed it is 81% vs 34%. In 74 cases the reply is also in the lead.
- **Spider-Man is named in 21 other pages' leads**, more than the next three combined. He receives 106 links and sends 9.
- **Snapshot re-derived:** the snapshot-revision wikitext of 42 pages reproduces 248/248 course links. The snapshot is exactly the article wikitext's links, with navboxes excluded. Including navboxes would add 12,062 links (7.8× denser). All 580 prose links checked against rendered HTML for 112 pages are confirmed.
- **Drift since August:** 21 of 303 characters no longer have a page (redirects after merges or deletion discussions; all of Strikeforce: Morituri). Their pages account for 76 of the 165 gone links. 89 links were edited out, and only 17 new links appeared.

## Checks done

- Reading the rendered HTML disproved our first hypothesis, that navboxes drive reciprocity. 13–16 links first classified as "navbox" are all in the article text, so the "navbox" class was dropped.
- Gone links were sampled by searching today's wikitext for the target and its redirects. "Gone" first looked like page rewrites. It turned out to be mostly page *deletions/merges*, which the page now reports.
- Rendered at 1280px and 390px: no errors, no unbound numbers, no overflow.

## Missing / could be better

- Link locations come from today's wikitext, not the August revision (rate limits). This was verified only on 42 pages.
- "Returned" means a link exists the other way, not that the two links describe the same relationship.
- Validation-agent review: done in the final parallel round (see GoNuts/README.md).
