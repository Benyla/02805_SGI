/* Go Nuts shared helpers.
 *
 * GN.load(url)            fetch JSON (shows a friendly fallback box if it fails)
 * GN.bind(data, root)     fill every [data-v="a.b.c"] element from the JSON.
 *                         Optional attributes:
 *                           data-fmt="int|pct|pct1|f1|f2|f3|x|year|p|sign2|raw"
 *                           data-mul="100" multiply before formatting
 * GN.fmt(value, fmt)      the same formatter, for chart code
 * GN.get(obj, "a.b.c")    safe nested lookup
 * GN.tip()                one shared tooltip element: tip.show(evt, html), tip.hide()
 *
 * Every number in the prose of a post is bound this way, so nothing quoted on the
 * page is hand-typed: it all comes from the JSON that build.py writes.
 */
(function () {
  const GN = {};

  GN.get = function (obj, path) {
    return path.split(".").reduce((o, k) => (o == null ? undefined : o[k]), obj);
  };

  GN.fmt = function (v, fmt) {
    if (v == null || (typeof v === "number" && !isFinite(v))) return "–";
    switch (fmt) {
      case "int": return Math.round(v).toLocaleString("en-US");
      case "pct": return Math.round(v * 100) + "%";
      case "pct1": return (v * 100).toFixed(1) + "%";
      case "f1": return (+v).toFixed(1);
      case "f2": return (+v).toFixed(2);
      case "f3": return (+v).toFixed(3);
      case "x": return (+v).toFixed(1) + "×";
      case "year": return String(Math.round(v));
      case "sign2": return (v >= 0 ? "+" : "−") + Math.abs(v).toFixed(2);
      case "raw": return String(v);
      case "p": return v < 0.001 ? "< 0.001" : "≈ " + (+v).toFixed(v < 0.01 ? 3 : 2);
      default:
        if (typeof v === "number") {
          return Number.isInteger(v) ? v.toLocaleString("en-US") : v.toFixed(2);
        }
        return String(v);
    }
  };

  GN.bind = function (data, root) {
    (root || document).querySelectorAll("[data-v]").forEach((el) => {
      let v = GN.get(data, el.dataset.v);
      if (v === undefined) {
        el.classList.add("gn-missing");
        el.textContent = "?";
        console.warn("GN.bind: missing", el.dataset.v);
        return;
      }
      if (el.dataset.mul && typeof v === "number") v *= +el.dataset.mul;
      el.textContent = GN.fmt(v, el.dataset.fmt);
    });
  };

  GN.load = async function (url) {
    try {
      const r = await fetch(url);
      if (!r.ok) throw new Error(r.status + " " + r.statusText);
      return await r.json();
    } catch (e) {
      const box = document.createElement("div");
      box.className = "gn-fallback";
      box.innerHTML =
        "<strong>The data didn’t load.</strong> This page reads <code>" + url +
        "</code>. Browsers block that when a page is opened straight from disk. " +
        "Serve the folder instead: <code>python -m http.server</code> in <code>docs/</code>, " +
        "then open <code>http://localhost:8000/GoNuts/</code>.";
      document.body.prepend(box);
      throw e;
    }
  };

  GN.tip = function () {
    let el = document.querySelector(".gn-tip");
    if (!el) {
      el = document.createElement("div");
      el.className = "gn-tip";
      el.setAttribute("role", "tooltip");
      document.body.appendChild(el);
    }
    return {
      show(evt, html) {
        el.innerHTML = html;
        el.style.opacity = 1;
        const pad = 14, w = el.offsetWidth, h = el.offsetHeight;
        let x = evt.clientX + pad, y = evt.clientY + pad;
        if (x + w > window.innerWidth - 8) x = evt.clientX - w - pad;
        if (y + h > window.innerHeight - 8) y = evt.clientY - h - pad;
        el.style.transform = `translate(${Math.max(8, x)}px, ${Math.max(8, y)}px)`;
      },
      hide() { el.style.opacity = 0; },
    };
  };

  /* Responsive width for an svg container */
  GN.width = function (el, min) {
    return Math.max(min || 280, el.getBoundingClientRect().width);
  };

  /* Re-run a draw function on resize (debounced) */
  GN.onResize = function (fn) {
    let t;
    window.addEventListener("resize", () => { clearTimeout(t); t = setTimeout(fn, 150); });
  };

  window.GN = GN;
})();
