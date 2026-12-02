/* Week 7 · The Shadow Network — recovery bars, network overlay, shadow table, future strip.
 * Reads ../week7/shadow.json (written by week7/build.py). */
(async function () {
  const D = await GN.load("../week7/shadow.json");
  GN.bind(D);
  const tip = GN.tip();
  const css = getComputedStyle(document.documentElement);
  const C = (v) => css.getPropertyValue(v).trim();
  const REAL = C("--real"), SH = C("--shadow"), MISS = C("--miss"), CY = C("--cyan"), SOFT = C("--soft");
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const short = (n) => n.replace(/\s*\((character|Marvel Comics|comics|characters|Natasha Romanova)\)$/, "");
  const $ = (id) => document.getElementById(id);

  $("orgEx").textContent = D.org_examples.slice(0, 6).join(", ");
  $("unres").textContent = D.unresolved_person.slice(0, 5).map((d) => `${d[0]} ×${d[1]}`).join(", ");
  const nn = (name) => (D.sim_examples.find((s) => s.name.startsWith(name)) || { nn: [] }).nn.slice(0, 4).map(short).join(", ");
  $("nnStorm").textContent = nn("Storm");
  $("nnStrange").textContent = nn("Doctor Strange");
  const hel = D.future_pairs.find((p) => p.a.startsWith("Hellion"));
  $("hellionN").textContent = hel ? hel.mentions : "–";

  /* recovery bars */
  function drawRecovery() {
    const host = $("figRecovery");
    host.innerHTML = "";
    const order = ["dictionary mentions", "NER mentions", "embedding similarity", "co-mentions elsewhere"];
    const W = GN.width(host, 300), rowH = 52, m = { l: W < 560 ? 10 : 200, r: 20, t: 26, b: 30 };
    const H = m.t + order.length * rowH + m.b;
    const x = d3.scaleLinear().domain([0, 1]).range([m.l, W - m.r]);
    const svg = d3.select(host).append("svg").attr("viewBox", `0 0 ${W} ${H}`).attr("role", "img");
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(5));
    svg.append("line").attr("x1", x(0.5)).attr("x2", x(0.5)).attr("y1", m.t - 6).attr("y2", H - m.b).attr("stroke", SOFT).attr("stroke-dasharray", "3 3");
    svg.append("text").attr("x", x(0.5) + 4).attr("y", m.t - 10).style("font", "11px Space Mono").attr("fill", SOFT).text("coin flip (AUC)");
    const lg = svg.append("g").attr("transform", `translate(${W - m.r - 230},10)`);
    [["AUC", CY], [`precision@${D.stats.real_pairs.toLocaleString("en-US")}`, SH]].forEach(([t, c], i) => { lg.append("rect").attr("x", i * 90).attr("y", -8).attr("width", 10).attr("height", 10).attr("fill", c); lg.append("text").attr("x", i * 90 + 14).style("font", "11px Space Mono").attr("fill", SOFT).text(t); });
    order.forEach((k, i) => {
      const r = D.recovery[k], y0 = m.t + i * rowH;
      svg.append("text").attr("x", W < 560 ? m.l : m.l - 10).attr("y", W < 560 ? y0 + 10 : y0 + rowH / 2 + 4).attr("text-anchor", W < 560 ? "start" : "end").style("font", "700 13px Space Mono").attr("fill", REAL).text(k);
      const off = W < 560 ? 14 : 8;
      svg.append("rect").attr("x", m.l).attr("y", y0 + off).attr("width", x(r.auc) - m.l).attr("height", 14).attr("fill", CY);
      svg.append("rect").attr("x", m.l).attr("y", y0 + off + 17).attr("width", x(r.precision_at_m) - m.l).attr("height", 14).attr("fill", SH);
      svg.append("text").attr("x", x(r.auc) + 5).attr("y", y0 + off + 12).style("font", "11px Space Mono").attr("fill", REAL).text(r.auc.toFixed(2));
      svg.append("text").attr("x", x(r.precision_at_m) + 5).attr("y", y0 + off + 29).style("font", "11px Space Mono").attr("fill", REAL).text(Math.round(r.precision_at_m * 100) + "%");
    });
  }

  /* network overlay */
  let mode = "diff", sim = null;
  function drawNet() {
    const host = $("figNet");
    host.innerHTML = "";
    if (sim) sim.stop();
    const W = GN.width(host, 300), H = W < 560 ? 460 : 620;
    const nodes = D.graph.nodes.map((n, i) => ({ ...n, i }));
    const key = (a, b) => (a < b ? `${a}-${b}` : `${b}-${a}`);
    const realSet = new Set(D.graph.real.map(([a, b]) => key(a, b)));
    const shSet = new Set(D.graph.shadow.map(([a, b]) => key(a, b)));
    const all = new Map();
    D.graph.real.forEach(([a, b]) => all.set(key(a, b), { source: a, target: b, kind: shSet.has(key(a, b)) ? "both" : "real" }));
    D.graph.shadow.forEach(([a, b]) => { if (!all.has(key(a, b))) all.set(key(a, b), { source: a, target: b, kind: "shadow" }); });
    const links = [...all.values()].filter((l) => mode === "both" || mode === "diff" || (mode === "real" ? l.kind !== "shadow" : l.kind !== "real"));
    const col = { both: mode === "diff" ? "rgba(233,242,255,.07)" : "rgba(233,242,255,.35)", real: MISS, shadow: SH };
    const svg = d3.select(host).append("svg").attr("viewBox", `0 0 ${W} ${H}`).attr("role", "img");
    const g = svg.append("g");
    const ln = g.append("g").selectAll("line").data(links).join("line").attr("stroke", (d) => col[d.kind]).attr("stroke-width", (d) => (d.kind === "both" ? 0.7 : 1.3))
      .attr("stroke-opacity", (d) => (d.kind === "both" ? 0.6 : 0.85));
    const nd = g.append("g").selectAll("circle").data(nodes).join("circle").attr("r", (d) => 2 + Math.sqrt(d.d) * 0.8).attr("fill", REAL).attr("stroke", C("--bp")).attr("stroke-width", 0.8)
      .on("mousemove", (e, d) => tip.show(e, `<b>${esc(d.name)}</b><br>degree ${d.d}`)).on("mouseleave", () => tip.hide())
      .call(d3.drag().on("start", (e, d) => { if (!e.active) sim.alphaTarget(0.2).restart(); d.fx = d.x; d.fy = d.y; })
        .on("drag", (e, d) => { d.fx = e.x; d.fy = e.y; }).on("end", (e, d) => { if (!e.active) sim.alphaTarget(0); d.fx = null; d.fy = null; }));
    const big = nodes.filter((n) => n.d >= (W < 560 ? 90 : 55));
    const lab = g.append("g").selectAll("text").data(big).join("text").style("font", "700 11px Space Mono").attr("fill", CY)
      .attr("paint-order", "stroke").attr("stroke", C("--bp")).attr("stroke-width", 3).text((d) => short(d.name));
    sim = d3.forceSimulation(nodes)
      .force("link", d3.forceLink([...all.values()].map((l) => ({ ...l }))).distance(40).strength(0.15))
      .force("charge", d3.forceManyBody().strength(W < 560 ? -25 : -60))
      .force("center", d3.forceCenter(W / 2, H / 2))
      .force("x", d3.forceX(W / 2).strength(0.05)).force("y", d3.forceY(H / 2).strength(0.07))
      .force("collide", d3.forceCollide().radius((d) => 3 + Math.sqrt(d.d) * 0.8));
    sim.on("tick", () => {
      nodes.forEach((n) => { n.x = Math.max(8, Math.min(W - 8, n.x)); n.y = Math.max(8, Math.min(H - 8, n.y)); });
      ln.attr("x1", (d) => nodes[d.source.i ?? d.source].x).attr("y1", (d) => nodes[d.source.i ?? d.source].y)
        .attr("x2", (d) => nodes[d.target.i ?? d.target].x).attr("y2", (d) => nodes[d.target.i ?? d.target].y);
      nd.attr("cx", (d) => d.x).attr("cy", (d) => d.y);
      lab.attr("x", (d) => d.x + 6).attr("y", (d) => d.y - 6);
    });
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) { sim.stop(); for (let i = 0; i < 300; i++) sim.tick(); sim.on("tick")(); }
  }
  document.querySelectorAll("[data-ov]").forEach((b) => b.addEventListener("click", () => {
    mode = b.dataset.ov;
    document.querySelectorAll("[data-ov]").forEach((o) => o.setAttribute("aria-pressed", o === b));
    drawNet();
  }));

  /* shadow table */
  $("shadowTable").innerHTML = `<thead><tr><th>pair (never linked in August)</th><th class="n">names</th><th>a line that names them</th></tr></thead><tbody>` +
    D.shadow_top.slice(0, 10).map((s) => `<tr><td>${esc(short(s.a))} ↔ ${esc(short(s.b))}</td><td class="n">${s.mentions}</td><td>${s.ex ? `<span class="muted">${esc(short(s.ex.page))}:</span> ${esc(s.ex.s)}` : "–"}</td></tr>`).join("") + `</tbody>`;

  /* future strip */
  function drawFuture() {
    const host = $("figFuture");
    host.innerHTML = "";
    const order = ["dictionary mentions", "NER mentions", "embedding similarity", "co-mentions elsewhere"];
    const W = GN.width(host, 300), rowH = 52, m = { l: W < 560 ? 10 : 200, r: W < 560 ? 12 : 50, t: 16, b: 34 };
    const H = m.t + order.length * rowH + m.b;
    const x = d3.scaleLinear().domain([0, 1]).range([m.l, W - m.r]);
    const svg = d3.select(host).append("svg").attr("viewBox", `0 0 ${W} ${H}`).attr("role", "img");
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(5).tickFormat(d3.format(".0%")));
    if (W >= 560) svg.append("text").attr("x", W - m.r + 4).attr("y", m.t - 4).style("font", "11px Space Mono").attr("fill", SOFT).text("median");
    svg.append("text").attr("x", (m.l + W - m.r) / 2).attr("y", H - 4).attr("text-anchor", "middle").style("font", "11px Space Mono").attr("fill", SOFT).text("percentile among pairs not linked in August");
    svg.append("line").attr("x1", x(0.5)).attr("x2", x(0.5)).attr("y1", m.t).attr("y2", H - m.b).attr("stroke", SOFT).attr("stroke-dasharray", "3 3");
    // per-pair percentiles exist for the combined score; per-signal we show the medians + the shared dot positions via mentions/cos
    order.forEach((k, i) => {
      const f = D.future[k], y0 = m.t + i * rowH + rowH / 2;
      svg.append("text").attr("x", W < 560 ? m.l : m.l - 10).attr("y", W < 560 ? y0 - 12 : y0 + 4).attr("text-anchor", W < 560 ? "start" : "end").style("font", "700 12px Space Mono").attr("fill", REAL).text(k);
      svg.append("line").attr("x1", m.l).attr("x2", W - m.r).attr("y1", y0).attr("y2", y0).attr("stroke", "rgba(255,255,255,.15)");
      svg.append("rect").attr("x", x(f.median_percentile) - 2).attr("width", 4).attr("y", y0 - 17).attr("height", 34).attr("fill", SH).style("pointer-events", "none");
      D.future_pairs.forEach((p, j) => {
        const v = p.pct_by[k];
        const extra = k === "dictionary mentions" ? `<br>named ${p.mentions} time${p.mentions === 1 ? "" : "s"} in August` : k === "embedding similarity" ? `<br>cosine ${p.cos.toFixed(2)}` : "";
        svg.append("circle").attr("cx", x(v)).attr("cy", y0 + ((j % 7) - 3) * 4).attr("r", 4.5).attr("fill", CY).attr("opacity", 0.8)
          .on("mousemove", (e) => tip.show(e, `<b>${esc(short(p.a))} ↔ ${esc(short(p.b))}</b><br>${k}: ${Math.round(v * 100)}th percentile${extra}`))
          .on("mouseleave", () => tip.hide());
      });
      if (W >= 560) svg.append("text").attr("x", W - m.r + 4).attr("y", y0 + 4).style("font", "700 11px Space Mono").attr("fill", SH).text(`${Math.round(f.median_percentile * 100)}%`);
    });
  }

  drawRecovery(); drawNet(); drawFuture();
  GN.onResize(() => { drawRecovery(); drawNet(); drawFuture(); });
})();
