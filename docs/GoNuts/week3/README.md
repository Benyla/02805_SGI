# Week 3 · Team Hoppers

**Post:** [`posts/week3.html`](../posts/week3.html) · **Course week:** 3, *Advanced network measures* (betweenness and other centralities vs a degree-preserving null, homophily, removal)

## Question

Who holds the Marvel universe together beyond what their degree predicts, and is it the characters who have been on many teams?

This builds on the brief's openers: "most surprising character by any centrality against the right null", "which removal fragments the network most" and "homophily vs chance".

## What was made

| File | What |
|---|---|
| `build.py` | Betweenness on the giant component, z-scores against 100 degree-preserving rewirings, team counts from infobox "alliances", team-count vs z test (with a partial correlation controlling degree), team homophily vs 1,000 label shuffles, removal attacks in 5 orders, metro-map payload, detachment per broker |
| `hoppers.json` | Everything the page reads |
| `../assets/week3.js` | Broker scatter, z-by-team-count strip, metro map (10 biggest teams as lines), removal curves, broker cards |

Run: `python docs/GoNuts/week3/build.py` (about 25 s).

## Results (last build)

- 18 characters are more than 2 SD above their rewired betweenness. The top ones are Black Widow (z 4.6), Nightmask (degree 5), Guardsman, Rockman (degree 2), William Burnside, Motormouth, Hercules, Turbo and U.S. Agent.
- **Team hoppers aren't brokers.** Team count correlates with degree (ρ 0.60) and raw betweenness (0.57), but not with betweenness z (ρ 0.06, p 0.31; partial on degree 0.10).
- **Teams shape links.** 52% of linked pairs share a team, against 11% when team lists are shuffled (4.5×).
- **Removal (30 closures, share of the giant component left):** degree 80%, betweenness 81%, teams 83%, z 84%, random 88%.
- Brokers are pocket gatekeepers (New Universe, Eternals, The Twelve), but removing any single one detaches at most 3 characters. Pockets have several doors.

## Checks done

- The first scatter drew an approximate "null band" fitted from a few points. It was removed as misleading, and colour now shows each character's own z.
- The broker stories (Nightmask's New Universe neighbours, Ikaris → Eternals, Rockman → The Witness) were read off the neighbour lists in the JSON.
- Rendered at 1280px and 390px: no errors, no unbound numbers, no page overflow (the metro map scrolls inside its own box).

## Missing / could be better

- Infobox team lists are uneven, and 12 giant-component characters have no infobox.
- The betweenness null uses 100 rewirings, so z-scores for very low-betweenness nodes are noisy.
- Validation-agent review: done in the final parallel round (see GoNuts/README.md).
