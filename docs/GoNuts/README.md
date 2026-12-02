# Go Nuts · 02805 Social Graphs and Interactions

Seven free-form "Go Nuts" posts, one focused question per course week, each with its own visual design. They are served by GitHub Pages from `docs/`:

**https://benyla.github.io/02805_SGI/GoNuts/** (live once this branch is merged to `main`; Pages serves `main:/docs`).

| Week | Post | Question | Status |
|---|---|---|---|
| 1 | [Return to Sender](posts/week1.html) · [README](week1/README.md) | Where on the page is a link written, and does that decide whether it's returned? Snapshot re-derived from the API | ✅ done |
| 2 | [Old Money](posts/week2.html) · [README](week2/README.md) | Is Marvel rich-get-richer? Attachment kernel measured in debut order vs shuffled history | ✅ done |
| 3 | [Team Hoppers](posts/week3.html) · [README](week3/README.md) | Are team hoppers the bridges? Betweenness vs a degree-preserving null, team homophily, removal | ✅ done |
| 4 | [Time, Place or Thought?](posts/week4.html) · [README](week4/README.md) | Do philosopher communities follow century, language or school? Time travellers | ✅ done |
| 5 | [Frenemies](posts/week5.html) · [README](week5/README.md) | Signed links from sentences; structural balance; a word list on trial | ✅ done (AI labels, human spot-check κ = 0.60) |
| 6 | [Written Differently](posts/week6.html) · [README](week6/README.md) | Does Wikipedia write women through relationships? Term contrast, index, Word2Vec axis | ✅ done |
| 7 | [The Shadow Network](posts/week7.html) · [README](week7/README.md) | Rebuild the network from text (names, NER, embeddings); predict post-snapshot links | ✅ done |

## Layout

```
GoNuts/
  index.html            hub page (cards load their headline numbers from each week's JSON)
  posts/weekN.html      the seven posts (each has its own inline theme)
  assets/               gonuts.css + gonuts.js (shared: top bar, tooltip, number binding), weekN.js (figures)
  data/                 frozen course files + fetched Wikidata / wikitext / infobox / redirects
  tools/                shared Python (loaders, name matching, infobox parser, fetchers) and the page checker
  weekN/                build.py → JSON the post reads, README.md (what was done, checked, missing)
```

No number in a post is typed by hand. Prose numbers are `<span data-v="path">` elements filled from the week's JSON by `assets/gonuts.js`.

## Rebuild

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install networkx pandas numpy scipy scikit-learn matplotlib nltk gensim spacy sentence-transformers infomap python-louvain pillow
python -m spacy download en_core_web_sm

python docs/GoNuts/tools/fetch_wikidata.py        # Marvel Wikidata (slow: Wikidata rate limits)
python docs/GoNuts/week4/fetch_wikidata.py        # philosophers' Wikidata (slow)
python docs/GoNuts/tools/fetch_wikitext.py        # wikitext, templates, redirects (batched)
python docs/GoNuts/tools/infobox.py               # debut years, teams, aliases
python docs/GoNuts/week7/extract.py               # NER + embeddings (cache; HF_HUB_DISABLE_IMPLICIT_TOKEN=1 if an old HF token is set)
for w in 1 2 3 4 5 6 7; do python docs/GoNuts/week$w/build.py; done
```

View locally with `cd docs && python -m http.server`, then open http://localhost:8000/GoNuts/.

Check a page in headless Chrome (desktop and 390px phone; console errors, unbound numbers, overflow):

```bash
npm install puppeteer-core   # anywhere outside the repo
NODE_PATH=<that>/node_modules node docs/GoNuts/tools/check_page.cjs index.html posts/week1.html ...
```

## Validation

Every week was reviewed by smaller models:

- a **scope/soundness** reviewer (Sonnet) against the week's Go Nuts brief;
- a **number auditor** (Haiku) checking every bound number and typed claim against the JSON;
- a **final parallel round**, one agent per week, checking the brief and driving the UI in a browser.

Their findings and the fixes are listed in each week's README and in the section below.

### Final parallel round: what it changed

- **All weeks** pass brief compliance and the browser test: no console errors, every control works, no overflow at 390px, and all links resolve. The hub's numbers load in light and dark mode.
- **Bugs it found and we fixed:**
  - The SVG font attribute was invalid on every page.
  - Week 3's rewired null was biased by disconnected copies; it now uses connected swaps.
  - Week 5's highlighter leaked markup.
  - Week 6 still had contractions in the term contrast.
  - Week 7 never matched "Phoenix Force".
  - Week 1's "gone" category was mislabelled, and its snapshot claim is now tested in both directions.
- **Overclaims softened:** in weeks 2, 3, 4, 5, 6 and 7. Each week's README lists the details.

## Open items for the group

- **Week 5's labels were made by the AI assistant.** A blind human spot-check of 30 test sentences (`week5/spotcheck.html`) agrees 77% of the time (κ = 0.60). It is reported on the post.
- Link locations (week 1), infobox teams (week 3) and debut years (week 2) come from today's Wikipedia (Dec 2026), not the Aug 2026 snapshot. The API's rate limits made fetching 303 old revisions impractical. Each post says so.
- 21 of the 303 characters have been merged into other articles since August (week 1). They are missing from the infobox-based analyses.
