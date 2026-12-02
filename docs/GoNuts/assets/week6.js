/* Week 6 · Written Differently — word scatter, relationship index, community dumbbells, she–he axis.
 * Reads ../week6/written.json (written by week6/build.py). */
(async function () {
  const D = await GN.load("../week6/written.json");
  GN.bind(D);
  const tip = GN.tip();
  const css = getComputedStyle(document.documentElement);
  const C = (v) => css.getPropertyValue(v).trim();
  const WC = C("--w"), MC = C("--m"), NEU = C("--neutral"), INK = C("--ink");
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const short = (n) => n.replace(/\s*\(.*\)$/, "");
  const $ = (id) => document.getElementById(id);

  /* ------------------------------------------------ small text fills */
  $("filled").textContent = D.filled_names.map(short).join(", ");
  const dis = D.disagree[0];
  if (dis) { $("disagree").textContent = short(dis.name); $("disM").textContent = dis.m; $("disF").textContent = dis.f === 1 ? "one" : dis.f; }
  $("topM").innerHTML = D.top_m.slice(0, 12).map((x) => `<i>${esc(x.w)}</i>`).join(", ");
  $("topF").innerHTML = D.top_f.slice(0, 8).map((x) => `<i>${esc(x.w)}</i>`).join(", ");
  $("rankEx").innerHTML = D.rank_examples.slice(0, 2).map((e) => `“${esc(e.s)}” (${esc(short(e.who))})`).join("; ");
  $("highM").textContent = D.high_m.slice(0, 4).map((c) => `${short(c.name)} (${c.share.toFixed(2)})`).join(", ");
  $("lowW").textContent = D.low_w.slice(0, 4).map((c) => `${short(c.name)} (${c.share.toFixed(2)})`).join(", ");

  /* ------------------------------------------------ word scatter */
  const hl = { rel: true, cmb: true };
  let query = "", selected = null;
  const byWord = Object.fromEntries([...D.top_f, ...D.top_m].map((x) => [x.w, x]));
  function color(d) {
    if (hl.rel && d.rel) return WC;
    if (hl.cmb && d.cmb) return MC;
    return NEU;
  }
  function card(d) {
    selected = d.w;
    const full = byWord[d.w] || d;
    const side = d.z > 0 ? `<span class="tag w">women's side</span>` : `<span class="tag m">men's side</span>`;
    const ex = (full.ex || []).map((e) => `<div class="ex">“${esc(e.s).replace(new RegExp(`\\b(${d.w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")})\\b`, "gi"), "<b>$1</b>")}” <span class="muted">— ${esc(short(e.who))}</span></div>`).join("");
    $("wordcard").innerHTML = `<h4>${esc(d.w)}</h4>${side} <span class="muted">z = ${d.z.toFixed(1)}</span>
      <div style="font:14px var(--sans);margin-top:6px">${d.nW} uses on ${d.dfW} women's pages · ${d.nM} uses on ${d.dfM} men's pages${d.rel ? " · relationship list" : ""}${d.cmb ? " · combat list" : ""}</div>
      ${ex || `<p class="muted" style="font-size:14px">Example sentences are stored for the 15 most distinctive words on each side.</p>`}`;
    drawWords();
  }
  function drawWords() {
    const host = $("figWords");
    host.innerHTML = "";
    const W = GN.width(host, 300), H = W < 560 ? 420 : 520, m = { l: 44, r: 14, t: 14, b: 40 };
    const data = D.words;
    const x = d3.scaleLog().domain(d3.extent(data, (d) => d.nW + d.nM)).range([m.l, W - m.r]).nice();
    const yext = d3.max(data, (d) => Math.abs(d.z));
    const y = d3.scaleLinear().domain([-yext, yext]).range([H - m.b, m.t]).nice();
    const svg = d3.select(host).append("svg").attr("viewBox", `0 0 ${W} ${H}`).attr("role", "img");
    svg.append("rect").attr("x", m.l).attr("width", W - m.l - m.r).attr("y", m.t).attr("height", y(0) - m.t).attr("fill", C("--w-soft")).attr("opacity", 0.35);
    svg.append("rect").attr("x", m.l).attr("width", W - m.l - m.r).attr("y", y(0)).attr("height", H - m.b - y(0)).attr("fill", C("--m-soft")).attr("opacity", 0.35);
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(W < 560 ? 3 : 6, "~s"));
    svg.append("g").attr("class", "axis").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(6));
    svg.append("text").attr("x", W - m.r).attr("y", H - 6).attr("text-anchor", "end").style("font", "12px Libre Franklin").attr("fill", C("--ink-soft")).text("total uses (log)");
    svg.append("text").attr("x", m.l + 8).attr("y", m.t + 16).attr("font-family", "Playfair Display").attr("font-weight", 700).attr("fill", WC).text("↑ women's pages");
    svg.append("text").attr("x", m.l + 8).attr("y", H - m.b - 8).attr("font-family", "Playfair Display").attr("font-weight", 700).attr("fill", MC).text("↓ men's pages");
    const q = query.toLowerCase();
    const dots = svg.append("g").selectAll("circle").data(data.slice().sort((a, b) => (color(a) === NEU) - (color(b) === NEU)).reverse()).join("circle")
      .attr("cx", (d) => x(d.nW + d.nM)).attr("cy", (d) => y(d.z))
      .attr("r", (d) => (d.w === selected || (q && d.w.startsWith(q)) ? 6 : color(d) === NEU ? 2.2 : 3.6))
      .attr("fill", (d) => color(d)).attr("opacity", (d) => (q && !d.w.startsWith(q) ? 0.15 : color(d) === NEU ? 0.45 : 0.9))
      .attr("stroke", (d) => (d.w === selected ? INK : "none")).attr("stroke-width", 1.5)
      .style("cursor", "pointer")
      .on("mousemove", (e, d) => tip.show(e, `<b>${esc(d.w)}</b> z = ${d.z.toFixed(1)}<br>women's pages: ${d.nW} · men's: ${d.nM}`))
      .on("mouseleave", () => tip.hide())
      .on("click", (e, d) => card(d));
    // labels: the most extreme words per side, plus the selected / searched one
    const nLab = W < 560 ? 6 : 12;
    const lab = [...D.words.filter((d) => d.w === selected || (q && d.w === q)),
      ...D.words.filter((d) => d.z > 0).sort((a, b) => b.z - a.z).slice(0, nLab),
      ...D.words.filter((d) => d.z < 0).sort((a, b) => a.z - b.z).slice(0, nLab)];
    // greedy collision avoidance: drop a label whose box overlaps one already placed
    const placed = [];
    const keep = lab.filter((d) => {
      const bx = x(d.nW + d.nM) + 6, by = y(d.z) - 8, bw = d.w.length * 6.8, bh = 13;
      if (bx + bw > W - 2) return false;
      if (placed.some((p) => bx < p[0] + p[2] && bx + bw > p[0] && by < p[1] + p[3] && by + bh > p[1])) return false;
      placed.push([bx, by, bw, bh]);
      return true;
    });
    svg.append("g").selectAll("text").data(keep).join("text")
      .attr("x", (d) => x(d.nW + d.nM) + 6).attr("y", (d) => y(d.z) + 4)
      .style("font", "600 12px Libre Franklin").attr("fill", (d) => (color(d) === NEU ? INK : color(d)))
      .attr("paint-order", "stroke").attr("stroke", C("--paper")).attr("stroke-width", 3)
      .style("cursor", "pointer").on("click", (e, d) => card(d)).text((d) => d.w);
  }
  document.querySelectorAll("[data-hl]").forEach((b) => b.addEventListener("click", () => {
    hl[b.dataset.hl] = !hl[b.dataset.hl];
    b.setAttribute("aria-pressed", hl[b.dataset.hl]);
    drawWords();
  }));
  $("wq").addEventListener("input", (e) => {
    query = e.target.value.trim();
    const hit = D.words.find((d) => d.w === query.toLowerCase());
    if (hit) card(hit); else drawWords();
  });

  /* ------------------------------------------------ relationship index strip */
  function drawIndex() {
    const host = $("figIndex");
    host.innerHTML = "";
    const W = GN.width(host, 300), H = 230, m = { l: W < 560 ? 86 : 120, r: 16, t: 14, b: 38 };
    const data = D.chars.filter((c) => c.share != null && c.g);
    const x = d3.scaleLinear().domain([0, 1]).range([m.l, W - m.r]);
    const rows = { f: 70, m: 150 };
    const svg = d3.select(host).append("svg").attr("viewBox", `0 0 ${W} ${H}`).attr("role", "img");
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(5));
    svg.append("text").attr("x", (m.l + W - m.r) / 2).attr("y", H - 4).attr("text-anchor", "middle").style("font", "12px Libre Franklin").attr("fill", C("--ink-soft"))
      .text("relationship index: 0 = all combat words, 1 = all relationship words");
    // simple deterministic beeswarm-ish jitter: stack by bins
    const bins = {};
    data.forEach((d) => {
      const b = `${d.g}:${Math.round(x(d.share) / 7)}`;
      bins[b] = (bins[b] || 0) + 1;
      d._k = bins[b];
    });
    const yOf = (d) => rows[d.g] + ((d._k % 2 ? 1 : -1) * Math.ceil((d._k - 1) / 2) * 6.5);
    svg.append("text").attr("x", 4).attr("y", rows.f + 4).style("font", "700 14px Libre Franklin").attr("fill", WC).text(`women (${data.filter((d) => d.g === "f").length})`);
    svg.append("text").attr("x", 4).attr("y", rows.m + 4).style("font", "700 14px Libre Franklin").attr("fill", MC).text(`men (${data.filter((d) => d.g === "m").length})`);
    svg.append("g").selectAll("circle").data(data).join("circle")
      .attr("cx", (d) => x(d.share)).attr("cy", yOf).attr("r", 3.2)
      .attr("fill", (d) => (d.g === "f" ? WC : MC)).attr("opacity", 0.75)
      .on("mousemove", (e, d) => tip.show(e, `<b>${esc(d.name)}</b><br>index ${d.share.toFixed(2)} · ${d.r} relationship vs ${d.c} combat words<br>${d.n.toLocaleString()} words on the page`))
      .on("mouseleave", () => tip.hide());
    [["f", D.stats.mean_W], ["m", D.stats.mean_M]].forEach(([g, v]) => {
      svg.append("line").attr("x1", x(v)).attr("x2", x(v)).attr("y1", rows[g] - 34).attr("y2", rows[g] + 34).attr("stroke", INK).attr("stroke-width", 2.5);
      svg.append("text").attr("x", x(v) + 5).attr("y", rows[g] - 26).style("font", "700 12px Libre Franklin").attr("fill", INK).text(`mean ${v.toFixed(2)}`);
    });
  }

  /* ------------------------------------------------ communities dumbbell */
  function drawComm() {
    const host = $("figComm");
    host.innerHTML = "";
    const data = D.comm_gaps.slice().sort((a, b) => b.gap - a.gap);
    const W = GN.width(host, 300), row = 34, m = { l: W < 560 ? 128 : 220, r: 18, t: 10, b: 34 };
    const H = m.t + data.length * row + m.b;
    const x = d3.scaleLinear().domain([0, d3.max(data, (d) => Math.max(d.w, d.m)) * 1.1]).range([m.l, W - m.r]);
    const svg = d3.select(host).append("svg").attr("viewBox", `0 0 ${W} ${H}`).attr("role", "img");
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(5));
    const g = svg.selectAll("g.r").data(data).join("g").attr("transform", (d, i) => `translate(0,${m.t + i * row + row / 2})`);
    g.append("text").attr("x", 4).attr("dy", "0.35em").style("font", "13px Libre Franklin").attr("fill", INK)
      .text((d) => `${short(d.hub)}'s community`).append("tspan").attr("fill", C("--ink-faint")).text((d) => (W < 560 ? "" : `  ${d.nW} ♀ · ${d.nM} ♂`));
    g.append("line").attr("x1", (d) => x(d.m)).attr("x2", (d) => x(d.w)).attr("stroke", C("--hair")).attr("stroke-width", 4);
    g.append("circle").attr("cx", (d) => x(d.m)).attr("r", 7).attr("fill", MC);
    g.append("circle").attr("cx", (d) => x(d.w)).attr("r", 7).attr("fill", WC);
    g.append("rect").attr("x", 0).attr("width", W).attr("y", -row / 2).attr("height", row).attr("fill", "transparent")
      .on("mousemove", (e, d) => tip.show(e, `<b>${esc(short(d.hub))}'s community</b><br>women ${d.w.toFixed(2)} (${d.nW}) · men ${d.m.toFixed(2)} (${d.nM})<br>gap ${d.gap >= 0 ? "+" : ""}${d.gap.toFixed(2)}`))
      .on("mouseleave", () => tip.hide());
  }

  /* ------------------------------------------------ she–he axis */
  const ANCHOR = new Set(["love", "romance", "married", "marriage", "wedding", "relationship", "kiss", "children",
    "family", "parents", "pregnancy", "divorce", "armor", "weapons", "gun", "war", "army", "soldiers", "battle",
    "fight", "killed", "villain", "duel", "enemy", "mission", "sword"]);
  function drawAxis() {
    const host = $("figAxis");
    host.innerHTML = "";
    const data = D.w2v_words.filter((d) => d.rel || d.cmb);
    const W = GN.width(host, 300), m = { l: W < 560 ? 12 : 110, r: 16, t: 34, b: 44 };
    const rowY = { rel: 92, cmb: 214 }, H = 300;
    const ext = d3.max(data, (d) => Math.abs(d.x)) * 1.08;
    const x = d3.scaleLinear().domain([-ext, ext]).range([m.l, W - m.r]);
    const svg = d3.select(host).append("svg").attr("viewBox", `0 0 ${W} ${H}`).attr("role", "img");
    svg.append("line").attr("x1", x(0)).attr("x2", x(0)).attr("y1", m.t - 10).attr("y2", H - m.b).attr("stroke", C("--hair")).attr("stroke-dasharray", "3 3");
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(5).tickFormat(d3.format("+.2f")));
    svg.append("text").attr("x", m.l).attr("y", H - 6).style("font", "700 15px Playfair Display").attr("fill", MC).text("← he");
    svg.append("text").attr("x", W - m.r).attr("y", H - 6).attr("text-anchor", "end").style("font", "700 15px Playfair Display").attr("fill", WC).text("she →");
    for (const [key, col, name] of [["rel", WC, "relationship"], ["cmb", MC, "combat"]]) {
      const yy = rowY[key];
      const rows = data.filter((d) => d[key]);
      if (W >= 560) svg.append("text").attr("x", 4).attr("y", yy + 4).style("font", "700 13px Libre Franklin").attr("fill", col).text(name + " words");
      else svg.append("text").attr("x", m.l).attr("y", yy - 46).style("font", "700 12px Libre Franklin").attr("fill", col).text(name + " words");
      svg.append("line").attr("x1", m.l).attr("x2", W - m.r).attr("y1", yy).attr("y2", yy).attr("stroke", C("--hair"));
      svg.append("g").selectAll("circle").data(rows).join("circle")
        .attr("cx", (d) => x(d.x)).attr("cy", yy).attr("r", 4.5).attr("fill", col).attr("opacity", 0.55)
        .on("mousemove", (e, d) => tip.show(e, `<b>${esc(d.w)}</b> (${name})<br>${d.x >= 0 ? "+" : ""}${d.x.toFixed(3)} ± ${d.sd.toFixed(3)} over 5 seeds`))
        .on("mouseleave", () => tip.hide());
      const mean = rows.reduce((s, d) => s + d.x, 0) / rows.length;
      svg.append("line").attr("x1", x(mean)).attr("x2", x(mean)).attr("y1", yy - 16).attr("y2", yy + 16).attr("stroke", INK).attr("stroke-width", 3);
      svg.append("text").attr("x", x(mean)).attr("y", yy + 30).attr("text-anchor", "middle").style("font", "700 11px Libre Franklin").attr("fill", INK).text(`mean ${mean >= 0 ? "+" : ""}${mean.toFixed(2)}`);
      // anchor labels, alternating above the dots, with greedy collision avoidance in 2 lanes
      const lanes = [[], [], []];
      rows.filter((d) => ANCHOR.has(d.w)).sort((a, b) => a.x - b.x).forEach((d) => {
        const px = x(d.x), w = d.w.length * 7.6 + 8;
        let k = lanes.findIndex((ln) => !ln.some(([a0, a1]) => px - w / 2 < a1 && px + w / 2 > a0));
        if (k < 0) return;
        lanes[k].push([px - w / 2, px + w / 2]);
        const ly = yy - 14 - k * 16;
        svg.append("line").attr("x1", px).attr("x2", px).attr("y1", yy - 5).attr("y2", ly + 3).attr("stroke", col).attr("opacity", 0.4);
        svg.append("text").attr("x", px).attr("y", ly).attr("text-anchor", "middle").style("font", "600 12px Libre Franklin")
          .attr("fill", col).attr("paint-order", "stroke").attr("stroke", C("--paper")).attr("stroke-width", 3).text(d.w);
      });
    }
  }

  drawWords(); drawIndex(); drawComm(); drawAxis();
  GN.onResize(() => { drawWords(); drawIndex(); drawComm(); drawAxis(); });
})();
