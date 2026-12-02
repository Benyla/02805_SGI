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
- **Relationship index** (gender-neutral lists: no pronouns and no wife/husband/mother/sister). Women 0.26, men 0.14, a gap of 0.12. The gap is significant free, within community and within page-length third (p < 0.001, the floor of 5,000 permutations). Women's pages lean more towards relationships in 6 of the 7 mixed communities; the exception is the Hulk's.
- **Sensitivity.** With the gendered kin words back in, the gap is 0.14. Romance words only: 0.09. Ambiguous words dropped: 0.11. Dropping any single word: 0.10–0.12.
- **Word2Vec.** Relationship words +0.14 and combat words −0.02 on the she–he axis (45 and 64 words with vectors). The gap is 0.16–0.18 over 5 seeds, 0.15 without the 30 longest pages, and 0.10–0.13 with a pronoun-only axis.

## Validation done

- **Scope/soundness review (Sonnet agent).** It found that the index included gendered kin words, which inflated the gap by about 20%. The headline index is now gender-neutral, with the variants reported. Other changes from the review:
  - Contractions ("she's", "he's") were removed from the term contrast.
  - The term contrast is described as weak support, and the headline now leads with the "female"/rankings finding.
  - The number of axis words actually used is disclosed, and a pronoun-only axis was added.
  - The "named after a man" statistic was dropped from the sidebar because it had no male baseline.
  - The Wikidata-filled hard cases are now disclosed as single-source.
  - The limitations were extended (n = 61 women, p floor, our own word lists).
- **Number audit (Haiku agent).** All 55 bound numbers resolve. Three wording mismatches were fixed: Emma Frost's duel is "telepathic", "armour, weapons and armies" became "armour, suits, shields, the military", and the name is "Elton T. Morrow". The audit also flagged the duel split (about 6 women's and 5 men's duels), which is now stated.

## Checks done

- The claims in the "What we checked" boxes were verified against the text before publishing. Three first drafts were wrong and were rewritten from the data:
  - The highest-scoring men are Jericho Drumm, Cyclops, Quicksilver and Father Time, not Franklin Richards.
  - The lowest-scoring women are short pages about minor team members, not "soldiers and assassins".
  - "Duel" is driven by psychic duels and the video game *Marvel Duel*.
- Women's pages are *longer* than men's (median 1,878 vs 1,214 words). The first draft said shorter.
- The male "ranked as a man" comparison was dropped because `\bman\b` matches inside "Spider-Man".
- Rendered at 1280px and 390px with `tools/check_page.cjs`: no errors, no unbound numbers, no overflow.

## Final validation round (Sonnet agent: brief, soundness, UI in headless Chrome)

- **Brief and UI pass.** 8 claims checked. Word search, scatter clicks and tooltips work.
- **Fixed after the round:**
  - Contractions ("it's", "that's", "character's") still leaked into the term contrast. All tokens with an apostrophe are now dropped and the analysis rebuilt.
  - All SVG labels used `.attr("font")`, which SVG ignores, so labels rendered too large and overlapped. This was fixed in every week's JS with `.style("font")`.
  - "Holds inside teams" is now "in six of the seven communities".
  - "Men are the default" is softened to "consistent with", the opening claim is attributed to critics, and the duel note says only two of the women's duels are psychic.

## Missing / could be better

- The pages aren't split by section (biography vs reception), so we can't say whether the gap comes from the comics, the critics or the editors. This is the obvious next step.
- *Marvel Duel* (a game title) should be removed before training. Capitalised titles are lowercased in the Word2Vec corpus.
- The word lists are ours. A sensitivity check that drops one word at a time from each list is not done.
