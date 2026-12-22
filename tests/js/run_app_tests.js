/*
 * static/js/app.js uchun xulq (behavior) testlari.
 * Faqat Node ichki modullari (vm, assert, fs) ishlatiladi - qo'shimcha paket kerak emas.
 * Ishga tushirish:  node tests/js/run_app_tests.js
 * Tekstura tengligi testi uchun TEXTURE_EXPECTED=<json yo'li> beriladi (pytest o'rami beradi).
 * Chiqish kodi: 0 = hammasi o'tdi, 1 = kamida bittasi yiqildi.
 */
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const assert = require("assert");

const APP_JS = path.join(__dirname, "..", "..", "static", "js", "app.js");
const APP_SRC = fs.readFileSync(APP_JS, "utf8");
const I18N_SRC = fs.readFileSync(path.join(__dirname, "..", "..", "static", "js", "i18n.js"), "utf8");

// ---------------------------------------------------------------- fake DOM
function makeEl(id, tagName = "DIV") {
  const cls = new Set();
  const el = {
    id, tagName, style: {}, children: [], value: "", handlers: {}, attrs: {}, clicked: 0,
    _text: "", _html: "",
    classList: {
      add: (c) => cls.add(c), remove: (c) => cls.delete(c), contains: (c) => cls.has(c),
    },
    addEventListener(type, fn) { (el.handlers[type] = el.handlers[type] || []).push(fn); },
    appendChild(c) { el.children.push(c); return c; },
    getAttribute(n) { return el.attrs[n]; },
    setAttribute(n, v) { el.attrs[n] = v; },
    click() { el.clicked += 1; },
    remove() {},
  };
  Object.defineProperty(el, "textContent", {
    get: () => el._text,
    set: (v) => { el._text = String(v); el.children = []; },
  });
  Object.defineProperty(el, "innerHTML", {
    get: () => el._html,
    set: (v) => { el._html = String(v); el.children = []; },
  });
  el.isActive = () => cls.has("active");
  return el;
}

// ---------------------------------------------------------------- sandbox
function makeSandbox() {
  const els = {};
  const created = [];
  const alerts = [];
  const charts = {};
  const fetches = [];
  const qsa = {};
  let now = 0, tid = 0, timers = [];

  const getEl = (id) => els[id] || (els[id] = makeEl(id));
  const location = { href: "http://localhost/" };

  const ctx = {
    console,
    AbortController,
    setTimeout: (f, ms) => { const id = ++tid; timers.push({ id, t: now + ms, f }); return id; },
    clearTimeout: (id) => { timers = timers.filter((x) => x.id !== id); },
    alert: (m) => alerts.push(m),
    location,
    navigator: { clipboard: { writeText() {} } },
    URL: { createObjectURL: () => "blob:fake", revokeObjectURL() {} },
    document: {
      body: makeEl("body", "BODY"),
      getElementById: getEl,
      addEventListener() {},
      querySelectorAll: (sel) => qsa[sel] || [],
      createElement: (tag) => { const e = makeEl("", tag.toUpperCase()); created.push(e); return e; },
    },
    L: {
      divIcon: () => ({}),
      marker: () => ({ addTo() { return this; }, on() {}, setLatLng() {} }),
    },
    Chart: function (canvas, cfg) {
      charts[canvas.id] = cfg;
      this.destroy = () => {};
    },
    fetch: (url, opts = {}) => new Promise((resolve, reject) => {
      const rec = { url, opts, resolve, reject };
      fetches.push(rec);
      if (opts.signal) {
        opts.signal.addEventListener("abort", () =>
          reject(Object.assign(new Error("aborted"), { name: "AbortError" })));
      }
    }),
  };
  ctx.window = ctx;
  vm.createContext(ctx);
  vm.runInContext(I18N_SRC, ctx, { filename: "i18n.js" });   // app.js dan oldin (t, setLang, ...)
  vm.runInContext(APP_SRC, ctx, { filename: "app.js" });

  const sb = {
    ctx, els, created, alerts, charts, fetches, location, qsa,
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
  };
  return sb;
}

// ---------------------------------------------------------------- yordamchi ma'lumotlar
const DEPTHS = ["0-5cm", "5-15cm", "15-30cm", "30-60cm", "60-100cm"];
const v = (x) => ({ value: x });
function layer(o = {}) {
  return Object.assign({
    phh2o: v(7.8), soc: v(12), gumus: v(2.07), nitrogen: v(1), cec: v(18), bdod: v(1.3),
    clay: v(20), sand: v(40), silt: v(40),
  }, o);
}
function soilData(lat, lon, opts = {}) {
  const layers = {};
  DEPTHS.forEach((d) => { layers[d] = layer(); });
  Object.assign(layers, opts.layers || {});
  return {
    status: "success",
    data: {
      coordinates: { lat, lon }, zone_name: "ISRIC", source_note: "note", layers,
      assessment: Object.assign({
        ph: { grade: "g", advice: "a" }, humus: { grade: "g", advice: "a" },
        recommended_crops: "x", weights: { ph: 0.4, gumus: 0.3, tekstura: 0.3 },
        weighted_profile: { ph: 7.8, gumus: 2.07, gil: 20, qum: 40, chang: 40 },
        recommendations_by_depth: {}, recommendation_errors: {},
      }, opts.assessment || {}),
    },
  };
}
const resp = (status, body) => ({
  ok: status >= 200 && status < 300, status,
  json: async () => body, blob: async () => ({ size: 1 }),
});
function crops(n) {
  return Array.from({ length: n }, (_, i) => ({
    ekin: "Ekin" + i, percent: 90 - i, status: "optimal", s_final: 0.9, k_hard: 1,
    sim: 0.9, libix: 0.9, izoh: "ok",
  }));
}

// ---------------------------------------------------------------- test runner
const tests = [];
const test = (name, fn) => tests.push({ name, fn });

// ===== F1: timerlar bir-birini o'chirmasligi
test("F1a: ikkinchi so'rov 8 s dan keyin 'kechikmoqda' xabarini ko'rsatadi", async () => {
  const sb = makeSandbox();
  sb.ev("fetchSoilData(1, 1)");
  await sb.advance(1000);
  sb.ev("fetchSoilData(2, 2)");
  await sb.advance(8500);
  assert.strictEqual(sb.el("loadingDelayedMsg").style.display, "block");
});

test("F1b: javob bermagan so'rov 100 s da abort bo'ladi, banner + rollback + overlay yopiladi", async () => {
  const sb = makeSandbox();
  sb.ev("fetchSoilData(1, 1)");
  await sb.advance(1000);
  sb.ev("fetchSoilData(2, 2)");
  await sb.advance(99000);
  assert.strictEqual(sb.el("loadingOverlay").isActive(), true, "99 s da hali kutilyapti");
  await sb.advance(2000);
  assert.ok(sb.el("errorBannerText").textContent.includes("Server javob bermadi"),
    "banner matni: " + JSON.stringify(sb.el("errorBannerText").textContent));
  assert.strictEqual(String(sb.el("inputLat").value), "41.2485");
  assert.strictEqual(sb.el("loadingOverlay").isActive(), false);
});

test("F1c: oddiy so'rov 2 s da tugaydi: xabar yo'q, banner yo'q, oxirgi nuqta yangilanadi", async () => {
  const sb = makeSandbox();
  sb.ev("fetchSoilData(41.5, 69.5)");
  await sb.advance(2000);
  sb.fetches[0].resolve(resp(200, soilData(41.5, 69.5)));
  await sb.flush();
  assert.notStrictEqual(sb.el("loadingDelayedMsg").style.display, "block");
  assert.strictEqual(sb.el("errorBanner").style.display, undefined);
  assert.strictEqual(sb.ev("lastSuccessfulLat"), 41.5);
  assert.strictEqual(sb.el("loadingOverlay").isActive(), false);
  await sb.advance(50000);
  assert.strictEqual(sb.el("errorBanner").style.display, undefined, "keyin ham banner chiqmasligi kerak");
});

// ===== til: /api/soil so'roviga lang qo'shiladi (ekin nomlari server tomonda tilga mos)
test("lang: /api/soil URL ida lang bor (uz, so'ng en); til almashganda faqat /api/soil qayta so'raladi", async () => {
  const sb = makeSandbox();
  sb.ev("fetchSoilData(41.5, 69.5)");
  assert.ok(/[?&]lang=uz(&|$)/.test(sb.fetches[0].url), sb.fetches[0].url);
  sb.fetches[0].resolve(resp(200, soilData(41.5, 69.5)));
  await sb.flush();
  sb.ev('setLang("en")');
  await sb.flush();
  const soilReqs = sb.fetches.filter((f) => f.url.startsWith("/api/soil"));
  assert.ok(soilReqs.length >= 2, "til almashganda /api/soil qayta so'ralmadi");
  assert.ok(/[?&]lang=en(&|$)/.test(soilReqs[soilReqs.length - 1].url), soilReqs[soilReqs.length - 1].url);
});

// ===== eski band10 (xulq): oldingi so'rov bekor qilinadi, AbortError jim o'tadi
test("band10: yangi so'rov oldingisini abort qiladi va AbortError uchun banner/alert chiqmaydi", async () => {
  const sb = makeSandbox();
  sb.ev("fetchSoilData(1, 1)");
  sb.ev("fetchSoilData(2, 2)");
  await sb.flush();
  assert.strictEqual(sb.fetches[0].opts.signal.aborted, true);
  assert.strictEqual(sb.fetches[1].opts.signal.aborted, false);
  assert.strictEqual(sb.alerts.length, 0);
  assert.strictEqual(sb.el("errorBanner").style.display, undefined);
  assert.strictEqual(sb.el("loadingOverlay").isActive(), true, "B hali ketmoqda, overlay ochiq turishi kerak");
});

// ===== Olib tashlangan bloklar: DOM va JS da izi yo'q
const INDEX_HTML = fs.readFileSync(path.join(__dirname, "..", "..", "static", "index.html"), "utf8");
test("R1: textureChart / advice-card elementlari HTML va JS da yo'q; btnPrint va texture-card qoladi", async () => {
  for (const id of ["textureChart", "textureChartNote", "phAdvice", "humusAdvice", "cropsAdvice"]) {
    assert.ok(!INDEX_HTML.includes(`id="${id}"`), id + " HTML da qolgan");
    assert.ok(!APP_SRC.includes(`"${id}"`), id + " JS da qolgan");
  }
  assert.ok(!APP_SRC.includes("renderTextureChart") && !APP_SRC.includes("renderAgronomicAdvice"));
  assert.ok(INDEX_HTML.includes('id="btnPrint"') && INDEX_HTML.includes('id="depthProfileChart"'));
  assert.ok(INDEX_HTML.includes('id="textureName"'), "texture-card qolishi kerak");
});

// ===== Sho'rlanish (EC) kartochkasi va jadval ustuni
function ecData(ecs, sal) {
  const d = soilData(41, 69);
  const rbd = {};
  Object.keys(ecs).forEach((k) => { rbd[k] = { ec: ecs[k] }; });
  d.data.assessment.recommendations_by_depth = rbd;
  if (sal !== undefined) d.data.salinity = sal;
  return d.data;
}
function showEc(sb, data, depth) {
  sb.ev("currentSelectedDepth = " + JSON.stringify(depth));
  sb.ev("currentSoilData = " + JSON.stringify(data));
  sb.ev("renderSoilData(currentSoilData)");
}
test("EK1: 0-5cm ec=2.5 -> '2.50' va 'Kuchsiz'; 0-30 tab -> salinity.ec_0_30", async () => {
  const sb = makeSandbox();
  const data = ecData({ "0-5cm": 2.5 }, { available: true, ec_0_30: 5.1 });
  showEc(sb, data, "0-5cm");
  assert.strictEqual(sb.el("valEc").textContent, "2.50");
  assert.strictEqual(sb.el("badgeEc").textContent, "Kuchsiz");
  assert.ok(sb.el("ecNote").textContent.includes("HWSD v2.0"));
  sb.ev("currentSelectedDepth = '0-30cm'; updateDepthMetrics('0-30cm')");
  assert.strictEqual(sb.el("valEc").textContent, "5.10");
  assert.strictEqual(sb.el("badgeEc").textContent, "O'rtacha");
});
test("EK2: chegaralar 2/4/8/16 va past qiymat", async () => {
  const sb = makeSandbox();
  const cls = (x) => sb.ev(`ecClass(${x}).text`);
  assert.strictEqual(cls(1.99), "Sho'rlanmagan");
  assert.strictEqual(cls(0), "Sho'rlanmagan");
  assert.strictEqual(cls(2.0), "Kuchsiz");
  assert.strictEqual(cls(4.0), "O'rtacha");
  assert.strictEqual(cls(8.0), "Kuchli");
  assert.strictEqual(cls(16), "Juda kuchli");
  const sb2 = makeSandbox();
  showEc(sb2, ecData({ "5-15cm": 4.0 }), "5-15cm");
  assert.strictEqual(sb2.el("badgeEc").textContent, "O'rtacha");
  assert.ok(sb2.el("badgeEc").className.includes("badge-warning"));
  showEc(sb2, ecData({ "5-15cm": 16 }), "5-15cm");
  assert.strictEqual(sb2.el("badgeEc").textContent, "Juda kuchli");
});
test("EK3: 30-60cm / 60-100cm -> '-', 'Ma'lumot yo'q', 'HWSD faqat 0–40 sm'", async () => {
  const sb = makeSandbox();
  showEc(sb, ecData({ "0-5cm": 3 }), "30-60cm");
  assert.strictEqual(sb.el("valEc").textContent, "-");
  assert.strictEqual(sb.el("badgeEc").textContent, "Ma'lumot yo'q");
  assert.ok(sb.el("badgeEc").className.includes("badge-unknown"));
  assert.ok(sb.el("ecNote").textContent.includes("HWSD faqat 0–40 sm"));
  showEc(sb, ecData({}), "60-100cm");
  assert.strictEqual(sb.el("valEc").textContent, "-");
});
test("EK4: ec null / salinity yo'q / available false -> '-', to'qima son yo'q", async () => {
  const sb = makeSandbox();
  showEc(sb, ecData({ "0-5cm": null }), "0-5cm");
  assert.strictEqual(sb.el("valEc").textContent, "-");
  assert.strictEqual(sb.el("badgeEc").textContent, "Ma'lumot yo'q");
  showEc(sb, ecData({}, { available: false, ec_0_30: 9 }), "0-30cm");
  assert.strictEqual(sb.el("valEc").textContent, "-");
  showEc(sb, ecData({}), "0-30cm");
  assert.strictEqual(sb.el("valEc").textContent, "-");
  assert.strictEqual(sb.ev("ecClass(null).text"), "Ma'lumot yo'q");
  assert.strictEqual(sb.ev("ecClass('5').text"), "Ma'lumot yo'q");
  assert.strictEqual(sb.ev("fmtEc(undefined)"), "-");
});
test("EK5: jadvalda EC ustuni (qiymat yoki '-'), HTML belgilari qochiriladi", async () => {
  assert.ok(INDEX_HTML.includes("<th>EC (dS/m)</th>"));
  const sb = makeSandbox();
  showEc(sb, ecData({ "0-5cm": 2.5, "5-15cm": 2.5, "15-30cm": 3.333 }), "all");
  const rows = sb.el("layersTableBody").children;
  assert.strictEqual(rows.length, 5);
  assert.ok(rows[0].innerHTML.includes("<td>2.50</td>"));
  assert.ok(rows[2].innerHTML.includes("<td>3.33</td>"));
  assert.ok(rows[3].innerHTML.trim().endsWith("<td>-</td>"));
});
test("EK6: ma'lumot yo'q nuqta (showNoSoilData) EC kartani va jadvalni tozalaydi", async () => {
  const sb = makeSandbox();
  showEc(sb, ecData({ "0-5cm": 9 }), "0-5cm");
  assert.strictEqual(sb.el("badgeEc").textContent, "Kuchli");
  sb.ev("showNoSoilData(10, 10)");
  assert.strictEqual(sb.el("valEc").textContent, "-");
  assert.strictEqual(sb.el("badgeEc").textContent, "Ma'lumot yo'q");
  assert.strictEqual(sb.el("ecNote").textContent, "");
  assert.strictEqual(sb.el("layersTableBody").innerHTML, "");
});

// ===== F3, F4: banner
test("F3: showErrorBanner alert() chaqirmaydi", async () => {
  const sb = makeSandbox();
  sb.ev("showErrorBanner('xato matni')");
  assert.strictEqual(sb.alerts.length, 0);
  assert.strictEqual(sb.el("errorBannerText").textContent, "xato matni");
  assert.strictEqual(sb.el("errorBanner").style.display, "flex");
});
test("F4: ikkinchi banner birinchisining timeri bilan muddatidan oldin yopilmaydi", async () => {
  const sb = makeSandbox();
  sb.ev("showErrorBanner('bir')");
  await sb.advance(6000);
  sb.ev("showErrorBanner('ikki')");
  await sb.advance(3000); // t = 9 s
  assert.strictEqual(sb.el("errorBanner").style.display, "flex");
  await sb.advance(5100); // t = 14.1 s (ikkinchi banner 6 s + 8 s = 14 s da yopiladi)
  assert.strictEqual(sb.el("errorBanner").style.display, "none");
});

// ===== F5: CSV
async function clickCsv(sb, response) {
  sb.ev("setupEventListeners()");
  sb.ev("activeLat = 41.3; activeLon = 69.2");
  const h = sb.el("btnExportCsv").handlers.click[0];
  const p = h();
  await sb.flush();
  sb.fetches[sb.fetches.length - 1].resolve(response);
  await p;
  await sb.flush();
}
test("F5a: CSV serveri 503 -> sahifa o'zgarmaydi, banner chiqadi, yuklab olish yo'q", async () => {
  const sb = makeSandbox();
  await clickCsv(sb, resp(503, { detail: "ISRIC serveri vaqtincha ishlamayapti" }));
  assert.strictEqual(sb.location.href, "http://localhost/");
  assert.strictEqual(sb.el("errorBannerText").textContent, "ISRIC serveri vaqtincha ishlamayapti");
  assert.strictEqual(sb.created.filter((e) => e.tagName === "A").length, 0);
  assert.strictEqual(sb.alerts.length, 0);
});
test("F5b: CSV 200 -> bitta yuklab olish, sahifa o'zgarmaydi", async () => {
  const sb = makeSandbox();
  await clickCsv(sb, resp(200, {}));
  const links = sb.created.filter((e) => e.tagName === "A");
  assert.strictEqual(links.length, 1);
  assert.strictEqual(links[0].clicked, 1);
  assert.ok(/^tuproq_profili_.*\.csv$/.test(links[0].download), "fayl nomi: " + links[0].download);
  assert.strictEqual(sb.location.href, "http://localhost/");
  assert.ok(sb.fetches[sb.fetches.length - 1].url.includes("/api/export/csv?lat=41.3&lon=69.2"));
});

// ===== F6: vaznlar
test("F6a: yetishmagan vazn uchun '-' (0.3/0.4 default emas)", async () => {
  const sb = makeSandbox();
  sb.ev("updateWeightsUI({ ph: 0.4 })");
  const t = sb.el("calcWeightsVal").textContent;
  assert.ok(t.includes("pH 0.4"), t);
  assert.ok(t.includes("Gumus -") && t.includes("Tek -"), t);
  assert.ok(!t.includes("0.3"), t);
});
test("F6b: loadWeights /api/weights dan olib UI ni yangilaydi (eski band12 UI)", async () => {
  const sb = makeSandbox();
  const p = sb.ev("loadWeights()");
  await sb.flush();
  assert.ok(sb.fetches[0].url.includes("/api/weights"));
  sb.fetches[0].resolve(resp(200, { status: "success", weights: { ph: 0.5, gumus: 0.25, tekstura: 0.25 } }));
  await p;
  assert.strictEqual(sb.el("calcWeightsVal").textContent, "pH 0.5 / Gumus 0.25 / Tek 0.25");
});

// ===== Sho'rlanish (EC) ko'rsatish
test("EC1: salinity available -> EC/ESP, 'taxminiy' belgisi va masofa izohi", async () => {
  const sb = makeSandbox();
  sb.ev("renderSalinityInfo(" + JSON.stringify({ available: true, ec_0_30: 2.5, esp_0_30: 7, saline_share_pct: 0, masofa_km: 3.2 }) + ")");
  const h = sb.el("salinityInfo").innerHTML;
  assert.ok(h.includes("EC 2.5 dS/m") && h.includes("ESP 7 %"), h);
  assert.ok(h.includes("taxminiy (HWSD v2.0, ~1 km)") && h.includes("eng yaqin ma'lumotli katak, 3.2 km"), h);
  assert.ok(!h.includes("kuchli sho'rlanish"), h);
});
test("EC2: available false -> 'Sho'rlanish ma'lumoti yo'q'", async () => {
  const sb = makeSandbox();
  sb.ev("renderSalinityInfo({ available: false })");
  assert.ok(sb.el("salinityInfo").innerHTML.includes("Sho'rlanish ma'lumoti yo'q"));
});
test("EC3: saline_share_pct > 0 -> ogohlantirish; EC null -> '—'", async () => {
  const sb = makeSandbox();
  sb.ev("renderSalinityInfo(" + JSON.stringify({ available: true, ec_0_30: null, esp_0_30: 1, saline_share_pct: 30, masofa_km: 0 }) + ")");
  const h = sb.el("salinityInfo").innerHTML;
  assert.ok(h.includes("kuchli sho'rlanish ehtimoli (EC ≥ 4 dS/m)"), h);
  assert.ok(h.includes("Maydonning 30% ida"), h);
  assert.ok(h.includes("EC — dS/m") && !h.includes("eng yaqin"), h);
});
test("EC6: zararli ec_0_30 matni HTML bo'lib chiqmaydi", async () => {
  const sb = makeSandbox();
  sb.ev("renderSalinityInfo(" + JSON.stringify({ available: true, ec_0_30: "<img onerror=x>", esp_0_30: 1, saline_share_pct: 0, masofa_km: 0 }) + ")");
  const h = sb.el("salinityInfo").innerHTML;
  assert.ok(!h.includes("<img") && h.includes("&lt;img"), h);
});
test("EC4: mu_ec null -> '—', son bo'lsa qiymat; mu_ec yo'q bo'lsa chip yo'q", async () => {
  const sb = makeSandbox();
  assert.ok(sb.ev("climateChipsHtml({ mu_ec: null, mu_harorat: 1 })").includes("EC μ: —"));
  assert.ok(sb.ev("climateChipsHtml({ mu_ec: 0.906 })").includes("EC μ: 0.906"));
  assert.ok(!sb.ev("climateChipsHtml({ mu_harorat: 1 })").includes("EC μ"));
});
test("EC5: vaznlar UIda ec bor bo'lsa ko'rsatiladi", async () => {
  const sb = makeSandbox();
  sb.ev("updateWeightsUI({ ph: 0.3, gumus: 0.25, tekstura: 0.25, ec: 0.2 })");
  assert.ok(sb.el("calcWeightsVal").textContent.endsWith("/ EC 0.2"));
});

// ===== F7: server sababi innerHTML ga tushmasligi
test("F7: reason matn sifatida chiqadi, HTML sifatida emas", async () => {
  const sb = makeSandbox();
  const bad = "<img src=x onerror=alert(1)>";
  sb.ev("currentSelectedDepth = '5-15cm'");
  sb.ev(`renderCropRecommendations({ recommendations_by_depth: {}, recommendation_errors: { '5-15cm': ${JSON.stringify(bad)} } }, '5-15cm')`);
  const c = sb.el("cropList");
  assert.ok(!c.innerHTML.includes("<img"), "innerHTML: " + c.innerHTML);
  assert.strictEqual(c.children.length, 1);
  assert.ok(c.children[0].textContent.includes(bad));
  assert.ok(c.children[0].textContent.startsWith("Bu qatlam uchun hisoblanmadi"));
});

// ===== F8: eskirgan javob yangisini bosib ketmasligi
test("F8: abort qilingan A ning kech kelgan javobi holatni o'zgartirmaydi", async () => {
  const sb = makeSandbox();
  sb.ev("fetchSoilData(1, 1)");
  await sb.flush();
  let releaseJson;
  const gate = new Promise((r) => { releaseJson = r; });
  sb.fetches[0].resolve({ ok: true, status: 200, json: () => gate });
  await sb.flush();
  sb.ev("fetchSoilData(2, 2)");
  await sb.flush();
  releaseJson(soilData(1, 1));
  await sb.flush();
  assert.strictEqual(sb.ev("lastSuccessfulLat"), 41.2485, "A holatni o'zgartirdi");
  assert.strictEqual(sb.el("dispLat").textContent, "", "A renderSoilData ni chaqirdi");
  sb.fetches[1].resolve(resp(200, soilData(2, 2)));
  await sb.flush();
  assert.strictEqual(sb.ev("lastSuccessfulLat"), 2);
  assert.strictEqual(sb.el("dispLat").textContent, "2.0000");
});

// ===== F9: tugma matni
test("F9: 'Barcha ekinlarni ko'rish (N)' - qattiq yozilgan 10 yo'q", async () => {
  const sb = makeSandbox();
  const a = { recommendations_by_depth: { "0-5cm": { crop_suitability: crops(5), profile: { ph: 7.8, gumus: 1.2, milliy_nom: "x", milliy_sinf: 3 }, warnings: [] } }, recommendation_errors: {} };
  sb.ev("showAllCrops = false");
  sb.ev(`renderCropRecommendations(${JSON.stringify(a)}, '0-5cm')`);
  assert.strictEqual(sb.el("btnToggleText").textContent, "Barcha ekinlarni ko'rish (5)");
});

// ===== F10 + eski band6: qatlam kartochkalari
test("F10a: bo'sh qatlam {} -> textureName 'Bu qatlam uchun ma'lumot yo'q'", async () => {
  const sb = makeSandbox();
  const d = soilData(41, 69, { layers: { "5-15cm": {} } });
  sb.ev("currentSoilData = " + JSON.stringify(d.data));
  sb.ev("updateDepthMetrics('5-15cm')");
  assert.ok(sb.el("textureName").textContent.includes("Bu qatlam uchun ma'lumot yo'q"), sb.el("textureName").textContent);
  assert.strictEqual(sb.el("valPh").textContent, "-");
});
test("F10b: recommendation_errors sababi bo'lsa matnga qo'shiladi", async () => {
  const sb = makeSandbox();
  const d = soilData(41, 69, { layers: { "5-15cm": {} }, assessment: { recommendation_errors: { "5-15cm": "pH yo'q" } } });
  sb.ev("currentSoilData = " + JSON.stringify(d.data));
  sb.ev("updateDepthMetrics('5-15cm')");
  assert.ok(sb.el("textureName").textContent.includes("pH yo'q"), sb.el("textureName").textContent);
});
test("band6: tekstura nomi har qatlam o'z qiymatidan hisoblanadi (faqat topsoil emas)", async () => {
  const sb = makeSandbox();
  const d = soilData(41, 69, { layers: {
    "0-5cm": layer({ clay: v(20), sand: v(40), silt: v(40) }),   // loam
    "30-60cm": layer({ clay: v(60), sand: v(20), silt: v(20) }), // clay
  } });
  sb.ev("currentSoilData = " + JSON.stringify(d.data));
  sb.ev("updateDepthMetrics('0-5cm')");
  const t0 = sb.el("textureName").textContent;
  sb.ev("updateDepthMetrics('30-60cm')");
  const t1 = sb.el("textureName").textContent;
  assert.ok(t0.includes("Loam"), t0);
  assert.ok(t1.includes("Clay"), t1);
});

test("0-30cm: tekstura assessment.texture dan ko'rsatiladi (qayta hisoblanmaydi)", async () => {
  const sb = makeSandbox();
  // wp qiymatlari JS da "Loam" bersa ham, backend sinfi ko'rsatilishi kerak
  const d = soilData(41, 69, { assessment: {
    texture: { usda: "Clay loam", uz: "Og'ir qumoq", category: "Og'ir qumoq" },
    weighted_profile: { ph: 7.8, gumus: 2.07, gil: 26.97, qum: 33, chang: 40.03 },
  } });
  sb.ev("currentSoilData = " + JSON.stringify(d.data));
  sb.ev("updateDepthMetrics('0-30cm')");
  assert.ok(sb.el("textureName").textContent.includes("Clay loam"), sb.el("textureName").textContent);
});

// ===== xato javoblari: banner + rollback (422/429/503)
for (const [status, detail] of [[422, "Koordinatalar O'zbekiston hududidan tashqarida"],
  [429, "ISRIC so'rovlar limitiga yetildi."], [503, "ISRIC serveri vaqtincha ishlamayapti."]]) {
  test(`xato ${status}: banner matni serverdagi detail, rollback, alert yo'q`, async () => {
    const sb = makeSandbox();
    sb.ev("fetchSoilData(41.5, 69.5)");
    await sb.flush();
    sb.fetches[0].resolve(resp(status, { detail }));
    await sb.flush();
    assert.strictEqual(sb.el("errorBannerText").textContent, detail);
    assert.strictEqual(String(sb.el("inputLat").value), "41.2485");
    assert.strictEqual(sb.alerts.length, 0);
    assert.strictEqual(sb.el("loadingOverlay").isActive(), false);
  });
}

// ===== tuproq ma'lumoti yo'q (404): marker tanlangan nuqtada qoladi
const NOSOIL_MSG = "Bu nuqtada tuproq ma'lumoti yo'q (shahar, suv yoki toshloq yer). Yaqindagi ekin maydonini tanlang.";
test("404 ma'lumot yo'q: marker/inputlar tanlangan nuqtada, banner to'g'ri, lastSuccessful o'zgarmaydi", async () => {
  const sb = makeSandbox();
  sb.ev("fetchSoilData(41.5, 69.5)");
  await sb.flush();
  sb.fetches[0].resolve(resp(200, soilData(41.5, 69.5)));
  await sb.flush();
  sb.ev("updateSelectedPoint = updateSelectedPoint"); // mavjudligini tekshiradi
  sb.ev("fetchSoilData(40.1, 68.2)");
  await sb.flush();
  sb.fetches[sb.fetches.length - 1].resolve(resp(404, { detail: "SoilGrids ma'lumot bermadi" }));
  await sb.flush();
  assert.strictEqual(sb.el("errorBannerText").textContent, NOSOIL_MSG);
  assert.strictEqual(String(sb.el("inputLat").value), "40.1");
  assert.strictEqual(String(sb.el("inputLon").value), "68.2");
  assert.strictEqual(sb.ev("activeLat"), 40.1);
  assert.strictEqual(sb.ev("activeLon"), 68.2);
  assert.strictEqual(sb.ev("lastSuccessfulLat"), 41.5);
  assert.strictEqual(sb.ev("lastSuccessfulLon"), 69.5);
  assert.strictEqual(sb.ev("currentSoilData"), null, "eski natija tozalanmadi");
  assert.strictEqual(sb.el("cropList").innerHTML, "");
  assert.strictEqual(sb.el("loadingOverlay").isActive(), false);
});

test("404 dan keyin yaxshi nuqta normal ishlaydi", async () => {
  const sb = makeSandbox();
  sb.ev("fetchSoilData(40.1, 68.2)");
  await sb.flush();
  sb.fetches[0].resolve(resp(404, { detail: "x" }));
  await sb.flush();
  sb.ev("fetchSoilData(40.5, 68.7)");
  await sb.flush();
  sb.fetches[sb.fetches.length - 1].resolve(resp(200, soilData(40.5, 68.7)));
  await sb.flush();
  assert.strictEqual(sb.ev("lastSuccessfulLat"), 40.5);
  assert.strictEqual(sb.el("dispLat").textContent, "40.5000");
  assert.notStrictEqual(sb.ev("currentSoilData"), null);
});

test("500 va tarmoq xatosi: rollback avvalgidek (404 yo'li ishlamaydi)", async () => {
  const sb = makeSandbox();
  sb.ev("fetchSoilData(40.1, 68.2)");
  await sb.flush();
  sb.fetches[0].resolve(resp(500, { detail: "Server xatoligi" }));
  await sb.flush();
  assert.strictEqual(sb.el("errorBannerText").textContent, "Server xatoligi");
  assert.strictEqual(String(sb.el("inputLat").value), "41.2485");
  sb.ev("fetchSoilData(40.3, 68.3)");
  await sb.flush();
  sb.fetches[sb.fetches.length - 1].reject(new Error("net"));
  await sb.flush();
  assert.ok(sb.el("errorBannerText").textContent.includes("Serverga ulanib bo'lmadi"));
  assert.strictEqual(String(sb.el("inputLat").value), "41.2485");
});

// ===== G: iqlim (yer turi, /api/recommend, /api/weather)
const ANNUAL_MSG = "Ekin tavsiyasi 1991-2020 ko'p yillik YILLIK iqlim me'yori (ERA5-Land, Copernicus) asosida hisoblandi; joriy yil ma'lumoti tavsiyaga kirmaydi.";
const SOILONLY_MSG = "Ob-havo ma'lumotlari yuklanmadi - tavsiya faqat tuproq ma'lumotlari bo'yicha hisoblandi.";
function soilWithRecs(lat, lon) {
  const rec = (n) => ({ crop_suitability: crops(n), profile: { ph: 7.8, gumus: 2.07, milliy_nom: "Soil", milliy_sinf: 3 }, warnings: [] });
  return soilData(lat, lon, { assessment: { recommendations_by_depth: { "0-5cm": rec(5), "0-30cm": rec(6) } } });
}
function climateCrop(o = {}) {
  return Object.assign({
    ekin: "Paxta", percent: 80, status: "optimal", s_final: 0.8, k_hard: 1, sim: 0.9, libix: 0.85, izoh: "ok",
    mu_harorat: 0.95, mu_sovuqsiz: 1, mu_suv: 1, t_mavsum: 24.3, p_mavsum: 120, iqlim_ishlatildi: true,
  }, o);
}
function recommendData(o = {}) {
  const used = o.used !== false;
  return {
    status: "success", lat: 41, lon: 69, yer_turi: o.yer_turi || "sugoriladigan",
    iqlim: { used, message: used ? ANNUAL_MSG : SOILONLY_MSG, detail: used ? null : "fayl yo'q", info: null },
    profile: { ph: 7.8, gumus: 2.07, milliy_nom: "Soil", milliy_sinf: 3 },
    crop_suitability: o.crops || [climateCrop()], warnings: o.warnings || [],
    weights: { ph: 0.24, gumus: 0.18, tekstura: 0.18, harorat: 0.2, sovuqsiz: 0.08, suv: 0.12 }, gamma: 0.3,
  };
}
function weatherData(o = {}) {
  const nm = { t_mean_c: 13.4, precip_mm: 410.2, et0_mm: 1320.7, water_balance_mm: -910.5, gdd10: 3900, frost_free_days: 215, hot_days_35: 22 };
  const rm = { t_mean_c: 15.1, precip_mm: 190, et0_mm: 900, water_balance_mm: -710, gdd10: 2800, frost_free_days: 190, hot_days_35: 12 };
  const normals = o.normals || { available: true, period: { start: "1991-01-01", end: "2020-12-31" }, metrics: nm };
  const recent = o.recent || { available: true, period: { start: "2026-01-01", end: "2026-09-30" }, metrics: rm };
  return {
    available: !!(normals.available && recent.available), message: null,
    location: { cell_lat: 41.3, cell_lon: 69.2, elevation_m: 455.4 },
    source: { name: "ERA5-Land", type: "reanaliz", resolution: "~11 km", et0_method: "Hargreaves", attribution: "Generated using Copernicus Climate Change Service information" },
    recent, normals,
  };
}
const UNAV = { available: false, reason: "no_data", detail: "x", message: "Ob-havo ma'lumotlari yuklanmadi" };
// /api/weather haqiqiy javob shakli: {status, lat, lon, weather: {...}}
const wxEnv = (w) => ({ status: "success", lat: 41, lon: 69, weather: w });
// tuproq javobini beradi, /api/recommend va /api/weather so'rovlarini qaytaradi
async function loadPoint(sb, lat = 41, lon = 69, depth = "0-30cm") {
  sb.ev(`currentSelectedDepth = '${depth}'`);
  sb.ev(`fetchSoilData(${lat}, ${lon})`);
  sb.fetches[0].resolve(resp(200, soilWithRecs(lat, lon)));
  await sb.flush();
  return {
    rec: sb.fetches.find((f) => f.url.startsWith("/api/recommend")),
    wx: sb.fetches.find((f) => f.url.startsWith("/api/weather")),
  };
}

test("G1: tuproq muvaffaqiyatli bo'lsa /api/recommend (sug'oriladigan) va /api/weather so'raladi", async () => {
  const sb = makeSandbox();
  const { rec, wx } = await loadPoint(sb);
  assert.ok(rec, "recommend so'rovi yo'q");
  assert.ok(wx, "weather so'rovi yo'q");
  assert.ok(rec.url.includes("lat=41") && rec.url.includes("lon=69") && rec.url.includes("yer_turi=sugoriladigan"), rec.url);
  assert.ok(wx.url.includes("lat=41") && wx.url.includes("lon=69"), wx.url);
});

test("G1c: /api/recommend so'roviga lang qo'shiladi (standart uz)", async () => {
  const sb = makeSandbox();
  const { rec } = await loadPoint(sb);
  assert.ok(rec.url.includes("&lang=uz"), rec.url);
});

test("G1d: til almashganda tavsiya lang bilan qayta so'raladi, ekin_nom ko'rsatiladi; boshqa nuqta bo'lmasa so'rov yo'q", async () => {
  const sb = makeSandbox();
  // nuqta tanlanmagan: til almashishi so'rov yubormaydi
  sb.ev("setLang('en')");
  await sb.flush();
  assert.strictEqual(sb.fetches.filter((f) => f.url.startsWith("/api/recommend")).length, 0);
  sb.ev("setLang('uz')");
  const { rec } = await loadPoint(sb);
  rec.resolve(resp(200, recommendData()));
  await sb.flush();
  const n0 = sb.fetches.filter((f) => f.url.startsWith("/api/recommend")).length;
  sb.ev("setLang('en')");
  await sb.flush();
  const recs = sb.fetches.filter((f) => f.url.startsWith("/api/recommend"));
  assert.strictEqual(recs.length, n0 + 1, "til almashganda bitta qayta so'rov kutilgan");
  const last = recs[recs.length - 1];
  assert.ok(last.url.includes("lat=41") && last.url.includes("lon=69") && last.url.includes("&lang=en"), last.url);
  last.resolve(resp(200, recommendData({ crops: [climateCrop({ ekin: "Paxta", ekin_nom: "Cotton" })] })));
  await sb.flush();
  const html = sb.el("cropList").innerHTML;
  assert.ok(html.includes("Cotton") && !html.includes(">Paxta<"), html);
});

test("G1b: tuproq xato bo'lsa iqlim so'rovlari yuborilmaydi", async () => {
  const sb = makeSandbox();
  sb.ev("fetchSoilData(41, 69)");
  sb.fetches[0].resolve(resp(500, { detail: "xato" }));
  await sb.flush();
  assert.strictEqual(sb.fetches.length, 1);
});

test("G2: 0-30 sm da iqlim natijasi: ekin, iqlim chiplari, 'yillik me'yor' xabari, vaznlar, badge", async () => {
  const sb = makeSandbox();
  const { rec } = await loadPoint(sb);
  // javob kelguncha: yuklanmoqda xabari, ro'yxat tuproq bo'yicha
  assert.ok(sb.el("climateNote").textContent.includes("hisoblanmoqda"), sb.el("climateNote").textContent);
  rec.resolve(resp(200, recommendData()));
  await sb.flush();
  const html = sb.el("cropList").innerHTML;
  assert.ok(html.includes("Paxta"), html);
  assert.ok(html.includes("Harorat μ: 0.95 (24.3°C)"), html);
  assert.ok(html.includes("Sovuqsiz μ: 1"), html);
  assert.ok(html.includes("Suv μ: 1"), html);
  assert.ok(!html.includes("(120 mm)"), "sug'oriladigan yerda yog'in mm ko'rsatilmasligi kerak");
  assert.ok(sb.el("climateNote").textContent.includes("YILLIK iqlim me'yori"), sb.el("climateNote").textContent);
  assert.ok(sb.el("climateNote").textContent.includes("sug'oriladigan"), sb.el("climateNote").textContent);
  assert.ok(sb.el("calcWeightsVal").textContent.includes("Harorat 0.2"), sb.el("calcWeightsVal").textContent);
  assert.strictEqual(sb.el("recMethodBadge").textContent, "Tuproq + iqlim");
  assert.strictEqual(sb.el("climateNote").style.display, "block");
});

test("G2b: lalmi javobida yog'in (mm) ham ko'rsatiladi", async () => {
  const sb = makeSandbox();
  const { rec } = await loadPoint(sb);
  rec.resolve(resp(200, recommendData({ yer_turi: "lalmi", crops: [climateCrop({ mu_suv: 0.6, p_mavsum: 310 })] })));
  await sb.flush();
  const html = sb.el("cropList").innerHTML;
  assert.ok(html.includes("Suv μ: 0.6 (310 mm)"), html);
  assert.ok(sb.el("climateNote").textContent.includes("lalmi"), sb.el("climateNote").textContent);
});

test("G2c: 'Jadval' (all) ko'rinishi ham 0-30 sm iqlim natijasini ishlatadi", async () => {
  const sb = makeSandbox();
  const { rec } = await loadPoint(sb, 41, 69, "all");
  rec.resolve(resp(200, recommendData()));
  await sb.flush();
  assert.ok(sb.el("cropList").innerHTML.includes("Harorat μ"), sb.el("cropList").innerHTML);
});

test("G3: alohida qatlamda (0-5 sm) iqlim ishlatilmaydi va foydalanuvchiga aytiladi", async () => {
  const sb = makeSandbox();
  const { rec } = await loadPoint(sb, 41, 69, "0-5cm");
  rec.resolve(resp(200, recommendData()));
  await sb.flush();
  const html = sb.el("cropList").innerHTML;
  assert.ok(html.includes("Ekin0"), html);
  assert.ok(!html.includes("Harorat μ"), "0-5 sm da iqlim chiplari bo'lmasligi kerak");
  assert.ok(sb.el("climateNote").textContent.includes("faqat tuproq"), sb.el("climateNote").textContent);
  assert.strictEqual(sb.el("recMethodBadge").textContent, "Faziy-Kosinus");
});

test("G4: /api/recommend 500 bo'lsa - tuproq ro'yxati qoladi, 'yuklanmadi' xabari, banner/alert yo'q", async () => {
  const sb = makeSandbox();
  const { rec } = await loadPoint(sb);
  rec.resolve(resp(500, { detail: "ichki xato" }));
  await sb.flush();
  const html = sb.el("cropList").innerHTML;
  assert.ok(html.includes("Ekin0") && !html.includes("Harorat μ"), html);
  assert.strictEqual(sb.el("climateNote").textContent, SOILONLY_MSG);
  assert.strictEqual(sb.el("climateNote").className, "climate-note warn");
  assert.strictEqual(sb.el("errorBanner").style.display, undefined);
  assert.strictEqual(sb.alerts.length, 0);
});

test("G4b: /api/recommend tarmoq xatosi (reject) ham jim va xavfsiz", async () => {
  const sb = makeSandbox();
  const { rec } = await loadPoint(sb);
  rec.reject(new Error("network"));
  await sb.flush();
  assert.strictEqual(sb.el("climateNote").textContent, SOILONLY_MSG);
  assert.ok(sb.el("cropList").innerHTML.includes("Ekin0"));
});

test("G5: server iqlim.used=false desa - xabar serverdan olinadi, ro'yxat tuproq bo'yicha", async () => {
  const sb = makeSandbox();
  const { rec } = await loadPoint(sb);
  rec.resolve(resp(200, recommendData({ used: false, crops: crops(3) })));
  await sb.flush();
  assert.strictEqual(sb.el("climateNote").textContent, SOILONLY_MSG);
  const html = sb.el("cropList").innerHTML;
  assert.ok(html.includes("Ekin0") && !html.includes("Harorat μ"), html);
  assert.strictEqual(sb.el("recMethodBadge").textContent, "Faziy-Kosinus");
});

test("G5b: noto'g'ri javob shakli (crop_suitability yo'q) xato sifatida qaraladi", async () => {
  const sb = makeSandbox();
  const { rec } = await loadPoint(sb);
  rec.resolve(resp(200, { status: "success" }));
  await sb.flush();
  assert.strictEqual(sb.el("climateNote").textContent, SOILONLY_MSG);
});

test("G6: yer turi 'lalmi' ga o'tsa faqat recommend qayta so'raladi, eski so'rov bekor, tugma holati yangilanadi", async () => {
  const sb = makeSandbox();
  const bIrr = makeEl("a", "BUTTON"); bIrr.attrs["data-land-type"] = "sugoriladigan"; bIrr.classList.add("active");
  const bRain = makeEl("b", "BUTTON"); bRain.attrs["data-land-type"] = "lalmi";
  sb.qsa[".land-type-btn"] = [bIrr, bRain];
  const { rec, wx } = await loadPoint(sb);
  const before = sb.fetches.length;
  sb.ev("setLandType('lalmi')");
  await sb.flush();
  assert.strictEqual(sb.fetches.length, before + 1, "faqat bitta yangi so'rov bo'lishi kerak");
  const last = sb.fetches[sb.fetches.length - 1];
  assert.ok(last.url.startsWith("/api/recommend") && last.url.includes("yer_turi=lalmi"), last.url);
  assert.strictEqual(rec.opts.signal.aborted, true, "eski recommend bekor qilinmadi");
  assert.strictEqual(wx.opts.signal.aborted, false, "ob-havo so'rovi bekor qilinmasligi kerak");
  assert.strictEqual(bRain.isActive(), true);
  assert.strictEqual(bIrr.isActive(), false);
  assert.strictEqual(sb.ev("currentLandType"), "lalmi");
});

test("G6b: noto'g'ri yer turi e'tiborsiz; tuproq yuklanmagan bo'lsa so'rov yuborilmaydi", async () => {
  const sb = makeSandbox();
  sb.ev("setLandType('boshqa')");
  assert.strictEqual(sb.ev("currentLandType"), "sugoriladigan");
  sb.ev("setLandType('lalmi')");
  await sb.flush();
  assert.strictEqual(sb.fetches.length, 0);
});

test("G6d: ob-havo manbai 'prognoz' ga o'tsa faqat recommend davr=prognoz bilan qayta so'raladi", async () => {
  const sb = makeSandbox();
  const bObs = makeEl("o", "BUTTON"); bObs.attrs["data-davr"] = "kuzatuv"; bObs.classList.add("active");
  const bFc = makeEl("f", "BUTTON"); bFc.attrs["data-davr"] = "prognoz";
  sb.qsa[".davr-btn"] = [bObs, bFc];
  const { rec, wx } = await loadPoint(sb);
  assert.ok(rec.url.includes("davr=kuzatuv"), rec.url);
  const before = sb.fetches.length;
  sb.ev("setDavr('prognoz')");
  await sb.flush();
  assert.strictEqual(sb.fetches.length, before + 1);
  const last = sb.fetches[sb.fetches.length - 1];
  assert.ok(last.url.startsWith("/api/recommend") && last.url.includes("davr=prognoz"), last.url);
  assert.strictEqual(rec.opts.signal.aborted, true);
  assert.strictEqual(wx.opts.signal.aborted, false);
  assert.strictEqual(bFc.isActive(), true);
  assert.strictEqual(bObs.isActive(), false);
  sb.ev("setDavr('boshqa')");
  assert.strictEqual(sb.ev("currentDavr"), "prognoz");
});

test("G6c: yer turi o'zgarganda eski natija yo'qoladi (yuklanmoqda), yangi javob kelgach yangilanadi", async () => {
  const sb = makeSandbox();
  const { rec } = await loadPoint(sb);
  rec.resolve(resp(200, recommendData()));
  await sb.flush();
  sb.ev("setLandType('lalmi')");
  assert.strictEqual(sb.ev("currentRecommendation"), null);
  assert.ok(sb.el("climateNote").textContent.includes("hisoblanmoqda"));
  const last = sb.fetches[sb.fetches.length - 1];
  last.resolve(resp(200, recommendData({ yer_turi: "lalmi", crops: [climateCrop({ ekin: "Bug'doy" })] })));
  await sb.flush();
  assert.ok(sb.el("cropList").innerHTML.includes("Bug&#39;doy"));
  assert.ok(sb.el("climateNote").textContent.includes("lalmi"));
});

test("G7: yangi nuqta tanlansa eski nuqtaning iqlim natijasi tozalanadi", async () => {
  const sb = makeSandbox();
  const { rec } = await loadPoint(sb);
  rec.resolve(resp(200, recommendData()));
  await sb.flush();
  assert.ok(sb.ev("currentRecommendation") !== null);
  sb.ev("fetchSoilData(42, 70)");
  sb.fetches[sb.fetches.length - 1].resolve(resp(200, soilWithRecs(42, 70)));
  await sb.flush();
  assert.strictEqual(sb.ev("currentRecommendation"), null);
  assert.ok(!sb.el("cropList").innerHTML.includes("Harorat μ"));
  const recs = sb.fetches.filter((f) => f.url.startsWith("/api/recommend"));
  assert.ok(recs[recs.length - 1].url.includes("lat=42"), recs[recs.length - 1].url);
});

test("W1: ob-havo kartasi: me'yor va joriy yil qiymatlari, manba va atribut ko'rinadi", async () => {
  const sb = makeSandbox();
  const { wx } = await loadPoint(sb);
  assert.ok(sb.el("weatherMessage").textContent.includes("yuklanmoqda"));
  wx.resolve(resp(200, wxEnv(weatherData())));
  await sb.flush();
  const t = sb.el("weatherTableWrap").innerHTML;
  assert.ok(t.includes("1991–2020"), t);
  assert.ok(t.includes("2026 (2026-01-01 — 2026-09-30)"), t);
  assert.ok(t.includes("13.4") && t.includes("410") && t.includes("-911") && t.includes("15.1"), t);
  assert.strictEqual(sb.el("weatherTableWrap").style.display, "block");
  assert.ok(sb.el("weatherSource").textContent.includes("Copernicus Climate Change Service"));
  assert.ok(sb.el("weatherSource").textContent.includes("455"), "balandlik");
  assert.strictEqual(sb.el("weatherMessage").style.display, "none");
});

test("W1c: P10 sovuqsiz davr qatori me'yor ustunida ko'rinadi, joriy yil ustunida '-'", async () => {
  const sb = makeSandbox();
  const { wx } = await loadPoint(sb);
  const w = weatherData();
  w.normals.metrics.frost_free_days_p10 = 188;
  wx.resolve(resp(200, wxEnv(w)));
  await sb.flush();
  const t = sb.el("weatherTableWrap").innerHTML;
  assert.ok(t.includes("10 yilning 9 tasida kafolat), kun</td><td>188</td><td>-</td>"), t);
});

test("W7: me'yor fayli bo'lmasa (faqat joriy yil) - ogohlantirish yo'q, me'yor ustuni va P10 qatori ko'rsatilmaydi", async () => {
  const sb = makeSandbox();
  const { wx } = await loadPoint(sb);
  wx.resolve(resp(200, wxEnv(weatherData({ normals: UNAV }))));
  await sb.flush();
  const t = sb.el("weatherTableWrap").innerHTML;
  assert.ok(t.includes("15.1") && !t.includes("1991") && !t.includes("kafolat"), t);
  assert.strictEqual(sb.el("weatherMessage").style.display, "none");
  assert.strictEqual(sb.el("weatherTableWrap").style.display, "block");
});

test("W8: joriy yil oylik jadvali: yanvar-sentyabr ustunlari, qiymatlar va null '-'", async () => {
  const sb = makeSandbox();
  const { wx } = await loadPoint(sb);
  const w = weatherData();
  w.recent.monthly = {
    t: [1.5, 3.2, 9.9, 15, 21, 26, 28, 27, 20],
    p: [40, 55, 70, 60, 30, 10, 2, 1, null],
    e: [20, 30, 60, 100, 150, 190, 210, 190, 130],
    h: [0, 0, 0, 0, 0, 3, 12, 8, 0],
  };
  wx.resolve(resp(200, wxEnv(w)));
  await sb.flush();
  const t = sb.el("weatherTableWrap").innerHTML;
  assert.ok(t.includes("Oylar bo'yicha"), t);
  assert.ok(t.includes("<th>Yan</th>") && t.includes("<th>Sen</th>") && !t.includes("<th>Okt</th>"), t);
  assert.ok(t.includes("<td>1.5</td><td>3.2</td><td>9.9</td>"), t);
  assert.ok(t.includes("<td>2</td><td>1</td><td>-</td></tr>"), "null yog'in '-' bo'lishi kerak: " + t);
  assert.ok(t.includes("Issiq kunlar (&gt;35\u00b0C)</td><td>0</td>"), t);
});

test("W9: eski fayl (ET0/issiq kunlar qatori yo'q) - faqat harorat va yog'in qatorlari", async () => {
  const sb = makeSandbox();
  const { wx } = await loadPoint(sb);
  const w = weatherData();
  w.recent.monthly = { t: [1, 2, 3], p: [10, 20, 30] };
  wx.resolve(resp(200, wxEnv(w)));
  await sb.flush();
  const t = sb.el("weatherTableWrap").innerHTML;
  assert.ok(t.includes("<td>Harorat, \u00b0C</td>") && t.includes("<td>Yog&#39;in, mm</td>"), t);
  assert.ok(!t.includes("ET\u2080, mm</td>") && !t.includes("Issiq kunlar (&gt;35\u00b0C)</td><td>"), t);
});

test("W10: joriy yil yo'q bo'lsa oylik jadval chizilmaydi", async () => {
  const sb = makeSandbox();
  const { wx } = await loadPoint(sb);
  wx.resolve(resp(200, wxEnv(weatherData({ recent: UNAV }))));
  await sb.flush();
  assert.ok(!sb.el("weatherTableWrap").innerHTML.includes("Oylar bo'yicha"));
});

test("W1b: null qiymat '-' ko'rsatiladi (to'qilmaydi)", async () => {
  const sb = makeSandbox();
  const { wx } = await loadPoint(sb);
  const w = weatherData();
  w.normals.metrics.hot_days_35 = null;
  wx.resolve(resp(200, wxEnv(w)));
  await sb.flush();
  const t = sb.el("weatherTableWrap").innerHTML;
  assert.ok(t.includes("Issiq kunlar (&gt;35°C), kun</td><td>-</td>"), t);
});

test("W2: /api/weather 500 -> 'Ob-havo ma'lumotlari yuklanmadi', tuproq qismi buzilmaydi", async () => {
  const sb = makeSandbox();
  const { wx } = await loadPoint(sb);
  wx.resolve(resp(500, { detail: "x" }));
  await sb.flush();
  assert.strictEqual(sb.el("weatherMessage").textContent, "Ob-havo ma'lumotlari yuklanmadi");
  assert.strictEqual(sb.el("weatherTableWrap").style.display, "none");
  assert.strictEqual(sb.el("dispLat").textContent, "41.0000");
  assert.strictEqual(sb.el("errorBanner").style.display, undefined);
});

test("W2b: weather tarmoq xatosi (reject) -> xuddi shu xabar", async () => {
  const sb = makeSandbox();
  const { wx } = await loadPoint(sb);
  wx.reject(new Error("network"));
  await sb.flush();
  assert.strictEqual(sb.el("weatherMessage").textContent, "Ob-havo ma'lumotlari yuklanmadi");
});

test("W3: ikki bo'lim ham mavjud emas (available=false) -> serverdagi xabar, jadval yo'q", async () => {
  const sb = makeSandbox();
  const { wx } = await loadPoint(sb);
  wx.resolve(resp(200, wxEnv(weatherData({ normals: UNAV, recent: UNAV }))));
  await sb.flush();
  assert.strictEqual(sb.el("weatherMessage").textContent, "Ob-havo ma'lumotlari yuklanmadi");
  assert.strictEqual(sb.el("weatherTableWrap").style.display, "none");
});

const FC = {
  available: true, init: "2026-10", months: ["2026-10", "2026-11", "2026-12", "2027-01", "2027-02", "2027-03"],
  monthly: { t: [14.1, 7.2, 2.0, -0.5, 1.5, 8.0], p: [20, 35, 40, 45, 50, null], e: [80, 40, 20, 18, 30, 60] },
  cell_lat: 41, cell_lon: 69, source: { name: "C3S ECMWF SEAS5", type: "prognoz", resolution: "~100 km" },
};

test("W3b: prognoz bo'limi jadvalda (oy-yil sarlavhalari, null '-'), manba va boshlanish oyi yoziladi", async () => {
  const sb = makeSandbox();
  const { wx } = await loadPoint(sb);
  wx.resolve(resp(200, wxEnv(Object.assign(weatherData(), { forecast: FC }))));
  await sb.flush();
  const t = sb.el("weatherTableWrap").innerHTML;
  assert.ok(t.includes("Prognoz (keyingi 6 oy)"), t);
  assert.ok(t.includes("27</th>"), "yil sarlavhada bo'lishi kerak");
  assert.ok(t.includes("14.1") && t.includes("C3S ECMWF SEAS5") && t.includes("boshlanish: 2026-10"));
  assert.ok(!t.includes("Issiq kunlar (>35°C)</td><td>0"), "prognozda issiq kunlar qatori bo'lmasligi kerak");
});

test("W3c: faqat prognoz bor (kuzatuv va me'yor yo'q) - prognoz ko'rsatiladi, joriy yil xabari bilan", async () => {
  const sb = makeSandbox();
  const { wx } = await loadPoint(sb);
  wx.resolve(resp(200, wxEnv(Object.assign(weatherData({ normals: UNAV, recent: UNAV }), { forecast: FC }))));
  await sb.flush();
  const t = sb.el("weatherTableWrap").innerHTML;
  assert.strictEqual(sb.el("weatherTableWrap").style.display, "block");
  assert.ok(t.includes("Prognoz") && !t.includes("me'yor (yillik)"), t);
  assert.ok(sb.el("weatherMessage").textContent.includes("yuklanmadi"));
});

test("W3d: javobda 'weather' bo'lmasa (eski/noto'g'ri shakl) - xato sifatida, jadval yo'q", async () => {
  const sb = makeSandbox();
  const { wx } = await loadPoint(sb);
  wx.resolve(resp(200, weatherData()));           // ichki qatlamsiz: API bunday qaytarmaydi
  await sb.flush();
  assert.strictEqual(sb.el("weatherMessage").textContent, "Ob-havo ma'lumotlari yuklanmadi");
  assert.strictEqual(sb.el("weatherTableWrap").style.display, "none");
});

test("W4: faqat joriy yil yo'q bo'lsa - me'yor ko'rsatiladi, joriy yil ustuni '-' va aniq xabar", async () => {
  const sb = makeSandbox();
  const { wx } = await loadPoint(sb);
  wx.resolve(resp(200, wxEnv(weatherData({ recent: UNAV }))));
  await sb.flush();
  const t = sb.el("weatherTableWrap").innerHTML;
  assert.ok(t.includes("13.4"), t);
  assert.ok(!t.includes("15.1"), "yo'q bo'limdan qiymat ko'rsatilmasligi kerak");
  assert.ok(sb.el("weatherMessage").textContent.toLowerCase().includes("joriy yil"), sb.el("weatherMessage").textContent);
  assert.ok(sb.el("weatherMessage").textContent.includes("yuklanmadi"));
});

test("W5: eski nuqtaning ob-havo javobi yangi nuqta kartasini bosib ketmaydi", async () => {
  const sb = makeSandbox();
  const { wx } = await loadPoint(sb);
  sb.ev("fetchSoilData(42, 70)");
  sb.fetches[sb.fetches.length - 1].resolve(resp(200, soilWithRecs(42, 70)));
  await sb.flush();
  wx.resolve(resp(200, wxEnv(weatherData())));   // eski, allaqachon bekor qilingan so'rov
  await sb.flush();
  assert.ok(sb.el("weatherMessage").textContent.includes("yuklanmoqda"), sb.el("weatherMessage").textContent);
  assert.strictEqual(sb.el("weatherTableWrap").style.display, "none");
});

// abortga e'tibor bermaydigan fetch bilan ham eski javob yangi holatni bosib ketmasligi kerak (himoya qatlami)
function ignoreAbortFetch(sb) {
  sb.ctx.fetch = (url, opts = {}) => new Promise((resolve, reject) => { sb.fetches.push({ url, opts, resolve, reject }); });
}
test("W5b: abortni e'tiborsiz qoldiruvchi fetch bilan eski ob-havo javobi yangi kartani bosmaydi", async () => {
  const sb = makeSandbox();
  ignoreAbortFetch(sb);
  const { wx } = await loadPoint(sb);
  sb.ev("fetchSoilData(42, 70)");
  sb.fetches[sb.fetches.length - 1].resolve(resp(200, soilWithRecs(42, 70)));
  await sb.flush();
  wx.resolve(resp(200, wxEnv(weatherData())));
  await sb.flush();
  assert.ok(sb.el("weatherMessage").textContent.includes("yuklanmoqda"), sb.el("weatherMessage").textContent);
  assert.strictEqual(sb.ev("currentWeather"), null);
});
test("G6d: abortni e'tiborsiz qoldiruvchi fetch bilan eski yer turi javobi yangisini bosmaydi", async () => {
  const sb = makeSandbox();
  ignoreAbortFetch(sb);
  const { rec } = await loadPoint(sb);
  sb.ev("setLandType('lalmi')");
  await sb.flush();
  rec.resolve(resp(200, recommendData({ yer_turi: "sugoriladigan" })));   // eski (sug'oriladigan)
  await sb.flush();
  assert.strictEqual(sb.ev("currentRecommendation"), null, "eski javob qabul qilindi");
  const last = sb.fetches[sb.fetches.length - 1];
  last.resolve(resp(200, recommendData({ yer_turi: "lalmi" })));
  await sb.flush();
  assert.strictEqual(sb.ev("currentRecommendation.yer_turi"), "lalmi");
});

test("W6: ob-havo/iqlim so'rovlari kechiksa ham tuproq yuklanishi bloklanmaydi (overlay yopiladi)", async () => {
  const sb = makeSandbox();
  await loadPoint(sb);
  assert.strictEqual(sb.el("loadingOverlay").isActive(), false);
  assert.strictEqual(sb.el("dispLat").textContent, "41.0000");
});

test("E1: iqlim matnlari (escapeHtml) maxsus belgilarni qochiradi", async () => {
  const sb = makeSandbox();
  assert.strictEqual(sb.ev(`escapeHtml('<b>"x"&\\'')`), "&lt;b&gt;&quot;x&quot;&amp;&#39;");
  assert.strictEqual(sb.ev("escapeHtml(null)"), "");
});

// ===== tekstura tengligi: JS classifyTexture == Python usda_sinf
test("tekstura: JS classifyTexture Python usda_sinf bilan 100% mos", async () => {
  const file = process.env.TEXTURE_EXPECTED;
  if (!file) { console.log("  (o'tkazib yuborildi: TEXTURE_EXPECTED berilmagan)"); return; }
  const rows = JSON.parse(fs.readFileSync(file, "utf8"));
  assert.ok(rows.length > 500, "kutilgan jadval juda kichik");
  const sb = makeSandbox();
  const seen = new Set();
  const bad = [];
  for (const [clay, sand, silt, usda] of rows) {
    const got = sb.ev(`classifyTexture(${clay}, ${sand}, ${silt})`).usda.toLowerCase();
    seen.add(got);
    if (got !== usda) bad.push([clay, sand, silt, usda, got]);
  }
  assert.deepStrictEqual(bad.slice(0, 5), [], `${bad.length} ta nomuvofiqlik`);
  assert.strictEqual(seen.size, 12, "12 ta USDA sinfining hammasi uchramadi: " + [...seen].join(","));
});

// ===== T08: gibrid model
function gibCrop(o = {}) {
  return Object.assign({
    ekin: "g'o'za", ekin_nom: "G'o'za (paxta)", takroriy: false, S: 84.1, orin: 1, holat: "yaroqli",
    veto_sababi: null, min_omil: "harorat", yoq_omillar: [], mu: { ph: 1, harorat: 0.6 }, t_mavsum: 20, D: 0.3,
  }, o);
}
function gibData(ekinlar, o = {}) {
  return Object.assign({
    mavjud: true, gamma: 0.5, eps: 0.05, holat_parametr: "vaqtinchalik: T06 dan keyin yangilanadi",
    ekinlar, ogohlantirishlar: [],
  }, o);
}

test("T08a: renderGibridCrops: yaroqsiz ekin izohida veto sababi, S bar va belgi bor", async () => {
  const sb = makeSandbox();
  const g = gibData([gibCrop({ ekin_nom: "Sholi", S: 0, holat: "yaroqsiz", veto_sababi: "ph", min_omil: "ph" })]);
  sb.ev(`renderGibridCrops(${JSON.stringify(g)})`);
  const html = sb.el("cropList").innerHTML;
  assert.ok(html.includes("Yaroqsiz: pH chegaradan tashqarida"), html);
  assert.ok(html.includes("Sholi") && html.includes("width: 0%"), html);
  assert.ok(html.includes("badge-rej"), html);
});

test("T08b: renderGibridCrops: yoq_omillar matni, cheklovchi omil va banner chiqadi", async () => {
  const sb = makeSandbox();
  const g = gibData([gibCrop({ yoq_omillar: ["ec", "harorat"] })]);
  sb.ev(`renderGibridCrops(${JSON.stringify(g)})`);
  const html = sb.el("cropList").innerHTML;
  assert.ok(html.includes("Ma&#39;lumot yo&#39;q: sho&#39;rlanish (EC), mavsum harorati"), html);
  assert.ok(html.includes("Cheklovchi omil: mavsum harorati (μ = 0.6)"), html);
  assert.ok(html.includes("Gibrid model: γ = 0.5, vaqtinchalik, kalibrlanmagan"), html);
  assert.ok(html.includes("badge-opt") && html.includes("width: 84.1%"), html);
});

test("T08b1: renderGibridCrops: parametr_yoq alohida kulrang matn bilan chiqadi", async () => {
  const sb = makeSandbox();
  const g = gibData([gibCrop({ parametr_yoq: ["ec"] })]);
  sb.ev(`renderGibridCrops(${JSON.stringify(g)})`);
  const html = sb.el("cropList").innerHTML;
  assert.ok(html.includes("Bu ekin uchun parametr yo&#39;q: sho&#39;rlanish (EC)"), html);
  assert.ok(html.includes("crop-note noparam"), html);
  assert.ok(!html.includes("Ma&#39;lumot yo&#39;q"), html);
});

test("T08b2: holat_parametr bo'sh bo'lsa banner yo'q; hisoblanmadi -> S o'rniga '—', bar 0", async () => {
  const sb = makeSandbox();
  const g = gibData([gibCrop({ S: null, holat: "hisoblanmadi", min_omil: null, yoq_omillar: ["ph"] })], { holat_parametr: null });
  sb.ev(`renderGibridCrops(${JSON.stringify(g)})`);
  const html = sb.el("cropList").innerHTML;
  assert.ok(!html.includes("gib-banner"), html);
  assert.ok(html.includes("Hisoblanmadi") && html.includes("width: 0%") && !html.includes("Cheklovchi"), html);
});

test("T08c: renderGibridCrops: mavjud=false bo'lsa ro'yxat o'rniga sabab matni", async () => {
  const sb = makeSandbox();
  sb.ev(`renderGibridCrops({ mavjud: false, sabab: "Lalmi yer uchun suv omili yo'q" })`);
  const c = sb.el("cropList");
  assert.strictEqual(c.innerHTML, "");
  assert.strictEqual(c.children.length, 1);
  assert.strictEqual(c.children[0].textContent, "Lalmi yer uchun suv omili yo'q");
});

test("T08d: renderGibridCrops: HTML maxsus belgilar escape qilinadi (nom, veto sababi, omil, banner)", async () => {
  const sb = makeSandbox();
  const g = gibData([gibCrop({ ekin_nom: "<img src=x onerror=1>", holat: "yaroqsiz", S: 0, veto_sababi: "<b>x</b>",
                               yoq_omillar: ["<script>"] })], { gamma: "<i>" });
  sb.ev(`renderGibridCrops(${JSON.stringify(g)})`);
  const html = sb.el("cropList").innerHTML;
  assert.ok(!html.includes("<img") && !html.includes("<b>") && !html.includes("<script>") && !html.includes("<i>"), html);
  assert.ok(html.includes("&lt;img src=x onerror=1&gt;") && html.includes("&lt;b&gt;x&lt;/b&gt;"), html);
});

function gibRecommend(o = {}) {
  return Object.assign({
    status: "success", lat: 41, lon: 69, yer_turi: "sugoriladigan", davr: "kuzatuv", model: "gibrid",
    iqlim: { used: true, message: ANNUAL_MSG, detail: null, info: null },
    profile: { ph: 7.8, gumus: 2.07, milliy_nom: "Soil", milliy_sinf: 3 },
    salinity: null, gibrid: gibData([gibCrop(), gibCrop({ ekin_nom: "Sholi", S: 40, holat: "cheklangan" })]),
    warnings: ["w1"],
  }, o);
}

test("T08e: standart model kosinus; so'rovga &model= qo'shiladi", async () => {
  const sb = makeSandbox();
  assert.strictEqual(sb.ev("currentModel"), "kosinus");
  const { rec } = await loadPoint(sb);
  assert.ok(rec.url.includes("&model=kosinus"), rec.url);
});

test("T08f: setModel('gibrid') faqat recommend ni qayta so'raydi; tugma holati; noto'g'ri qiymat e'tiborsiz", async () => {
  const sb = makeSandbox();
  const bC = makeEl("c", "BUTTON"); bC.attrs["data-model"] = "kosinus"; bC.classList.add("active");
  const bG = makeEl("g", "BUTTON"); bG.attrs["data-model"] = "gibrid";
  sb.qsa[".model-btn"] = [bC, bG];
  const { rec, wx } = await loadPoint(sb);
  const before = sb.fetches.length;
  sb.ev("setModel('boshqa')");
  assert.strictEqual(sb.ev("currentModel"), "kosinus");
  assert.strictEqual(sb.fetches.length, before);
  sb.ev("setModel('gibrid')");
  await sb.flush();
  assert.strictEqual(sb.fetches.length, before + 1, "faqat bitta yangi so'rov");
  const last = sb.fetches[sb.fetches.length - 1];
  assert.ok(last.url.startsWith("/api/recommend") && last.url.includes("model=gibrid"), last.url);
  assert.strictEqual(rec.opts.signal.aborted, true);
  assert.strictEqual(wx.opts.signal.aborted, false);
  assert.strictEqual(bG.isActive(), true);
  assert.strictEqual(bC.isActive(), false);
});

test("T08g: gibrid javobi 0-30 sm da ro'yxatni chizadi; boshqa qatlamda 'faqat 0-30 sm' xabari", async () => {
  const sb = makeSandbox();
  const { rec } = await loadPoint(sb);
  sb.ev("currentModel = 'gibrid'");
  sb.ev("setModel('gibrid')");
  await sb.flush();
  const last = sb.fetches[sb.fetches.length - 1];
  last.resolve(resp(200, gibRecommend()));
  await sb.flush();
  const html = sb.el("cropList").innerHTML;
  assert.ok(html.includes("G&#39;o&#39;za (paxta)") && html.includes("Gibrid model: γ = 0.5"), html);
  assert.ok(!html.includes("Ekin0"), "kosinus ro'yxati chiqmasligi kerak");
  assert.strictEqual(sb.el("recMethodBadge").textContent, "Gibrid (Veto + Libix + WGM)");
  sb.ev("currentSelectedDepth = '0-5cm'; refreshCropView()");
  assert.strictEqual(sb.el("cropList").children[0].textContent, "Gibrid model faqat 0–30 sm qatlam uchun");
  assert.strictEqual(sb.el("climateNote").textContent, "Gibrid model faqat 0–30 sm qatlam uchun");
});

test("T08h: gibrid javobida 'gibrid' bloki yo'q bo'lsa xato holati (jim to'qima yo'q)", async () => {
  const sb = makeSandbox();
  await loadPoint(sb);
  sb.ev("setModel('gibrid')");
  await sb.flush();
  const last = sb.fetches[sb.fetches.length - 1];
  last.resolve(resp(200, gibRecommend({ gibrid: undefined })));
  await sb.flush();
  assert.strictEqual(sb.ev("climateState"), "error");
  assert.ok(!sb.el("cropList").innerHTML.includes("badge-opt"));
});

// ===== T26: gibrid model v2
test("T26a: v2 ekin: sinf belgisi, to'liq emas, ekspert, ogohlantirish, yaxshilash va Duxovniy qatori", async () => {
  const sb = makeSandbox();
  const g = gibData([gibCrop({
    S: 62, sinf: "S3", min_omil: "esp", mu: { ph: 1, ec: 0.776, esp: 0.62 }, toliq_emas: true, oylar_holati: "ekspert",
    ec_duxovniy: 0.45, ogoh: ["tuproq og'ir"], yaxshilash: ["<b>organik</b>"],
  })], { gamma: 1, holat_parametr: null });
  sb.ev(`renderGibridCrops(${JSON.stringify(g)})`);
  const html = sb.el("cropList").innerHTML;
  for (const s of ["S3 · cheklangan mos", "badge-mod", "natriy (ESP) (μ = 0.62)", "Ma&#39;lumot to&#39;liq emas", "ekspert qarori",
    "FAO 78 %", "(Duxovniy) 45 %", "Ogohlantirish: tuproq og&#39;ir", "Yaxshilash mumkin: &lt;b&gt;organik"]) {
    assert.ok(html.includes(s), s + " yo'q: " + html);
  }
  assert.ok(!html.includes("gib-banner") && !html.includes("<b>organik"), html);
});

test("T26b: v2 yaroqsiz ekinda sinf o'rniga 'Yaroqsiz' va veto sababi; v1 javobida v2 izohlari yo'q", async () => {
  const sb = makeSandbox();
  sb.ev(`renderGibridCrops(${JSON.stringify(gibData([gibCrop({ S: 0, sinf: "N", holat: "yaroqsiz", veto_sababi: "ec", min_omil: "ec" })]))})`);
  let html = sb.el("cropList").innerHTML;
  assert.ok(html.includes("Yaroqsiz: sho&#39;rlanish (EC)") && !html.includes("N · mos emas"), html);
  sb.ev(`renderGibridCrops(${JSON.stringify(gibData([gibCrop()]))})`);
  html = sb.el("cropList").innerHTML;
  assert.ok(html.includes("Yaroqli") && !html.includes("Ogohlantirish") && !html.includes("Yaxshilash"), html);
});

test("T26c: setModel('gibrid_v2') so'rovi va ko'rinishi; boshqa model javobi qabul qilinmaydi", async () => {
  const sb = makeSandbox();
  await loadPoint(sb);
  sb.ev("setModel('gibrid_v2')");
  await sb.flush();
  let last = sb.fetches[sb.fetches.length - 1];
  assert.ok(last.url.endsWith("model=gibrid_v2"), last.url);
  last.resolve(resp(200, gibRecommend({ model: "gibrid_v2", gibrid: gibData([gibCrop({ sinf: "S2" })], { gamma: 1, holat_parametr: null }) })));
  await sb.flush();
  assert.ok(sb.el("cropList").innerHTML.includes("S2 · mos"));
  assert.strictEqual(sb.el("recMethodBadge").textContent, "Gibrid v2 (cheklovchi omil)");
  sb.ev("setModel('gibrid_v2')");
  await sb.flush();
  last = sb.fetches[sb.fetches.length - 1];
  last.resolve(resp(200, gibRecommend()));
  await sb.flush();
  assert.strictEqual(sb.ev("climateState"), "error");
});

// ---------------------------------------------------------------- ishga tushirish
(async () => {
  let failed = 0;
  for (const t of tests) {
    try {
      await t.fn();
      console.log("PASS  " + t.name);
    } catch (e) {
      failed += 1;
      console.log("FAIL  " + t.name + "\n        " + String(e && e.message || e).split("\n").slice(0, 3).join("\n        "));
    }
  }
  console.log(`\n${tests.length - failed}/${tests.length} o'tdi`);
  process.exit(failed ? 1 : 0);
})();
