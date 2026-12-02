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
- **Held-out test (100 random sentences):** the loud list is right on 66%, and answering "neither" every time gets 58%. Its FRIEND calls are right 9/14 and its FOE calls 11/25. Pooled over all 210 labels, which mixes in tuning sets, FRIEND is right 71% and FOE 39%.
- **Friend of a friend is a friend: likely.** Loud list: 81% vs 62% under the plain shuffle and 64% under the community-aware shuffle (p < 0.001). Strict list: 97% vs 90% community-aware, p ≈ 0.10 (26 triangles).
- **Friend of my enemy:** loud 56% vs 63% community-aware, p ≈ 0.05. This is the direction balance predicts.
- **Enemy of my enemy:** not answerable. The loud list's FOE calls are mostly wrong, and the strict list has only 4 such cases.
- **Enemies across communities: tentative.** Both lists put fewer hostile links inside a Louvain community than the shuffles do.

## Validation done

- **Scope/soundness review (Sonnet agent).** It flagged the pooled precision overclaim, the missing baseline, the null that ignores communities, the dropped friend-of-enemy case, the undefined terms and the undisclosed labeller. All were fixed: there is now a held-out table with Wilson intervals and the "neither" baseline, a community-aware null (signs shuffled within inside/between strata), a friend-of-enemy paragraph, definitions of wedge and closing link, and a disclosure that the AI labelled the sentences.
- **Number audit (Haiku agent).** All 44 bound numbers resolve correctly. It found three mismatches, now fixed: "two-thirds" became "nearly two-thirds", the strict-sample provenance was corrected (13 of its 60 sentences are no longer signed after the lowercase fix), and the unverifiable "twenty heroes" was removed.

## Checks done

- Name matching: collisions such as "She-Hulk", "Ghost Rider" and "Captain Marvel" go to the canonical page. Bracket qualifiers are not names. "Spider-Man Noir" is not "Spider-Man".
- Cue words must be lower case. This fixed "Lethal **Foes**", "Superior **Foes** of Spider-Man" and "Doctor **Nemesis**".
- The friend–friend–friend triangles were read: they cluster around Spider-Man (22 of 106) and the X-Men.
- Page rendered at 1280px and 390px with `tools/check_page.cjs`: no console errors, no unbound numbers, no horizontal overflow.

## Final validation round (Sonnet agent: brief, soundness, UI in headless Chrome)

- **Brief and UI pass.** 14 numbers checked, all earlier fixes verified, and the reader and game work at both widths.
- **Fixed after the round:**
  - A highlighter bug inserted stray markup (`friend">best friend`). It is rewritten as a single pass, and a browser test over all 286 characters finds no leaks.
  - "Random sign errors pull toward the null" was removed (errors cluster around hubs such as Spider-Man).
  - The strict list's own held-out failure to beat the baseline is now stated.
  - Friend-of-enemy is marked as one of six cells tested.
  - Game buttons lock after an answer, and same-name pairs are flagged.

## Label transcription fix (found by the spot-check page)

- Building `spotcheck.html` showed that 16 of the 100 test labels in `handlabels.tsv` didn't match the labels written down while reading the sentences. Three were transposed around position 42, and positions 80–99 were shifted by one when the list was typed out.
- They were restored from the original per-sentence notes, and the 50 dev and 60 strict labels were checked and were correct.
- **Effect:** the loud list's held-out accuracy is 66%, not 59%, against a 58% baseline. FRIEND precision is 9/14, and FOE precision is 11/25.
- The post's claim that the list "does no better than saying nothing" was wrong and has been rewritten: it beats the baseline, but only by a few points. The balance results don't use the test labels and are unchanged.

## Human spot-check

`spotcheck.html` (built by `make_spotcheck.py`) is a blind click-through of 30 random test sentences that works offline. It downloads `handlabels_human.tsv`. Put that file here and rerun `build.py`, and the post reports human–AI agreement (and Cohen's κ) and scores the word lists against the human labels.

**Done (group member, blind):**
- 30 sentences, 77% agreement with the AI labels, Cohen's κ = 0.60.
- 4 of the 7 disagreements are sentences the AI called "neither" where the human read an implied relationship.
- On the human labels, the loud list is right on 60% of sentences against a 53% "neither" baseline. That agrees with the 66% vs 58% on the full test set, given n = 30.

## Missing / could be better

- No grammar. A window can't tell who did what to whom. A dependency parse (subject/object of the cue verb) is the obvious next step but belongs to later weeks.
- Aliases such as "Peter Parker" for Spider-Man aren't matched yet, so some edges look sentence-less.
- **The 210 labels were made by the AI assistant.** A human spot-check of 30 test sentences gives κ = 0.60 (see above). The other labels are still single-annotator.
- Signs are decided per pair by majority vote, but validation is per sentence, so pair-level accuracy is unmeasured.
