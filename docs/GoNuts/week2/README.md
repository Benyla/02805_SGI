# Week 2 · Old Money

**Post:** [`posts/week2.html`](../posts/week2.html) · **Course week:** 2, *Models and null models* (ER, WS, BA, configuration model, shuffle tests)

## Question

Is the Marvel universe rich-get-richer? Barabási–Albert says hubs exist because newcomers link to whoever is already popular. Debut years let us replay the universe in publication order and **measure** the attachment rule (Jeong, Néda & Barabási 2003), instead of reading it off the final degree distribution.

This builds on the brief's openers: "is the degree distribution random-like, BA-like or neither, and what can't be concluded" and "grow a BA network to n = 303 and compare".

## What was made

| File | What |
|---|---|
| `../tools/fetch_wikitext.py`, `../tools/infobox.py` | Batched wikitext fetch and infobox parser → `data/infobox.json` (debut years for 270 of 303) |
| `build.py` | Decade shares, in-degree "price" history, attachment kernel r(k) and exponent α, and three nulls: shuffled debut years (500×), uniform attachment replay (60×), BA replay (60×). Also the time arrow of links, concentration and age correlation |
| `oldmoney.json` | Everything the page reads |
| `../assets/week2.js` | Ticker tape, decade bars, replay slider with leaderboard and price lines, kernel plot, α-vs-nulls plot, forward-link table |

Run: `python docs/GoNuts/week2/build.py` (about 5 s).

## Results (last build)

- 270 dated characters (1939–2020). Debut year vs in-degree: Spearman −0.27.
- The 1960s are 13% of the cast and hold 30% of the in-links (2.4× fair share). The older 1940s hold less than their share.
- **Measured α = 0.48** (sub-linear preference). Nulls: uniform ≈ −0.02, BA replay ≈ 0.65, **shuffled history ≈ 0.63 (0.51–0.73)**. Real order is *not* more preferential than shuffled order (p ≈ 0.99 for "stronger"). The apparent preference is hubs being hubs, not compounding.
- Of the links between dated characters, 940 go newer → older and 555 (35%) go forward in time. Links are written retrospectively.
- Top 10 take 38% of backward links: BA-like (30–41%), not uniform (13%). But age predicts fame less than in either model (ρ −0.50 vs BA −0.73 and uniform −0.85).

## Checks done

- The kernel method was validated on synthetic histories: about 0 for uniform, about 0.65 for the BA replay.
- Rendered at 1280px and 390px: no errors, no unbound numbers, no overflow.

## Final validation round (Sonnet agent: brief, soundness, UI in headless Chrome)

- **Brief and UI pass.** 10/10 numbers checked, the slider and leaderboard work, and there are no console errors or overflow. The kernel logic and the one-sided shuffle p were confirmed correct.
- **Fixed after the round:**
  - The post now says the real α is also below the BA-replay range.
  - It explains why the BA replay reaches about 0.65, not 1 (draws without repeats, in-degree + 1 weights, k = 0 left out of the fit). k = 0 is noted, and a bootstrap CI is listed as not done.
  - "Fame is minted, not compounded" was softened to "no detectable compounding in story-time order".
  - The kernel legend was moved out of the data, the phone ticker uses fewer ticks, and ticker lines have wider hover targets.

## Missing / could be better

- Infobox debut years come from the current revision (Dec 2026), not the Aug snapshot (they rarely change).
- 33 characters have no parseable debut year and are excluded.
- α is fitted on k = 1–30 with √expected weights. Other fitting choices (cumulative kernel) aren't shown.
