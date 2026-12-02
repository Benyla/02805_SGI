# Week 5 · Frenemies

**Post:** [`posts/week5.html`](../posts/week5.html) · **Course week:** 5, *From language to numbers* (tokens, concordances, word lists, n-grams)

## Question

Can you tell friend from foe in a Marvel wiki-link by reading the sentence that makes it? If you can, does the signed network follow Heider's structural balance, so that the enemy of my enemy is my friend?

This builds on the course's Go Nuts opener (a): "typed network: extract the sentence on A's page mentioning B, label edges with a small word list, ask whether enemies sit in different communities."

## What was made

| File | What |
|---|---|
| `build.py` | Full pipeline: concordance lines per edge, roster filter, two word-list instruments, pair signs, triangle census and closing probabilities against 2,000 sign shuffles, Louvain community test, validation against hand labels, payload for the page |
| `frenemies.json` | Everything the page reads. All numbers in the post are bound from this file |
| `handlabels_dev.tsv` | 50 sentences labelled by hand. **Dev set**, used to tune the loud word list |
| `handlabels.tsv` | 100 sentences labelled by hand, drawn *after* tuning. **Test set** |
| `handlabels_strict.tsv` | 60 sentences the strict list signed (30 foe, 30 friend), labelled by hand to measure its precision |
| `sample_*.tsv` | The random draws behind the label files (kept for provenance) |
| `../assets/week5.js` | Concordance reader, "you be the judge" game, balance and community figures (D3) |

Run: `python docs/GoNuts/week5/build.py` (about 30 s; needs networkx and numpy).

## Results (as of the last build)

- 1,516 of 1,784 links (85%) have a sentence naming the target. There are 6,388 concordance lines after dropping 88 roster sentences.
- **Loud** list (verbs and nouns, ±10 tokens): 448 friendly and 272 hostile pairs. **Strict** list (relationship nouns, ±4 tokens): 184 friendly and 27 hostile.
- **Validation (pooled over 210 labelled sentences):** FRIEND calls are right 65% (loud) and 67% (strict) of the time. FOE calls are right 35% (loud) and 24% (strict). Hostile words mostly describe a fight involving a third character.
- Loud accuracy fell from 74% on dev to 59% on test. We report the test number.
- **Friend of a friend is a friend.** This holds under both lists: 81% vs 62% null (p < 0.001) and 97% vs 86% (p ≈ 0.04).
- **Enemy of my enemy.** Not answerable: the loud list's enemies are mostly wrong, and the strict list has only 4 such cases.
- **Enemies across communities.** Tentative. Both lists put fewer hostile links inside a Louvain community than the shuffles do.

## Checks done

- Name matching: collisions such as "She-Hulk", "Ghost Rider" and "Captain Marvel" go to the canonical page. Bracket qualifiers such as "(Ultimate Marvel character)" are not names. "Spider-Man Noir" is not "Spider-Man".
- Cue words must be lower case. This fixed "Lethal **Foes**", "Superior **Foes** of Spider-Man" and "Doctor **Nemesis**". The bug was found while labelling the strict sample, so strict precision is slightly optimistic. The post says so.
- The friend–friend–friend triangles were read: they cluster around Spider-Man (22 of 106) and the X-Men.
- Page rendered at 1280px and 390px with `tools/check_page.cjs`: no console errors, no unbound numbers, no horizontal overflow.

## Missing / could be better

- No grammar. A window can't tell who did what to whom. A dependency parse (subject/object of the cue verb) is the obvious next step but belongs to later weeks.
- Aliases such as "Peter Parker" for Spider-Man aren't matched yet, so some edges look sentence-less.
- Hand labels are from one annotator. There is no inter-annotator agreement.
- Validation-agent review: see the section below once it has run.
