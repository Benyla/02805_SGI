/* Week 5 · Frenemies — concordance reader, judge game, balance and community figures.
 * Reads ../week5/frenemies.json (written by week5/build.py). */
(async function () {
  const D = await GN.load("../week5/frenemies.json");
  GN.bind(D);
  const tip = GN.tip();
  const css = getComputedStyle(document.documentElement);
  const C = (v) => css.getPropertyValue(v).trim();
  const FOE = C("--foe"), FRIEND = C("--friend"), INK = C("--ink");
  const name = Object.fromEntries(D.nodes.map((n) => [n.id, n.name]));
  const esc = (s) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  const HOSTILE = new Set([...D.lexicon.loud.hostile, ...D.lexicon.strict.hostile]);
  function highlight(text, cues, names) {
    let h = esc(text);
    (names || []).forEach((n) => {
      const base = n.replace(/\s*\(.*\)$/, "");
      if (base.length > 2) h = h.split(esc(base)).join(`<mark class="name">${esc(base)}</mark>`);
    });
    (cues || []).forEach((w) => {
      const cls = HOSTILE.has(w) ? "foe" : "friend";
      h = h.replace(new RegExp(`(^|[^\\w-])(${w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")})(?![\\w-])`, "g"),
        `$1<mark class="${cls}">$2</mark>`);
    });
    return h;
  }
  const verdict = (v) => `<span class="verdict v${v}">${v > 0 ? "FRIEND" : v < 0 ? "FOE" : "–"}</span>`;

  /* ---------------------------------------------------------- lexicons */
  function lex(el, L) {
    el.innerHTML = Object.entries(L).map(([cat, ws]) =>
      `<div><b>${cat}</b> ${ws.map((w) => `<span class="chip ${cat === "hostile" ? "foe" : "friend"}">${esc(w)}</span>`).join("")}</div>`).join("");
  }
  lex(document.getElementById("lexLoud"), D.lexicon.loud);
  lex(document.getElementById("lexStrict"), D.lexicon.strict);

  /* ---------------------------------------------------------- concordance reader */
  const byNode = {};
  D.pairs.forEach((p) => {
    (byNode[p.u] = byNode[p.u] || []).push(p);
    (byNode[p.v] = byNode[p.v] || []).push(p);
  });
  const sel = document.getElementById("who");
  const order = D.nodes.filter((n) => byNode[n.id]).sort((a, b) => b.deg - a.deg);
  sel.innerHTML = order.map((n) => `<option value="${esc(n.id)}">${esc(n.name)} (${n.deg})</option>`).join("");
  const start = order.find((n) => n.id === "Black_Cat_(Marvel_Comics)") || order[0];
  sel.value = start.id;
  const onlyCue = document.getElementById("onlycue");
  function renderReader() {
    const me = sel.value;
    let ps = (byNode[me] || []).slice().sort((a, b) => (Math.abs(b.l) + Math.abs(b.s)) - (Math.abs(a.l) + Math.abs(a.s)) || b.n - a.n);
    if (onlyCue.checked) ps = ps.filter((p) => p.ex.some((e) => e.cues.length));
    document.getElementById("readerList").innerHTML = ps.map((p) => {
      const other = p.u === me ? p.v : p.u;
      const lines = p.ex.length
        ? p.ex.map((e) => `<p><span class="muted">${esc(name[e.from])}:</span> ${highlight(e.t, e.cues, [name[other], name[me]])}</p>`).join("")
        : `<p class="nosent">No sentence names the other character: the link sits in a template, infobox or list, or uses a name we don't match.</p>`;
      return `<div class="rrow"><h4>${esc(name[other])} <span class="muted" style="font-weight:400">loud</span> ${verdict(p.l)} <span class="muted" style="font-weight:400">strict</span> ${verdict(p.s)}</h4>${lines}</div>`;
    }).join("") || `<div class="rrow"><p class="nosent">No lines with a cue word.</p></div>`;
  }
  sel.addEventListener("change", renderReader);
  onlyCue.addEventListener("change", renderReader);
  renderReader();

  /* ---------------------------------------------------------- judge game */
  const deck = D.game.slice();
  for (let i = deck.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [deck[i], deck[j]] = [deck[j], deck[i]]; }
  let gi = 0, answered = false;
  const score = { you: [0, 0], loud: [0, 0], strict: [0, 0] };
  const lab = (v) => (v > 0 ? "friend" : v < 0 ? "foe" : "neither");
  function showCard() {
    const g = deck[gi % deck.length];
    answered = false;
    document.getElementById("gSentence").innerHTML = highlight(g.s, [], [g.a, g.b]);
    document.getElementById("gWho").innerHTML = `What is <b>${esc(g.a)}</b> to <b>${esc(g.b)}</b> in this sentence?`;
    document.getElementById("gReveal").innerHTML = "";
  }
  function answer(v) {
    if (answered) return;
    answered = true;
    const g = deck[gi % deck.length];
    const tally = (k, pred) => { score[k][1]++; if (pred === g.gold) score[k][0]++; };
    tally("you", v); tally("loud", g.loud); tally("strict", g.strict);
    document.getElementById("gSentence").innerHTML = highlight(g.s, g.cues, [g.a, g.b]);
    document.getElementById("gReveal").innerHTML =
      `Our label: ${verdict(g.gold)} · loud list: ${verdict(g.loud)} · strict list: ${verdict(g.strict)}` +
      (v === g.gold ? " · <b>you agree with us</b>" : ` · you said <b>${lab(v)}</b>`) +
      (g.cues.length ? `<br><span class="muted">cue words: ${g.cues.map(esc).join(", ")}</span>` : `<br><span class="muted">no cue word near the name</span>`);
    for (const [k, id] of [["you", "sYou"], ["loud", "sLoud"], ["strict", "sStrict"]]) {
      document.getElementById(id).textContent = `${score[k][0]} / ${score[k][1]}`;
    }
  }
  document.querySelectorAll(".choices [data-g]").forEach((b) => b.addEventListener("click", () => answer(+b.dataset.g)));
  document.getElementById("gNext").addEventListener("click", () => { gi++; showCard(); });
  document.addEventListener("keydown", (e) => {
    if (!document.getElementById("judge").contains(document.activeElement) && document.activeElement !== document.body) return;
    if (e.key === "f") answer(1); else if (e.key === "e") answer(-1); else if (e.key === "n") answer(0);
  });
  showCard();

  /* ---------------------------------------------------------- validation table */
  const P = D.pooled;
  const pct = (v) => (v == null ? "–" : Math.round(v * 100) + "%");
  document.getElementById("vtable").innerHTML = `
    <thead><tr><th class="l">When the list says…</th><th>Loud: right</th><th>Loud: says it</th><th>Strict: right</th><th>Strict: says it</th></tr></thead>
    <tbody>
      <tr><td class="l"><span class="verdict v1">FRIEND</span></td><td><b>${pct(P.loud.precision_pos)}</b></td><td>${P.loud.n_pos}×</td><td><b>${pct(P.strict.precision_pos)}</b></td><td>${P.strict.n_pos}×</td></tr>
      <tr><td class="l"><span class="verdict v-1">FOE</span></td><td><b>${pct(P.loud.precision_neg)}</b></td><td>${P.loud.n_neg}×</td><td><b>${pct(P.strict.precision_neg)}</b></td><td>${P.strict.n_neg}×</td></tr>
      <tr><td class="l" colspan="5" style="font-size:14px">Of the loud list's ${P.loud.n_neg} FOE calls, ${P.loud.none_neg} were sentences with no relation between the two and ${P.loud.wrong_sign_neg} were actually friendly. Pooled over all ${P.loud.n} labelled sentences.</td></tr>
    </tbody>`;
  document.getElementById("falseHostile").innerHTML = D.false_hostile.slice(0, 6).map(([w, n]) => `<span class="chip foe">${esc(w)}</span>`).join(" ");
  document.getElementById("pppTop").textContent = D.results.loud.ppp_top.slice(1, 6).map((d) => `${d.name.replace(/\s*\(.*\)$/, "")} ${d.n}`).join(", ");

  /* ---------------------------------------------------------- figure: balance */
  function drawBalance() {
    const host = document.getElementById("figBalance");
    host.innerHTML = "";
    const W = GN.width(host, 300), rowH = 46, groupGap = 28;
    const rows = [];
    const groups = [["pp", "friend + friend", "Friend of my friend…"], ["pn", "friend + foe", "Friend of my enemy…"], ["nn", "foe + foe", "Enemy of my enemy…"]];
    groups.forEach(([k, short, long], gi) => {
      ["loud", "strict"].forEach((inst, ii) => rows.push({ k, short, long, inst, gi, ii, ...D.results[inst].closing[k] }));
    });
    const left = W < 560 ? 118 : 200, right = 24, top = 30;
    const H = top + rows.length * rowH + 2 * groupGap + 40;
    const x = d3.scaleLinear().domain([0, 1]).range([left, W - right]);
    const svg = d3.select(host).append("svg").attr("viewBox", `0 0 ${W} ${H}`).attr("role", "img");
    const y = (r) => top + (r.gi * 2 + r.ii) * rowH + r.gi * groupGap + rowH / 2;
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - 30})`)
      .call(d3.axisBottom(x).ticks(5).tickFormat(d3.format(".0%")));
    svg.append("text").attr("x", (left + W - right) / 2).attr("y", H - 2).attr("text-anchor", "middle")
      .attr("font-size", 13).attr("fill", INK).text("share of closing links that are friendly");
    groups.forEach(([k, short, long], gi) => {
      svg.append("text").attr("x", 4).attr("y", top + gi * (2 * rowH + groupGap) - 6)
        .attr("font-family", "Bangers").attr("font-size", 20).attr("letter-spacing", ".04em").attr("fill", INK)
        .text(long + (W < 560 ? "" : ` (${short})`));
    });
    const g = svg.selectAll("g.row").data(rows).join("g").attr("class", "row").attr("transform", (r) => `translate(0,${y(r)})`);
    g.append("text").attr("x", 4).attr("dy", "0.35em").attr("font-size", 14).attr("font-weight", 700)
      .attr("fill", (r) => (r.inst === "loud" ? FOE : FRIEND)).text((r) => r.inst + (W < 560 ? "" : " list"));
    g.append("line").attr("x1", left).attr("x2", W - right).attr("stroke", "#ddd");
    g.filter((r) => r.null_lo != null).append("rect").attr("x", (r) => x(r.null_lo)).attr("width", (r) => Math.max(2, x(r.null_hi) - x(r.null_lo)))
      .attr("y", -9).attr("height", 18).attr("fill", "#bdb6aa").attr("opacity", 0.75);
    g.filter((r) => r.p_pos != null).append("circle").attr("cx", (r) => x(r.p_pos)).attr("r", (r) => Math.max(6, Math.min(13, 3 + Math.sqrt(r.n))))
      .attr("fill", (r) => (r.inst === "loud" ? FOE : FRIEND)).attr("stroke", INK).attr("stroke-width", 2.5);
    g.append("text").attr("x", (r) => (r.p_pos != null ? x(r.p_pos) : left) + 18).attr("dy", "-0.9em").attr("font-size", 12)
      .attr("fill", C("--ink-soft")).text((r) => (r.p_pos == null ? "no cases" : `n = ${r.n}`));
    g.append("rect").attr("x", left).attr("width", W - right - left).attr("y", -rowH / 2).attr("height", rowH).attr("fill", "transparent")
      .on("mousemove", (e, r) => tip.show(e, `<b>${r.long}</b> (${r.inst} list)<br>observed: ${r.p_pos == null ? "–" : Math.round(r.p_pos * 100) + "%"} of ${r.n} cases<br>shuffled: ${r.null_lo == null ? "–" : Math.round(r.null_lo * 100) + "–" + Math.round(r.null_hi * 100) + "%"}${r.p_value != null ? `<br>p ≈ ${r.p_value.toFixed(3)}` : ""}`))
      .on("mouseleave", () => tip.hide());
  }

  /* ---------------------------------------------------------- figure: across communities */
  function drawRiver() {
    const host = document.getElementById("figRiver");
    host.innerHTML = "";
    const W = GN.width(host, 300), H = 190, left = W < 560 ? 92 : 150, right = 24, top = 18;
    const x = d3.scaleLinear().domain([0, 1]).range([left, W - right]);
    const svg = d3.select(host).append("svg").attr("viewBox", `0 0 ${W} ${H}`).attr("role", "img");
    const rows = ["loud", "strict"].map((inst, i) => ({ inst, i, ...D.results[inst].community }));
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - 30})`).call(d3.axisBottom(x).ticks(5).tickFormat(d3.format(".0%")));
    svg.append("text").attr("x", (left + W - right) / 2).attr("y", H - 2).attr("text-anchor", "middle").attr("font-size", 13)
      .attr("fill", INK).text("share of links that fall inside one community");
    const g = svg.selectAll("g.r").data(rows).join("g").attr("transform", (r) => `translate(0,${top + 30 + r.i * 62})`);
    g.append("text").attr("x", 4).attr("dy", "0.35em").attr("font-weight", 700).attr("font-size", 14)
      .attr("fill", (r) => (r.inst === "loud" ? FOE : FRIEND)).text((r) => r.inst + " list");
    g.append("line").attr("x1", left).attr("x2", W - right).attr("stroke", "#ddd");
    g.append("rect").attr("x", (r) => x(r.null_neg_lo)).attr("width", (r) => x(r.null_neg_hi) - x(r.null_neg_lo)).attr("y", -9).attr("height", 18)
      .attr("fill", "#bdb6aa").attr("opacity", 0.75);
    const mark = (cls, key, color, label) => {
      g.append("circle").attr("cx", (r) => x(r[key])).attr("r", 9).attr("fill", color).attr("stroke", INK).attr("stroke-width", 2.5);
      g.append("text").attr("x", (r) => x(r[key])).attr("dy", "-1.2em").attr("text-anchor", "middle").attr("font-size", 12).attr("fill", color)
        .attr("font-weight", 700).text(label);
    };
    mark("n", "within_neg", FOE, "foes");
    mark("p", "within_pos", FRIEND, "friends");
    g.append("rect").attr("x", left).attr("width", W - right - left).attr("y", -28).attr("height", 56).attr("fill", "transparent")
      .on("mousemove", (e, r) => tip.show(e, `<b>${r.inst} list</b><br>friends inside a community: ${Math.round(r.within_pos * 100)}%<br>foes inside a community: ${Math.round(r.within_neg * 100)}%<br>foes under shuffling: ${Math.round(r.null_neg_lo * 100)}–${Math.round(r.null_neg_hi * 100)}%`))
      .on("mouseleave", () => tip.hide());
  }
  drawBalance();
  drawRiver();
  GN.onResize(() => { drawBalance(); drawRiver(); });
})();
