/* Render Go Nuts pages in headless Chrome and report problems.
 *
 *   NODE_PATH=<dir with puppeteer-core> node docs/GoNuts/tools/check_page.cjs posts/week5.html [more pages] [--out DIR]
 *
 * (npm install puppeteer-core somewhere outside the repo; it drives the Chrome you
 * already have.) For each page, at 1280px and at a 390px phone viewport:
 *   - console errors, page errors, failed requests
 *   - data-v numbers that never got filled, or are missing from the JSON
 *   - horizontal overflow at phone width, with the elements that stick out
 *   - full-page screenshots in --out (default: system temp)
 */
const http = require("http");
const fs = require("fs");
const path = require("path");
const os = require("os");
const puppeteer = require("puppeteer-core");

const DOCS = path.resolve(__dirname, "../..");
const args = process.argv.slice(2);
const outIdx = args.indexOf("--out");
const OUT = outIdx >= 0 ? args.splice(outIdx, 2)[1] : os.tmpdir();
const pages = args.length ? args : ["index.html"];
const CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json",
  ".png": "image/png", ".svg": "image/svg+xml", ".bin": "application/octet-stream", ".tsv": "text/plain" };

const server = http.createServer((req, res) => {
  const p = path.join(DOCS, decodeURIComponent(req.url.split("?")[0].split("#")[0]));
  fs.readFile(p.endsWith("/") ? p + "index.html" : p, (err, buf) => {
    if (err) { res.writeHead(404); res.end("not found"); return; }
    res.writeHead(200, { "Content-Type": TYPES[path.extname(p)] || "application/octet-stream" });
    res.end(buf);
  });
});

(async () => {
  const PORT = +(process.env.PORT || 8766);
  await new Promise((r) => server.listen(PORT, r));
  const browser = await puppeteer.launch({ executablePath: CHROME, headless: true, args: ["--no-sandbox"] });
  let bad = 0;
  for (const rel of pages) {
    const url = `http://localhost:${PORT}/GoNuts/${rel}`;
    for (const vp of [{ name: "desktop", width: 1280, height: 900 }, { name: "phone", width: 390, height: 844, isMobile: true, hasTouch: true, deviceScaleFactor: 1 }]) {
      const page = await browser.newPage();
      const problems = [];
      page.on("console", (m) => { if (m.type() === "error" || m.type() === "warning") problems.push(`console.${m.type()}: ${m.text()}`); });
      page.on("pageerror", (e) => problems.push(`pageerror: ${e.message}`));
      page.on("requestfailed", (r) => problems.push(`requestfailed: ${r.url()} ${r.failure() && r.failure().errorText}`));
      page.on("response", (r) => { if (r.status() >= 400) problems.push(`HTTP ${r.status()}: ${r.url()}`); });
      await page.setViewport(vp);
      await page.goto(url, { waitUntil: "networkidle0", timeout: 60000 });
      await new Promise((r) => setTimeout(r, 1500));
      const info = await page.evaluate(() => {
        const vw = document.documentElement.clientWidth;
        const unbound = [...document.querySelectorAll("[data-v]")].filter((e) => ["…", "?", ""].includes(e.textContent.trim())).map((e) => e.dataset.v);
        const wide = [...document.querySelectorAll("body *")]
          .filter((el) => { const r = el.getBoundingClientRect(); return r.width > 0 && r.right > vw + 1; })
          .filter((el) => !el.closest("[data-allow-scroll]") && getComputedStyle(el).position !== "fixed")
          .filter((el) => ![...el.children].some((c) => c.getBoundingClientRect().right > vw + 1))
          .slice(0, 10)
          .map((el) => `${el.tagName.toLowerCase()}${el.id ? "#" + el.id : ""}${typeof el.className === "string" && el.className ? "." + el.className.trim().split(/\s+/)[0] : ""} (right ${Math.round(el.getBoundingClientRect().right)}px)`);
        return { vw, sw: document.documentElement.scrollWidth, unbound, wide,
          dataV: document.querySelectorAll("[data-v]").length, svgs: document.querySelectorAll("svg").length,
          fallback: !!document.querySelector(".gn-fallback"), missing: [...document.querySelectorAll(".gn-missing")].map((e) => e.dataset.v) };
      });
      const shot = path.join(OUT, `${path.basename(rel, ".html")}.${vp.name}.png`);
      await page.screenshot({ path: shot, fullPage: true });
      const overflow = info.sw > info.vw + 1;
      const ok = !problems.length && !info.unbound.length && !info.missing.length && !info.fallback && !overflow;
      if (!ok) bad++;
      console.log(`\n${ok ? "OK  " : "FAIL"} ${rel} @ ${vp.name} (${vp.width}px)  data-v=${info.dataV} svg=${info.svgs}`);
      if (info.unbound.length) console.log("  unbound:", [...new Set(info.unbound)].join(", "));
      if (info.missing.length) console.log("  missing in JSON:", info.missing.join(", "));
      if (info.fallback) console.log("  data failed to load");
      if (overflow) console.log(`  horizontal overflow: page ${info.sw}px > viewport ${info.vw}px\n   `, info.wide.join("\n    "));
      problems.slice(0, 15).forEach((p) => console.log("  " + p));
      console.log("  screenshot:", shot);
      await page.close();
    }
  }
  await browser.close();
  server.close();
  process.exit(bad ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(2); });
