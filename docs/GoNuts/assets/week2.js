/* Week 2 · Old Money — tape, decades, replay board + ticker, kernel, alpha vs nulls, forward links.
 * Reads ../week2/oldmoney.json (written by week2/build.py). */
(async function () {
  const D = await GN.load("../week2/oldmoney.json");
  GN.bind(D);
  const tip = GN.tip();
  const css = getComputedStyle(document.documentElement);
  const C = (v) => css.getPropertyValue(v).trim();
  const AMB = C("--amber"), UP = C("--up"), DOWN = C("--down"), FAINT = C("--ink-faint"), LINE = C("--line"), INK = C("--ink");
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const short = (n) => n.replace(/\s*\(.*\)$/, "");
  const sym = (n) => short(n).replace(/[^A-Za-z]/g, "").slice(0, 4).toUpperCase();
  const $ = (id) => document.getElementById(id);

  /* tape: today's top characters with their debut "IPO" and price */
  const tapeItems = D.characters.slice().sort((a, b) => b.in - a.in).slice(0, 24)
    .map((c) => `<span><b>${esc(sym(c.name))}</b> ${c.in} <i>▲</i> <span class="muted">IPO ${c.y}</span></span>`).join("");
  $("tape").innerHTML = tapeItems + tapeItems;

  /* decades */
  function drawDecades() {
    const host = $("figDecades");
    host.innerHTML = "";
    const data = D.decades.filter((d) => d.n >= 2);
    const W = GN.width(host, 300), H = 260, m = { l: 40, r: 10, t: 14, b: 30 };
    const x0 = d3.scaleBand().domain(data.map((d) => d.decade)).range([m.l, W - m.r]).padding(0.25);
    const x1 = d3.scaleBand().domain(["c", "i"]).range([0, x0.bandwidth()]).padding(0.1);
    const y = d3.scaleLinear().domain([0, d3.max(data, (d) => Math.max(d.share_chars, d.share_in)) * 1.12]).range([H - m.b, m.t]);
    const svg = d3.select(host).append("svg").attr("viewBox", `0 0 ${W} ${H}`).attr("role", "img");
    svg.append("g").attr("class", "grid").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(4).tickSize(-(W - m.l - m.r)).tickFormat("")).select(".domain").remove();
    svg.append("g").attr("class", "axis").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(4).tickFormat(d3.format(".0%")));
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - m.b})`).call(d3.axisBottom(x0).tickFormat((d) => `${d}s`));
    const g = svg.selectAll("g.d").data(data).join("g").attr("transform", (d) => `translate(${x0(d.decade)},0)`);
    g.append("rect").attr("x", x1("c")).attr("width", x1.bandwidth()).attr("y", (d) => y(d.share_chars)).attr("height", (d) => y(0) - y(d.share_chars)).attr("fill", FAINT);
    g.append("rect").attr("x", x1("i")).attr("width", x1.bandwidth()).attr("y", (d) => y(d.share_in)).attr("height", (d) => y(0) - y(d.share_in)).attr("fill", AMB);
    g.append("rect").attr("width", x0.bandwidth()).attr("y", m.t).attr("height", H - m.b - m.t).attr("fill", "transparent")
      .on("mousemove", (e, d) => tip.show(e, `<b>${d.decade}s</b><br>${d.n} characters (${Math.round(d.share_chars * 100)}% of cast)<br>${d.in} in-links (${Math.round(d.share_in * 100)}%)<br>${d.ratio.toFixed(1)}× fair share`))
      .on("mouseleave", () => tip.hide());
  }

  /* replay board + ticker */
  const leaders = new Map(D.leaders.map((l) => [l.year, l]));
  function board(y) {
    $("yrOut").textContent = y;
    const l = leaders.get(+y);
    $("leader").innerHTML = l.top.map((t, i) => `<div><span class="muted">#${i + 1} · IPO ${t.debut}</span><b>${esc(t.name.replace(/ \((character|Marvel Comics|comics)\)$/, ""))}</b><i>${t.k}</i></div>`).join("");
    drawTicker(+y);
  }
  function drawTicker(cur) {
    const host = $("figTicker");
    host.innerHTML = "";
    const W = GN.width(host, 300), H = 320, m = { l: 36, r: W < 560 ? 70 : 150, t: 10, b: 28 };
    const years = D.ticker.years;
    const x = d3.scaleLinear().domain([1939, 2026]).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([0, d3.max(D.ticker.series, (s) => d3.max(s.price)) * 1.05]).range([H - m.b, m.t]);
    const svg = d3.select(host).append("svg").attr("viewBox", `0 0 ${W} ${H}`).attr("role", "img");
    svg.append("g").attr("class", "grid").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5).tickSize(-(W - m.l - m.r)).tickFormat("")).select(".domain").remove();
    svg.append("g").attr("class", "axis").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5));
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(W < 560 ? 4 : 8).tickFormat(d3.format("d")));
    svg.append("line").attr("x1", x(cur)).attr("x2", x(cur)).attr("y1", m.t).attr("y2", H - m.b).attr("stroke", AMB).attr("stroke-dasharray", "4 3");
    const col = d3.scaleOrdinal(["#2ee59d", "#5aa9ff", "#ffb627", "#ff5a6a", "#b48cff", "#36d6e7", "#f78fb3", "#c3e88d", "#ffcb6b", "#89ddff"]);
    const line = d3.line().x((d) => x(d[0])).y((d) => y(d[1])).curve(d3.curveStepAfter);
    const labels = [];
    D.ticker.series.forEach((s, i) => {
      const pts = years.map((yy, j) => [yy, s.price[j]]).filter((p) => p[0] >= s.debut);
      svg.append("path").attr("d", line(pts)).attr("fill", "none").attr("stroke", col(i)).attr("stroke-width", 2);
      svg.append("path").attr("d", line(pts)).attr("fill", "none").attr("stroke", "transparent").attr("stroke-width", 12)
        .on("mousemove", (e) => tip.show(e, `<b>${esc(s.name)}</b><br>IPO ${s.debut} · today ${s.final} in-links`)).on("mouseleave", () => tip.hide());
      const at = pts.filter((p) => p[0] <= cur).pop();
      if (at) svg.append("circle").attr("cx", x(at[0] === cur ? cur : Math.min(cur, at[0]))).attr("cy", y(at[1])).attr("r", 3).attr("fill", col(i));
      labels.push({ y: y(pts[pts.length - 1][1]), t: `${sym(s.name)} ${pts[pts.length - 1][1]}`, c: col(i), name: s.name });
    });
    labels.sort((a, b) => a.y - b.y);
    for (let i = 1; i < labels.length; i++) if (labels[i].y - labels[i - 1].y < 13) labels[i].y = labels[i - 1].y + 13;
    labels.forEach((l) => svg.append("text").attr("x", W - m.r + 6).attr("y", l.y + 4).style("font", "600 12px IBM Plex Mono").attr("fill", l.c)
      .text(W < 560 ? l.t : `${short(l.name).slice(0, 14)} ${l.t.split(" ")[1]}`));
  }
  $("yr").addEventListener("input", (e) => board(e.target.value));

  /* kernel */
  function drawKernel() {
    const host = $("figKernel");
    host.innerHTML = "";
    const data = D.kernel.filter((d) => d.k >= 1 && d.r > 0);
    const W = GN.width(host, 260), H = 300, m = { l: 44, r: 10, t: 12, b: 36 };
    const x = d3.scaleLog().domain([1, d3.max(data, (d) => d.k) * 1.1]).range([m.l, W - m.r]);
    const y = d3.scaleLog().domain([0.1, 10]).range([H - m.b, m.t]).clamp(true);
    const svg = d3.select(host).append("svg").attr("viewBox", `0 0 ${W} ${H}`).attr("role", "img");
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(4, "~d"));
    svg.append("g").attr("class", "axis").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(4, "~g"));
    svg.append("text").attr("x", W - m.r).attr("y", H - 4).attr("text-anchor", "end").style("font", "12px IBM Plex Mono").attr("fill", FAINT).text("in-degree k at time of purchase");
    svg.append("text").attr("x", m.l + 4).attr("y", m.t + 10).style("font", "12px IBM Plex Mono").attr("fill", FAINT).text("r(k) = observed / uniform");
    // fitted line through the weighted mean point
    const fit = data.filter((d) => d.k <= 30 && d.exp >= 1);
    const wsum = d3.sum(fit, (d) => Math.sqrt(d.exp));
    const mx = d3.sum(fit, (d) => Math.sqrt(d.exp) * Math.log(d.k)) / wsum, my = d3.sum(fit, (d) => Math.sqrt(d.exp) * Math.log(d.r)) / wsum;
    const lineAt = (a) => [[1, Math.exp(my + a * (0 - mx))], [30, Math.exp(my + a * (Math.log(30) - mx))]];
    [[0, FAINT, "4 4", "α = 0"], [1, DOWN, "4 4", "α = 1"], [D.stats.alpha, AMB, null, `α = ${D.stats.alpha.toFixed(2)}`]].forEach(([a, c, dash, lab]) => {
      const L = lineAt(a);
      svg.append("line").attr("x1", x(L[0][0])).attr("y1", y(L[0][1])).attr("x2", x(L[1][0])).attr("y2", y(L[1][1])).attr("stroke", c).attr("stroke-width", dash ? 1.5 : 2.5).attr("stroke-dasharray", dash);
    });
    [[0, FAINT, "α = 0 (uniform)"], [1, DOWN, "α = 1 (linear PA)"], [D.stats.alpha, AMB, `α = ${D.stats.alpha.toFixed(2)} (fit)`]].forEach(([a, c, lab], i) => {
      svg.append("line").attr("x1", m.l + 50).attr("x2", m.l + 70).attr("y1", m.t + 26 + i * 15).attr("y2", m.t + 26 + i * 15).attr("stroke", c).attr("stroke-width", 2.5);
      svg.append("text").attr("x", m.l + 76).attr("y", m.t + 30 + i * 15).style("font", "600 11px IBM Plex Mono").attr("fill", c).text(lab);
    });
    svg.append("g").selectAll("circle").data(data).join("circle").attr("cx", (d) => x(d.k)).attr("cy", (d) => y(d.r))
      .attr("r", (d) => Math.max(2, Math.min(11, Math.sqrt(d.exp) * 1.2))).attr("fill", UP).attr("opacity", 0.7)
      .on("mousemove", (e, d) => tip.show(e, `k = ${d.k}<br>observed ${d.obs} · expected ${d.exp.toFixed(1)}<br>r = ${d.r.toFixed(2)}`)).on("mouseleave", () => tip.hide());
  }

  /* alpha vs nulls */
  function drawAlpha() {
    const host = $("figAlpha");
    host.innerHTML = "";
    const rows = [["uniform attachment", D.nulls.uniform, FAINT], ["shuffled history", D.nulls.shuffle, C("--violet")], ["BA replay", D.nulls.pa, DOWN]];
    const W = GN.width(host, 260), H = 300, m = { l: W < 400 ? 10 : 130, r: 14, t: 40, b: 36 };
    const x = d3.scaleLinear().domain([-0.2, 1.05]).range([m.l, W - m.r]);
    const svg = d3.select(host).append("svg").attr("viewBox", `0 0 ${W} ${H}`).attr("role", "img");
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(5));
    svg.append("text").attr("x", (m.l + W - m.r) / 2).attr("y", H - 4).attr("text-anchor", "middle").style("font", "12px IBM Plex Mono").attr("fill", FAINT).text("attachment exponent α");
    const rowH = (H - m.t - m.b) / (rows.length + 1);
    rows.forEach(([lab, b, c], i) => {
      const yy = m.t + rowH * (i + 0.5);
      svg.append("text").attr("x", W < 400 ? m.l : m.l - 8).attr("y", W < 400 ? yy - 12 : yy + 4).attr("text-anchor", W < 400 ? "start" : "end").style("font", "12px IBM Plex Mono").attr("fill", c).text(lab);
      svg.append("rect").attr("x", x(b.lo)).attr("width", x(b.hi) - x(b.lo)).attr("y", yy - 7).attr("height", 14).attr("fill", c).attr("opacity", 0.45);
      svg.append("line").attr("x1", x(b.mean)).attr("x2", x(b.mean)).attr("y1", yy - 10).attr("y2", yy + 10).attr("stroke", c).attr("stroke-width", 2);
    });
    const yy = m.t + rowH * (rows.length + 0.5);
    svg.append("text").attr("x", W < 400 ? m.l : m.l - 8).attr("y", W < 400 ? yy - 12 : yy + 4).attr("text-anchor", W < 400 ? "start" : "end").style("font", "700 12px IBM Plex Mono").attr("fill", AMB).text("Marvel, real order");
    svg.append("circle").attr("cx", x(D.stats.alpha)).attr("cy", yy).attr("r", 8).attr("fill", AMB);
    svg.append("line").attr("x1", x(D.stats.alpha)).attr("x2", x(D.stats.alpha)).attr("y1", m.t - 10).attr("y2", H - m.b).attr("stroke", AMB).attr("stroke-dasharray", "3 3").attr("opacity", 0.6);
  }

  /* forward links */
  $("fwdTable").innerHTML = `<thead><tr><th>older page</th><th>links forward to</th><th>gap</th></tr></thead><tbody>` +
    D.fwd_examples.map((f) => `<tr><td>${esc(short(f.from))} <span class="muted">(${f.from_year})</span></td><td>${esc(short(f.to))} <span class="muted">(${f.to_year})</span></td><td class="up">+${f.gap} yrs</td></tr>`).join("") + `</tbody>`;

  drawDecades(); board(1965); drawKernel(); drawAlpha();
  GN.onResize(() => { drawDecades(); drawTicker(+$("yr").value); drawKernel(); drawAlpha(); });
})();
