/* Boston's Morning Coffee Run: static dashboard (D71). Built from public_data/ only, by
   `python -m coffee export --steps site`. No external scripts, fonts or map tiles. Every value's
   tooltip and table view carry its metric ID, label, scenario and source dates; a missing value is
   drawn as missing, never as zero. Written by the automated process, not human-reviewed (D51). */
(function () {
  "use strict";
  const D = window.COFFEE_DATA;
  const T = {};  // restore the columns site.py packed (one value for a whole file)
  for (const [name, v] of Object.entries(D.tables)) T[name] = Array.isArray(v) ? v : v.rows.map((r) => Object.assign({}, v.const, r));
  const NS = "http://www.w3.org/2000/svg";
  const BRANDS = ["dunkin", "starbucks"];
  const NAME = { dunkin: "Dunkin'", starbucks: "Starbucks", both: "Both", neither: "Neither", unknown: "Unknown",
    other_coffee_first: "Other coffee-first" };
  const STRAT = { "1": "Residents only", "0.75": "Mostly residents", "0.5": "Even", "0.25": "Mostly jobs", "0": "Jobs only" };
  const WEIGHT = { pop: "2020 residents (observed)", pop_now: "Current residents (modeled)", jobs: "Jobs (observed)" };
  const VENUE = { primary_set: "Street entrances", secondary_set: "Street plus secondary" };
  const MAINJ = "likely administrative set aside";  // [D73] the main job reading
  const JOBS = [[MAINJ, "Main (D73)"], ["all blocks", "All blocks"], ["flagged blocks set aside", "All flagged set aside"]];
  const state = { brand: "dunkin", alpha: "0.5", jobs: MAINJ, minutes: 10, weight: "pop", venue: "primary_set",
    cweight: "pop", cvenue: "primary_set", pbrand: "dunkin", pjobs: MAINJ, ebrand: "dunkin", first: null,
    vbrand: "dunkin", vbase: "pop", flip: "none", focusCorr: null, pick: null };
  const renderers = [];
  let uid = 0;

  /* ---------- helpers ---------- */
  const bkey = (b) => String(b || "").toLowerCase().replace("'", "");
  const num = (v) => (v === null || v === undefined || v === "" || Number.isNaN(Number(v)) ? null : Number(v));
  const F = {
    int: (v) => (num(v) === null ? "n/a" : Math.round(num(v)).toLocaleString("en-US")),
    pct1: (v) => (num(v) === null ? "n/a" : (num(v) * 100).toFixed(1) + "%"),
    pct0: (v) => (num(v) === null ? "n/a" : Math.round(num(v) * 100) + "%"),
    f2: (v) => (num(v) === null ? "n/a" : num(v).toFixed(2)),
    f3: (v) => (num(v) === null ? "n/a" : num(v).toFixed(3)),
    usd: (v) => (num(v) === null ? "n/a" : "$" + (num(v) / 1e6).toFixed(2) + "M"),
    idx: (v) => (num(v) === null ? "n/a" : num(v).toFixed(1)),
    compact: (v) => {
      const x = num(v);
      if (x === null) return "n/a";
      const a = Math.abs(x);
      if (a >= 1e6) return (x / 1e6).toFixed(a >= 1e7 ? 0 : 1) + "M";
      if (a >= 1e4) return Math.round(x / 1e3) + "K";
      return Math.round(x).toLocaleString("en-US");
    },
  };
  const axisFmt = (max) => (max >= 1e4 ? (v) => (v === 0 ? "0" : Math.round(v / 1e3) + "K") : F.int);  // one style per axis
  function el(tag, attrs, ...kids) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k === "text") e.textContent = v;
      else if (k === "on") for (const [ev, fn] of Object.entries(v)) e.addEventListener(ev, fn);
      else e.setAttribute(k, v);
    }
    for (const c of kids.flat()) if (c !== null && c !== undefined) e.append(c instanceof Node ? c : document.createTextNode(String(c)));
    return e;
  }
  function sv(tag, attrs, ...kids) {
    const e = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k === "text") e.textContent = v;
      else if (k === "on") for (const [ev, fn] of Object.entries(v)) e.addEventListener(ev, fn);
      else e.setAttribute(k, v);
    }
    for (const c of kids.flat()) if (c) e.append(c);
    return e;
  }
  const color = (k) => `var(--${k === "other_coffee_first" ? "neither" : k})`;
  function scale(d0, d1, r0, r1) {
    const f = (v) => r0 + ((v - d0) / (d1 - d0 || 1)) * (r1 - r0);
    f.inv = (p) => d0 + ((p - r0) / (r1 - r0 || 1)) * (d1 - d0);
    return f;
  }
  function niceMax(v) {
    if (!(v > 0)) return 1;
    const p = Math.pow(10, Math.floor(Math.log10(v)));
    for (const m of [1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10]) if (m * p >= v) return m * p;
    return 10 * p;
  }
  function ticks(max, n) {
    const step = niceMax(max / n);
    const out = [];
    for (let t = 0; t <= max + 1e-9; t += step) out.push(+t.toFixed(10));
    return out;
  }
  function textWidth(s, size) { return String(s).length * size * 0.56; }
  const metric = (id) => D.headline.find((m) => m.metric_id === id) || null;
  function mtext(id, fmt) {
    const m = metric(id);
    const span = el("span", { class: "mref", tabindex: "0", text: m ? F[fmt](m.value) : "n/a" });
    if (m) bindTip(span, () => ({ rows: [{ v: F[fmt](m.value), k: m.unit || "" }], meta: metaOf(m) }));
    return span;
  }
  function metaOf(r, extra) {
    if (!r) return [];
    const out = [];
    out.push(["metric", r.metric_id || "n/a"]);
    if (extra) for (const e of extra) out.push(e);
    out.push(["numerator", r.numerator !== undefined && num(r.numerator) !== null ? F.int(r.numerator) : "n/a"]);
    out.push(["denominator", r.denominator !== undefined && num(r.denominator) !== null ? F.int(r.denominator) : "n/a"]);
    out.push(["label", r.label || "n/a"]);
    out.push(["scenario", r.scenario || "n/a"]);
    out.push(["sources", r.source_dates || "n/a"]);
    return out;
  }

  /* ---------- tooltip ---------- */
  const tip = document.getElementById("tip");
  function key(c, shape) {
    const s = sv("svg", { width: 14, height: 10, "aria-hidden": "true" });
    if (shape === "line") s.append(sv("line", { x1: 0, y1: 5, x2: 14, y2: 5, stroke: c, "stroke-width": 2.5 }));
    else s.append(sv("rect", { x: 2, y: 1, width: 10, height: 8, rx: 2, fill: c }));
    return s;
  }
  function showTip(x, y, content) {
    tip.replaceChildren();
    if (content.title) tip.append(el("div", { class: "k", text: content.title, style: "font-weight:600;margin-bottom:4px" }));
    for (const r of content.rows || []) {
      const row = el("div", { class: "row" });
      if (r.c) row.append(key(r.c, r.shape));
      row.append(el("span", { class: "v", text: r.v }), el("span", { class: "k", text: r.k || "" }));
      tip.append(row);
    }
    if (content.meta && content.meta.length) {
      const m = el("div", { class: "meta" });
      for (const [k, v] of content.meta) m.append(el("div", { text: `${k}: ${v}` }));
      tip.append(m);
    }
    tip.style.display = "block";
    const w = tip.offsetWidth, h = tip.offsetHeight;
    let left = x + 14, top = y + 14;
    if (left + w > window.innerWidth - 8) left = x - w - 14;
    if (top + h > window.innerHeight - 8) top = y - h - 14;
    tip.style.left = Math.max(8, left) + "px";
    tip.style.top = Math.max(8, top) + "px";
  }
  const hideTip = () => { tip.style.display = "none"; };
  function bindTip(node, fn) {
    node.addEventListener("pointermove", (e) => showTip(e.clientX, e.clientY, fn(e)));
    node.addEventListener("pointerleave", hideTip);
    node.addEventListener("focus", () => { const b = node.getBoundingClientRect(); showTip(b.right, b.top, fn(null)); });
    node.addEventListener("blur", hideTip);
  }

  /* ---------- figure container with table view ---------- */
  function figure(grid, span, title, sub, draw, table, caption) {
    const id = "fig" + ++uid;
    const btn = el("button", { class: "tablebtn", type: "button", "aria-pressed": "false", "aria-controls": id + "t", text: "Table view" });
    const head = el("header", {}, el("div", {}, el("h3", { text: title }), sub ? el("p", { class: "sub", text: sub }) : null), btn);
    const chart = el("div", { class: "chart", id: id + "c" });
    const tw = el("div", { class: "tablewrap", id: id + "t", hidden: "hidden" });
    const slug = title.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
    const fig = el("figure", { class: `card span-${span}`, "data-shot": slug }, head, chart, tw, caption ? el("figcaption", { text: caption }) : null);
    grid.append(fig);
    let showTable = false;
    btn.addEventListener("click", () => {
      showTable = !showTable;
      btn.setAttribute("aria-pressed", String(showTable));
      btn.textContent = showTable ? "Chart view" : "Table view";
      chart.hidden = showTable; tw.hidden = !showTable;
      if (showTable) renderTable();
    });
    function renderTable() {
      if (!table) return;
      const t = table();
      const tb = el("table", { class: "data" });
      tb.append(el("thead", {}, el("tr", {}, t.cols.map((c) => el("th", { scope: "col", text: c.h })))));
      const body = el("tbody");
      for (const r of t.rows) body.append(el("tr", {}, t.cols.map((c) => el("td", { class: c.num ? "num" : null, text: c.f ? c.f(r) : (r[c.k] === null || r[c.k] === undefined ? "n/a" : String(r[c.k])) }))));
      tb.append(body);
      tw.replaceChildren(tb);
    }
    function render() {
      const w = Math.max(280, chart.clientWidth || fig.clientWidth - 36);
      chart.replaceChildren();
      draw(chart, w);
      if (showTable) renderTable();
    }
    renderers.push(render);
    return { render, chart };
  }

  /* ---------- controls ---------- */
  function seg(host, label, opts, get, set) {
    const g = el("div", { class: "seg", role: "group", "aria-label": label });
    for (const [v, t] of opts) {
      const b = el("button", { type: "button", "aria-pressed": String(String(get()) === String(v)), text: t });
      b.addEventListener("click", () => {
        set(v);
        for (const x of g.children) x.setAttribute("aria-pressed", "false");
        b.setAttribute("aria-pressed", "true");
        redraw();
      });
      g.append(b);
    }
    host.append(el("label", {}, label, g));
    return g;
  }
  function select(host, label, opts, get, set) {
    const s = el("select", { "aria-label": label });
    for (const [v, t] of opts) s.append(el("option", { value: v, text: t, selected: String(get()) === String(v) ? "selected" : null }));
    s.addEventListener("change", () => { set(s.value); redraw(); });
    host.append(el("label", {}, label, s));
    return s;
  }
  function redraw() { for (const r of renderers) r(); }
  function legend(host, items) {
    const lg = el("div", { class: "legend" });
    for (const it of items) {
      const s = sv("svg", { viewBox: "0 0 14 14", "aria-hidden": "true" });
      if (it.shape === "line") s.append(sv("line", { x1: 1, y1: 7, x2: 13, y2: 7, stroke: it.c, "stroke-width": 2.5 }));
      else if (it.shape === "circle") s.append(sv("circle", { cx: 7, cy: 7, r: 5, fill: it.hollow ? "none" : it.c, stroke: it.c, "stroke-width": it.hollow ? 2 : 0 }));
      else if (it.shape === "square") s.append(sv("rect", { x: 2, y: 2, width: 10, height: 10, fill: it.hollow ? "none" : it.c, stroke: it.c, "stroke-width": it.hollow ? 2 : 0 }));
      else if (it.shape === "dash") s.append(sv("line", { x1: 0, y1: 7, x2: 14, y2: 7, class: "refline" }));
      else {
        s.append(sv("rect", { x: 1, y: 2, width: 12, height: 10, rx: 2, fill: it.c, stroke: it.outline ? "var(--axis)" : "none" }));
        if (it.pattern) s.append(sv("path", { d: "M1 12 L11 2 M5 12 L13 4 M1 7 L6 2", stroke: "var(--hatch)", "stroke-width": 1.2 }));
      }
      lg.append(el("span", {}, s, it.t));
    }
    host.append(lg);
  }
  function brandShape(b, x, y, r, opts) {
    const o = opts || {};
    const fill = o.hollow ? "var(--surface-1)" : color(b);
    const common = { fill, stroke: o.hollow ? color(b) : "var(--surface-1)", "stroke-width": 2 };
    if (b === "starbucks") return sv("rect", { x: x - r, y: y - r, width: 2 * r, height: 2 * r, ...common });
    return sv("circle", { cx: x, cy: y, r, ...common });
  }
  function defs(svg) {
    const id = "p" + ++uid;
    const d = sv("defs");
    const p = sv("pattern", { id: id + "b", width: 6, height: 6, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" });
    p.append(sv("rect", { width: 6, height: 6, fill: "var(--both)" }), sv("line", { x1: 0, y1: 0, x2: 0, y2: 6, stroke: "var(--hatch)", "stroke-width": 2 }));
    const u = sv("pattern", { id: id + "u", width: 6, height: 6, patternUnits: "userSpaceOnUse", patternTransform: "rotate(135)" });
    u.append(sv("rect", { width: 6, height: 6, fill: "var(--unknown)" }), sv("line", { x1: 0, y1: 0, x2: 0, y2: 6, stroke: "var(--hatch)", "stroke-width": 1.5 }));
    d.append(p, u);
    svg.append(d);
    return { both: `url(#${id}b)`, unknown: `url(#${id}u)` };
  }
  function barPath(x0, x1, y, h) {  // horizontal bar, square at x0 (baseline), 4px round at the data end
    const r = Math.min(4, Math.abs(x1 - x0) / 2, h / 2);
    if (x1 >= x0) return `M${x0},${y}H${x1 - r}Q${x1},${y} ${x1},${y + r}V${y + h - r}Q${x1},${y + h} ${x1 - r},${y + h}H${x0}Z`;
    return `M${x0},${y}H${x1 + r}Q${x1},${y} ${x1},${y + r}V${y + h - r}Q${x1},${y + h} ${x1 + r},${y + h}H${x0}Z`;
  }
  function xAxis(svg, x, y0, y1, tickVals, fmt, label) {
    for (const t of tickVals) {
      svg.append(sv("line", { class: "gridline", x1: x(t), x2: x(t), y1: y0, y2: y1 }));
      svg.append(sv("text", { class: "lbl", x: x(t), y: y1 + 16, "text-anchor": "middle", text: fmt(t) }));
    }
    if (label) svg.append(sv("text", { class: "lbl", x: x(tickVals[tickVals.length - 1]), y: y1 + 32, "text-anchor": "end", text: label }));
  }
  function yAxis(svg, y, x0, x1, tickVals, fmt) {
    for (const t of tickVals) {
      svg.append(sv("line", { class: "gridline", x1: x0, x2: x1, y1: y(t), y2: y(t) }));
      svg.append(sv("text", { class: "lbl", x: x0 - 6, y: y(t) + 4, "text-anchor": "end", text: fmt(t) }));
    }
  }

  function endLabels(svg, items, gapMin) {  // [{x, y, text}] at line ends; spread apart, with leader lines when moved
    const g = gapMin || 15;
    const s = items.slice().sort((p, q) => p.y - q.y);
    s.forEach((it, i) => { it.ly = i && it.y - s[i - 1].ly < g ? s[i - 1].ly + g : it.y; });
    for (const it of s) {
      const ly = it.ly;
      if (Math.abs(ly - it.y) > 2) svg.append(sv("line", { x1: it.x + 2, y1: it.y, x2: it.x + 10, y2: ly, stroke: "var(--axis)", "stroke-width": 1 }));
      svg.append(sv("text", { class: "lbl", x: it.x + 12, y: ly + 4, text: it.text }));
    }
  }

  /* ---------- data shortcuts ---------- */
  const rowsOf = (name) => T[name] || [];
  const cards = () => rowsOf("decision_corridors").filter((r) => bkey(r.brand) === state.brand);
  const strat = () => rowsOf("strategy_robust");
  const modelStatus = () => rowsOf("model_status");

  /* ---------- chapter 1: decision ---------- */
  function chapterDecision() {
    const g = document.getElementById("g-decision");
    const f = document.getElementById("f-decision");
    const lede = document.getElementById("decision-lede");
    lede.append("No corridor holds up across the tested settings for either brand: robust corridors ",
      mtext("opt_robust_dunkin", "int"), " for Dunkin' and ", mtext("opt_robust_starbucks", "int"),
      " for Starbucks (robust needs the top three in 63 of 90 runs under each resident baseline; the best reach ",
      mtext("opt_best_runs_2020_dunkin", "int"), " and ", mtext("opt_best_runs_2020_starbucks", "int"),
      "). Under the main job reading (D73: the job blocks whose floor area cannot hold their jobs set aside) the best reach ",
      mtext("d73_d27_best_2020_dunkin", "int"), " and ", mtext("d73_d27_best_2020_starbucks", "int"),
      ". Main picks: Warren Avenue for Dunkin', Camden Street for Starbucks; both are on zoning hold.");
    seg(f, "Brand", [["dunkin", "Dunkin'"], ["starbucks", "Starbucks"]], () => state.brand, (v) => { state.brand = v; state.focusCorr = null; });
    select(f, "Strategy (post hoc, D69)", ["1", "0.75", "0.5", "0.25", "0"].map((k) => [k, `${STRAT[k]} (alpha ${k})`]), () => state.alpha, (v) => { state.alpha = v; });
    seg(f, "Job blocks", JOBS, () => state.jobs, (v) => { state.jobs = v; });

    // tiles
    const tilesFig = el("figure", { class: "card span-12", "data-shot": "tiles" });
    const tiles = el("div", { class: "tiles" });
    function tile(label, id, fmt, note) {
      const m = metric(id);
      const v = el("div", { class: "value", tabindex: "0", text: m ? F[fmt](m.value) : "n/a" });
      if (m) bindTip(v, () => ({ rows: [{ v: F[fmt](m.value), k: m.unit || "" }], meta: metaOf(m) }));
      tiles.append(el("div", { class: "tile" }, el("div", { class: "label", text: label }), v, note ? el("div", { class: "note", text: note }) : null));
    }
    tile("Robust corridors, Dunkin' (D27)", "opt_robust_dunkin", "int", "top three in 63 of 90 runs, both baselines");
    tile("Robust corridors, Starbucks (D27)", "opt_robust_starbucks", "int", "top three in 63 of 90 runs, both baselines");
    tile("Corridor-strategy pairs robust, Dunkin'", "strategy_robust_pairs_dunkin", "int", "post hoc: 13 of 18 runs within one weighting (D69)");
    tile("Corridor-strategy pairs robust, Starbucks", "strategy_robust_pairs_starbucks", "int", "post hoc: 13 of 18 runs within one weighting (D69)");
    tile("Same, main reading (D73)", "strategy_robust_pairs_d73_total", "int", "both brands; likely administrative job blocks set aside");
    tile("Job blocks flagged", "job_blocks_flagged", "int", "hold ≥ half of a catchment's jobs and ≥ 1,000 jobs");
    tile("Likely administrative geocoding (D73)", "d73_blocks_admin", "int", "over 10 jobs per 1,000 sq ft of non-residential floor area");
    tilesFig.append(el("header", {}, el("h3", { text: "The decision in seven numbers" })), tiles);
    g.append(tilesFig);

    // map
    figure(g, 7, "Candidate frontage points", "All candidates (small, muted); the base-setting pick and the corridors closest to the bar in the brand's color and shape", (host, w) => {
      const geo = D.geo;
      const cand = rowsOf("candidates").filter((r) => bkey(r.brand) === state.brand);
      let lon0 = Infinity, lon1 = -Infinity, lat0 = Infinity, lat1 = -Infinity;
      for (const ft of geo.features) for (const ring of rings(ft.geometry)) for (const [lo, la] of ring) {
        lon0 = Math.min(lon0, lo); lon1 = Math.max(lon1, lo); lat0 = Math.min(lat0, la); lat1 = Math.max(lat1, la);
      }
      const k = Math.cos((((lat0 + lat1) / 2) * Math.PI) / 180);
      const h = Math.round((w * (lat1 - lat0)) / ((lon1 - lon0) * k));
      const x = scale(lon0, lon1, 4, w - 4), y = scale(lat0, lat1, h - 4, 4);
      const svg = sv("svg", { width: w, height: h, viewBox: `0 0 ${w} ${h}`, role: "img", "aria-label": "Map of candidate points over Boston neighborhoods" });
      for (const ft of geo.features) {
        let d = "";
        for (const ring of rings(ft.geometry)) d += "M" + ring.map(([lo, la]) => `${x(lo).toFixed(1)},${y(la).toFixed(1)}`).join("L") + "Z";
        const p = sv("path", { d, fill: "var(--land)", stroke: "var(--land-stroke)", "stroke-width": 1 });
        svg.append(p);
      }
      const hl = new Set(cards().map((c) => c.corridor_id));
      const pickIds = new Set(cards().filter((c) => c.main_reading === true || String(c.role).startsWith("base-setting")).map((c) => c.candidate_id));
      const pts = [];
      for (const r of cand) {
        if (num(r.lon) === null) continue;
        const px = x(r.lon), py = y(r.lat);
        pts.push({ r, px, py });
        if (!hl.has(r.corridor_id)) svg.append(sv("circle", { cx: px, cy: py, r: 1.6, fill: "var(--neither)", opacity: 0.55 }));
      }
      for (const p of pts) if (hl.has(p.r.corridor_id)) svg.append(brandShape(state.brand, p.px, p.py, pickIds.has(p.r.candidate_id) ? 7 : 4.5));
      // label one point per highlighted corridor; a label that would overlap another is left to the tooltip
      const done = new Set(), boxes = [];
      const hits = (b) => boxes.some((o) => b.x0 < o.x1 && b.x1 > o.x0 && b.y0 < o.y1 && b.y1 > o.y0);
      let skipped = 0;
      for (const p of pts) {
        if (!hl.has(p.r.corridor_id) || done.has(p.r.corridor_id)) continue;
        done.add(p.r.corridor_id);
        const tw = textWidth(p.r.corridor_id, 12), placed = [[9, -8, "start"], [9, 16, "start"], [-9, -8, "end"], [-9, 16, "end"]].find(([dx, dy, an]) => {
          const x0 = an === "start" ? p.px + dx : p.px + dx - tw;
          const b = { x0, x1: x0 + tw, y0: p.py + dy - 12, y1: p.py + dy + 3 };
          if (b.x0 < 0 || b.x1 > w || hits(b)) return false;
          boxes.push(b);
          return true;
        });
        if (!placed) { skipped++; continue; }
        svg.append(sv("text", { class: "lbl-strong", x: p.px + placed[0], y: p.py + placed[1], "text-anchor": placed[2], text: p.r.corridor_id }));
      }
      if (skipped) svg.append(sv("text", { class: "lbl", x: 6, y: h - 8, text: `${skipped} overlapping label${skipped > 1 ? "s" : ""} left to the tooltip and table view` }));
      const hit = sv("rect", { x: 0, y: 0, width: w, height: h, fill: "transparent", tabindex: "0", "aria-label": "Hover for the nearest candidate" });
      bindTip(hit, (e) => {
        if (!e) return { rows: [{ v: String(cand.length), k: "candidates for " + NAME[state.brand] }] };
        const b = svg.getBoundingClientRect();
        const mx = e.clientX - b.left, my = e.clientY - b.top;
        let best = null, bd = 1e9;
        for (const p of pts) { const dd = (p.px - mx) ** 2 + (p.py - my) ** 2; if (dd < bd) { bd = dd; best = p; } }
        if (!best || bd > 900) return { rows: [{ v: "", k: "move closer to a point" }] };
        const r = best.r;
        return { title: `${r.corridor_id} · ${r.candidate_id}`, rows: [
          { v: F.f3(r.score_a50), k: "access score, alpha 0.5 (modeled)" },
          { v: F.int(r.new_residents), k: "new residents within 10 min (modeled)" },
          { v: F.int(r.new_jobs), k: "new jobs within 10 min (modeled)" },
          { v: r.corridor_type || "n/a", k: "corridor type" }], meta: metaOf(r) };
      });
      svg.append(hit);
      host.append(svg);
      legend(host, [{ c: "var(--neither)", t: "Other candidates", shape: "circle" },
        { c: color(state.brand), t: `${NAME[state.brand]} highlighted corridors`, shape: state.brand === "starbucks" ? "square" : "circle" }]);
    }, () => ({ cols: [{ h: "Corridor", k: "corridor_id" }, { h: "Candidate", k: "candidate_id" }, { h: "Score (alpha 0.5)", num: true, f: (r) => F.f3(r.score_a50) },
      { h: "New residents", num: true, f: (r) => F.int(r.new_residents) }, { h: "New jobs", num: true, f: (r) => F.int(r.new_jobs) }],
      rows: rowsOf("candidates").filter((r) => bkey(r.brand) === state.brand && new Set(cards().map((c) => c.corridor_id)).has(r.corridor_id)) }),
      "Neighborhood outlines: Analyze Boston (S09), simplified. No basemap tiles.");

    // robustness dot plot (D27)
    figure(g, 5, "Top-three runs against the robust bar (D27)", "Corridors with the most top-three runs, of 90 per resident baseline", (host, w) => {
      const rows = rowsOf("robust_counts").filter((r) => bkey(r.brand) === state.brand)
        .sort((a, b) => (b.runs_2020 + b.runs_modeled) - (a.runs_2020 + a.runs_modeled)).slice(0, 10);
      const left = Math.min(220, w * 0.45), rh = 26, top = 26, h = top + rows.length * rh + 40;
      const x = scale(0, 90, left, w - 16);
      const svg = sv("svg", { width: w, height: h, role: "img", "aria-label": "Dot plot of top-three runs per corridor" });
      xAxis(svg, x, top, top + rows.length * rh, [0, 30, 60, 90], (t) => String(t), "runs of 90");
      svg.append(sv("line", { class: "refline", x1: x(63), x2: x(63), y1: top - 6, y2: top + rows.length * rh }));
      svg.append(sv("text", { class: "lbl", x: x(63), y: top - 10, "text-anchor": "middle", text: "robust bar 63" }));
      rows.forEach((r, i) => {
        const cy = top + i * rh + rh / 2;
        const name = r.corridor_id.length > 30 ? r.corridor_id.slice(0, 29) + "…" : r.corridor_id;
        const t = sv("text", { class: state.focusCorr === r.corridor_id ? "lbl-strong" : "lbl", x: left - 8, y: cy + 4, "text-anchor": "end", text: name });
        svg.append(t);
        svg.append(sv("line", { class: "gridline", x1: x(Math.min(r.runs_2020, r.runs_modeled)), x2: x(Math.max(r.runs_2020, r.runs_modeled)), y1: cy, y2: cy, style: "stroke:var(--axis);stroke-width:2" }));
        const g2 = brandShape(state.brand, x(r.runs_modeled), cy, 6, { hollow: true });  // ring first: equal counts read as ring plus dot
        const g1 = brandShape(state.brand, x(r.runs_2020), cy, 4);
        const hitr = sv("rect", { x: 0, y: cy - rh / 2, width: w, height: rh, fill: "transparent", tabindex: "0", style: "cursor:pointer" });
        bindTip(hitr, () => ({ title: r.corridor_id, rows: [{ v: String(r.runs_2020), k: "runs in the top three, 2020 residents" },
          { v: String(r.runs_modeled), k: "runs, modeled current residents" }, { v: r.robust_label, k: "D27 label" }], meta: metaOf(r) }));
        hitr.addEventListener("click", () => { state.focusCorr = state.focusCorr === r.corridor_id ? null : r.corridor_id; redraw(); });
        svg.append(g2, g1, hitr);
      });
      host.append(svg);
      legend(host, [{ c: color(state.brand), t: "2020 residents (observed)", shape: state.brand === "starbucks" ? "square" : "circle" },
        { c: color(state.brand), t: "Current residents (modeled)", shape: state.brand === "starbucks" ? "square" : "circle", hollow: true },
        { t: "Robust bar", shape: "dash" }]);
    }, () => ({ cols: [{ h: "Corridor", k: "corridor_id" }, { h: "Runs, 2020", k: "runs_2020", num: true }, { h: "Runs, modeled", k: "runs_modeled", num: true }, { h: "Label", k: "robust_label" }],
      rows: rowsOf("robust_counts").filter((r) => bkey(r.brand) === state.brand).sort((a, b) => (b.runs_2020 + b.runs_modeled) - (a.runs_2020 + a.runs_modeled)) }),
      "Click a corridor to highlight its evidence card below.");

    // per strategy (D69)
    figure(g, 12, "Choose a strategy, then see what holds (post hoc, D69)",
      "For each residents/jobs weighting, the leading corridors' top-three runs out of that weighting's 18; robust needs 13 under both resident baselines", (host, w) => {
        const jtxt = { "all blocks": "all blocks counted (sensitivity).", "flagged blocks set aside": "every flagged block set aside (sensitivity).",
          [MAINJ]: "main reading (D73): only blocks whose floor area makes the density implausible are set aside." };
        host.append(el("p", { class: "posthoc", text: "Post hoc: asked for after the D27 result was seen. D27's bar applies under every reading and this never fills a shortlist slot. Job blocks: " + jtxt[state.jobs] }));
        const rows = [];
        for (const a of ["1", "0.75", "0.5", "0.25", "0"]) {
          const s = strat().filter((r) => bkey(r.brand) === state.brand && String(r.alpha) === a && r.jobs === state.jobs)
            .sort((p, q) => (q.runs_2020 + q.runs_modeled) - (p.runs_2020 + p.runs_modeled) || String(p.corridor_id).localeCompare(q.corridor_id)).slice(0, 3);
          s.forEach((r, i) => rows.push({ ...r, a, first: i === 0 }));
        }
        const left = Math.min(380, w * 0.5), rh = 22, top = 22;
        const h = top + rows.length * rh + 5 * 6 + 40;
        const x = scale(0, 18, left, w - 70);
        const svg = sv("svg", { width: w, height: h, role: "img", "aria-label": "Per-strategy robustness" });
        const yEnd = top + rows.length * rh + 5 * 6;
        xAxis(svg, x, top, yEnd, [0, 6, 12, 18], (t) => String(t), "runs of 18");
        svg.append(sv("line", { class: "refline", x1: x(13), x2: x(13), y1: top - 6, y2: yEnd }));
        svg.append(sv("text", { class: "lbl", x: x(13), y: top - 10, "text-anchor": "middle", text: "bar 13 of 18" }));
        let yy = top, last = null;
        for (const r of rows) {
          if (r.a !== last) { if (last !== null) yy += 6; last = r.a; }
          const cy = yy + rh / 2;
          const sel = r.a === state.alpha;
          if (r.first) svg.append(sv("text", { class: sel ? "lbl-strong" : "lbl", x: 0, y: cy + 4, text: `${STRAT[r.a]} (${r.a})` }));
          svg.append(sv("text", { class: sel ? "lbl-strong" : "lbl", x: left - 8, y: cy + 4, "text-anchor": "end", text: r.corridor_id.length > 30 ? r.corridor_id.slice(0, 29) + "…" : r.corridor_id }));
          svg.append(sv("line", { x1: x(Math.min(r.runs_2020, r.runs_modeled)), x2: x(Math.max(r.runs_2020, r.runs_modeled)), y1: cy, y2: cy, stroke: "var(--axis)", "stroke-width": 2 }));
          svg.append(brandShape(state.brand, x(r.runs_modeled), cy, sel ? 6.5 : 5.5, { hollow: true }), brandShape(state.brand, x(r.runs_2020), cy, sel ? 4.5 : 4));
          svg.append(sv("text", { class: r.robust_label === "robust" ? "lbl-strong" : "lbl", x: w - 64, y: cy + 4, text: r.robust_label === "robust" ? "robust" : r.robust_label === "baseline-sensitive" ? "one baseline" : "" }));
          const hitr = sv("rect", { x: 0, y: yy, width: w, height: rh, fill: "transparent", tabindex: "0" });
          bindTip(hitr, () => ({ title: `${r.corridor_id} · ${STRAT[r.a]} (alpha ${r.a})`, rows: [{ v: String(r.runs_2020), k: "of 18 runs, 2020 residents" },
            { v: String(r.runs_modeled), k: "of 18 runs, modeled residents" }, { v: r.robust_label, k: "label (post hoc, per strategy)" }],
            meta: metaOf(r, [["job blocks", r.jobs]]) }));
          svg.append(hitr);
          yy += rh;
        }
        host.append(svg);
        legend(host, [{ c: color(state.brand), t: "2020 residents", shape: state.brand === "starbucks" ? "square" : "circle" },
          { c: color(state.brand), t: "Modeled current residents", shape: state.brand === "starbucks" ? "square" : "circle", hollow: true }, { t: "Bar (13 of 18)", shape: "dash" }]);
      }, () => ({ cols: [{ h: "Strategy", f: (r) => `${STRAT[String(r.alpha)]} (${r.alpha})` }, { h: "Corridor", k: "corridor_id" }, { h: "Runs, 2020", k: "runs_2020", num: true },
        { h: "Runs, modeled", k: "runs_modeled", num: true }, { h: "Label", k: "robust_label" }, { h: "Job blocks", k: "jobs" }],
        rows: strat().filter((r) => bkey(r.brand) === state.brand && r.jobs === state.jobs).sort((p, q) => q.alpha - p.alpha || (q.runs_2020 + q.runs_modeled) - (p.runs_2020 + p.runs_modeled)) }));

    // evidence cards
    const cf = el("figure", { class: "card span-12", "data-shot": "evidence" });
    const ch = el("div", { class: "cards" });
    cf.append(el("header", {}, el("div", {}, el("h3", { text: "Evidence cards" }), el("p", { class: "sub", text: "Base-setting pick, the corridors closest to the bar (not robust) and the rejected alternative. Survival and suitability show their model status (D70)." }))), ch);
    g.append(cf);
    renderers.push(() => {
      ch.replaceChildren();
      for (const c of cards()) {
        const usd = String(c.sales_unit || "").startsWith("USD");
        const sf = usd ? F.usd : F.idx;
        const dl = el("dl");
        const add = (k, v) => dl.append(el("dt", { text: k }), el("dd", { text: v }));
        add("New residents, 10 min", F.int(c.new_residents_10min_modeled) + " (modeled)");
        add("New jobs, 10 min", F.int(c.new_jobs_10min_modeled) + " (modeled)");
        add("Near neither chain", F.int(c.neither_residents_modeled));
        add("Projected net sales, main (D73)", num(c.net_sales_p50_d73) === null ? "n/a (not in the Monte Carlo)" :
          `${sf(c.net_sales_p10_d73)} – ${sf(c.net_sales_p50_d73)} – ${sf(c.net_sales_p90_d73)} (P10–P50–P90${usd ? ", USD a year" : ", index"})`);
        add("Same, all blocks", num(c.net_sales_p50_projected) === null ? "n/a (not in the Monte Carlo)" :
          `${sf(c.net_sales_p10_projected)} – ${sf(c.net_sales_p50_projected)} – ${sf(c.net_sales_p90_projected)}`);
        add("5-year survival", F.f2(c.survival_5y_modeled) + ` (${c.survival_status || "modeled"})`);
        add("Suitability percentile", F.int(c.suitability_pct_modeled) + ` (${c.suitability_status || "modeled"})`);
        add("Top-three runs", num(c.runs_2020) === null ? "n/a" : `${c.runs_2020} and ${c.runs_modeled} of 90`);
        add("Zoning (desk check)", c.field_zoning || "n/a");
        add("Barriers", c.field_barriers || "n/a");
        add("Nearby cafés", c.field_nearby_cafes || "n/a");
        add("Availability", c.field_availability || "n/a");
        const dim = state.focusCorr && state.focusCorr !== c.corridor_id;
        const head = el("h4", {}, el("span", { text: c.corridor_id }), c.main_reading === true ? el("span", { class: "pill", text: "main pick (D73)" }) : null,
          el("span", { class: "pill", text: c.robust_label || "rejected" }));
        const card = el("article", { class: "ecard" + (dim ? " dim" : ""), tabindex: "0" }, head, el("div", { class: "sub", text: `${c.role} · ${c.candidate_id} · ${c.corridor_type || ""}` }), dl);
        bindTip(card, () => ({ title: c.corridor_id, rows: [{ v: c.role, k: "" }], meta: metaOf(c) }));
        ch.append(card);
      }
    });
  }
  function rings(geom) {
    if (!geom) return [];
    if (geom.type === "Polygon") return geom.coordinates;
    if (geom.type === "MultiPolygon") return geom.coordinates.flat();
    return [];
  }

  /* ---------- chapter 2: compare ---------- */
  function chapterCompare() {
    const g = document.getElementById("g-compare");
    const f = document.getElementById("f-compare");
    seg(f, "Walk", [[5, "5 min"], [10, "10 min"], [15, "15 min"]], () => state.minutes, (v) => { state.minutes = v; });
    seg(f, "Weight", [["pop", "2020 residents"], ["pop_now", "Current (modeled)"], ["jobs", "Jobs"]], () => state.weight, (v) => { state.weight = v; });
    seg(f, "Venues (curves)", [["primary_set", "Street"], ["secondary_set", "Street + secondary"]], () => state.venue, (v) => { state.venue = v; });

    figure(g, 5, "From license to door: which outlets count?", "Outlets left after each step (observed)", (host, w) => {
      const rows = rowsOf("outlet_waterfall");
      const left = Math.min(240, w * 0.5), bh = 10, gap = 2, rh = 2 * bh + gap + 22, top = 4;
      const max = niceMax(Math.max(...rows.map((r) => Math.max(num(r.dunkin) || 0, num(r.starbucks) || 0))));
      const x = scale(0, max, left, w - 40);
      const h = top + rows.length * rh + 30;
      const svg = sv("svg", { width: w, height: h, role: "img", "aria-label": "Outlet waterfall" });
      xAxis(svg, x, top, top + rows.length * rh, ticks(max, 3), F.int);
      rows.forEach((r, i) => {
        const y0 = top + i * rh + 4;
        const words = String(r.step).split(" "); let line = "", ly = y0 + 9, lines = [];
        for (const wd of words) { if (textWidth(line + " " + wd, 12) > left - 12) { lines.push(line); line = wd; } else line = line ? line + " " + wd : wd; }
        lines.push(line);
        lines.slice(0, 3).forEach((ln, j) => svg.append(sv("text", { class: "lbl", x: left - 8, y: ly + j * 13, "text-anchor": "end", text: ln })));
        BRANDS.forEach((b, j) => {
          const v = num(r[b]);
          const yb = y0 + j * (bh + gap);
          if (v === null) { svg.append(sv("text", { class: "lbl", x: left + 4, y: yb + 9, text: "no data" })); return; }
          const p = sv("path", { d: barPath(x(0), x(v), yb, bh), fill: color(b), class: "mark-hover", tabindex: "0" });
          bindTip(p, () => ({ title: r.step, rows: [{ v: F.int(v), k: `${NAME[b]} outlets`, c: color(b) }], meta: metaOf(r) }));
          svg.append(p, sv("text", { class: "lbl", x: x(v) + 5, y: yb + 9, text: F.int(v) }));
        });
      });
      host.append(svg);
      legend(host, BRANDS.map((b) => ({ c: color(b), t: NAME[b] })));
    }, () => ({ cols: [{ h: "Step", k: "step" }, { h: "Dunkin'", k: "dunkin", num: true }, { h: "Starbucks", k: "starbucks", num: true }, { h: "Label", k: "label" }], rows: rowsOf("outlet_waterfall") }),
    "Steps from license hits to qualified street entrances. A completeness bar per step is not drawn: no completeness measure was exported.");

    const groups = [["dunkin_only", "dunkin"], ["both", "both"], ["starbucks_only", "starbucks"], ["neither", "neither"], ["unknown", "unknown"]];
    const accRows = () => rowsOf("access_by_neighborhood").filter((r) => Number(r.minutes) === Number(state.minutes) && r.weight === state.weight && !String(r.neighborhood).startsWith("("));
    figure(g, 7, "Who reaches whom, by neighborhood", "Share of each neighborhood's weight by which chain is within the walk (street entrances)", (host, w) => {
      const share = (r) => (num(r.total) ? (num(r.dunkin_only) + num(r.both)) / num(r.total) : -1);  // no data sorts last
      const rows = accRows().slice().sort((a, b) => share(b) - share(a));
      const left = Math.min(170, w * 0.32), bh = 12, rh = 17, top = 4;
      const x = scale(0, 1, left, w - 8);
      const h = top + rows.length * rh + 28;
      const svg = sv("svg", { width: w, height: h, role: "img", "aria-label": "Stacked shares by neighborhood" });
      const pat = defs(svg);
      xAxis(svg, x, top, top + rows.length * rh, [0, 0.25, 0.5, 0.75, 1], F.pct0);
      rows.forEach((r, i) => {
        const y0 = top + i * rh + 2;
        svg.append(sv("text", { class: "lbl", x: left - 6, y: y0 + 10, "text-anchor": "end", text: r.neighborhood }));
        const tot = num(r.total);
        if (!tot) { svg.append(sv("text", { class: "lbl", x: left + 4, y: y0 + 10, text: "no data" })); return; }
        let acc = 0;
        for (const [col, k] of groups) {
          const v = num(r[col]);
          if (v === null || v <= 0) continue;
          const x0 = x(acc / tot), x1 = x((acc + v) / tot);
          acc += v;
          const fill = k === "both" ? pat.both : k === "unknown" ? pat.unknown : color(k);
          const rect = sv("rect", { x: x0 + 1, y: y0, width: Math.max(0, x1 - x0 - 2), height: bh, fill, class: "mark-hover", tabindex: "-1" });
          bindTip(rect, () => ({ title: `${r.neighborhood} · ${state.minutes} min`, rows: [{ v: F.pct1(v / tot), k: NAME[k] + (k === "dunkin" || k === "starbucks" ? " only" : ""), c: color(k) },
            { v: F.int(v), k: WEIGHT[state.weight] }], meta: metaOf({ ...r, numerator: v, denominator: tot }) }));
          svg.append(rect);
        }
      });
      host.append(svg);
      legend(host, [{ c: color("dunkin"), t: "Dunkin' only" }, { c: color("both"), t: "Both", pattern: true }, { c: color("starbucks"), t: "Starbucks only" },
        { c: color("neither"), t: "Neither" }, { c: color("unknown"), t: "Unknown (disconnected or unresolved)", pattern: true }]);
    }, () => ({ cols: [{ h: "Neighborhood", k: "neighborhood" }, ...groups.map(([c, k]) => ({ h: NAME[k], num: true, f: (r) => F.int(r[c]) })), { h: "Total", num: true, f: (r) => F.int(r.total) }], rows: accRows() }),
    "Unknown weight stays in the denominator (D59). Venue set: street entrances only for this view.");

    figure(g, 6, "Coverage curves", "Share of the weight within each minute of a brand's nearest door", (host, w) => {
      const rows = rowsOf("coverage_curves").filter((r) => r.weight === state.weight && r.venue_set === state.venue);
      const left = 44, top = 10, ph = 220, h = top + ph + 34;
      const xs = [...new Set(rows.map((r) => Number(r.minutes)))].sort((a, b) => a - b);
      const x = scale(0, Math.max(...xs), left, w - 90), y = scale(0, 1, top + ph, top);
      const svg = sv("svg", { width: w, height: h, role: "img", "aria-label": "Coverage curves" });
      yAxis(svg, y, left, w - 90, [0, 0.25, 0.5, 0.75, 1], F.pct0);
      xAxis(svg, x, top + ph, top + ph, [0, 5, 10, 15, 20], (t) => t + " min");
      for (const b of BRANDS) {
        const s = rows.filter((r) => r.brand === b).sort((p, q) => p.minutes - q.minutes);
        if (!s.length) continue;
        svg.append(sv("path", { d: "M" + s.map((r) => `${x(r.minutes)},${y(r.share)}`).join("L"), fill: "none", stroke: color(b), "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round" }));
        const e = s[s.length - 1];
        svg.append(brandShape(b, x(e.minutes), y(e.share), 4), sv("text", { class: "lbl", x: x(e.minutes) + 8, y: y(e.share) + 4, text: `${NAME[b]} ${F.pct0(e.share)}` }));
      }
      const cross = sv("line", { x1: 0, x2: 0, y1: top, y2: top + ph, stroke: "var(--axis)", "stroke-width": 1, visibility: "hidden" });
      svg.append(cross);
      const hit = sv("rect", { x: left, y: top, width: w - 90 - left, height: ph, fill: "transparent", tabindex: "0" });
      bindTip(hit, (e) => {
        let m = 10;
        if (e) { const bb = svg.getBoundingClientRect(); m = Math.round(x.inv(e.clientX - bb.left)); }
        m = Math.max(xs[0], Math.min(xs[xs.length - 1], m));
        cross.setAttribute("x1", x(m)); cross.setAttribute("x2", x(m)); cross.setAttribute("visibility", "visible");
        const at = rows.filter((r) => Number(r.minutes) === m);
        return { title: `${m} minutes · ${WEIGHT[state.weight]} · ${VENUE[state.venue]}`, rows: at.map((r) => ({ v: F.pct1(r.share), k: NAME[r.brand], c: color(r.brand), shape: "line" })), meta: metaOf(at[0]) };
      });
      hit.addEventListener("pointerleave", () => cross.setAttribute("visibility", "hidden"));
      svg.append(hit);
      host.append(svg);
      legend(host, BRANDS.map((b) => ({ c: color(b), t: NAME[b], shape: "line" })));
    }, () => ({ cols: [{ h: "Minutes", k: "minutes", num: true }, { h: "Brand", f: (r) => NAME[r.brand] }, { h: "Share", num: true, f: (r) => F.pct1(r.share) }],
      rows: rowsOf("coverage_curves").filter((r) => r.weight === state.weight && r.venue_set === state.venue) }));

    figure(g, 6, "Dunkin' against Starbucks, by neighborhood", "Share of the weight within the walk of each brand (either alone or both)", (host, w) => {
      const rows = accRows().map((r) => ({ n: r.neighborhood, d: (num(r.dunkin_only) + num(r.both)) / num(r.total), s: (num(r.starbucks_only) + num(r.both)) / num(r.total), r }))
        .filter((r) => Number.isFinite(r.d) && Number.isFinite(r.s)).sort((a, b) => b.d - a.d);
      const left = Math.min(170, w * 0.34), rh = 16, top = 4, h = top + rows.length * rh + 28;
      const x = scale(0, 1, left, w - 10);
      const svg = sv("svg", { width: w, height: h, role: "img", "aria-label": "Dumbbell chart" });
      xAxis(svg, x, top, top + rows.length * rh, [0, 0.25, 0.5, 0.75, 1], F.pct0);
      rows.forEach((r, i) => {
        const cy = top + i * rh + rh / 2;
        svg.append(sv("text", { class: "lbl", x: left - 6, y: cy + 4, "text-anchor": "end", text: r.n }));
        svg.append(sv("line", { x1: x(Math.min(r.d, r.s)), x2: x(Math.max(r.d, r.s)), y1: cy, y2: cy, stroke: "var(--axis)", "stroke-width": 2 }));
        svg.append(brandShape("dunkin", x(r.d), cy, 4.5), brandShape("starbucks", x(r.s), cy, 4.5));
        const hitr = sv("rect", { x: 0, y: cy - rh / 2, width: w, height: rh, fill: "transparent" });
        bindTip(hitr, () => ({ title: `${r.n} · ${state.minutes} min`, rows: [{ v: F.pct1(r.d), k: "Dunkin'", c: color("dunkin") }, { v: F.pct1(r.s), k: "Starbucks", c: color("starbucks") }], meta: metaOf(r.r) }));
        svg.append(hitr);
      });
      host.append(svg);
      legend(host, [{ c: color("dunkin"), t: "Dunkin'", shape: "circle" }, { c: color("starbucks"), t: "Starbucks", shape: "square" }]);
    }, () => ({ cols: [{ h: "Neighborhood", k: "neighborhood" }, { h: "Dunkin'", num: true, f: (r) => F.pct1((num(r.dunkin_only) + num(r.both)) / num(r.total)) },
      { h: "Starbucks", num: true, f: (r) => F.pct1((num(r.starbucks_only) + num(r.both)) / num(r.total)) }], rows: accRows() }));

    figure(g, 12, "Does size explain the lead?", "Dunkin's lead within 10 minutes split into extra stores and placement (street entrances; Boston border as drawn)", (host, w) => {
      const wt = state.weight === "jobs" ? "jobs" : "pop";
      const rows = rowsOf("equal_footprint").filter((r) => r.weight === wt && r.border === "none" && r.venue_set === state.venue);
      const left = 150, rh = 30, bh = 14, top = 6, h = top + rows.length * rh + 30;
      const vals = rows.map((r) => num(r.value));
      const lo = Math.min(0, ...vals), hi = Math.max(0, ...vals);
      const span = niceMax(Math.max(Math.abs(lo), Math.abs(hi)));
      const x = scale(lo < 0 ? -span : 0, span, left, w - 70);
      const svg = sv("svg", { width: w, height: h, role: "img", "aria-label": "Lead split" });
      const tv = lo < 0 ? [-span, -span / 2, 0, span / 2, span] : ticks(span, 4);
      xAxis(svg, x, top, top + rows.length * rh, tv, (v) => (v < 0 ? "−" : "") + axisFmt(span)(Math.abs(v)), state.weight === "jobs" ? "jobs" : "residents");
      svg.append(sv("line", { class: "axisline", x1: x(0), x2: x(0), y1: top, y2: top + rows.length * rh }));
      const names = { lead: "Dunkin' lead", extra_stores: "From extra stores", placement: "From placement" };
      rows.forEach((r, i) => {
        const y0 = top + i * rh + (rh - bh) / 2, v = num(r.value);
        svg.append(sv("text", { class: "lbl", x: left - 8, y: y0 + 11, "text-anchor": "end", text: names[r.part] || r.part }));
        const p = sv("path", { d: barPath(x(0), x(v), y0, bh), fill: "var(--ramp-2)", class: "mark-hover", tabindex: "0" });
        bindTip(p, () => ({ title: names[r.part], rows: [{ v: F.int(v), k: r.unit === "pop" ? "residents" : "jobs" }, { v: r.limitation || "", k: "" }], meta: metaOf(r) }));
        svg.append(p, sv("text", { class: "lbl", x: v >= 0 ? x(v) + 5 : x(v) - 5, y: y0 + 11, "text-anchor": v >= 0 ? "start" : "end", text: F.int(v) }));
      });
      host.append(svg);
    }, () => ({ cols: [{ h: "Part", k: "part" }, { h: "Venue", k: "venue_set" }, { h: "Border", k: "border" }, { h: "Weight", k: "weight" }, { h: "Value", num: true, f: (r) => F.int(r.value) }, { h: "Metric", k: "metric_id" }],
      rows: rowsOf("equal_footprint") }), "Placement is what is left after giving Starbucks Dunkin's store count; for jobs it is negative (Starbucks sits closer to jobs). The remove-one-outlet check is in reports/06_export.md.");
  }

  /* ---------- chapter 3: commute ---------- */
  function chapterCommute() {
    const g = document.getElementById("g-commute");
    const f = document.getElementById("f-commute");
    seg(f, "Venues", [["primary_set", "Street"], ["secondary_set", "Street + secondary"]], () => state.cvenue, (v) => { state.cvenue = v; });
    seg(f, "Weight", [["pop", "Residents"], ["jobs", "Jobs"]], () => state.cweight, (v) => { state.cweight = v; });
    figure(g, 7, "Coffee on the way to the T", "Share of eligible people who can pass the brand within the extra walk allowed", (host, w) => {
      const rows = rowsOf("signature_detour").filter((r) => r.venue_set === state.cvenue && r.weight === state.cweight);
      const xs = [...new Set(rows.map((r) => Number(r.budget_s)))].sort((a, b) => a - b);
      const left = 44, top = 10, ph = 220, h = top + ph + 34;
      const maxY = niceMax(Math.max(...rows.map((r) => num(r.share) || 0)));
      const x = scale(0, Math.max(...xs), left, w - 110), y = scale(0, maxY, top + ph, top);
      const svg = sv("svg", { width: w, height: h, role: "img", "aria-label": "Detour curves" });
      yAxis(svg, y, left, w - 110, ticks(maxY, 4), F.pct0);
      xAxis(svg, x, top + ph, top + ph, [0, ...xs], (t) => (t === 0 ? "0" : t / 60 + " min"));
      for (const b of BRANDS) {
        const s = rows.filter((r) => r.brand === b).sort((p, q) => p.budget_s - q.budget_s);
        if (!s.length) continue;
        svg.append(sv("path", { d: "M" + s.map((r) => `${x(r.budget_s)},${y(r.share)}`).join("L"), fill: "none", stroke: color(b), "stroke-width": 2 }));
        for (const r of s) svg.append(brandShape(b, x(r.budget_s), y(r.share), 4));
        const e = s[s.length - 1];
        svg.append(sv("text", { class: "lbl", x: x(e.budget_s) + 8, y: y(e.share) + 4, text: `${NAME[b]} ${F.pct1(e.share)}` }));
      }
      const hit = sv("rect", { x: left, y: top, width: w - 110 - left, height: ph, fill: "transparent", tabindex: "0" });
      bindTip(hit, (e) => {
        let bsel = 120;
        if (e) { const bb = svg.getBoundingClientRect(); const v = x.inv(e.clientX - bb.left); bsel = xs.reduce((a, c) => (Math.abs(c - v) < Math.abs(a - v) ? c : a), xs[0]); }
        const at = rows.filter((r) => Number(r.budget_s) === bsel);
        return { title: `${bsel / 60} extra min · ${VENUE[state.cvenue]}`, rows: at.flatMap((r) => [{ v: F.pct1(r.share), k: `${NAME[r.brand]} (${F.int(r.numerator)} of ${F.int(r.denominator)})`, c: color(r.brand), shape: "line" }]), meta: metaOf(at[0]) };
      });
      svg.append(hit);
      host.append(svg);
      legend(host, BRANDS.map((b) => ({ c: color(b), t: NAME[b], shape: "line" })));
    }, () => ({ cols: [{ h: "Brand", f: (r) => NAME[r.brand] }, { h: "Extra seconds", k: "budget_s", num: true }, { h: "Share", num: true, f: (r) => F.pct1(r.share) },
      { h: "Numerator", num: true, f: (r) => F.int(r.numerator) }, { h: "Denominator", num: true, f: (r) => F.int(r.denominator) }, { h: "Metric", k: "metric_id" }],
      rows: rowsOf("signature_detour").filter((r) => r.venue_set === state.cvenue && r.weight === state.cweight) }),
    "Eligible: within 15 minutes of a rapid-transit entrance that its pathways show can be entered (D67).");
    const mf = el("figure", { class: "card span-5 media", "data-shot": "showcase" }, el("header", {}, el("div", {}, el("h3", { text: "Showcase route" }), el("p", { class: "sub", text: "Phase 3 route check: a walk to the T with a coffee stop (modeled on the OSM walking graph)" }))));
    if (D.media.showcase) mf.append(el("img", { src: D.media.showcase, alt: "Map of a showcase walking route from a home block past a coffee outlet to a rapid-transit entrance" }));
    mf.append(el("figcaption", { text: "© OpenStreetMap contributors (ODbL)." }));
    g.append(mf);
  }

  /* ---------- chapter 4: predict ---------- */
  function chapterPredict() {
    const g = document.getElementById("g-predict");
    const f = document.getElementById("f-predict");
    seg(f, "Brand (sales)", [["dunkin", "Dunkin'"], ["starbucks", "Starbucks"]], () => state.pbrand, (v) => { state.pbrand = v; });
    seg(f, "Job blocks (sales)", JOBS, () => state.pjobs, (v) => { state.pjobs = v; });

    figure(g, 12, "Does each model beat its baseline? (D70)", "Share of 4,000 paired bootstrap resamples in which the model beats its baseline; kept needs 80%", (host, w) => {
      const rows = modelStatus();
      const left = Math.min(330, w * 0.42), rh = 26, top = 6, h = top + rows.length * rh + 34;
      const x = scale(0, 1, left, w - 120);
      const svg = sv("svg", { width: w, height: h, role: "img", "aria-label": "Model margins" });
      xAxis(svg, x, top, top + rows.length * rh, [0, 0.2, 0.4, 0.6, 0.8, 1], F.pct0);
      svg.append(sv("line", { class: "refline", x1: x(0.8), x2: x(0.8), y1: top - 4, y2: top + rows.length * rh }));
      rows.forEach((r, i) => {
        const cy = top + i * rh + rh / 2, v = num(r.beats_share);
        svg.append(sv("text", { class: "lbl", x: left - 8, y: cy + 4, "text-anchor": "end", text: r.model }));
        if (v === null) { svg.append(sv("text", { class: "lbl", x: left + 4, y: cy + 4, text: "no baseline" })); }
        else {
          svg.append(sv("line", { x1: x(0), x2: x(v), y1: cy, y2: cy, stroke: "var(--grid)", "stroke-width": 2 }));
          svg.append(sv("circle", { cx: x(v), cy, r: 5, fill: "var(--ramp-2)", stroke: "var(--surface-1)", "stroke-width": 2 }));
        }
        svg.append(sv("text", { class: r.status === "kept" ? "lbl-strong" : "lbl", x: w - 112, y: cy + 4, text: r.status }));
        const hitr = sv("rect", { x: 0, y: cy - rh / 2, width: w, height: rh, fill: "transparent", tabindex: "0" });
        bindTip(hitr, () => ({ title: r.model, rows: [{ v: v === null ? "n/a" : F.pct1(v), k: "of resamples, model ahead" }, { v: `${F.f3(r.model_value)} vs ${num(r.baseline_value) === null ? "no baseline" : F.f3(r.baseline_value)}`, k: r.measure },
          { v: r.status, k: r.resampled }], meta: metaOf(r) }));
        svg.append(hitr);
      });
      svg.append(sv("text", { class: "lbl", x: x(0.8) + 4, y: top + rows.length * rh + 30, text: "keep margin: 80%" }));
      host.append(svg);
    }, () => ({ cols: [{ h: "Model", k: "model" }, { h: "Measure", k: "measure" }, { h: "Model", k: "model_value", num: true }, { h: "Baseline", k: "baseline_value", num: true },
      { h: "Ahead in resamples", num: true, f: (r) => (num(r.beats_share) === null ? "n/a" : F.pct1(r.beats_share)) }, { h: "Resampled", k: "resampled" }, { h: "Status", k: "status" }], rows: modelStatus() }),
    "Accuracy figures are agreement with labels drafted by AI and confirmed by the user, or decided by the automated process (D51). Tied: shown only as context, decides nothing.");

    figure(g, 6, "Store survival by category (observed openings)", "Kaplan-Meier estimate from license and inspection history", (host, w) => {
      const rows = rowsOf("survival_curves");
      const cats = ["dunkin", "starbucks", "other_coffee_first"];
      const left = 44, top = 10, ph = 220, h = top + ph + 34;
      const maxX = Math.max(...rows.map((r) => num(r.years)));
      const x = scale(0, maxX, left, w - 130), y = scale(0, 1, top + ph, top);
      const svg = sv("svg", { width: w, height: h, role: "img", "aria-label": "Survival curves" });
      yAxis(svg, y, left, w - 130, [0, 0.25, 0.5, 0.75, 1], F.pct0);
      xAxis(svg, x, top + ph, top + ph, ticks(maxX, 5), (t) => t + " y");
      const ends = [];
      for (const c of cats) {
        const s = rows.filter((r) => bkey(r.category) === c).sort((p, q) => p.years - q.years);
        if (!s.length) continue;
        let d = `M${x(s[0].years)},${y(s[0].survival)}`;
        for (let i = 1; i < s.length; i++) d += `H${x(s[i].years)}V${y(s[i].survival)}`;
        svg.append(sv("path", { d, fill: "none", stroke: color(c), "stroke-width": 2 }));
        const e = s[s.length - 1];
        ends.push({ x: x(e.years), y: y(e.survival), text: `${NAME[c]} ${F.pct0(e.survival)}` });
      }
      endLabels(svg, ends);
      const hit = sv("rect", { x: left, y: top, width: w - 130 - left, height: ph, fill: "transparent", tabindex: "0" });
      bindTip(hit, (e) => {
        let yr = 5;
        if (e) { const bb = svg.getBoundingClientRect(); yr = Math.max(0, Math.round(x.inv(e.clientX - bb.left) * 2) / 2); }
        const out = [];
        for (const c of cats) {
          const s = rows.filter((r) => bkey(r.category) === c && num(r.years) <= yr).sort((p, q) => q.years - p.years)[0];
          if (s) out.push({ v: F.pct1(s.survival), k: `${NAME[c]} (${s.stores} stores)`, c: color(c), shape: "line" });
        }
        return { title: `${yr} years`, rows: out, meta: metaOf(rows[0]) };
      });
      svg.append(hit);
      host.append(svg);
      legend(host, cats.map((c) => ({ c: color(c), t: NAME[c], shape: "line" })));
    }, () => ({ cols: [{ h: "Category", f: (r) => NAME[bkey(r.category)] || r.category }, { h: "Years", k: "years", num: true }, { h: "Survival", num: true, f: (r) => F.pct1(r.survival) }, { h: "Stores", k: "stores", num: true }],
      rows: rowsOf("survival_curves") }), "Stores first seen before 2008 have no observed opening and are left out (D39).");

    figure(g, 6, "Projected net new sales, top sites", "P10 to P90 (line) and P50 (mark) of the 10,000-draw Monte Carlo; projected, not predicted", (host, w) => {
      const b = state.pbrand;
      const tag = { "all blocks": "all", "flagged blocks set aside": "set_aside", [MAINJ]: "d73" }[state.pjobs];
      const src = `p50_${tag}`, lo = `p10_${tag}`, hi = `p90_${tag}`;
      const rows = rowsOf("sales_set_aside").filter((r) => bkey(r.brand) === b && num(r[src]) !== null).sort((p, q) => q[src] - p[src]).slice(0, 12);
      const usd = b === "starbucks", sf = usd ? F.usd : F.idx;
      const left = Math.min(260, w * 0.46), rh = 22, top = 4, h = top + rows.length * rh + 34;
      const max = niceMax(Math.max(...rows.map((r) => num(r[hi]) || 0)));
      const x = scale(0, max, left, w - 16);
      const svg = sv("svg", { width: w, height: h, role: "img", "aria-label": "Projected sales intervals" });
      xAxis(svg, x, top, top + rows.length * rh, ticks(max, 4), usd ? (t) => "$" + (t / 1e6).toFixed(1) + "M" : (t) => String(Math.round(t)), usd ? "USD a year" : "index (average existing store = 100)");
      rows.forEach((r, i) => {
        const cy = top + i * rh + rh / 2;
        const nm = String(r.corridor_id || "").replace(/ #\d+$/, "");
        svg.append(sv("text", { class: "lbl", x: left - 8, y: cy + 4, "text-anchor": "end", text: `${nm.length > 24 ? nm.slice(0, 23) + "…" : nm} · ${String(r.candidate_id).slice(-7)}` }));
        svg.append(sv("line", { x1: x(r[lo]), x2: x(r[hi]), y1: cy, y2: cy, stroke: color(b), "stroke-width": 2, opacity: 0.5 }));
        svg.append(brandShape(b, x(r[src]), cy, 4.5));
        const hitr = sv("rect", { x: 0, y: cy - rh / 2, width: w, height: rh, fill: "transparent", tabindex: "0" });
        bindTip(hitr, () => ({ title: `${r.candidate_id} · ${r.corridor_id || ""}`, rows: [{ v: sf(r[src]), k: "P50" }, { v: `${sf(r[lo])} – ${sf(r[hi])}`, k: "P10 – P90" },
          { v: r.top_block_share === null || r.top_block_share === undefined ? "n/a" : F.pct0(r.top_block_share), k: "largest job block's share of 10-min jobs" },
          { v: `${r.rank_all} · ${r.rank_d73} · ${r.rank_set_aside}`, k: "rank: all blocks · main (D73) · all flagged set aside" }], meta: metaOf(r, [["job blocks", state.pjobs]]) }));
        svg.append(hitr);
      });
      host.append(svg);
    }, () => ({ cols: [{ h: "Candidate", k: "candidate_id" }, { h: "P50, main (D73)", num: true, f: (r) => (state.pbrand === "starbucks" ? F.usd : F.idx)(r.p50_d73) }, { h: "Rank", k: "rank_d73", num: true },
      { h: "P50, all blocks", num: true, f: (r) => (state.pbrand === "starbucks" ? F.usd : F.idx)(r.p50_all) }, { h: "Rank", k: "rank_all", num: true },
      { h: "P50, set aside", num: true, f: (r) => (state.pbrand === "starbucks" ? F.usd : F.idx)(r.p50_set_aside) }, { h: "Rank", k: "rank_set_aside", num: true },
      { h: "Largest block share", num: true, f: (r) => F.pct0(r.top_block_share) }], rows: rowsOf("sales_set_aside").filter((r) => bkey(r.brand) === state.pbrand).sort((p, q) => p.rank_all - q.rank_all) }),
    "Starbucks in USD (calibrated to the derived $2.41M average, D38); Dunkin' as an index (no dollars). Brands never share an axis.");

    figure(g, 12, "Which corridors grow by 2030?", "Projected residents added within the corridor's new 10-minute reach (Article 80 pipeline, P10 to P90)", (host, w) => {
      const rows = rowsOf("growth_corridors").slice().sort((p, q) => (num(q.growth_p50) || 0) - (num(p.growth_p50) || 0));
      const left = Math.min(300, w * 0.4), rh = 20, top = 4, h = top + rows.length * rh + 34;
      const max = niceMax(Math.max(...rows.map((r) => num(r.growth_p90) || 0)));
      const x = scale(0, max, left, w - 16);
      const svg = sv("svg", { width: w, height: h, role: "img", "aria-label": "Growth intervals" });
      xAxis(svg, x, top, top + rows.length * rh, ticks(max, 4), F.int, "residents added (projected)");
      rows.forEach((r, i) => {
        const cy = top + i * rh + rh / 2, b = bkey(r.brand);
        svg.append(sv("text", { class: "lbl", x: left - 8, y: cy + 4, "text-anchor": "end", text: `${r.corridor_id} (${NAME[b]})` }));
        if (num(r.growth_p50) === null) { svg.append(sv("text", { class: "lbl", x: left + 4, y: cy + 4, text: "unknown" })); return; }
        svg.append(sv("line", { x1: x(r.growth_p10), x2: x(r.growth_p90), y1: cy, y2: cy, stroke: color(b), "stroke-width": 2, opacity: 0.5 }));
        svg.append(brandShape(b, x(r.growth_p50), cy, 4));
        const hitr = sv("rect", { x: 0, y: cy - rh / 2, width: w, height: rh, fill: "transparent", tabindex: "0" });
        bindTip(hitr, () => ({ title: r.corridor_id, rows: [{ v: F.int(r.growth_p50), k: "P50 residents added" }, { v: `${F.int(r.growth_p10)} – ${F.int(r.growth_p90)}`, k: "P10 – P90" },
          { v: String(r.case), k: "rank case" }, { v: String(r.housing_change_confirmed), k: "housing change confirmed (desk check)" }], meta: metaOf(r) }));
        svg.append(hitr);
      });
      host.append(svg);
    }, () => ({ cols: [{ h: "Brand", k: "brand" }, { h: "Corridor", k: "corridor_id" }, { h: "P10", num: true, f: (r) => F.int(r.growth_p10) }, { h: "P50", num: true, f: (r) => F.int(r.growth_p50) },
      { h: "P90", num: true, f: (r) => F.int(r.growth_p90) }, { h: "Case", k: "case" }], rows: rowsOf("growth_corridors") }));
  }

  /* ---------- chapter 5: expand ---------- */
  function chapterExpand() {
    const g = document.getElementById("g-expand");
    const f = document.getElementById("f-expand");
    seg(f, "Brand", [["dunkin", "Dunkin'"], ["starbucks", "Starbucks"]], () => state.ebrand, (v) => { state.ebrand = v; state.first = null; state.pick = null; firstSel(); });
    const fs = el("select", { "aria-label": "Lock the first site" });
    fs.addEventListener("change", () => { state.first = fs.value; redraw(); });
    f.append(el("label", {}, "First site (pairs)", fs));
    function firstSel() {
      const rows = rowsOf("pair_partners").filter((r) => bkey(r.brand) === state.ebrand);
      fs.replaceChildren(...rows.map((r) => el("option", { value: r.first_site, text: r.first_site })));
      state.first = rows.length ? rows[0].first_site : null;
    }
    firstSel();
    figure(g, 7, "Find the next corridor: new residents against new jobs", "Each candidate's new reach within 10 minutes (base setting); the Pareto frontier in the brand's shape", (host, w) => {
      const b = state.ebrand;
      const rows = rowsOf("candidates").filter((r) => bkey(r.brand) === b && num(r.new_residents) !== null && num(r.new_jobs) !== null);
      const left = 54, top = 10, ph = 300, h = top + ph + 40;
      const mx = niceMax(Math.max(...rows.map((r) => r.new_residents))), my = niceMax(Math.max(...rows.map((r) => r.new_jobs)));
      const x = scale(0, mx, left, w - 14), y = scale(0, my, top + ph, top);
      const svg = sv("svg", { width: w, height: h, role: "img", "aria-label": "Pareto scatter" });
      yAxis(svg, y, left, w - 14, ticks(my, 4), axisFmt(my));
      xAxis(svg, x, top + ph, top + ph, ticks(mx, 4), axisFmt(mx), "new residents (modeled)");
      svg.append(sv("text", { class: "lbl", x: left, y: top - 2, text: "new jobs" }));
      for (const r of rows) if (!r.pareto || r.pareto === "False") svg.append(sv("circle", { cx: x(r.new_residents), cy: y(r.new_jobs), r: 2, fill: "var(--neither)", opacity: 0.6 }));
      const fr = rows.filter((r) => r.pareto === true || r.pareto === "True").sort((p, q) => p.new_residents - q.new_residents);
      if (fr.length) svg.append(sv("path", { d: "M" + fr.map((r) => `${x(r.new_residents)},${y(r.new_jobs)}`).join("L"), fill: "none", stroke: color(b), "stroke-width": 1.5, opacity: 0.6 }));
      for (const r of fr) svg.append(brandShape(b, x(r.new_residents), y(r.new_jobs), state.pick === r.candidate_id ? 7 : 4.5));
      const hit = sv("rect", { x: left, y: top, width: w - 14 - left, height: ph, fill: "transparent", tabindex: "0", style: "cursor:pointer" });
      const nearest = (e) => {
        const bb = svg.getBoundingClientRect(); const px = e.clientX - bb.left, py = e.clientY - bb.top;
        let best = null, bd = 1e9;
        for (const r of rows) { const d = (x(r.new_residents) - px) ** 2 + (y(r.new_jobs) - py) ** 2; if (d < bd) { bd = d; best = r; } }
        return bd < 900 ? best : null;
      };
      bindTip(hit, (e) => {
        const r = e ? nearest(e) : fr[0];
        if (!r) return { rows: [{ v: "", k: "move closer to a point" }] };
        return { title: `${r.candidate_id} · ${r.corridor_id}`, rows: [{ v: F.int(r.new_residents), k: "new residents" }, { v: F.int(r.new_jobs), k: "new jobs" },
          { v: r.pareto === true || r.pareto === "True" ? "on the frontier" : "dominated", k: "" }, { v: r.corridor_type || "n/a", k: "corridor type" }], meta: metaOf(r) };
      });
      hit.addEventListener("click", (e) => { const r = nearest(e); if (r) { state.pick = r.candidate_id; redraw(); } });
      svg.append(hit);
      host.append(svg);
      legend(host, [{ c: "var(--neither)", t: "Dominated candidates", shape: "circle" }, { c: color(b), t: "Pareto frontier", shape: b === "starbucks" ? "square" : "circle" }]);
    }, () => ({ cols: [{ h: "Candidate", k: "candidate_id" }, { h: "Corridor", k: "corridor_id" }, { h: "New residents", num: true, f: (r) => F.int(r.new_residents) }, { h: "New jobs", num: true, f: (r) => F.int(r.new_jobs) }],
      rows: rowsOf("candidates").filter((r) => bkey(r.brand) === state.ebrand && (r.pareto === true || r.pareto === "True")) }), "Click a point to show its card on the right.");

    const side = el("figure", { class: "card span-5", "data-shot": "candidate-card" });
    const sideBody = el("div");
    side.append(el("header", {}, el("div", {}, el("h3", { text: "Candidate card" }), el("p", { class: "sub", text: "The main pick (D73) until you pick a point on the scatter" }))), sideBody);
    g.append(side);
    renderers.push(() => {
      sideBody.replaceChildren();
      const base = rowsOf("decision_corridors").find((c) => bkey(c.brand) === state.ebrand && c.main_reading === true);
      const id = state.pick || (base && base.candidate_id);
      const r = rowsOf("candidates").find((c) => bkey(c.brand) === state.ebrand && c.candidate_id === id);
      if (!r) { sideBody.append(el("p", { class: "sub", text: "No candidate picked yet." })); return; }
      const dl = el("dl");
      const add = (k, v) => dl.append(el("dt", { text: k }), el("dd", { text: v }));
      add("Candidate", r.candidate_id); add("Corridor", r.corridor_id); add("Street", r.street || "n/a"); add("Corridor type", r.corridor_type || "n/a");
      add("Status", r.status || "n/a"); add("Access score, alpha 0.5", F.f3(r.score_a50)); add("New residents", F.int(r.new_residents)); add("New jobs", F.int(r.new_jobs));
      add("Label", r.label);
      sideBody.append(el("div", { class: "ecard" }, dl));
    });

    figure(g, 12, "Pick two sites: which partner works best with the first?", "Union of new reach, counted once (alpha 0.5 score): the best partner against the naive next-best site", (host, w) => {
      const r = rowsOf("pair_partners").find((p) => bkey(p.brand) === state.ebrand && p.first_site === state.first);
      if (!r) { host.append(el("p", { class: "sub", text: "No pair data." })); return; }
      const items = [["First site alone", r.first_score, r.first_site], ["With the naive partner", r.naive_union_score, r.naive_partner], ["With the best partner", r.union_score, r.best_partner]];
      const left = 190, rh = 30, bh = 14, top = 4, h = top + items.length * rh + 30;
      const max = niceMax(Math.max(...items.map((i) => num(i[1]) || 0)));
      const x = scale(0, max, left, w - 150);
      const svg = sv("svg", { width: w, height: h, role: "img", "aria-label": "Pair comparison" });
      xAxis(svg, x, top, top + items.length * rh, ticks(max, 4), F.f2, "access score (modeled)");
      items.forEach(([lab, v, site], i) => {
        const y0 = top + i * rh + (rh - bh) / 2;
        svg.append(sv("text", { class: "lbl", x: left - 8, y: y0 + 11, "text-anchor": "end", text: lab }));
        const p = sv("path", { d: barPath(x(0), x(num(v)), y0, bh), fill: color(state.ebrand), class: "mark-hover", tabindex: "0" });
        bindTip(p, () => ({ title: lab, rows: [{ v: F.f3(v), k: "score" }, { v: site, k: "site" }], meta: metaOf(r) }));
        svg.append(p, sv("text", { class: "lbl", x: x(num(v)) + 5, y: y0 + 11, text: `${F.f2(v)} · ${site}` }));
      });
      host.append(svg);
    }, () => ({ cols: [{ h: "First site", k: "first_site" }, { h: "Score", num: true, f: (r) => F.f3(r.first_score) }, { h: "Best partner", k: "best_partner" }, { h: "Union", num: true, f: (r) => F.f3(r.union_score) },
      { h: "Naive partner", k: "naive_partner" }, { h: "Naive union", num: true, f: (r) => F.f3(r.naive_union_score) }], rows: rowsOf("pair_partners").filter((r) => bkey(r.brand) === state.ebrand) }));
  }

  /* ---------- chapter 6: verify ---------- */
  function chapterVerify() {
    const g = document.getElementById("g-verify");
    const f = document.getElementById("f-verify");
    seg(f, "Brand", [["dunkin", "Dunkin'"], ["starbucks", "Starbucks"]], () => state.vbrand, (v) => { state.vbrand = v; });
    seg(f, "Resident baseline", [["pop", "2020 (observed)"], ["pop_now", "Current (modeled)"]], () => state.vbase, (v) => { state.vbase = v; });
    seg(f, "Flip the main assumption", [["none", "All runs"], ["1", "Residents only"], ["0", "Jobs only"]], () => state.flip, (v) => { state.flip = v; });
    figure(g, 12, "Corridor rank over the 90 runs", "Columns: runs grouped by weighting (residents only → jobs only), then walk limit, speed and venue set; cells: rank 1–3 in that run", (host, w) => {
      const rows = rowsOf("rank_heatmap").filter((r) => bkey(r.brand) === state.vbrand && r.resident_baseline === state.vbase);
      const runKey = (r) => [r.alpha, r.limit_min, r.speed, r.venue_set].join("|");
      const runs = [...new Map(rows.map((r) => [runKey(r), r])).values()].sort((p, q) => q.alpha - p.alpha || p.limit_min - q.limit_min || p.speed - q.speed || String(p.venue_set).localeCompare(q.venue_set));
      const counts = {};
      for (const r of rows) counts[r.corridor] = (counts[r.corridor] || 0) + 1;
      const corr = Object.entries(counts).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, 14).map((c) => c[0]);
      const left = Math.min(240, w * 0.3), top = 22, ch = 16;
      const cw = Math.max(3, (w - left - 10) / runs.length);
      const h = top + corr.length * ch + 24;
      const svg = sv("svg", { width: w, height: h, role: "img", "aria-label": "Rank heatmap" });
      const idx = new Map(runs.map((r, i) => [runKey(r), i]));
      let lastA = null;
      runs.forEach((r, i) => {
        if (r.alpha !== lastA) {
          lastA = r.alpha;
          svg.append(sv("text", { class: "lbl", x: left + i * cw + 2, y: 12, text: STRAT[String(r.alpha)] }));
          if (i) svg.append(sv("line", { class: "axisline", x1: left + i * cw, x2: left + i * cw, y1: top - 4, y2: top + corr.length * ch }));
        }
      });
      corr.forEach((c, j) => svg.append(sv("text", { class: "lbl", x: left - 6, y: top + j * ch + 12, "text-anchor": "end", text: c.length > 32 ? c.slice(0, 31) + "…" : c })));
      const fills = { 1: "var(--ramp-1)", 2: "var(--ramp-2)", 3: "var(--ramp-3)" };
      for (const r of rows) {
        const j = corr.indexOf(r.corridor);
        if (j < 0) continue;
        const i = idx.get(runKey(r));
        const off = state.flip !== "none" && String(r.alpha) !== state.flip;
        const rect = sv("rect", { x: left + i * cw + 0.5, y: top + j * ch + 1, width: Math.max(1, cw - 1), height: ch - 2, fill: fills[r.rank], opacity: off ? 0.15 : 1 });
        bindTip(rect, () => ({ title: r.corridor, rows: [{ v: "rank " + r.rank, k: "in this run's top three" }, { v: `${STRAT[String(r.alpha)]} (alpha ${r.alpha})`, k: "weighting" },
          { v: `${r.limit_min} min, ${r.speed} m/min, ${VENUE[r.venue_set]}`, k: "" }, { v: r.top_site, k: "top site in this run" }], meta: metaOf(r) }));
        svg.append(rect);
      }
      host.append(svg);
      legend(host, [{ c: "var(--ramp-1)", t: "Rank 1" }, { c: "var(--ramp-2)", t: "Rank 2" }, { c: "var(--ramp-3)", t: "Rank 3" }, { c: "var(--surface-1)", t: "Not in the top three", outline: true }]);
    }, () => ({ cols: [{ h: "Corridor", k: "corridor" }, { h: "Alpha", k: "alpha", num: true }, { h: "Limit", k: "limit_min", num: true }, { h: "Speed", k: "speed", num: true }, { h: "Venues", k: "venue_set" }, { h: "Rank", k: "rank", num: true }],
      rows: rowsOf("rank_heatmap").filter((r) => bkey(r.brand) === state.vbrand && r.resident_baseline === state.vbase) }),
    "Only the 14 corridors with the most top-three runs are drawn; the table view lists every row.");

    figure(g, 12, "Job blocks that dominate a catchment (D69, D73)", "Blocks holding at least half of some candidate's 10-minute jobs and at least 1,000 jobs, shaded by floor-area plausibility (D73)", (host, w) => {
      const rows = rowsOf("job_blocks").slice(0, 14);
      const pl = { "likely administrative geocoding": "var(--ramp-1)", "plausible density": "var(--ramp-3)", "floor area unknown": "var(--unknown)" };
      const left = Math.min(220, w * 0.45), rh = 22, bh = 12, top = 4, h = top + rows.length * rh + 30;
      const max = niceMax(Math.max(...rows.map((r) => num(r.jobs) || 0)));
      const x = scale(0, max, left, w - 180);
      const svg = sv("svg", { width: w, height: h, role: "img", "aria-label": "Flagged job blocks" });
      xAxis(svg, x, top, top + rows.length * rh, ticks(max, 3), axisFmt(max), "jobs");
      rows.forEach((r, i) => {
        const y0 = top + i * rh + (rh - bh) / 2;
        svg.append(sv("text", { class: "lbl", x: left - 8, y: y0 + 10, "text-anchor": "end", text: `${r.neighborhood} · …${String(r.geoid20).slice(-6)}` }));
        const p = sv("path", { d: barPath(x(0), x(num(r.jobs)), y0, bh), fill: pl[r.plausibility] || "var(--ramp-2)", class: "mark-hover", tabindex: "0" });
        bindTip(p, () => ({ title: `Block ${r.geoid20}`, rows: [{ v: F.int(r.jobs), k: "jobs (observed)" }, { v: F.pct1(r.share_city_jobs), k: "of Boston's jobs" },
          { v: r.plausibility || "n/a", k: "D73 (10 per 1,000 sq ft)" }, { v: r.plausibility_at_6 || "n/a", k: "at 6 per 1,000 sq ft" },
          { v: num(r.jobs_per_1000sqft) === null ? "n/a" : (r.floor_area_is_lower_bound ? "≤ " : "") + num(r.jobs_per_1000sqft).toFixed(1), k: "jobs per 1,000 sq ft" },
          { v: (r.floor_area_is_lower_bound ? "≥ " : "") + F.int(r.nonres_sqft), k: "non-residential sq ft (FY26)" },
          { v: String(r.candidates_dominated), k: "candidates whose catchment it dominates" }, { v: F.pct0(r.max_share), k: "largest share of a catchment" }], meta: metaOf(r) }));
        const dens = num(r.jobs_per_1000sqft) === null ? "" : ` · ${(r.floor_area_is_lower_bound ? "≤" : "") + num(r.jobs_per_1000sqft).toFixed(1)} per 1,000 sq ft`;
        svg.append(p, sv("text", { class: "lbl", x: x(num(r.jobs)) + 5, y: y0 + 10, text: F.int(r.jobs) + dens }));
      });
      host.append(svg);
      legend(host, [{ c: "var(--ramp-1)", t: "Likely administrative geocoding (set aside in the main reading)" }, { c: "var(--ramp-3)", t: "Plausible density (kept)" },
        { c: "var(--unknown)", t: "Floor area unknown (kept)" }]);
    }, () => ({ cols: [{ h: "Block", k: "geoid20" }, { h: "Neighborhood", k: "neighborhood" }, { h: "Jobs", num: true, f: (r) => F.int(r.jobs) }, { h: "City share", num: true, f: (r) => F.pct1(r.share_city_jobs) },
      { h: "Non-res. sq ft", num: true, f: (r) => (r.floor_area_is_lower_bound ? "≥ " : "") + F.int(r.nonres_sqft) }, { h: "Jobs per 1,000 sq ft", num: true, f: (r) => (num(r.jobs_per_1000sqft) === null ? "n/a" : num(r.jobs_per_1000sqft).toFixed(1)) },
      { h: "D73", k: "plausibility" }, { h: "D73 at 6", k: "plausibility_at_6" },
      { h: "Candidates dominated", k: "candidates_dominated", num: true }, { h: "Largest share", num: true, f: (r) => F.pct0(r.max_share) }], rows: rowsOf("job_blocks") }),
    "Set aside means placement unknown (out of numerator and denominator); the observed counts are not changed.");

    figure(g, 12, "Sources and dates", "Every accepted source behind the views", (host) => {
      const tb = el("table", { class: "data" });
      tb.append(el("thead", {}, el("tr", {}, ["Source", "File", "Source date", "License"].map((h) => el("th", { text: h })))));
      const body = el("tbody");
      const iso = (s) => { const d = new Date(s); return s && !Number.isNaN(d.getTime()) ? d.toISOString().slice(0, 10) : String(s || "n/a"); };
      for (const r of rowsOf("source_dates")) body.append(el("tr", {}, [r.source_id, r.file_label, iso(r.source_date || r.fetched_utc), r.license_note || "n/a"].map((v) => el("td", { text: v }))));
      tb.append(body);
      host.append(el("div", { class: "tablewrap" }, tb));
    }, () => ({ cols: [{ h: "Source", k: "source_id" }, { h: "File", k: "file_label" }, { h: "Date", k: "source_date" }, { h: "License", k: "license_note" }], rows: rowsOf("source_dates") }));

    figure(g, 12, "Desk review of the finalists", "Desk check, decided by the automated process, not human-reviewed (D51): no site was visited", (host) => {
      const tb = el("table", { class: "data" });
      const cols = [["Brand", "brand"], ["Candidate", "candidate_id"], ["Why", "why_finalist"], ["Zoning", "zoning"], ["Barriers", "barriers"], ["Nearby cafés", "nearby_cafes"], ["Status", "status"]];
      tb.append(el("thead", {}, el("tr", {}, cols.map((c) => el("th", { text: c[0] })))));
      const body = el("tbody");
      for (const r of rowsOf("field_desk_review")) body.append(el("tr", {}, cols.map((c) => el("td", { text: r[c[1]] === null || r[c[1]] === undefined ? "n/a" : String(r[c[1]]) }))));
      tb.append(body);
      host.append(el("div", { class: "tablewrap" }, tb));
    }, () => ({ cols: [{ h: "Brand", k: "brand" }, { h: "Candidate", k: "candidate_id" }, { h: "Review", k: "review" }], rows: rowsOf("field_desk_review") }));
  }

  /* ---------- walkthrough and footer ---------- */
  function walkthrough() {
    const g = document.getElementById("g-walk");
    const fig = el("figure", { class: "card span-12", "data-shot": "video" });
    if (D.media.video) {
      const v = el("video", { controls: "controls", preload: "metadata", poster: D.media.poster || null });
      v.append(el("source", { src: D.media.video, type: "video/mp4" }));
      if (D.media.vtt) v.append(el("track", { kind: "captions", src: D.media.vtt, srclang: "en", label: "English", default: "default" }));
      fig.append(v, el("figcaption", { text: "Rendered from docs/walkthrough_script.md and the dashboard's own screens (D71). Captions are burned in and also provided as WebVTT." }));
    } else fig.append(el("p", { class: "sub", text: "The video has not been rendered in this build." }));
    g.append(fig);
    const ft = document.getElementById("footer");
    ft.append(el("p", {}, el("strong", { text: "Boston's Morning Coffee Run, by Advait Kulkarni." }),
      " From D51 on, reviews, labels and calls were made by an automated, AI-assisted process and were not human-reviewed."));
    ft.append(el("p", { text: `Built ${D.meta.built} from public_data/ (${Object.keys(T).length} extracts). Decisions D01–${D.meta.last_decision} in docs/plan.md. Credits and licenses: public_data/ATTRIBUTION.md; OpenStreetMap data © OpenStreetMap contributors (ODbL).` }));
    ft.append(el("p", { text: "Prohibited uses: no claims of actual sales, customer counts, market share or a chain's intent." }));
  }

  /* ---------- theme ---------- */
  function theme() {
    const btns = document.querySelectorAll("[data-theme-set]");
    const set = (t) => {
      if (t === "auto") document.documentElement.removeAttribute("data-theme");
      else document.documentElement.setAttribute("data-theme", t);
      btns.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.themeSet === t)));
    };
    btns.forEach((b) => b.addEventListener("click", () => set(b.dataset.themeSet)));
    const q = new URLSearchParams(location.search).get("theme");
    if (q) set(q);
  }

  const params = new URLSearchParams(location.search);
  for (const k of ["brand", "alpha", "jobs", "pbrand", "pjobs", "ebrand", "vbrand", "vbase", "flip"]) if (params.get(k)) state[k] = params.get(k);
  theme();
  chapterDecision();
  chapterCompare();
  chapterCommute();
  chapterPredict();
  chapterExpand();
  chapterVerify();
  walkthrough();
  const shot = params.get("shot");
  if (shot) {  // capture mode for the walkthrough video: only the named views, full width
    const keep = new Set(shot.split(","));
    document.body.classList.add("shot");
    document.querySelectorAll("figure.card").forEach((fg) => { if (!keep.has(fg.dataset.shot)) fg.style.display = "none"; });
    document.querySelectorAll("section.chapter").forEach((s) => {
      if (![...s.querySelectorAll("figure.card")].some((fg) => fg.style.display !== "none")) s.style.display = "none";
    });
    document.querySelector(".honesty").style.display = "none";
    document.getElementById("footer").style.display = "none";
  }
  redraw();
  let t = null;
  window.addEventListener("resize", () => { clearTimeout(t); t = setTimeout(redraw, 120); });
  document.documentElement.dataset.ready = "1";
})();
