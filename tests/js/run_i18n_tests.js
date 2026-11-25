/*
 * static/js/i18n.js va app.js (til qatlami) testlari. Faqat Node ichki modullari.
 * Ishga tushirish:  node tests/js/run_i18n_tests.js
 * I18N_JS=<yo'l> berilsa, i18n.js o'rniga shu fayl yuklanadi (mutatsiya tekshiruvi uchun).
 * Chiqish kodi: 0 = hammasi o'tdi, 1 = kamida bittasi yiqildi.
 */
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const assert = require("assert");

const ROOT = path.join(__dirname, "..", "..");
const I18N_JS = process.env.I18N_JS || path.join(ROOT, "static", "js", "i18n.js");
const APP_JS = path.join(ROOT, "static", "js", "app.js");
const HTML = path.join(ROOT, "static", "index.html");
const I18N_SRC = fs.readFileSync(I18N_JS, "utf8");
const APP_SRC = fs.readFileSync(APP_JS, "utf8");

// o'zbekcha qoldiq belgilari: harf+apostrof (o', g', ma'lumot), o‘ g‘ ʻ ʼ va h.k.
const UZ_APOS = /[A-Za-z][ʻʼ'’‘`´][A-Za-z]|[ʻʼ‘’]/;
const UZ_WORDS = /\b(uchun|bilan|ma|yoq|tuproq|ekin|ekinlar|qatlam|mavsum|hisoblan\w*|yuklan\w*|ob-havo|harorat|yog)\b/i;

// ---------------------------------------------------------------- fake DOM
function makeEl(id, tagName = "DIV") {
  const cls = new Set();
  const el = {
    id, tagName, style: {}, children: [], value: "", handlers: {}, attrs: {},
    _text: "", _html: "",
    classList: { add: (c) => cls.add(c), remove: (c) => cls.delete(c), contains: (c) => cls.has(c) },
    addEventListener(type, fn) { (el.handlers[type] = el.handlers[type] || []).push(fn); },
    appendChild(c) { el.children.push(c); return c; },
    getAttribute(n) { return el.attrs[n]; },
    setAttribute(n, v) { el.attrs[n] = v; },
    removeAttribute(n) { delete el.attrs[n]; },
    click() {}, remove() {},
  };
  Object.defineProperty(el, "textContent", {
    get: () => el._text, set: (v) => { el._text = String(v); el.children = []; },
  });
  Object.defineProperty(el, "innerHTML", {
    get: () => el._html, set: (v) => { el._html = String(v); el.children = []; },
  });
  el.isActive = () => cls.has("active");
  return el;
}

function makeSandbox(opts = {}) {
  const els = {}, created = [], alerts = [], charts = {}, fetches = [], qsa = {};
  let now = 0, tid = 0, timers = [];
  const getEl = (id) => els[id] || (els[id] = makeEl(id));
  const documentElement = { lang: "" };
  const store = {};
  const ctx = {
    console, AbortController,
    setTimeout: (f, ms) => { const id = ++tid; timers.push({ id, t: now + ms, f }); return id; },
    clearTimeout: (id) => { timers = timers.filter((x) => x.id !== id); },
    alert: (m) => alerts.push(m),
    location: { href: "http://localhost/", search: opts.search || "" },
    navigator: { clipboard: { writeText() {} } },
    URL: { createObjectURL: () => "blob:fake", revokeObjectURL() {} },
    document: {
      documentElement,
      body: makeEl("body", "BODY"),
      getElementById: getEl,
      addEventListener() {},
      querySelectorAll: (sel) => qsa[sel] || [],
      createElement: (tag) => { const e = makeEl("", tag.toUpperCase()); created.push(e); return e; },
    },
    L: { divIcon: () => ({}), marker: () => ({ addTo() { return this; }, on() {}, setLatLng() {} }) },
    Chart: function (canvas, cfg) { charts[canvas.id] = cfg; this.destroy = () => {}; },
    fetch: (url, o = {}) => new Promise((resolve, reject) => {
      fetches.push({ url, opts: o, resolve, reject });
      if (o.signal) o.signal.addEventListener("abort", () =>
        reject(Object.assign(new Error("aborted"), { name: "AbortError" })));
    }),
  };
  if (opts.localStorage === "throw") {
    ctx.localStorage = {
      getItem() { throw new Error("denied"); },
      setItem() { throw new Error("denied"); },
    };
  } else if (opts.localStorage !== "none") {
    Object.assign(store, opts.store || {});
    ctx.localStorage = {
      getItem: (k) => (k in store ? store[k] : null),
      setItem: (k, v) => { store[k] = String(v); },
    };
  }
  ctx.window = ctx;
  vm.createContext(ctx);
  vm.runInContext(I18N_SRC, ctx, { filename: "i18n.js" });
  if (opts.app) vm.runInContext(APP_SRC, ctx, { filename: "app.js" });
  const sb = {
    ctx, els, created, alerts, charts, fetches, qsa, store, documentElement,
    el: getEl,
    ev: (code) => vm.runInContext(code, ctx),
    flush: async () => { for (let i = 0; i < 5; i++) await new Promise((r) => setImmediate(r)); },
    advance: async (ms) => {
      const end = now + ms;
      for (;;) {
        timers.sort((a, b) => a.t - b.t);
        const nxt = timers[0];
        if (!nxt || nxt.t > end) break;
        now = nxt.t; timers.shift(); nxt.f();
        await sb.flush();
      }
      now = end;
      await sb.flush();
    },
    // ko'rinadigan barcha matn: elementlar matni/HTML, atributlar, alertlar, grafik yozuvlari
    dump: () => {
      const parts = [];
      const add = (e) => {
        parts.push(e._text, e._html);
        Object.entries(e.attrs).forEach(([k, v]) => { if (k !== "data-i18n" && k !== "data-i18n-attr") parts.push(String(v)); });
      };
      Object.values(els).forEach(add);
      created.forEach(add);
      alerts.forEach((a) => parts.push(a));
      Object.values(charts).forEach((c) => parts.push(JSON.stringify(c.data.datasets.map((d) => d.label)),
        JSON.stringify(Object.values(c.options.scales).map((s) => s.title && s.title.text))));
      return parts.join("\n");
    },
  };
  return sb;
}

// ---------------------------------------------------------------- yordamchilar
const DEPTHS = ["0-5cm", "5-15cm", "15-30cm", "30-60cm", "60-100cm"];
const v = (x) => ({ value: x });
function layer(o = {}) {
  return Object.assign({
    phh2o: v(7.8), soc: v(12), gumus: v(2.07), nitrogen: v(1), cec: v(18), bdod: v(1.3),
    clay: v(20), sand: v(40), silt: v(40),
  }, o);
}
function cropItem(i, extra = {}) {
  return Object.assign({
    ekin: "Crop" + i, percent: 90 - i, status: i === 0 ? "optimal" : (i === 1 ? "low" : "moderate"),
    s_final: 0.9, k_hard: 1, sim: 0.9, libix: 0.9, izoh: "ok",
  }, extra);
}
function soilData(opts = {}) {
  const layers = {};
  DEPTHS.forEach((d) => { layers[d] = layer(opts.layer || {}); });
  const rbd = {};
  ["0-5cm", "30-60cm"].forEach((d) => {
    rbd[d] = {
      crop_suitability: [cropItem(0), cropItem(1), cropItem(2, { status: "rejected", s_final: 0, k_hard: 0 })],
      profile: { ph: 7.8, gumus: 2.07, usda: "Loam", milliy_nom: "Name", milliy_sinf: 2 },
      warnings: [], ec: opts.ec === undefined ? 3.2 : opts.ec,
    };
  });
  return {
    status: "success",
    data: {
      coordinates: { lat: 41.5, lon: 69.5 }, zone_name: "ISRIC", source_note: "note", layers,
      salinity: { available: true, ec_0_30: 3.2, esp_0_30: 5, masofa_km: 2, saline_share_pct: 10 },
      assessment: {
        weights: { ph: 0.4, gumus: 0.3, tekstura: 0.3, ec: 0.2, bdod: 0.1, azot: 0.1 },
        weighted_profile: { ph: 7.8, gumus: 2.07, gil: 20, qum: 40, chang: 40 },
        texture: null, recommendations_by_depth: rbd, recommendation_errors: { "5-15cm": "reason" },
      },
    },
  };
}
const resp = (status, body) => ({ ok: status >= 200 && status < 300, status, json: async () => body, blob: async () => ({ size: 1 }) });
const recommendBody = () => ({
  status: "success", yer_turi: "lalmi", iqlim: { used: true, message: "Climate ok." },
  weights: { ph: 0.2, gumus: 0.1, tekstura: 0.1, harorat: 0.2, sovuqsiz: 0.2, suv: 0.2 },
  profile: { ph: 7.8, gumus: 2.07, usda: "Loam", milliy_nom: "Name", milliy_sinf: 2 },
  crop_suitability: [cropItem(0, {
    iqlim_ishlatildi: true, mu_ec: 0.9, mu_harorat: 0.8, t_mavsum: 20, mu_sovuqsiz: 0.7, mu_suv: 0.6, p_mavsum: 300,
    korsatkichlar: { gdd10: 1500, et0_mm: 900, suv_balansi_mm: -400, issiq_kunlar: 20 },
  })],
});
const weatherBody = () => ({
  status: "success",
  weather: {
    normals: { available: true, metrics: { t_mean_c: 14, precip_mm: 300, frost_free_days_p10: 150 } },
    recent: {
      available: true, period: { start: "2026-01-01", end: "2026-09-30" }, metrics: { t_mean_c: 15 },
      monthly: { t: [1, 2, 3], p: [10, 20, 30], e: [5, 6, 7], h: [0, 0, 1] },
    },
    forecast: {
      available: true, months: ["2026-10", "2026-11"], init: "2026-10", cell_lat: 41.5, cell_lon: 69.5,
      monthly: { t: [10, 5], p: [20, 30], e: [40, 20] }, source: { name: "SEAS5", type: "forecast", resolution: "1 deg" },
    },
    source: { name: "ERA5-Land", type: "reanalysis", resolution: "11 km", et0_method: "Hargreaves", attribution: "Copernicus" },
    location: { cell_lat: 41.5, cell_lon: 69.5, elevation_m: 400 },
  },
});

// to'liq oqim: tuproq + tavsiya + ob-havo javoblari qabul qilinadi
async function loadAll(sb, soil = soilData()) {
  sb.ev("fetchSoilData(41.5, 69.5)");
  await sb.flush();
  sb.fetches[0].resolve(resp(200, soil));
  await sb.flush();
  for (const f of sb.fetches.slice(1)) {
    if (f.url.startsWith("/api/recommend")) f.resolve(resp(200, recommendBody()));
    else if (f.url.startsWith("/api/weather")) f.resolve(resp(200, weatherBody()));
  }
  await sb.flush();
}

// ---------------------------------------------------------------- test runner
const tests = [];
const test = (name, fn) => tests.push({ name, fn });

test("(a) uz va en kalit to'plamlari teng", () => {
  const { I18N } = require(I18N_JS);
  const uz = Object.keys(I18N.uz).sort(), en = Object.keys(I18N.en).sort();
  assert.deepStrictEqual(uz.filter((k) => !en.includes(k)), [], "en da yo'q kalitlar");
  assert.deepStrictEqual(en.filter((k) => !uz.includes(k)), [], "uz da yo'q kalitlar");
  assert.ok(uz.length > 100);
  uz.forEach((k) => { assert.ok(String(I18N.uz[k]).length > 0 && String(I18N.en[k]).length > 0, "bo'sh: " + k); });
});

test("(a2) har kalitda {param} lar uz va en da bir xil", () => {
  const { I18N } = require(I18N_JS);
  const ph = (s) => (String(s).match(/\{\w+\}/g) || []).sort().join(",");
  // tex_display: en da {usda} ataylab tushiriladi (nom allaqachon inglizcha)
  const bad = Object.keys(I18N.uz).filter((k) => k !== "tex_display" && k in I18N.en && ph(I18N.uz[k]) !== ph(I18N.en[k]));
  assert.deepStrictEqual(bad, []);
});

test("(b) setLang('en'): t() inglizcha, getLang()==='en', localStorage ga yozilgan, <html lang>", () => {
  const sb = makeSandbox();
  assert.strictEqual(sb.ev("getLang()"), "uz");
  assert.strictEqual(sb.ev("t('btn_analyze')"), "Tahlil");
  assert.strictEqual(sb.ev("setLang('en')"), "en");
  assert.strictEqual(sb.ev("getLang()"), "en");
  assert.strictEqual(sb.ev("t('btn_analyze')"), "Analyze");
  assert.strictEqual(sb.store.lang, "en");
  assert.strictEqual(sb.documentElement.lang, "en");
  sb.ev("setLang('uz')");
  assert.strictEqual(sb.ev("t('btn_analyze')"), "Tahlil");
  assert.strictEqual(sb.documentElement.lang, "uz");
});

test("(b2) t() params: {name} almashtiriladi, yo'q param joyida qoladi, 0 qiymat saqlanadi", () => {
  const sb = makeSandbox();
  assert.strictEqual(sb.ev("t('fc_sub', {n: 6})"), "Prognoz (keyingi 6 oy)");
  assert.strictEqual(sb.ev("t('fc_sub', {n: 0})"), "Prognoz (keyingi 0 oy)");
  assert.strictEqual(sb.ev("t('fc_sub')"), "Prognoz (keyingi {n} oy)");
  sb.ev("setLang('en')");
  assert.strictEqual(sb.ev("t('fc_sub', {n: 6})"), "Forecast (next 6 months)");
});

test("(c) noma'lum kalit -> kalitning o'zi (undefined emas); en da yo'q kalit -> uz matn", () => {
  const sb = makeSandbox();
  assert.strictEqual(sb.ev("t('no_such_key_xyz')"), "no_such_key_xyz");
  sb.ev("setLang('en')");
  assert.strictEqual(sb.ev("t('no_such_key_xyz')"), "no_such_key_xyz");
  assert.strictEqual(sb.ev("t('constructor')"), "constructor");
  assert.strictEqual(sb.ev("t('toString')"), "toString");
  sb.ev("delete I18N.en.btn_analyze");
  assert.strictEqual(sb.ev("t('btn_analyze')"), "Tahlil");
});

test("(c2) noma'lum til setLang('fr') -> 'uz'; bo'sh/null/undefined ham", () => {
  const sb = makeSandbox();
  sb.ev("setLang('en')");
  assert.strictEqual(sb.ev("setLang('fr')"), "uz");
  assert.strictEqual(sb.ev("getLang()"), "uz");
  assert.strictEqual(sb.store.lang, "uz");
  sb.ev("setLang('en')");
  for (const bad of ["''", "null", "undefined", "'EN'", "123"]) {
    sb.ev("setLang('en')");
    assert.strictEqual(sb.ev(`setLang(${bad})`), "uz", bad);
  }
});

test("(d) localStorage throw qilsa ham ishlaydi; localStorage umuman yo'q bo'lsa ham", () => {
  for (const ls of ["throw", "none"]) {
    const sb = makeSandbox({ localStorage: ls });
    assert.strictEqual(sb.ev("getLang()"), "uz");
    assert.strictEqual(sb.ev("setLang('en')"), "en");
    assert.strictEqual(sb.ev("t('btn_analyze')"), "Analyze");
  }
});

test("ustuvorlik: ?lang= > localStorage > 'uz'; noto'g'ri ?lang= e'tiborsiz", () => {
  assert.strictEqual(makeSandbox().ev("getLang()"), "uz");
  assert.strictEqual(makeSandbox({ store: { lang: "en" } }).ev("getLang()"), "en");
  assert.strictEqual(makeSandbox({ store: { lang: "en" }, search: "?lang=uz" }).ev("getLang()"), "uz");
  assert.strictEqual(makeSandbox({ store: { lang: "uz" }, search: "?x=1&lang=en" }).ev("getLang()"), "en");
  assert.strictEqual(makeSandbox({ store: { lang: "en" }, search: "?lang=fr" }).ev("getLang()"), "en");
  assert.strictEqual(makeSandbox({ store: { lang: "fr" }, search: "?lang=fr" }).ev("getLang()"), "uz");
});

test("DOM: data-i18n va data-i18n-attr yangilanadi, UZ/EN tugmasi active, qayta chizish callback chaqiriladi", () => {
  const sb = makeSandbox();
  const a = makeEl("a"); a.attrs["data-i18n"] = "btn_analyze";
  const b = makeEl("b"); b.attrs["data-i18n-attr"] = "placeholder:ph_lat;title:title_csv; bad ;aria-label:lang_switch";
  const bu = makeEl("bu"); bu.attrs["data-set-lang"] = "uz";
  const be = makeEl("be"); be.attrs["data-set-lang"] = "en";
  sb.qsa["[data-i18n]"] = [a];
  sb.qsa["[data-i18n-attr]"] = [b];
  sb.qsa["[data-set-lang]"] = [bu, be];
  sb.ev("globalThis.__cb = 0; onLangChange(() => { globalThis.__cb += 1; })");
  sb.ev("setLang('en')");
  assert.strictEqual(a.textContent, "Analyze");
  assert.strictEqual(b.attrs.placeholder, "Latitude (Lat)");
  assert.strictEqual(b.attrs.title, "Download Excel / CSV");
  assert.strictEqual(b.attrs["aria-label"], "Til / Language");
  assert.strictEqual(be.isActive(), true);
  assert.strictEqual(bu.isActive(), false);
  assert.strictEqual(sb.ev("globalThis.__cb"), 1);
  sb.ev("setLang('uz')");
  assert.strictEqual(a.textContent, "Tahlil");
  assert.strictEqual(b.attrs.placeholder, "Kenglik (Lat)");
  assert.strictEqual(sb.ev("globalThis.__cb"), 2);
});

test("callback xato tashlasa ham keyingilari chaqiriladi va setLang yiqilmaydi", () => {
  const sb = makeSandbox();
  sb.ev("globalThis.__ok = 0; onLangChange(() => { throw new Error('x'); }); onLangChange(() => { globalThis.__ok = 1; })");
  const origErr = console.error; console.error = () => {};
  try { assert.strictEqual(sb.ev("setLang('en')"), "en"); } finally { console.error = origErr; }
  assert.strictEqual(sb.ev("globalThis.__ok"), 1);
});

test("(e) en qiymatlarida o'zbekcha qoldiq yo'q (apostrof, o‘/g‘, ʻ, o'zbekcha so'zlar)", () => {
  const { I18N } = require(I18N_JS);
  const bad = [];
  Object.entries(I18N.en).forEach(([k, val]) => {
    if (UZ_APOS.test(val)) bad.push(`${k}: apostrof -> ${val}`);
    else if (UZ_WORDS.test(val)) bad.push(`${k}: o'zbekcha so'z -> ${val}`);
  });
  assert.deepStrictEqual(bad, []);
});

test("(e2) mavjud kalitlarda uz qiymati en bilan farq qilishi: faqat ruxsat etilgan bir xil qiymatlar", () => {
  const { I18N } = require(I18N_JS);
  const same = Object.keys(I18N.uz).filter((k) => I18N.uz[k] === I18N.en[k]);
  // bir xil bo'lishi mumkin: belgilar, birliklar, umumiy atamalar
  const allowed = new Set(["w_ph", "w_ec", "u_degc", "u_mm", "mon_3", "mon_4", "mon_5", "tex_cat_init", "b_ph_init",
    "badge_opt", "chip_ec", "mr_e", "th_soc", "th_n", "wr_et0", "lang_switch", "mon_1", "mon_2", "mon_6", "mon_7", "mon_8",
    "mon_9", "mon_10", "mon_11", "mon_12"]);
  const unexpected = same.filter((k) => !allowed.has(k) && String(I18N.uz[k]).length > 12);
  assert.deepStrictEqual(unexpected, [], "tarjima qilinmagan ko'rinadi");
});

test("(f1) app.js da qotib qolgan o'zbekcha ko'rinadigan matn qolmagan (statik skan)", () => {
  const offenders = [];
  APP_SRC.split("\n").forEach((line, i) => {
    if (/^\s*(\/\/|\/\*|\*)/.test(line)) return;
    if (line.includes("console.") || line.includes("usda:")) return;      // log va TEXTURE_DICT (uz maydoni zaxira)
    const code = line.replace(/\s\/\/.*$/, "");
    if (/"[^"\n]*[A-Za-z][ʻ'’‘][A-Za-z][^"\n]*"/.test(code) || /`[^`\n]*[A-Za-z][ʻ'’‘][A-Za-z][^`\n]*`/.test(code)) {
      offenders.push(`${i + 1}: ${code.trim()}`);
    }
  });
  assert.deepStrictEqual(offenders, []);
});

test("(f2) app.js va index.html dagi barcha t('kalit') / data-i18n kalitlari lug'atda bor", () => {
  const { I18N } = require(I18N_JS);
  const html = fs.readFileSync(HTML, "utf8");
  const keys = new Set();
  for (const m of APP_SRC.matchAll(/\bt\("([a-z0-9_]+)"/g)) { if (!m[1].endsWith("_")) keys.add(m[1]); }   // "tex_" + key dinamik
  for (const m of APP_SRC.matchAll(/"((?:wr|u|mr|base)_[a-z0-9_]+)"/g)) keys.add(m[1]);
  for (const m of html.matchAll(/data-i18n="([^"]+)"/g)) keys.add(m[1]);
  for (const m of html.matchAll(/data-i18n-attr="([^"]+)"/g)) {
    m[1].split(";").forEach((p) => { if (p.includes(":")) keys.add(p.split(":")[1].trim()); });
  }
  for (let i = 1; i <= 12; i++) keys.add("mon_" + i);
  ["clay", "sandy_clay", "silty_clay", "sandy_clay_loam", "clay_loam", "silty_clay_loam", "sand", "loamy_sand",
    "sandy_loam", "loam", "silt_loam", "silt"].forEach((k) => { keys.add("tex_" + k); keys.add("texcat_" + k); });
  const missing = [...keys].filter((k) => !(k in I18N.uz) || !(k in I18N.en));
  assert.deepStrictEqual(missing, []);
  assert.ok(keys.size > 100);
});

test("(f3) index.html: i18n.js app.js dan oldin, app.js ?v=2.4.0, UZ/EN tugmasi, uz matn saqlangan", () => {
  const html = fs.readFileSync(HTML, "utf8");
  assert.ok(html.indexOf("/static/js/i18n.js?v=2.3.2") > 0);
  assert.ok(html.indexOf("/static/js/i18n.js") < html.indexOf("/static/js/app.js"));
  assert.ok(html.includes("style.css?v=2.3.1") && html.includes("app.js?v=2.4.0"));
  assert.ok(!html.includes("v=2.2.1"));
  assert.ok(html.includes('data-set-lang="uz"') && html.includes('data-set-lang="en"'));
  assert.ok(html.includes('<html lang="uz">'));
  // HTML ichidagi asl o'zbekcha matn data-i18n li elementda saqlangan va lug'atning uz qiymatiga teng
  const { I18N } = require(I18N_JS);
  const re = /data-i18n="([^"]+)"[^>]*>([^<]*)</g;
  const diffs = [];
  for (const m of html.matchAll(re)) {
    const txt = m[2].replace(/\s+/g, " ").trim();
    const exp = String(I18N.uz[m[1]]).replace(/\s+/g, " ").trim();
    if (txt && txt !== exp) diffs.push(`${m[1]}: html="${txt}" uz="${exp}"`);
  }
  assert.deepStrictEqual(diffs, []);
});

test("(f4) app.js en da render: ko'rinadigan matnda o'zbekcha belgi/so'z yo'q (server matnlari hisobga olinmaydi)", async () => {
  const { I18N } = require(I18N_JS);
  const sb = makeSandbox({ app: true });
  sb.ev("setLang('en')");
  await loadAll(sb);
  const dumps = [sb.dump()];
  // pH / gumus / EC tarmoqlari va turli qatlamlar
  for (const [ph, hum, ec] of [[5.5, 0.5, 17], [7.0, 1.0, 9], [7.8, 1.5, 5], [8.5, 2.5, 2.5], [7.0, 1.0, 0.5]]) {
    sb.ev(`currentSoilData = ${JSON.stringify(soilData({ layer: { phh2o: v(ph), gumus: v(hum) }, ec }).data)}`);
    for (const d of ["0-5cm", "5-15cm", "30-60cm", "60-100cm", "0-30cm"]) {
      sb.ev(`currentSelectedDepth = "${d}"`);
      sb.ev(`updateDepthMetrics("${d}"); renderCropRecommendations(currentSoilData.assessment, "${d}")`);
    }
    dumps.push(sb.dump());
  }
  sb.ev(`currentSoilData.layers["0-5cm"] = {}; updateDepthMetrics("0-5cm")`);
  dumps.push(sb.dump());
  sb.ev(`currentSoilData.assessment.weighted_profile = {}; updateDepthMetrics("0-30cm")`);
  dumps.push(sb.dump());
  sb.ev(`showAllCrops = true; renderCropRecommendations(currentSoilData.assessment, "0-5cm")`);
  dumps.push(sb.dump());
  // xato holatlari
  sb.ev(`renderWeatherCard(null, "error")`); dumps.push(sb.dump());
  sb.ev(`renderWeatherCard({normals:{}, recent:{}, forecast:{}}, "ready")`); dumps.push(sb.dump());
  sb.ev(`renderWeatherCard({normals:{}, recent:{available:false}, forecast:{available:true, months:["2026-10"], monthly:{t:[1]}}}, "ready")`); dumps.push(sb.dump());
  sb.ev(`renderSalinityInfo(null)`); dumps.push(sb.dump());
  sb.ev(`climateState = "error"; refreshCropView()`); dumps.push(sb.dump());
  sb.ev(`currentLandType = "sugoriladigan"; currentRecommendation = null; climateState = "ready"; refreshCropView()`); dumps.push(sb.dump());
  // tarmoq xatolari (banner), 404 (tuproq yo'q), vaqt tugashi
  const sb2 = makeSandbox({ app: true });
  sb2.ev("setLang('en')");
  sb2.ev("fetchSoilData(1, 1)"); await sb2.flush();
  sb2.fetches[0].resolve(resp(404, { detail: "x" })); await sb2.flush();
  dumps.push(sb2.dump());
  sb2.ev("fetchSoilData(2, 2)"); await sb2.flush();
  sb2.fetches[1].reject(new Error("net")); await sb2.flush();
  const origErr = console.error; console.error = () => {};
  try { dumps.push(sb2.dump()); } finally { console.error = origErr; }
  sb2.ev("fetchSoilData(3, 3)"); await sb2.advance(100500);
  dumps.push(sb2.dump());
  sb2.ev("fetchSoilData(4, 4)"); await sb2.flush();
  sb2.fetches[sb2.fetches.length - 1].resolve(resp(500, {})); await sb2.flush();
  dumps.push(sb2.dump());
  sb2.ev("fetchSoilData(5, 5)"); await sb2.flush();
  sb2.fetches[sb2.fetches.length - 1].resolve(resp(200, { status: "error" })); await sb2.flush();
  dumps.push(sb2.dump());

  const all = dumps.join("\n");
  assert.ok(all.includes("Not calculated for this layer") && all.includes("Weather data not loaded"), "inglizcha matn chiqmadi");
  assert.ok(!UZ_APOS.test(all.replace(/\/api\/[^\s]*/g, "")), "o'zbekcha apostrof: " + (all.match(/.{20}[A-Za-z][ʻʼ'’‘][A-Za-z].{20}/) || [""])[0]);
  const leftovers = [];
  Object.keys(I18N.uz).forEach((k) => {
    const uz = String(I18N.uz[k]);
    if (uz !== I18N.en[k] && uz.length >= 4 && !/\{\w+\}/.test(uz) && all.includes(uz)) leftovers.push(`${k}: ${uz}`);
  });
  assert.deepStrictEqual(leftovers, []);
});

test("(g) til almashganda oxirgi natija xotiradan qayta chiziladi: qayta fetch YO'Q", async () => {
  const sb = makeSandbox({ app: true });
  await loadAll(sb);
  sb.ev(`currentSelectedDepth = "0-30cm"`);
  sb.ev(`renderSoilData(currentSoilData)`);
  const other = () => sb.fetches.filter((f) => !f.url.startsWith("/api/recommend")).length;
  const nFetch = other();
  const nRec = () => sb.fetches.filter((f) => f.url.startsWith("/api/recommend")).length;
  const nRec0 = nRec();
  assert.ok(sb.el("humusStock").textContent.includes("t/ga"));
  assert.ok(sb.el("badgeEc").textContent.length > 0);
  assert.ok(sb.el("weatherTableWrap").innerHTML.includes("Yan"));
  const uzWx = sb.el("weatherTableWrap").innerHTML;
  assert.ok(uzWx.includes("Oylar bo'yicha"));
  assert.ok(sb.el("cropList").innerHTML.includes("Harorat μ"));
  const zone = sb.el("zoneName").textContent;
  const crop0 = "Crop0";

  sb.ev("setLang('en')");
  await sb.flush();
  const soilNew = sb.fetches.filter((f) => f.url.startsWith("/api/soil"));
  assert.strictEqual(other(), nFetch + 1, "faqat /api/soil (assessment) qayta so'raladi, ob-havo emas");
  assert.ok(/[?&]lang=en(&|$)/.test(soilNew[soilNew.length - 1].url), soilNew[soilNew.length - 1].url);
  assert.strictEqual(nRec(), nRec0 + 1, "tavsiya tilga qarab bir marta qayta so'raladi");
  assert.ok(sb.fetches.filter((f) => f.url.startsWith("/api/recommend")).pop().url.includes("&lang=en"));
  assert.ok(sb.el("humusStock").textContent.includes("t/ha"), sb.el("humusStock").textContent);
  assert.ok(sb.el("weatherTableWrap").innerHTML.includes("By month (current year)"));
  assert.ok(sb.el("weatherTableWrap").innerHTML.includes("Jan"));
  assert.ok(sb.el("weatherTableWrap").innerHTML.includes("Forecast (next 2 months)"));
  assert.ok(sb.el("cropList").innerHTML.includes("Temperature μ"));
  assert.ok(sb.el("cropList").innerHTML.includes(crop0), "server matni (ekin nomi) saqlanishi kerak");
  assert.ok(sb.el("recDepthSubtitle").textContent.startsWith("Selected layer"));
  assert.ok(sb.el("climateNote").textContent.startsWith("Climate ok. Land type: rainfed."), sb.el("climateNote").textContent);
  assert.ok(sb.el("calcWeightsVal").textContent.includes("Frost-free"));
  assert.strictEqual(sb.el("zoneName").textContent, zone, "server matni (zona nomi) o'zgarmasligi kerak");
  assert.strictEqual(sb.el("sourceNote").textContent, "note");
  assert.strictEqual(sb.el("recMethodBadge").textContent, "Soil + climate");
  assert.ok(sb.el("salinityInfo").innerHTML.includes("Soil salinity (0-30 cm)"));
  assert.ok(sb.charts.depthProfileChart.data.datasets[0].label === "pH level");
  assert.strictEqual(sb.el("valEc").textContent, "3.20");     // raqamlar o'zgarmaydi

  sb.ev("setLang('uz')");
  await sb.flush();
  assert.strictEqual(other(), nFetch + 2, "uz ga qaytganda /api/soil yana bir marta so'raladi");
  assert.strictEqual(nRec(), nRec0 + 2);
  assert.ok(sb.fetches.filter((f) => f.url.startsWith("/api/recommend")).pop().url.includes("&lang=uz"));
  assert.ok(/[?&]lang=uz(&|$)/.test(sb.fetches.filter((f) => f.url.startsWith("/api/soil")).pop().url));
  assert.ok(sb.el("humusStock").textContent.includes("t/ga"));
  assert.ok(sb.el("weatherTableWrap").innerHTML.includes("Oylar bo'yicha"));
  assert.ok(sb.charts.depthProfileChart.data.datasets[0].label === "pH darajasi");
});

test("(g2) 'tuproq yo'q' holatida til almashsa matn tilga mos; ob-havo xabari qayta chizilmaydi", async () => {
  const sb = makeSandbox({ app: true });
  sb.ev("fetchSoilData(1, 1)"); await sb.flush();
  sb.fetches[0].resolve(resp(404, { detail: "x" })); await sb.flush();
  assert.ok(sb.el("textureName").textContent.startsWith("Bu nuqtada"));
  const n = sb.fetches.length;
  sb.ev("setLang('en')");
  assert.ok(sb.el("textureName").textContent.startsWith("No soil data at this point"), sb.el("textureName").textContent);
  assert.strictEqual(sb.el("weatherMessage").style.display, "none");
  assert.strictEqual(sb.fetches.length, n);
});

test("(g3) UZ tugmasi bosilganda setLang chaqiriladi (app.js ulaydi)", () => {
  const sb = makeSandbox({ app: true });
  const be = makeEl("be"); be.attrs["data-set-lang"] = "en";
  sb.qsa["[data-set-lang]"] = [be];
  sb.ev("setupEventListeners()");
  assert.strictEqual(be.handlers.click.length, 1);
  be.handlers.click[0]();
  assert.strictEqual(sb.ev("getLang()"), "en");
});

test("(h1) setLang: har almashishda eski grafik 1 marta destroy, faol grafiklar ko'paymaydi", async () => {
  const sb = makeSandbox({ app: true });
  sb.ctx.__live = 0; sb.ctx.__destroyed = 0;
  sb.ev(`Chart = function (canvas, cfg) { __live++; this.destroy = () => { __destroyed++; __live--; }; }`);
  await loadAll(sb);
  assert.strictEqual(sb.ctx.__live, 1);
  const d0 = sb.ctx.__destroyed;
  sb.ev("setLang('en')"); await sb.flush();
  assert.strictEqual(sb.ctx.__destroyed - d0, 1);
  assert.strictEqual(sb.ctx.__live, 1);
  sb.ev("setLang('uz')"); await sb.flush();
  assert.strictEqual(sb.ctx.__destroyed - d0, 2);
  assert.strictEqual(sb.ctx.__live, 1);
});

test("(h2) setLang 2 marta: qatlam boshqaruvi bitta qoladi (eskisi remove qilinadi)", () => {
  const sb = makeSandbox({ app: true });
  sb.ctx.__active = 0; sb.ctx.__created = 0;
  sb.ev(`L.control = { layers: () => { __created++; __active++; const c = { remove() { __active--; }, addTo() { return c; } }; return c; } };
         map = {}; baseLayerDefs = [["wx_normals_head", {}]]; buildLayersControl();`);
  assert.strictEqual(sb.ctx.__active, 1);
  sb.ev("setLang('en')");
  sb.ev("setLang('uz')");
  assert.strictEqual(sb.ctx.__active, 1, "faol boshqaruvlar soni");
  assert.ok(sb.ctx.__created >= 2, "til almashganda qayta qurilishi kerak");
});

test("(h3) XSS: ekin kartalarida xom <img yo'q (sim, libix, s_final, ekin, izoh, warnings)", async () => {
  const bad = '"><img src=x onerror=alert(1)>';
  const soil = soilData();
  Object.values(soil.data.assessment.recommendations_by_depth).forEach((r) => {
    r.crop_suitability = [cropItem(0, { sim: bad, libix: bad, s_final: bad, ekin: bad, izoh: bad })];
    r.warnings = [bad];
  });
  const sb = makeSandbox({ app: true });
  await loadAll(sb, soil);
  sb.ev(`currentSelectedDepth = "0-5cm"`);
  sb.ev(`renderSoilData(currentSoilData)`);
  const html = sb.el("cropList").innerHTML;
  assert.ok(html.includes("&lt;img"), "tarkib ekranlangan holda ko'rinishi kerak");
  assert.ok(!html.includes("<img"), html.slice(0, 300));
  Object.values(sb.els).forEach((e) => assert.ok(!String(e._html).includes("<img"), e.id));
});

(async () => {
  let failed = 0;
  for (const tc of tests) {
    try { await tc.fn(); console.log("PASS  " + tc.name); }
    catch (e) {
      failed += 1;
      console.log("FAIL  " + tc.name + "\n        " + String((e && e.message) || e).split("\n").slice(0, 6).join("\n        "));
    }
  }
  console.log(`\n${tests.length - failed}/${tests.length} o'tdi`);
  process.exit(failed ? 1 : 0);
})();
