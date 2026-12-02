// Build the 3-slide talk: slides/ghost_artists_talk.pptx (10 minutes, ~3 min per slide).
// Each slide tells one step of the story left to right (or top to bottom), joined by thin arrows.
// Figures come from `python -m src.figures.slides`; numbers match paper/numbers.tex.
//
//   npm install pptxgenjs        (once, anywhere on NODE_PATH)
//   node slides/build_deck.js    (from project/)
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");

const FIG = path.join(__dirname, "figures");
const OUT = path.join(__dirname, "ghost_artists_talk.pptx");

// The paper's colours: orange = ghost-like, blue = real artist.
const INK = "1F2328", NAVY = "1C2434", MUTED = "6B6A66", ARROW = "9A9994";
const CARD = "F4F5F7", ANSWER = "EAF0F8", GHOST = "EB6834", REAL = "2A78D6";
const W = 13.333, M = 0.5;
const HEAD = "Cambria", BODY = "Arial";

function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.title = "Many faces, few hands";
pres.subject = "Ghost artists on Spotify: 02805 Social Graphs and Interactions";
pres.author = "August Holm Jørgensen, Bertram Nyvold Larsen, Saxe Brøten";
pres.theme = { headFontFace: HEAD, bodyFontFace: BODY };

pres.defineSlideMaster({
  title: "STORY",
  background: { color: "FFFFFF" },
  objects: [
    { placeholder: { options: { name: "kicker", type: "body", x: M, y: 0.3, w: 9, h: 0.3, fontSize: 12, bold: true,
        color: GHOST, charSpacing: 1, margin: 0, valign: "top", fontFace: BODY }, text: "" } },
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.6, w: W - 2 * M, h: 0.65, fontSize: 28,
        bold: true, color: NAVY, fontFace: HEAD, margin: 0, valign: "top", align: "left" }, text: "" } },
    { text: { text: "Many faces, few hands  ·  Jørgensen, Larsen & Brøten  ·  02805 Social Graphs and Interactions, DTU",
        options: { x: M, y: 7.05, w: 10, h: 0.25, fontSize: 10, color: MUTED, margin: 0, fontFace: BODY } } },
  ],
  slideNumber: { x: W - M - 1.0, y: 7.05, w: 1.0, h: 0.25, fontSize: 10, color: MUTED, align: "right", margin: 0 },
});

function newSlide(section, kicker, title) {
  pres.addSection({ title: section });
  const s = pres.addSlide({ masterName: "STORY", sectionTitle: section });
  s.addText(kicker.toUpperCase(), { placeholder: "kicker" });
  s.addText(title, { placeholder: "title" });
  return s;
}
function text(s, t, o) {
  s.addText(t, { isTextBox: true, margin: 0, color: INK, fontSize: 15, valign: "top", fontFace: BODY, ...o });
}
function card(s, x, y, w, h, fill = CARD, name = "card") {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.1, fill: { color: fill }, line: { type: "none" },
    objectName: name });
}
function arrow(s, x1, y1, x2, y2) {
  s.addShape(pres.shapes.LINE, { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1),
    line: { color: ARROW, width: 1.5, endArrowType: "triangle" }, objectName: "arrow" });
}
// Numbered step: a small navy circle with the number, then a heading beside it.
function step(s, n, label, x, y, w) {
  s.addText(String(n), { shape: pres.shapes.OVAL, x, y, w: 0.42, h: 0.42, fill: { color: NAVY }, color: "FFFFFF",
    fontSize: 15, bold: true, align: "center", valign: "middle", margin: 0, fontFace: BODY, objectName: `step ${n}` });
  text(s, label, { x: x + 0.55, y: y + 0.02, w: w - 0.55, h: 0.4, fontSize: 19, bold: true, color: NAVY, fontFace: HEAD,
    valign: "middle" });
}
function fig(s, name, x, y, w, alt) {
  const file = path.join(FIG, name), p = pngSize(file), h = (w * p.h) / p.w;
  s.addImage({ path: file, x, y, w, h, altText: alt, objectName: name.replace(".png", "") });
  return h;
}

// ================================================================ slide 1
{
  const s = newSlide("Story and data", "1  ·  The story and our data",
    "Who is really behind the music on Spotify's mood playlists?");

  // ---- opener: why this matters, as short bullets in four cards joined by arrows, ending in our question
  const sy = 1.35, sh = 1.8, n = 4, sg = 0.3, sw = (W - 2 * M - (n - 1) * sg) / n;
  const story = [
    ["Slots worth millions", ["Sleep, Deep Focus and more", "Most followed on Spotify", "One slot: millions of streams"]],
    ["Cheap music fills them", ["Mass-produced mood music", "Now also AI slop", "Deezer: half of uploads AI"]],
    ["Few hands, many names", ["One company: 830 names", "One composer: 650+ names", "Known only from leaks"]],
    ["Our question", ["Who holds these slots?", "Can public data show it?"]],
  ];
  story.forEach(([head, body], i) => {
    const x = M + i * (sw + sg), last = i === n - 1;
    card(s, x, sy, sw, sh, last ? GHOST : CARD, `opener ${i + 1}`);
    text(s, [{ text: head, options: { bold: true, fontSize: 15, color: last ? "FFFFFF" : GHOST, breakLine: true,
                                      paraSpaceAfter: 6 } },
             ...body.map((b, j) => ({ text: "•  " + b, options: { fontSize: 13, color: last ? "FFFFFF" : INK, bold: last,
                                      breakLine: j < body.length - 1 } }))],
         { x: x + 0.2, y: sy + 0.1, w: sw - 0.3, h: sh - 0.2, valign: "middle", paraSpaceAfter: 5 });
    if (!last) arrow(s, x + sw + 0.05, sy + sh / 2, x + sw + sg - 0.05, sy + sh / 2);
  });

  // ---- two steps: (1) collect from Spotify + Deezer, (2) flag and count
  const y0 = 3.3, h = 3.65, pad = 0.25;
  const c1x = M, c1w = 5.75, c2x = M + c1w + 0.5, c2w = W - M - c2x;
  card(s, c1x, y0, c1w, h, CARD, "step card 1");
  card(s, c2x, y0, c2w, h, CARD, "step card 2");
  arrow(s, c1x + c1w + 0.08, y0 + 0.43, c2x - 0.08, y0 + 0.43);

  // 1 collect: Spotify -> Deezer
  step(s, 1, "Collect the data", c1x + pad, y0 + 0.22, c1w - 2 * pad);
  const colw = 2.4, lx = c1x + pad, rx = c1x + c1w - pad - colw;
  const src = (x, name, sub) => {
    text(s, name, { x, y: y0 + 0.78, w: colw, h: 0.32, fontSize: 16, bold: true, color: NAVY, fontFace: HEAD });
    text(s, sub, { x, y: y0 + 1.08, w: colw, h: 0.3, fontSize: 12, color: MUTED, italic: true });
  };
  const stat = (x, y, num, lab, sub) => {
    text(s, [{ text: num + " ", options: { fontSize: 24, bold: true, color: NAVY, fontFace: HEAD } },
             { text: lab, options: { fontSize: 14, bold: true } }], { x, y, w: colw, h: 0.45, valign: "bottom" });
    if (sub) text(s, sub, { x, y: y + 0.47, w: colw, h: 0.45, fontSize: 12, color: MUTED });
  };
  src(lx, "Spotify", "web player, 4 Nov 2026");
  stat(lx, y0 + 1.35, "50", "playlists", "45 mood + 5 genre (control)");
  stat(lx, y0 + 2.05, "8,093", "tracks", "credits, cover art");
  stat(lx, y0 + 2.75, "5,024", "names", "profile, “Fans also like”");
  arrow(s, lx + colw - 0.3, y0 + 0.94, rx - 0.08, y0 + 0.94);
  src(rx, "Deezer", "matched on artist, title, length");
  stat(rx, y0 + 1.35, "72%", "matched", "of mood tracks (genre: 94%)");
  text(s, [{ text: "Gives each recording its ", options: {} }, { text: "ISRC code", options: { bold: true } },
           { text: ": who registered it. Used on slide 2.", options: {} }],
       { x: rx, y: y0 + 2.2, w: colw, h: 0.7, fontSize: 13 });
  text(s, [{ text: "+ 30 s previews", options: { bold: true } }, { text: " to compare the sound (slide 3)" }],
       { x: rx, y: y0 + 2.95, w: colw, h: 0.6, fontSize: 13 });

  // 2 flag and count
  step(s, 2, "Flag ghost-like names, then count", c2x + pad, y0 + 0.22, c2w - 2 * pad);
  const hw = 2.6, fx = c2x + pad, kx = c2x + c2w - pad - hw;
  text(s, "Ghost-like if ≥ 4 of 5 missing:", { x: fx, y: y0 + 0.8, w: hw, h: 0.3, fontSize: 13, bold: true });
  ["Verified badge", "Bio", "External link", "Gallery photo", "“This Is” playlist"].forEach((m, i) => {
    const y = y0 + 1.13 + i * 0.25;
    s.addShape(pres.shapes.OVAL, { x: fx, y: y + 0.07, w: 0.15, h: 0.15, fill: { color: "FFFFFF" },
      line: { color: MUTED, width: 1 }, objectName: `marker ${i + 1}` });
    text(s, m, { x: fx + 0.26, y, w: hw - 0.26, h: 0.28, fontSize: 13, valign: "middle" });
  });
  text(s, "Checked on known groups:", { x: fx, y: y0 + 2.42, w: hw, h: 0.28, fontSize: 13, bold: true });
  fig(s, "s1_check.png", fx, y0 + 2.68, hw - 0.5, "Share flagged: 90% of a leaked ghost catalogue, 3% of known real artists");

  arrow(s, fx + hw + 0.06, y0 + 1.15, kx - 0.06, y0 + 1.15);
  text(s, "75%", { x: kx, y: y0 + 0.7, w: hw, h: 0.9, fontSize: 54, bold: true, color: GHOST, fontFace: HEAD });
  text(s, "of mood-playlist slots go to ghost-like names", { x: kx, y: y0 + 1.55, w: hw, h: 0.6, fontSize: 15, bold: true });
  fig(s, "s1_slots.png", kx, y0 + 2.2, hw - 0.45, "Share of slots: mood playlists 75% ghost-like, genre playlists 1%");
  text(s, [{ text: "■ ", options: { color: GHOST } }, { text: "ghost-like    " },
           { text: "■ ", options: { color: REAL } }, { text: "real artist" }],
       { x: kx, y: y0 + 3.3, w: hw, h: 0.28, fontSize: 12, color: MUTED });

  s.addNotes(
`~3 min. Story: why it matters → collect → flag and count.

Opener (top row, ~45 s). Playlists like Sleep, Deep Focus or Jazz in the Background are among the most followed on Spotify. A slot on them brings millions of streams, so every slot is worth real money. And there is a growing worry about what fills them: cheap, mass-produced background music, and now AI slop. Liz Pelly (Harper's, 2025) describes Spotify's "Perfect Fit Content" programme, in which production companies supply cheap music for its playlists, and in July 2026 Deezer said over half of its daily uploads were fully AI-generated. Leaks suggest that single companies release this music under hundreds of invented artist names: in 2022 Dagens Nyheter got a list of 830 names linked to one company, Firefly Entertainment, and in 2024 traced one composer behind more than 650 names. But all of this rests on leaked lists and interviews. Our question: can public data alone show who really holds these slots, and how they reach listeners?

1 Collect. Spotify's official API no longer serves editorial playlists, so we took one snapshot through the web player on 4 November 2026: 45 mood playlists plus 5 genre playlists with known real artists as a control. That is 9,004 slots, 8,093 tracks and 5,024 artist names. For every track the credits and cover; for every name its public profile and its "Fans also like" list (100,380 links).
Spotify does not show the recording code, so we matched every track to Deezer's public API by artist, title and length (titles agree for over 99% of matches). Deezer found 72% of mood-playlist tracks and 94% of genre tracks. That gives each recording its ISRC code, which says who registered it (slide 2), and a 30-second preview, which we use to compare the sound (slide 3).

2 Flag and count. A name is ghost-like if at least 4 of 5 public markers are missing: verified badge, bio, external link, gallery photo, a "This Is" playlist. It is one sentence anyone can check, and it uses nothing we test later: not who made the music, not listening, not recommendations.
Does it find the right names? It flags 90% of the names released by Firefly Entertainment and only 3% of the artists on the genre playlists. (Its main error: 18% of classical-label names, session ensembles without profiles. That error works against our results.)
Then count: ghost-like names hold 75% of mood-playlist slots, against 1% on the genre playlists. Next question: who is behind them?`);
}

// ================================================================ slide 2
{
  const s = newSlide("Network analysis", "2  ·  Network analysis: houses and links",
    "Two networks: who makes the music, and how Spotify links it");
  const cw = (W - 2 * M - 0.5) / 2, lx = M, rx = M + cw + 0.5;

  text(s, [{ text: "● ", options: { color: GHOST } }, { text: "ghost-like name      " },
           { text: "● ", options: { color: REAL } }, { text: "real artist      " },
           { text: "● ", options: { color: "1F1F1E" } }, { text: "house (left)" }],
       { x: M, y: 1.4, w: W - 2 * M, h: 0.3, fontSize: 13, color: MUTED, align: "center" });

  // 1 ownership: names around the house that registered their recordings
  step(s, 1, "Who registered each name: the house", lx, 1.85, cw);
  const hw = 4.88;
  fig(s, "s2_houses.png", lx + (cw - hw) / 2, 2.4, hw,
      "Ownership network: artist names around the house that registered their recordings");
  text(s, [{ text: "House", options: { bold: true } },
           { text: " = first 5 characters of a recording’s ISRC code, i.e. who registered it. " },
           { text: "The credits say “self-released”; the codes say otherwise." }],
       { x: lx, y: 5.5, w: cw, h: 0.68, fontSize: 13 });

  // 2 recommendation: "Fans also like" links between the same names
  step(s, 2, "Who Spotify links each name to", rx, 1.85, cw);
  const nw = 5.6;
  fig(s, "s2_network.png", rx + (cw - nw) / 2, 2.4, nw,
      "Fans also like network between the same names, with the eight largest clusters named after their main home playlist");
  text(s, [{ text: "Directed links", options: { bold: true } },
           { text: " (drawn without arrows): each name → the artists on its “Fans also like” list. Clusters are named after their names’ most common " },
           { text: "home playlist", options: { bold: true } },
           { text: " (where a name has most slots)." }],
       { x: rx, y: 5.5, w: cw, h: 0.68, fontSize: 13 });

  // bottom line of each column
  card(s, lx, 6.25, cw, 0.68, ANSWER, "answer 1");
  text(s, "81%", { x: lx + 0.2, y: 6.25, w: 1.1, h: 0.68, fontSize: 30, bold: true, color: GHOST, fontFace: HEAD,
                   valign: "middle" });
  text(s, "of ghost-like names come from just\n8 houses (7 of them Swedish)",
       { x: lx + 1.35, y: 6.25, w: cw - 1.55, h: 0.68, fontSize: 14, bold: true, valign: "middle" });
  card(s, rx, 6.25, cw, 0.68, ANSWER, "answer 2");
  text(s, [{ text: "Next: ", options: { bold: true, color: GHOST } },
           { text: "does Spotify funnel listeners from real artists to ghost-like names?", options: { bold: true } }],
       { x: rx + 0.2, y: 6.25, w: cw - 0.4, h: 0.68, fontSize: 15, valign: "middle" });

  s.addNotes(
`~3 min. Two networks built on the same names: left, who makes the music; right, how Spotify links it.

1 Houses (left). In the credits, 55% of ghost-like names list their own name as the label (real artists: 13%), so each looks like a self-released musician. But every recording has an ISRC code, and its first five characters say who registered it (country + registrant). We call that the house; example: SE69Z is the largest house in our data. Linking every name to the house that registered most of its tracks gives a bipartite network: each dark dot is a house, the dots around it are its names; orange = ghost-like, blue = real.
What it shows: real artists sit in many small houses. Ghost-like names pile up in a few huge ones: of the 2,311 ghost-like names with a code, 81% come from just eight houses with 194 to 377 names each. Seven of the eight use Swedish-issued codes, which fits the press reports. One is Firefly Entertainment, two belong to Overtone Studios (owned by Epidemic Sound), and for four no company appears anywhere in the credits.
Caveat: a house is whoever registered the recording, a label or distributor, not necessarily the composer; 28% of mood slots have no code because the Deezer match failed.

2 "Fans also like" (right). Every artist page lists up to 20 similar artists. Each name gets a directed link to every name on its list that is also in our data (100,380 links collected; the drawing shows the largest connected group, without arrows). Louvain community detection splits it into clusters. We name each cluster after its main home playlist, the playlist where most of its names have most of their slots, and show the share of ghost-like names in it.
At a glance the clusters look like playlists: Sleep, Jazz in the Background, Coffee Beats. Next question (slide 3): does Spotify use these links to funnel listeners from real artists to ghost-like names?`);
}

// ================================================================ slide 3
{
  const s = newSlide("Recommender and NLP", "3  ·  The recommender and NLP",
    "The recommender mirrors the playlists, and a listener can hardly tell");
  const qx = M, qw = 3.1, fx = 4.0, fw = 4.9, ax = 9.3, aw = W - M - ax, rh = 2.3, pad = 0.22;
  const rows = [
    { y: 1.5, n: 1, q: "Does Spotify funnel listeners to ghosts?",
      how: "We compare the “Fans also like” links between real and ghost-like names with random links.",
      fig: "s3_links.png", alt: "Fans-also-like links between real and ghost-like names, divided by chance",
      a: [{ text: "No funnel.", options: { bold: true } }, { text: " Both directions are rarer than chance.", options: { breakLine: true } },
          { text: "Clusters follow playlists ", options: { bold: true } }, { text: "(NMI\u00a00.70)", options: { color: GHOST, bold: true } },
          { text: ", not houses (0.32).", options: {} }] },
    { y: 3.95, n: 2, q: "Could a listener tell?",
      how: "For each thing a listener sees, we train a classifier (TF-IDF, CLIP, audio features) and test it on names it has not seen.",
      fig: "s3_auc.png", alt: "How well each kind of content predicts the flag (ROC AUC)",
      a: [{ text: "Name, titles and sound:", options: { bold: true } }, { text: " close to guessing.", options: { breakLine: true } },
          { text: "Only the bio gives it away, and just ", options: {} }, { text: "22%", options: { bold: true, color: GHOST } },
          { text: " of ghost-like names have one.", options: {} }] },
  ];
  rows.forEach((r) => {
    card(s, qx, r.y, qw, rh, CARD, `question ${r.n}`);
    card(s, ax, r.y, aw, rh, ANSWER, `answer ${r.n}`);
    text(s, r.q, { x: qx + pad, y: r.y + 0.18, w: qw - 2 * pad, h: 0.75, fontSize: 17, bold: true, color: NAVY, fontFace: HEAD });
    text(s, r.how, { x: qx + pad, y: r.y + 0.98, w: qw - 2 * pad, h: 1.2, fontSize: 13, color: MUTED });
    fig(s, r.fig, fx, r.y + (rh - 2.25) / 2, fw, r.alt);
    arrow(s, qx + qw + 0.06, r.y + rh / 2, fx - 0.04, r.y + rh / 2);
    arrow(s, fx + fw + 0.04, r.y + rh / 2, ax - 0.06, r.y + rh / 2);
    text(s, r.a, { x: ax + pad, y: r.y + 0.2, w: aw - 2 * pad, h: rh - 0.4, fontSize: 15, valign: "middle", paraSpaceAfter: 6 });
  });
  text(s, [{ text: "So: ", options: { bold: true, color: GHOST } },
           { text: "the playlists, not the recommender, put ghost artists in front of listeners, and recording codes show who is behind them.",
             options: { bold: true, color: NAVY } }],
       { x: M, y: 6.4, w: W - 2 * M, h: 0.5, fontSize: 15, valign: "middle" });

  s.addNotes(
`~3 min. Two questions, each: question → result → answer.

Does the recommender funnel listeners to ghosts? (The question from slide 2.) Every artist page lists up to 20 "Fans also like" artists. We compared the links with random links that keep each page's number of links (grey), and with random links that may only point into the same playlist (dark).
We expected a funnel from real artists to ghosts. There is none: real → ghost is 0.48× chance and ghost → real 0.56×, both reduced. Inside the same playlist the gap almost closes (0.82× and 0.86×): listeners who found a name on Sleep also listen to other Sleep names. Louvain clusters match the home playlist (NMI 0.70) far more than the house (0.32). Same-house names are linked a bit more than playlists alone explain (1.37×).

Could a listener tell? For each thing a listener sees we trained a simple classifier to predict the flag, using mood-playlist names only, and scored it on names it had not seen (ROC AUC: 0.5 is guessing, 1 is perfect).
- Sound 0.52: nothing. On the same playlist, ghost tracks sound like real ones (tempo, loudness, brightness, timbre from 624 previews).
- Artist names 0.61, track titles 0.63: close to guessing. 58% of ghost-like names are a "Firstname Lastname", exactly as many as real artists: they are built to look like people.
- Covers 0.75: covers carry a house style.
- Bios 0.89, the NLP result: ghost bios describe a mood (quiet, calm, stillness), real bios a career (album, released, debut); named entities appear in 88% of real bios but 43% of ghost bios. But only 22% of ghost-like names have a bio at all (91% of real).

Conclusion: ghost-like names get their listeners from the playlists (68% were found mainly through one of our editorial playlists), not from the recommender. And recording codes are a cheap, public audit tool for who is behind a playlist.`);
}

// pptxgenjs writes folder entries into the zip, which some cloud services fail to open; drop them.
pres.writeFile({ fileName: OUT }).then((f) => {
  require("child_process").execFileSync("zip", ["-dq", f, "*/"]);
  console.log("wrote", f);
});
