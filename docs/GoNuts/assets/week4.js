/* Week 4 · Time, Place or Thought? — map of traditions, jury bars, one-century bars, travellers.
 * Reads ../week4/philosophers.json (written by week4/build.py). */
(async function () {
  const D = await GN.load("../week4/philosophers.json");
  GN.bind(D);
  const tip = GN.tip();
  const css = getComputedStyle(document.documentElement);
  const C = (v) => css.getPropertyValue(v).trim();
  const INK = C("--ink"), RUB = C("--rubric"), FAINT = C("--ink-faint");
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const yr = (y) => (y < 0 ? `${-y} BC` : `${y}`);
  const $ = (id) => document.getElementById(id);

  // our reading of each row, keyed by the row's best-connected member (a human label, not model output)
  const READING = {
    "Plato": "the ancient world", "Aristotle": "the Schoolmen: medieval Latin and Arabic",
    "Gottfried Wilhelm Leibniz": "early modern: English and French", "Immanuel Kant": "German philosophy",
    "Bertrand Russell": "the turn of the century: analytic and pragmatist", "Madhvacharya": "the Indian tradition",
    "Confucius": "the Chinese tradition",
  };
  const PAL = ["#1f4f8f", "#a3241b", "#b48a2c", "#3f7f6a", "#6b3e75", "#8b5a2b", "#2a7f8f", "#c0587e", "#7a7a2a", "#4f5d75"];
  const OTHER = "#b9ad95";
  const big = D.communities.filter((c) => c.size >= D.params.min_comm).sort((a, b) => a.median - b.median);
  const nodes = D.nodes.filter((n) => big.some((c) => c.id === n.c));
  const travellers = new Map(D.travellers.map((t) => [t.id, t]));
  const topLang = D.lang_top.slice(0, 10).map((d) => d[0]);
  const movCount = d3.rollup(nodes.filter((n) => n.m), (v) => v.length, (n) => n.m);
  const topMov = [...movCount].sort((a, b) => b[1] - a[1]).slice(0, 10).map((d) => d[0]);
  let mode = "lang", selected = null;

  function colorOf(n) {
    if (mode === "lang") { const i = topLang.indexOf(n.l); return i >= 0 ? PAL[i] : OTHER; }
    if (mode === "mov") { const i = topMov.indexOf(n.m); return n.m ? (i >= 0 ? PAL[i] : OTHER) : "transparent"; }
    return travellers.has(n.id) ? RUB : OTHER;
  }
  function legend() {
    const items = mode === "lang" ? topLang.map((l, i) => [l, PAL[i]]).concat([["other / unknown", OTHER]])
      : mode === "mov" ? topMov.map((l, i) => [l, PAL[i]]).concat([["other movement", OTHER]])
      : [["time traveller", RUB], ["everyone else", OTHER]];
    $("legend").innerHTML = items.map(([l, c]) => `<span style="--c:${c}">${esc(l)}</span>`).join("") +
      (mode === "mov" ? `<span class="muted" style="font-style:italic">(philosophers with no movement on Wikidata are hidden)</span>` : "");
  }

  // stretched time scale: dense centuries get more room
  const DOM = [-1000, -300, 500, 1300, 1600, 1750, 1910];
  const FR = [0, 0.11, 0.22, 0.36, 0.52, 0.7, 1];

  function drawMap() {
    const host = $("figMap");
    host.innerHTML = "";
    const W = GN.width(host, 300), narrow = W < 620;
    const m = { l: narrow ? 8 : 300, r: 14, t: 8, b: 34 }, rowH = narrow ? 70 : 58;
    const H = m.t + big.length * rowH + m.b;
    const x = d3.scaleLinear().domain(DOM).range(FR.map((f) => m.l + f * (W - m.l - m.r)));
    const svg = d3.select(host).append("svg").attr("viewBox", `0 0 ${W} ${H}`).attr("role", "img");
    const ticks = [-500, 0, 500, 1000, 1300, 1500, 1600, 1700, 1800, 1900];
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - m.b})`)
      .call(d3.axisBottom(x).tickValues(narrow ? [-500, 500, 1300, 1600, 1800] : ticks).tickFormat((d) => (d < 0 ? `${-d} BC` : d)));
    ticks.forEach((t) => svg.append("line").attr("x1", x(t)).attr("x2", x(t)).attr("y1", m.t).attr("y2", H - m.b).attr("stroke", C("--rule")).attr("stroke-width", 0.6));
    big.forEach((c, i) => {
      const y0 = m.t + i * rowH;
      const g = svg.append("g").attr("transform", `translate(0,${y0})`).style("cursor", "pointer").on("click", () => panel(c));
      g.append("rect").attr("x", 0).attr("width", W).attr("height", rowH).attr("fill", selected === c.id ? "rgba(180,138,44,.13)" : i % 2 ? "rgba(255,255,255,.25)" : "transparent");
      const lx = narrow ? 6 : 4, ly = narrow ? 13 : rowH / 2 - 4;
      g.append("text").attr("x", lx).attr("y", ly).style("font", "700 14px Cinzel").attr("fill", RUB)
        .attr("paint-order", "stroke").attr("stroke", C("--vellum")).attr("stroke-width", 3).text(narrow ? `${c.hub}'s row · ${c.size}` : `${c.hub}'s row`);
      g.append("text").attr("x", lx + (narrow ? 0 : 0)).attr("y", ly + (narrow ? 0 : 17)).attr("dx", narrow ? `${c.hub.length * 8 + 70}px` : 0)
        .style("font", "italic 14px EB Garamond").attr("fill", C("--ink-soft"))
        .text(narrow ? "" : `${READING[c.hub] || ""} · ${c.size}`);
      // median marker
      g.append("line").attr("x1", x(c.median)).attr("x2", x(c.median)).attr("y1", 6).attr("y2", rowH - 6).attr("stroke", INK).attr("stroke-width", 1.5).attr("stroke-dasharray", "2 2");
    });
    const rowIdx = new Map(big.map((c, i) => [c.id, i]));
    const hash = (s) => { let h = 0; for (const ch of s) h = (h * 31 + ch.charCodeAt(0)) | 0; return (Math.abs(h) % 1000) / 1000; };
    svg.append("g").selectAll("circle").data(nodes.filter((n) => mode !== "mov" || n.m)).join("circle")
      .attr("cx", (n) => x(Math.max(DOM[0], Math.min(DOM[DOM.length - 1], n.y))))
      .attr("cy", (n) => m.t + rowIdx.get(n.c) * rowH + (narrow ? 26 : 8) + hash(n.id) * (rowH - (narrow ? 32 : 16)))
      .attr("r", (n) => Math.max(2.2, Math.min(7, Math.sqrt(n.d) * 0.7)))
      .attr("fill", colorOf).attr("opacity", (n) => (mode === "trav" && !travellers.has(n.id) ? 0.35 : 0.85))
      .attr("stroke", (n) => (mode === "trav" && travellers.has(n.id) ? INK : "none")).attr("stroke-width", 0.8)
      .on("mousemove", (e, n) => {
        const t = travellers.get(n.id);
        tip.show(e, `<b>${esc(n.name)}</b> · born ${yr(n.y)}${n.wd ? "" : " (century midpoint)"}<br>${esc(n.l || "language unknown")}${n.m ? " · " + esc(n.m) : ""}<br>${n.d} links${t ? `<br><b>time traveller</b>: born ${Math.abs(Math.round(t.gap))} years from this row's median` : ""}`);
      })
      .on("mouseleave", () => tip.hide())
      .on("click", (e, n) => panel(D.communities.find((c) => c.id === n.c)));
  }
  function panel(c) {
    selected = c.id;
    drawMap();
    const eras = c.eras.map((v, i) => (v ? `${D.era_short[i]}: ${v}` : "")).filter(Boolean).join(" · ");
    $("commPanel").innerHTML = `<h3>${esc(c.hub)}'s row <span class="muted" style="font:italic 16px EB Garamond">${esc(READING[c.hub] || "")}</span></h3>
      <div>${c.size} philosophers · median birth ${yr(Math.round(c.median))} (middle half ${yr(Math.round(c.q1))}–${yr(Math.round(c.q3))})</div>
      <div><b>Best connected:</b> ${c.top.map(esc).join(", ")}</div>
      <div><b>Languages:</b> ${c.langs.map(([l, n]) => `${esc(l)} ${n}`).join(", ") || "–"} <span class="muted">(${c.lang_cov} with a language)</span></div>
      <div><b>Movements:</b> ${c.movs.map(([l, n]) => `${esc(l)} ${n}`).join(", ") || "–"} <span class="muted">(${c.mov_cov} with a movement)</span></div>
      <div class="muted" style="font-size:15px">${eras}</div>`;
  }
  document.querySelectorAll("[data-col]").forEach((b) => b.addEventListener("click", () => {
    mode = b.dataset.col;
    document.querySelectorAll("[data-col]").forEach((o) => o.setAttribute("aria-pressed", o === b));
    legend(); drawMap();
  }));

  /* ------------------------------------------------ jury bars */
  let sub = "common";
  const JC = { time: C("--gold"), place: C("--lapis"), thought: C("--verdigris") };
  function drawJury() {
    const host = $("figJury");
    host.innerHTML = "";
    const W = GN.width(host, 300), H = 300, m = { l: 40, r: 10, t: 16, b: 50 };
    const methods = ["louvain", "louvain_w", "infomap"], juries = ["time", "place", "thought"];
    const x0 = d3.scaleBand().domain(methods).range([m.l, W - m.r]).padding(0.22);
    const x1 = d3.scaleBand().domain(juries).range([0, x0.bandwidth()]).padding(0.08);
    const key = sub === "common" ? "ami_common" : "ami";
    const y = d3.scaleLinear().domain([0, 0.65]).range([H - m.b, m.t]);
    const svg = d3.select(host).append("svg").attr("viewBox", `0 0 ${W} ${H}`).attr("role", "img");
    svg.append("g").attr("class", "axis").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5));
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - m.b})`).call(d3.axisBottom(x0).tickSize(0).tickPadding(W > 520 ? 24 : 6).tickFormat((d) => D.methods[d].name))
      .selectAll("text").attr("font-size", 15).attr("font-weight", 600).attr("fill", INK);
    svg.append("text").attr("x", m.l).attr("y", 10).style("font", "13px EB Garamond").attr("fill", C("--ink-soft")).text("AMI");
    methods.forEach((meth) => {
      juries.forEach((j) => {
        const v = D.scores[meth][j][key];
        const xx = x0(meth) + x1(j);
        svg.append("rect").attr("x", xx).attr("width", x1.bandwidth()).attr("y", y(v)).attr("height", y(0) - y(v)).attr("fill", JC[j])
          .on("mousemove", (e) => tip.show(e, `<b>${D.methods[meth].name}</b> vs <b>${j}</b><br>AMI ${v.toFixed(3)} on ${D.scores[meth][j][sub === "common" ? "n_common" : "n"]} philosophers`))
          .on("mouseleave", () => tip.hide());
        const sp = D.seed_spread[meth] && D.seed_spread[meth][j];
        if (sp) {
          const lo = sub === "common" ? sp.min_common : sp.min, hi = sub === "common" ? sp.max_common : sp.max;
          svg.append("line").attr("x1", xx + x1.bandwidth() / 2).attr("x2", xx + x1.bandwidth() / 2).attr("y1", y(lo)).attr("y2", y(hi)).attr("stroke", INK).attr("stroke-width", 1.5);
          [lo, hi].forEach((v2) => svg.append("line").attr("x1", xx + x1.bandwidth() * 0.3).attr("x2", xx + x1.bandwidth() * 0.7).attr("y1", y(v2)).attr("y2", y(v2)).attr("stroke", INK));
        }
        if (W > 520) svg.append("text").attr("x", xx + x1.bandwidth() / 2).attr("y", y(0) + 14).attr("text-anchor", "middle").style("font", "12px EB Garamond").attr("fill", JC[j]).text(j);
      });
    });
    if (W <= 520) {
      const lg = svg.append("g").attr("transform", `translate(${m.l},${H - 10})`);
      juries.forEach((j, i) => { lg.append("rect").attr("x", i * 80).attr("y", -9).attr("width", 10).attr("height", 10).attr("fill", JC[j]); lg.append("text").attr("x", i * 80 + 14).style("font", "13px EB Garamond").text(j); });
    }
  }
  document.querySelectorAll("[data-sub]").forEach((b) => b.addEventListener("click", () => {
    sub = b.dataset.sub;
    document.querySelectorAll("[data-sub]").forEach((o) => o.setAttribute("aria-pressed", o === b));
    drawJury();
  }));

  /* ------------------------------------------------ inside the 19th century */
  function draw19() {
    const host = $("fig19");
    host.innerHTML = "";
    const W = GN.width(host, 300), rows = [["place", "language", C("--lapis")], ["thought", "movement", C("--verdigris")], ["subfield", "subfield", C("--ink-faint")]];
    const H = 40 + rows.length * 40, m = { l: 100, r: 60, t: 10, b: 28 };
    const x = d3.scaleLinear().domain([0, 0.3]).range([m.l, W - m.r]);
    const svg = d3.select(host).append("svg").attr("viewBox", `0 0 ${W} ${H}`).attr("role", "img");
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(4));
    rows.forEach(([k, lab, col], i) => {
      const v = D.inside19[k].ami, yy = m.t + i * 40;
      svg.append("text").attr("x", m.l - 8).attr("y", yy + 18).attr("text-anchor", "end").style("font", "15px EB Garamond").attr("fill", INK).text(lab);
      svg.append("rect").attr("x", m.l).attr("y", yy + 4).attr("width", x(v) - m.l).attr("height", 22).attr("fill", col);
      svg.append("text").attr("x", x(v) + 6).attr("y", yy + 20).style("font", "600 14px EB Garamond").attr("fill", INK).text(`${v.toFixed(2)}  (n=${D.inside19[k].n})`);
    });
  }

  /* ------------------------------------------------ travellers */
  const groups = [...d3.group(D.travellers, (t) => t.comm_hub)].sort((a, b) => b[1].length - a[1].length);
  let tfilter = "all";
  $("travFilter").innerHTML = `<span>Show travellers in:</span>` + [["all", `all rows (${D.travellers.length})`], ...groups.map(([h, v]) => [h, `${h}'s row (${v.length})`])]
    .map(([k, l]) => `<button data-tf="${esc(k)}" aria-pressed="${k === "all"}">${esc(l)}</button>`).join("");
  // the travellers the text tells stories about come first, then the rest by distance
  const STORY = ["Gemistos Plethon", "Bessarion", "Marsilio Ficino", "Franciscus Patricius", "Michel de Montaigne",
    "Augustine of Hippo", "Boethius", "Pseudo-Dionysius the Areopagite", "Jacques Maritain", "Étienne Gilson",
    "Jamal al-Din al-Afghani", "Muhammad Abduh", "Thomas More"];
  const ranked = D.travellers.slice().sort((a, b) => {
    const sa = STORY.indexOf(a.name), sb = STORY.indexOf(b.name);
    return (sa < 0 ? 99 : sa) - (sb < 0 ? 99 : sb) || Math.abs(b.gap) - Math.abs(a.gap);
  });
  let showAll = false;
  function travList() {
    const all = ranked.filter((t) => tfilter === "all" || t.comm_hub === tfilter);
    const list = showAll ? all : all.slice(0, 12);
    $("travList").innerHTML = list.map((t) => `<div class="tcard"><h4>${esc(t.name)}</h4>
      <div class="gap">${t.gap < 0 ? "pulled forward" : "pulled back"} ${Math.abs(Math.round(t.gap))} years</div>
      <div>born ${yr(t.born)} · placed in <b>${esc(t.comm_hub)}'s row</b> (median ${yr(Math.round(t.comm_median))})</div>
      <div style="margin-top:4px"><i>pulled by</i> ${t.pulled_by.slice(0, 4).map((p) => `${esc(p.name)} <span class="muted">(${yr(p.born)})</span>`).join(", ")}</div>
      <div class="muted" style="font-size:14px">${t.inside} links inside the row, ${t.outside} outside</div></div>`).join("") +
      (all.length > 12 ? `<div class="tcard" style="display:grid;place-items:center"><button id="travMore" style="font:600 15px var(--body);padding:6px 14px;cursor:pointer">${showAll ? "show fewer" : `show all ${all.length}`}</button></div>` : "");
    const more = document.getElementById("travMore");
    if (more) more.addEventListener("click", () => { showAll = !showAll; travList(); });
  }
  $("travFilter").addEventListener("click", (e) => {
    const b = e.target.closest("[data-tf]");
    if (!b) return;
    tfilter = b.dataset.tf;
    $("travFilter").querySelectorAll("[data-tf]").forEach((o) => o.setAttribute("aria-pressed", o === b));
    travList();
  });
  const an = D.anchors.find((a) => a.name === "Aristotle");
  if (an) $("aristotleGap").textContent = Math.round(an.median - an.born).toLocaleString("en-US");
  const arNode = D.nodes.find((n) => n.name === "Aristotle");
  if (arNode) {
    const inside = D.aristotle_inside, total = arNode.d;
    if (inside != null) $("aristotle").textContent = `Even so, most of his own links (${total - inside} of ${total}) go outside it.`;
  }

  legend(); drawMap(); drawJury(); draw19(); travList();
  GN.onResize(() => { drawMap(); drawJury(); draw19(); });
})();
