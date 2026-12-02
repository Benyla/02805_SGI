/* Week 3 · Team Hoppers — broker scatter, z by team count, metro map, removal curves.
 * Reads ../week3/hoppers.json (written by week3/build.py). */
(async function () {
  const D = await GN.load("../week3/hoppers.json");
  GN.bind(D);
  const tip = GN.tip();
  const css = getComputedStyle(document.documentElement);
  const C = (v) => css.getPropertyValue(v).trim();
  const RED = C("--red"), INK = C("--ink"), GREY = "#b9b9b3";
  const LINE_COLS = ["--red", "--blue", "--green", "--yellow", "--purple", "--orange", "--teal", "--pink", "--brown", "--grey"].map(C);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const short = (n) => n.replace(/\s*\((character|Marvel Comics|comics|characters|Natasha Romanova)\)$/, "");
  const teamName = (t) => t.replace(/\s*\((comics|2008 team|1975 team)\)$/, "");
  const $ = (id) => document.getElementById(id);
  const zCol = d3.scaleLinear().domain([-1, 0, 2, 4.5]).range(["#9db7d9", "#d9d9d4", "#f0a07a", RED]).clamp(true);

  /* gatekeeper cards */
  $("zCards").innerHTML = D.top_z.slice(0, 8).map((c) => `<div class="card"><div class="z">z ${c.z.toFixed(1)}</div><h4>${esc(short(c.name))}</h4>
    <div class="meta">degree ${c.deg} · ${c.n_teams} team${c.n_teams === 1 ? "" : "s"}</div>
    <div style="margin-top:4px"><b>Links to:</b> ${c.nbr_top.slice(0, 5).map((n) => esc(short(n))).join(", ")}</div></div>`).join("");
  $("maxDetach").textContent = d3.max(D.top_z, (c) => c.detached);
  document.querySelectorAll("[data-who]").forEach((el) => {
    const c = D.chars.find((ch) => ch.name.startsWith(el.dataset.who));
    el.textContent = !c ? "–" : el.dataset.f === "z" ? c.z.toFixed(1) : c[el.dataset.f];
  });

  /* broker scatter */
  function drawBroker() {
    const host = $("figBroker");
    host.innerHTML = "";
    const data = D.chars.filter((c) => c.bt > 0);
    const W = GN.width(host, 300), H = W < 560 ? 380 : 440, m = { l: 52, r: 16, t: 12, b: 40 };
    const x = d3.scaleLog().domain([1, d3.max(data, (d) => d.deg) * 1.1]).range([m.l, W - m.r]);
    const y = d3.scaleLog().domain([d3.min(data, (d) => d.bt) * 0.8, d3.max(data, (d) => d.bt) * 1.3]).range([H - m.b, m.t]);
    const svg = d3.select(host).append("svg").attr("viewBox", `0 0 ${W} ${H}`).attr("role", "img");
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(5, "~d"));
    svg.append("g").attr("class", "axis").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(4, "~e"));
    svg.append("text").attr("x", W - m.r).attr("y", H - 6).attr("text-anchor", "end").style("font", "13px Barlow").attr("fill", C("--ink-soft")).text("degree");
    svg.append("text").attr("x", m.l + 6).attr("y", m.t + 12).style("font", "13px Barlow").attr("fill", C("--ink-soft")).text("betweenness");
    svg.append("g").selectAll("circle").data(data.sort((a, b) => a.z - b.z)).join("circle")
      .attr("cx", (d) => x(d.deg)).attr("cy", (d) => y(d.bt)).attr("r", (d) => (d.z > 2 ? 6 : 4))
      .attr("fill", (d) => zCol(d.z)).attr("stroke", (d) => (d.z > 2 ? INK : "none")).attr("stroke-width", 1)
      .on("mousemove", (e, d) => tip.show(e, `<b>${esc(d.name)}</b><br>degree ${d.deg} · betweenness ${d.bt.toFixed(4)}<br>z = ${d.z.toFixed(1)} vs rewired · ${d.t} teams`))
      .on("mouseleave", () => tip.hide());
    const placed = [];
    const lab = D.top_z.slice(0, W < 560 ? 5 : 10).filter((d) => {
      const bw = short(d.name).length * 8, bh = 14;
      d._left = x(d.deg) + 8 + bw > W - 4;
      const bx = d._left ? x(d.deg) - 8 - bw : x(d.deg) + 8, by = y(d.bt) - 9;
      if (placed.some((p) => bx < p[0] + p[2] && bx + bw > p[0] && by < p[1] + p[3] && by + bh > p[1])) return false;
      placed.push([bx, by, bw, bh]);
      return true;
    });
    svg.append("g").selectAll("text").data(lab).join("text").attr("x", (d) => (d._left ? x(d.deg) - 8 : x(d.deg) + 8)).attr("y", (d) => y(d.bt) + 4)
      .attr("text-anchor", (d) => (d._left ? "end" : "start"))
      .style("font", "700 13px Barlow Condensed").attr("fill", INK).attr("paint-order", "stroke").attr("stroke", "#fff").attr("stroke-width", 3)
      .text((d) => short(d.name));
  }

  /* z by team count */
  function drawHop() {
    const host = $("figHop");
    host.innerHTML = "";
    const data = D.chars.filter((c) => c.box);
    const grp = (t) => (t === 0 ? "0" : t <= 2 ? "1–2" : t <= 5 ? "3–5" : "6+");
    const W = GN.width(host, 300), H = 300, m = { l: 48, r: 12, t: 26, b: 40 };
    const x = d3.scaleBand().domain(["0", "1–2", "3–5", "6+"]).range([m.l, W - m.r]).padding(0.3);
    const y = d3.scaleLinear().domain(d3.extent(data, (d) => d.z)).nice().range([H - m.b, m.t]);
    const svg = d3.select(host).append("svg").attr("viewBox", `0 0 ${W} ${H}`).attr("role", "img");
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - m.b})`).call(d3.axisBottom(x));
    svg.append("g").attr("class", "axis").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5));
    svg.append("line").attr("x1", m.l).attr("x2", W - m.r).attr("y1", y(0)).attr("y2", y(0)).attr("stroke", "#999").attr("stroke-dasharray", "4 3");
    svg.append("text").attr("x", (m.l + W - m.r) / 2).attr("y", H - 4).attr("text-anchor", "middle").style("font", "13px Barlow").attr("fill", C("--ink-soft")).text("number of teams in the infobox");
    svg.append("text").attr("transform", `translate(12,${(m.t + H - m.b) / 2}) rotate(-90)`).attr("text-anchor", "middle").style("font", "13px Barlow").attr("fill", C("--ink-soft")).text("betweenness z vs rewired");
    const hash = (s) => { let h = 0; for (const ch of s) h = (h * 31 + ch.charCodeAt(0)) | 0; return (Math.abs(h) % 1000) / 1000 - 0.5; };
    svg.append("g").selectAll("circle").data(data).join("circle")
      .attr("cx", (d) => x(grp(d.t)) + x.bandwidth() / 2 + hash(d.id) * x.bandwidth() * 0.85).attr("cy", (d) => y(d.z))
      .attr("r", (d) => Math.max(2.5, Math.min(9, Math.sqrt(d.deg) * 1.1))).attr("fill", (d) => zCol(d.z)).attr("opacity", 0.85)
      .on("mousemove", (e, d) => tip.show(e, `<b>${esc(d.name)}</b><br>${d.t} teams · degree ${d.deg} · z ${d.z.toFixed(1)}`)).on("mouseleave", () => tip.hide());
    D.by_group.forEach((g) => {
      if (g.z_median == null) return;
      svg.append("line").attr("x1", x(g.g)).attr("x2", x(g.g) + x.bandwidth()).attr("y1", y(g.z_median)).attr("y2", y(g.z_median)).attr("stroke", INK).attr("stroke-width", 3);
      svg.append("text").attr("x", x(g.g) + x.bandwidth() / 2).attr("y", 12).attr("text-anchor", "middle").style("font", "600 12px Barlow").attr("fill", C("--ink-soft"))
        .text(`n=${g.n} · median deg ${g.deg_median}`);
    });
  }

  /* metro map */
  let stationColour = "z";
  function drawMetro() {
    const host = $("figMetro");
    host.innerHTML = "";
    const lines = D.lines, st = D.stations;
    const colW = 17, rowH = 32, m = { l: 240, r: 20, t: 120, b: 16 };
    const W = Math.max(GN.width(host.parentElement, 300), m.l + st.length * colW + m.r);
    const H = m.t + lines.length * rowH + m.b;
    const svg = d3.select(host).append("svg").attr("viewBox", `0 0 ${W} ${H}`).attr("width", W).attr("height", H).attr("role", "img");
    const xOf = (i) => m.l + i * colW + colW / 2;
    const yOf = (t) => m.t + lines.findIndex((l) => l.team === t) * rowH + rowH / 2;
    lines.forEach((l, i) => {
      const members = st.map((s, j) => (s.lines.includes(l.team) ? j : -1)).filter((j) => j >= 0);
      const yy = m.t + i * rowH + rowH / 2;
      svg.append("text").attr("x", m.l - 12).attr("y", yy + 5).attr("text-anchor", "end").style("font", "700 16px Barlow Condensed").attr("fill", LINE_COLS[i])
        .text(`${teamName(l.team)} (${l.size})`);
      svg.append("line").attr("x1", xOf(members[0])).attr("x2", xOf(members[members.length - 1])).attr("y1", yy).attr("y2", yy)
        .attr("stroke", LINE_COLS[i]).attr("stroke-width", 8).attr("stroke-linecap", "round");
    });
    const sc = stationColour === "z" ? (s) => zCol(s.z) : d3.scaleSequential(d3.interpolateGreys).domain([0, 60]);
    st.forEach((s, j) => {
      const ys = s.lines.map(yOf).sort((a, b) => a - b);
      const g = svg.append("g").style("cursor", "default")
        .on("mousemove", (e) => tip.show(e, `<b>${esc(s.name)}</b><br>${s.lines.map(teamName).map(esc).join(", ")}<br>${s.n_teams} teams in all · degree ${s.deg} · z ${s.z.toFixed(1)}`))
        .on("mouseleave", () => tip.hide());
      if (ys.length > 1) g.append("line").attr("x1", xOf(j)).attr("x2", xOf(j)).attr("y1", ys[0]).attr("y2", ys[ys.length - 1])
        .attr("stroke", INK).attr("stroke-width", 2.5);
      ys.forEach((yy) => g.append("circle").attr("cx", xOf(j)).attr("cy", yy).attr("r", 5.5)
        .attr("fill", stationColour === "z" ? sc(s) : sc(s.deg)).attr("stroke", INK).attr("stroke-width", 1.5));
      g.append("rect").attr("x", xOf(j) - colW / 2).attr("width", colW).attr("y", m.t - 4).attr("height", H - m.t).attr("fill", "transparent");
      if (j < 24) svg.append("text").attr("transform", `translate(${xOf(j) + 4},${m.t - 8}) rotate(-60)`).style("font", "600 12px Barlow").attr("fill", INK).text(s.name.replace(/\s*\(.*\)$/, ""));
    });
  }
  document.querySelectorAll("[data-sc]").forEach((b) => b.addEventListener("click", () => {
    stationColour = b.dataset.sc;
    document.querySelectorAll("[data-sc]").forEach((o) => o.setAttribute("aria-pressed", o === b));
    drawMetro();
  }));

  /* removal curves */
  function drawAttack() {
    const host = $("figAttack");
    host.innerHTML = "";
    const W = GN.width(host, 300), H = 300, m = { l: 46, r: W < 560 ? 12 : 140, t: 10, b: 40 };
    const keys = Object.keys(D.curves);
    const cols = { degree: INK, betweenness: C("--blue"), "surprise (z)": RED, teams: C("--purple"), random: GREY };
    const n = D.curves.degree.length - 1;
    const x = d3.scaleLinear().domain([0, n]).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([0.5, 1]).range([H - m.b, m.t]);
    const svg = d3.select(host).append("svg").attr("viewBox", `0 0 ${W} ${H}`).attr("role", "img");
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(6));
    svg.append("g").attr("class", "axis").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat(d3.format(".0%")));
    svg.append("text").attr("x", (m.l + W - m.r) / 2).attr("y", H - 4).attr("text-anchor", "middle").style("font", "13px Barlow").attr("fill", C("--ink-soft")).text("stations closed");
    keys.forEach((k, i) => {
      svg.append("path").attr("d", d3.line().x((d, j) => x(j)).y((d) => y(d))(D.curves[k])).attr("fill", "none").attr("stroke", cols[k]).attr("stroke-width", k === "random" ? 2 : 3)
        .attr("stroke-dasharray", k === "random" ? "5 4" : null);
    });
    if (W >= 560) {
      const labs = keys.map((k) => ({ k, y: y(D.curves[k][n]) })).sort((a, b) => a.y - b.y);
      for (let i = 1; i < labs.length; i++) if (labs[i].y - labs[i - 1].y < 15) labs[i].y = labs[i - 1].y + 15;
      labs.forEach((l) => {
        svg.append("line").attr("x1", x(n)).attr("x2", W - m.r + 4).attr("y1", y(D.curves[l.k][n])).attr("y2", l.y).attr("stroke", cols[l.k]).attr("stroke-width", 1);
        svg.append("text").attr("x", W - m.r + 6).attr("y", l.y + 4).style("font", "700 13px Barlow Condensed").attr("fill", cols[l.k]).text(l.k);
      });
    }
    if (W < 560) {
      const lg = svg.append("g").attr("transform", `translate(${m.l + 6},${m.t + 6})`);
      keys.forEach((k, i) => lg.append("text").attr("y", i * 15).style("font", "700 12px Barlow Condensed").attr("fill", cols[k]).text(k));
    }
  }

  drawBroker(); drawHop(); drawMetro(); drawAttack();
  GN.onResize(() => { drawBroker(); drawHop(); drawMetro(); drawAttack(); });
})();
