# Week 6 · Written Differently

**Post:** [`posts/week6.html`](../posts/week6.html) · **Course week:** 6, *From counts to meaning* (TF-IDF, term contrasts/Scattertext, topic models, PPMI, Word2Vec)

## Question

Does Wikipedia describe Marvel's women through their relationships and Marvel's men through their fights?

The question is answered three ways with this week's tools, following the brief's opener (e) "same question, two methods":

1. **Term contrast:** log-odds ratio with an informative Dirichlet prior (Monroe et al. 2008, the statistic behind Scattertext), women's vs men's pages, names filtered.
2. **Relationship index** per page: relationship ÷ (relationship + combat) words. Tested with label permutations: free, within Louvain community, and within page-length thirds.
3. **Word2Vec** trained on the Marvel pages (course settings: skip-gram, window 5, min_count 5, 5 seeds), with a she–he axis from 12 word pairs and relationship and combat words projected on it (Kozlowski et al. 2019).

## What was made

| File | What |
|---|---|
| `build.py` | Gender assignment, name filter, log-odds, relationship index and permutation tests, Word2Vec axis (5 seeds plus a retrain without the 30 longest pages), markedness counts, page payload |
| `written.json` | Everything the page reads. All numbers are bound from it |
| `../assets/week6.js` | Clickable word scatter with concordance cards, index strip, within-community dumbbells, she–he axis (D3) |

Run: `python docs/GoNuts/week6/build.py` (about 90 s, needs the repo `.venv` with gensim and scikit-learn).

## Results (last build)

- **Gender.** The pronoun rule (at least 70% of at least 10 gendered pronouns) settles 274 pages and agrees with Wikidata on 189 of 190. The one disagreement is Blue Diamond, where Wikidata is wrong. Wikidata fills 10 more (Shuri, Mayday Parker, …). Result: 61 women, 223 men, 19 undecided (teams and mantles held by several people).
- **Term contrast.** The most typical words of women's pages are *female, best, list, psychic, women, telepathy* plus *relationship, husband, love*. The men's side has *symbiote, armor, vengeance, suit, shield, military, vampire, gods*.
- **Markedness.** 52% of women's pages say "female", against 8% of men's pages saying "male". 39% of women's pages rank her on a "best female characters / heroines" list.
- **Relationship index.** Women 0.39, men 0.24 (gap 0.14). The gap is significant in a free permutation, within community and within page-length third (all p < 0.001, 5,000 permutations). Women's pages lean more towards relationships in 6 of the 7 mixed communities; the exception is the Hulk's.
- **Word2Vec.** Relationship words average +0.14 on the she–he axis and combat words −0.02. The gap is 0.16–0.18 over 5 seeds, and 0.15 without the 30 longest pages.

## Checks done

- The claims in the "What we checked" boxes were verified against the text before publishing. Three first drafts were wrong and were rewritten from the data:
  - The highest-scoring men are Jericho Drumm, Cyclops, Quicksilver and Father Time, not Franklin Richards.
  - The lowest-scoring women are short pages about minor team members, not "soldiers and assassins".
  - "Duel" is driven by psychic duels and the video game *Marvel Duel*.
- Women's pages are *longer* than men's (median 1,878 vs 1,214 words). The first draft said shorter.
- The male "ranked as a man" comparison was dropped because `\bman\b` matches inside "Spider-Man".
- Rendered at 1280px and 390px with `tools/check_page.cjs`: no errors, no unbound numbers, no overflow.

## Missing / could be better

- The pages aren't split by section (biography vs reception), so we can't say whether the gap comes from the comics, the critics or the editors. This is the obvious next step.
- *Marvel Duel* (a game title) should be removed before training. Capitalised titles are lowercased in the Word2Vec corpus.
- The word lists are ours. A sensitivity check that drops one word at a time from each list is not done.
- Validation-agent review: pending.
