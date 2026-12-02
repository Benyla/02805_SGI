/* Week 1 · Return to Sender — location bars, answered-by-location, lead table, mailbag.
 * Reads ../week1/sender.json (written by week1/build.py). */
(async function () {
  const D = await GN.load("../week1/sender.json");
  GN.bind(D);
  const tip = GN.tip();
  const css = getComputedStyle(document.documentElement);
  const C = (v) => css.getPropertyValue(v).trim();
  const COL = { lead: C("--lead"), body: C("--body"), infobox: C("--infobox"), "see also": C("--seealso"), gone: C("--gone") };
  const LABEL = { lead: "lead", body: "body", infobox: "infobox", "see also": "see also", gone: "gone since August" };
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const short = (n) => n.replace(/\s*\((character|Marvel Comics|comics|characters)\)$/, "");
  const $ = (id) => document.getElementById(id);
  const locs = D.locations;

  $("key").innerHTML = locs.map((l) => `<span style="--c:${COL[l]}">${LABEL[l]}</span>`).join("");

  function drawWhere() {
    const host = $("figWhere");
    host.innerHTML = "";
    const W = GN.width(host, 300), H = 120, m = { l: 4, r: 4, t: 30, b: 30 };
    const total = D.stats.edges;
    const x = d3.scaleLinear().domain([0, total]).range([m.l, W - m.r]);
    const svg = d3.select(host).append("svg").attr("viewBox", `0 0 ${W} ${H}`).attr("role", "img");
    let acc = 0;
    locs.forEach((l) => {
      const n = D.counts[l];
      const x0 = x(acc), w = x(acc + n) - x0;
      svg.append("rect").attr("x", x0).attr("y", m.t).attr("width", Math.max(1, w)).attr("height", H - m.t - m.b).attr("fill", COL[l])
        .on("mousemove", (e) => tip.show(e, `<b>${LABEL[l]}</b><br>${n} links (${Math.round(n / total * 100)}%)`)).on("mouseleave", () => tip.hide());
      const lab = `${LABEL[l]} ${n}`, labShort = `${l === "gone" ? "gone" : LABEL[l]} ${n}`;
      if (w > lab.length * 8.6 + 12) svg.append("text").attr("x", x0 + 8).attr("y", m.t + 26).attr("fill", "#fff").style("font", "700 14px Courier Prime").text(lab);
      else if (w > labShort.length * 8.6 + 12) svg.append("text").attr("x", x0 + 8).attr("y", m.t + 26).attr("fill", "#fff").style("font", "700 14px Courier Prime").text(labShort);
      acc += n;
    });
    svg.append("text").attr("x", m.l).attr("y", 18).style("font", "14px Courier Prime").attr("fill", C("--ink-soft")).text(`all ${total.toLocaleString("en-US")} links in the snapshot →`);
  }

  function drawAnswered() {
    const host = $("figAnswered");
    host.innerHTML = "";
    const W = GN.width(host, 300), narrow = W < 520, rowH = 44, m = { l: narrow ? 92 : 170, r: narrow ? 92 : 70, t: 6, b: 32 };
    const lbl = (l) => (narrow && l === "gone" ? "gone" : LABEL[l]);
    const H = m.t + locs.length * rowH + m.b;
    const x = d3.scaleLinear().domain([0, 1]).range([m.l, W - m.r]);
    const svg = d3.select(host).append("svg").attr("viewBox", `0 0 ${W} ${H}`).attr("role", "img");
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(narrow ? 3 : 5).tickFormat(d3.format(".0%")));
    locs.forEach((l, i) => {
      const r = D.recip[l], y0 = m.t + i * rowH;
      const faded = r.n < 20;
      const g = svg.append("g").attr("opacity", faded ? 0.45 : 1);
      g.append("text").attr("x", m.l - 10).attr("y", y0 + rowH / 2 + 5).attr("text-anchor", "end").style("font", "700 14px Courier Prime").attr("fill", COL[l]).text(lbl(l));
      g.append("rect").attr("x", m.l).attr("y", y0 + 8).attr("width", x(r.share) - m.l).attr("height", rowH - 16).attr("fill", COL[l]);
      g.append("line").attr("x1", x(r.expected)).attr("x2", x(r.expected)).attr("y1", y0 + 3).attr("y2", y0 + rowH - 3).attr("stroke", C("--ink")).attr("stroke-width", 3);
      g.append("text").attr("x", x(r.share) + 6).attr("y", y0 + rowH / 2 + 5).style("font", "700 14px Courier Prime").attr("fill", C("--ink")).text(narrow ? `${Math.round(r.share * 100)}%` : `${Math.round(r.share * 100)}%  (n=${r.n})`);
      g.append("rect").attr("x", 0).attr("y", y0).attr("width", W).attr("height", rowH).attr("fill", "transparent")
        .on("mousemove", (e) => tip.show(e, `<b>${LABEL[l]}</b>: ${r.returned} of ${r.n} returned (${Math.round(r.share * 100)}%)<br>degrees alone predict ${Math.round(r.expected * 100)}%<br>without namesake pairs: ${r.share_no_namesake == null ? "–" : Math.round(r.share_no_namesake * 100) + "%"}`))
        .on("mouseleave", () => tip.hide());
    });
  }

  $("leadTable").innerHTML = `<thead><tr><th>named in the lead of…</th><th class="n">other pages</th><th class="n">all in-links</th></tr></thead><tbody>` +
    D.lead_top.slice(0, 8).map((r) => `<tr><td>${esc(short(r.name))}</td><td class="n"><b>${r.lead_in}</b></td><td class="n">${r.in}</td></tr>`).join("") + `</tbody>`;

  $("mergedTable").innerHTML = `<thead><tr><th>page in the snapshot</th><th>now redirects to</th><th class="n">in-links</th></tr></thead><tbody>` +
    D.merged.slice(0, 10).map((m) => `<tr><td>${esc(m.name)}${m.afd ? ' <span class="muted">(deletion discussion)</span>' : ""}</td><td>${esc(m.to.replace(/#.*$/, ""))}</td><td class="n">${m.in}</td></tr>`).join("") +
    `<tr><td colspan="3" class="muted">…and ${D.merged.length - 10} more</td></tr></tbody>`;

  /* mailbag */
  const names = D.names;
  const ids = Object.keys(D.letters).sort((a, b) => (D.letters[b].in.length - D.letters[a].in.length) || names[a].localeCompare(names[b]));
  const sel = $("who");
  sel.innerHTML = ids.map((k) => `<option value="${esc(k)}">${esc(names[k])} (in ${D.letters[k].in.length}, out ${D.letters[k].out.length})</option>`).join("");
  sel.value = "Spider-Man";
  function env(other, w, r) {
    return `<span class="env ${r ? "r" : "u"}" style="--c:${COL[w]}" title="${esc(LABEL[w])} · ${r ? "answered" : "unanswered"}">${esc(short(names[other]))}</span>`;
  }
  const order = (a, b) => locs.indexOf(a.w) - locs.indexOf(b.w) || (b.r - a.r);
  function mailbag() {
    const L = D.letters[sel.value];
    $("outN").textContent = L.out.length;
    $("inN").textContent = L.in.length;
    $("outbox").innerHTML = L.out.slice().sort(order).map((o) => env(o.to, o.w, o.r)).join("") || `<span class="muted">no letters sent</span>`;
    $("inbox").innerHTML = L.in.slice().sort(order).map((o) => env(o.from, o.w, o.r)).join("") || `<span class="muted">no letters received</span>`;
  }
  sel.addEventListener("change", mailbag);
  mailbag();
  $("spIn").textContent = D.letters["Spider-Man"].in.length;
  $("spOut").textContent = D.letters["Spider-Man"].out.length;

  drawWhere(); drawAnswered();
  GN.onResize(() => { drawWhere(); drawAnswered(); });
})();
