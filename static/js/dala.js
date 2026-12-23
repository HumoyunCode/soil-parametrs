/*
 * "Dalam" sahifasi (T21): 1) dalani belgilash, 2) tahlil raqamlari, 3) ekinlar mosligi.
 * Hisob serverda (/api/lab, /api/lab/excel, tahlilsiz: /api/recommend?model=gibrid_v2). Bu yerda formula yo'q.
 * Fayl boshidagi sof funksiyalar Node testida tekshiriladi (tests/js/run_dala_tests.js).
 */
"use strict";

/* ---------------------------------------------------------------- Sof funksiyalar */
const YER_R = 6371008.8;   // Yerning o'rtacha radiusi, m

/** Burchaklar [[lat, lon], ...] ni metrga o'tkazadi (kichik maydon uchun mahalliy tekislik). */
function metrga(n) {
  const r = Math.PI / 180, lat0 = n.reduce((s, p) => s + p[0], 0) / n.length, lon0 = n[0][1];
  return n.map((p) => [(p[1] - lon0) * r * YER_R * Math.cos(lat0 * r), (p[0] - lat0) * r * YER_R]);
}

function maydonGa(n) {
  if (n.length < 3) return 0;
  const m = metrga(n);
  let s = 0;
  m.forEach((p, i) => { const q = m[(i + 1) % m.length]; s += p[0] * q[1] - q[0] * p[1]; });
  return Math.abs(s) / 2 / 10000;
}

/** Shakl markazi (og'irlik markazi). Yuzasi 0 bo'lsa burchaklar o'rtachasi. */
function markaz(n) {
  const lat0 = n[0][0], lon0 = n[0][1];
  let s = 0, a = 0, b = 0;
  n.forEach((p, i) => {
    const q = n[(i + 1) % n.length];
    const x1 = p[1] - lon0, y1 = p[0] - lat0, x2 = q[1] - lon0, y2 = q[0] - lat0, k = x1 * y2 - x2 * y1;
    s += k; a += (y1 + y2) * k; b += (x1 + x2) * k;
  });
  if (Math.abs(s) < 1e-14) return [0, 1].map((i) => n.reduce((t, p) => t + p[i], 0) / n.length);
  return [lat0 + a / (3 * s), lon0 + b / (3 * s)];
}

/** Dala chegarasi o'zini kesib o'tadimi (burchaklar noto'g'ri tartibda bosilgan). */
function kesishadi(n) {
  const yon = (a, b, c) => Math.sign((b[1] - a[1]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[1] - a[1]));
  const k = n.length;
  for (let i = 0; i < k; i++) {
    for (let j = i + 2; j < k; j++) {
      if (i === 0 && j === k - 1) continue;      // qo'shni tomonlar
      const a = n[i], b = n[i + 1], c = n[j], d = n[(j + 1) % k];
      if (yon(a, b, c) * yon(a, b, d) < 0 && yon(c, d, a) * yon(c, d, b) < 0) return true;
    }
  }
  return false;
}

/** "7,9" -> 7.9; bo'sh -> null; son bo'lmasa NaN. */
function sonOqi(matn) {
  const s = String(matn).trim().replace(",", ".");
  if (!s) return null;
  return /^\d*\.?\d+$|^\d+\.$/.test(s) ? Number(s) : NaN;
}

function gapMatni(n) {
  if (n.length === 0) return "Dalangizning bir burchagini bosing";
  if (n.length < 3) return "Keyingi burchakni bosing";
  if (kesishadi(n)) return "Chiziqlar kesishib qoldi. Burchakni suring yoki \"Orqaga\" ni bosing";
  const ga = maydonGa(n);
  return `Dala: ${ga < 0.1 ? "0.1 gektardan kichik" : ga.toFixed(ga < 100 ? 1 : 0) + " gektar"}. Burchak qo'shish yoki surish mumkin`;
}

/** "2025-10 - 2026-09" -> "10.2025 – 09.2026" (qator oxirida bo'linmaydi). */
function davrMatni(davr) {
  return String(davr).replace(/(\d{4})-(\d{2})/g, "$2.$1").replace(/ - /g, "\u00a0\u2013\u00a0");
}

const SINF_NOMI = { S1: "Juda mos", S2: "Mos", S3: "Kam mos", N: "Mos emas" };

/** Server qatoridan ekranga: sinf, joy va izoh. Ball yo'q bo'lsa son ko'rsatilmaydi. */
function ekinKorinishi(e, chala) {
  if (e.S === null || e.S === undefined) return { sinf: "", nomi: "Hisoblanmadi", joy: 0, eni: 0, izoh: "ma'lumot yetarli emas" };
  // Pastga yaxlitlanadi: 89.6 "90 ball" bo'lib, "Juda mos" chegarasiga zid ko'rinmasin
  const [a, b] = e.oraliq ? e.oraliq.S : [e.S, e.S], [sa, sb] = e.oraliq ? e.oraliq.sinf : [e.sinf, e.sinf];
  const ball = Math.floor(a) === Math.floor(b) ? Math.floor(a) : `${Math.floor(a)}\u2013${Math.floor(b)}`;
  const izoh = [`${ball} ball`, e.sabab || "cheklov topilmadi"];
  if (chala) izoh.push("ma'lumot to'liq emas");
  return { sinf: sa, nomi: sa === sb ? SINF_NOMI[sa] : `${SINF_NOMI[sa]} \u2013 ${SINF_NOMI[sb]}`, joy: a, eni: b - a, izoh: izoh.join(" · ") };
}

if (typeof module !== "undefined") {
  module.exports = { maydonGa, markaz, kesishadi, sonOqi, gapMatni, ekinKorinishi, davrMatni };
}

/* ---------------------------------------------------------------- Sahifa */
function dalaSahifasi() {
  const $ = (id) => document.getElementById(id);
  const sokin = matchMedia("(prefers-reduced-motion: reduce)");
  const xarita = L.map("xarita", {
    center: [41.3775, 64.5883], zoom: 6, minZoom: 5, maxZoom: 19, maxBounds: [[36.0, 54.0], [46.5, 74.5]], zoomControl: false,
  });
  L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    { attribution: "Tiles &copy; Esri &mdash; World Imagery | Qidiruv &copy; OpenStreetMap", maxNativeZoom: 18, maxZoom: 19 }).addTo(xarita);
  L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}",
    { maxNativeZoom: 18, maxZoom: 19 }).addTo(xarita);
  L.control.zoom({ position: "topright" }).addTo(xarita);
  document.querySelector(".leaflet-top.leaflet-right").style.top = "64px";

  let nuqta = [], belgilar = [], sozlama = null, sorov = 0, qatorlar = [], kechikish = 0;
  const shakl = L.polygon([], { color: "#6ee7b7", weight: 3, fillColor: "#34d399", fillOpacity: 0.3, interactive: false }).addTo(xarita);

  /* ---- 1-qadam: dala */
  function shaklYangila() {
    shakl.setLatLngs(nuqta);
    const yomon = nuqta.length > 2 && kesishadi(nuqta);
    shakl.setStyle({ color: yomon ? "#fb7185" : "#6ee7b7", fillColor: yomon ? "#fb7185" : "#34d399" });
    $("gap").textContent = gapMatni(nuqta);
    $("orqaga").disabled = $("boshidan").disabled = nuqta.length === 0;
  }

  function belgilarniQoy() {
    belgilar.forEach((b) => b.remove());
    belgilar = nuqta.map((p, i) => {
      const b = L.marker(p, {
        draggable: true, title: `${i + 1}-burchak`, alt: `${i + 1}-burchak`,
        icon: L.divIcon({ className: "burchak", iconSize: [22, 22] }),
      }).addTo(xarita);
      b.on("drag", () => { const q = b.getLatLng(); nuqta[i] = [q.lat, q.lng]; shaklYangila(); });
      b.on("dragend", dalaOzgardi);
      return b;
    });
    shaklYangila();
  }

  const dalaTayyor = () => nuqta.length > 2 && !kesishadi(nuqta) && maydonGa(nuqta) > 0;

  function dalaOzgardi() {
    // Kompyuterda natija xarita yonida turadi: dala o'zgarsa natija ham yangilanadi
    if (document.body.dataset.qadam === "3" && document.body.dataset.tur !== "excel" && dalaTayyor()) kechiktir(qaytaHisobla);
  }

  xarita.on("click", (e) => {
    if (nuqta.length >= 60) return;
    nuqta.push([e.latlng.lat, e.latlng.lng]);
    belgilarniQoy();
    dalaOzgardi();
  });
  $("orqaga").onclick = () => { nuqta.pop(); belgilarniQoy(); dalaOzgardi(); };
  $("boshidan").onclick = () => { nuqta = []; belgilarniQoy(); };

  function gapAyt(matn) {
    const g = $("gap");
    g.textContent = matn;
    g.classList.remove("silkin");
    void g.offsetWidth;            // animatsiya qaytadan boshlanishi uchun
    g.classList.add("silkin");
  }

  function dalaKerak() {
    if (dalaTayyor()) return true;
    qadam(1);
    gapAyt(nuqta.length > 2 ? gapMatni(nuqta) : "Avval dalaning kamida 3 burchagini bosing");
    return false;
  }

  function uchib(lat, lon, z) {
    if (sokin.matches) xarita.setView([lat, lon], z); else xarita.flyTo([lat, lon], z, { duration: 1.2 });
  }

  $("menTurgan").onclick = () => {
    if (!navigator.geolocation) { gapAyt("Bu qurilma joyni aniqlay olmaydi. Joy nomini yozib qidiring"); return; }
    $("gap").textContent = "Joyingiz aniqlanmoqda…";
    navigator.geolocation.getCurrentPosition(
      (p) => { uchib(p.coords.latitude, p.coords.longitude, 17); shaklYangila(); },
      (e) => gapAyt(e.code === 1 ? "Joyni aniqlashga ruxsat berilmadi. Joy nomini yozib qidiring" : "Joy aniqlanmadi. Joy nomini yozib qidiring"),
      { enableHighAccuracy: true, timeout: 15000 });
  };

  $("qidiruv").onsubmit = async (e) => {
    e.preventDefault();
    const nom = $("joyNomi").value.trim(), ul = $("topilgan");
    if (nom.length < 2) return;
    const yoz = (matn) => { const li = document.createElement("li"); li.textContent = matn; ul.replaceChildren(li); ul.hidden = false; };
    yoz("Qidirilmoqda…");
    try {
      const u = "https://nominatim.openstreetmap.org/search?" + new URLSearchParams({ q: nom, format: "jsonv2", countrycodes: "uz", limit: "6", "accept-language": "uz" });
      const r = await fetch(u);
      if (!r.ok) throw new Error(r.status);
      const joylar = await r.json();
      if (!joylar.length) { yoz("Topilmadi. Boshqacha yozib ko'ring yoki xaritani suring"); return; }
      ul.replaceChildren(...joylar.map((j) => {
        const li = document.createElement("li"), b = document.createElement("button");
        b.type = "button";
        b.textContent = j.display_name;
        b.onclick = () => { ul.hidden = true; uchib(Number(j.lat), Number(j.lon), 15); };
        li.append(b);
        return li;
      }));
    } catch (x) {
      yoz("Qidiruv ishlamadi. Internetni tekshiring yoki xaritani suring");
    }
  };
  $("joyNomi").oninput = () => { $("topilgan").hidden = true; };
  xarita.on("movestart click", () => { $("topilgan").hidden = true; });

  /* ---- Qadamlar */
  function qadam(n) {
    document.body.dataset.qadam = n;
    xatoYoz("");
    xarita.invalidateSize();
    $("sarlavha" + n).focus({ preventScroll: true });
    if (matchMedia("(max-width: 899px)").matches) window.scrollTo(0, 0);
  }
  document.querySelectorAll("button[data-qadam]").forEach((b) => { b.onclick = () => qadam(b.dataset.qadam); });
  $("tahlilBor").onclick = () => { if (dalaKerak()) { document.body.dataset.tur = "lab"; qadam(2); $("ph").focus(); } };
  $("tahlilYoq").onclick = () => { if (dalaKerak()) hisobYubor("taxminiy", $("tahlilYoq")); };

  function xatoYoz(matn) { $("xato").textContent = matn; $("xato").hidden = !matn; }

  /* ---- 2-qadam: raqamlar, jonli shkala */
  const belgiQoy = (i, joy, eni) => { i.style.left = joy + "%"; i.style.width = `calc(18px + ${eni}%)`; };
  const CHEGARA = { ph: [4, 10], ec: [0, 16] };     // shkala uchlari, faqat ko'rinish uchun

  /** o = [past, yuqori] yoki null. Oraliq bo'lsa belgi cho'ziladi. */
  function shkalaSur(id, o) {
    const s = document.querySelector(`#${id}Maydon .shkala`), [a, b] = CHEGARA[id];
    s.classList.toggle("bor", o !== null);
    if (o === null) return;
    const [p, q] = o.map((x) => Math.max(0, Math.min(100, (x - a) / (b - a) * 100)));
    belgiQoy(s.firstElementChild, p, q - p);
  }

  /** Maydon qiymati va xatosi. Xato matni yozib bo'lingach (majbur) yoki aniq xatoda chiqadi. */
  function maydonTekshir(id, majbur) {
    const x = sonOqi($(id).value), tur = $("ecTuri").value;
    let ch = sozlama && sozlama.chegaralar[id];
    if (id === "ec" && tur === "quruq") ch = [0, 100];
    let xato = "";
    if (Number.isNaN(x)) xato = "Faqat raqam yozing, masalan 7.9";
    else if (x !== null && ch && (x < ch[0] || x > ch[1])) xato = `${ch[0]} dan ${ch[1]} gacha bo'lishi kerak. Vergulni tekshiring`;
    const korsat = xato && (majbur || Number.isNaN(x) || x > (ch ? ch[1] : Infinity));
    const iz = $(id + "Izoh");
    $(id + "Maydon").classList.toggle("yomon", Boolean(korsat));
    $(id).setAttribute("aria-invalid", korsat ? "true" : "false");
    iz.textContent = korsat ? xato : iz.dataset.asl;
    let joy = xato || x === null ? null : [x, x];
    if (id === "ec" && joy !== null) {
      const t = sozlama && sozlama.ec_turlari[tur];
      joy = t && t.koef !== null ? t.koef.map((c) => x * c) : null;      // turi noma'lum bo'lsa shkalada joyi ham noma'lum
      if (!xato && joy === null && sozlama) iz.textContent = "Bu turda sho'rlanish hisobga olinmaydi";
      else if (!xato && joy && joy[0] !== joy[1]) iz.textContent = `ECe da ${joy.map((v) => v.toFixed(1)).join("\u2013")}`;
    }
    shkalaSur(id, joy);
    return { x, xato };
  }

  function kechiktir(f) { clearTimeout(kechikish); kechikish = setTimeout(f, 450); }

  function raqamOzgardi() {
    const p = maydonTekshir("ph"), e = maydonTekshir("ec");
    clearTimeout(kechikish);
    // Natija ko'rinib tursa (kompyuter), raqam o'zgarishi bilan ekinlar shkalada suriladi
    if (document.body.dataset.qadam === "3" && !p.xato && !e.xato && (p.x !== null || e.x !== null)) kechiktir(qaytaHisobla);
  }
  ["ph", "ec"].forEach((id) => { $(id).oninput = raqamOzgardi; $(id).onblur = () => maydonTekshir(id, true); });
  $("ecTuri").onchange = raqamOzgardi;

  $("raqamlar").onsubmit = (e) => {
    e.preventDefault();
    clearTimeout(kechikish);
    const p = maydonTekshir("ph", true), q = maydonTekshir("ec", true);
    if (p.xato || q.xato) { $(p.xato ? "ph" : "ec").focus(); return; }
    if (p.x === null && q.x === null) { xatoYoz("pH yoki sho'rlanishdan kamida bittasini yozing"); $("ph").focus(); return; }
    if (dalaKerak()) hisobYubor("lab", $("hisobla"));
  };

  /* ---- Server */
  async function javob(r) {
    const d = await r.json().catch(() => null);
    if (r.ok && d) return d;
    throw new Error(d && typeof d.detail === "string" ? d.detail : "Hisoblab bo'lmadi. Birozdan keyin qayta urinib ko'ring");
  }

  function sorovYubor(tur) {
    const [lat, lon] = markaz(nuqta);
    if (tur === "taxminiy") {
      return fetch("/api/recommend?" + new URLSearchParams({ lat: lat.toFixed(5), lon: lon.toFixed(5), model: "gibrid_v2" })).then(javob);
    }
    return fetch("/api/lab", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ lat, lon, ph: sonOqi($("ph").value), ec: sonOqi($("ec").value), ec_turi: $("ecTuri").value }),
    }).then(javob);
  }

  async function hisobYubor(tur, tugma, jonli) {
    const raqam = ++sorov;
    xatoYoz("");
    $("ekinlar").classList.add("kutish");
    if (tugma) { tugma.disabled = true; tugma.classList.add("band"); }
    try {
      const d = await sorovYubor(tur);
      if (raqam !== sorov) return;           // eskirgan javob
      document.body.dataset.tur = tur;
      $("namunaMaydon").hidden = true;
      if (!jonli) qadam(3);
      natijaChiz(tur === "lab" ? d : taxminiyMoslash(d), tur);
    } catch (x) {
      if (raqam === sorov) xatoYoz(x instanceof TypeError ? "Server javob bermadi. Internetni tekshiring" : x.message);
    } finally {
      if (raqam === sorov) $("ekinlar").classList.remove("kutish");
      if (tugma) { tugma.disabled = false; tugma.classList.remove("band"); }
    }
  }
  const qaytaHisobla = () => { if (dalaTayyor()) hisobYubor(document.body.dataset.tur, null, true); };

  function taxminiyMoslash(d) {
    const es = [...(d.warnings || [])];
    if (!d.iqlim.used) es.unshift(d.iqlim.message);
    return { ekinlar: d.gibrid.ekinlar || [], eslatmalar: es, iqlim: { used: d.iqlim.used, davr: d.iqlim.info && d.iqlim.info.davr } };
  }

  /* ---- 3-qadam: natija */
  function manbaMatni(d, tur) {
    const ob = d.iqlim.used ? `ob-havo ${davrMatni(d.iqlim.davr)}` : "ob-havosiz";
    if (tur === "taxminiy") return `Taxminiy: ochiq tuproq xaritasidan (bir katagi taxminan 250 metr), ${ob}.`;
    const k = d.kirish, r = [];
    if (k.ph !== null) r.push(`pH ${k.ph}`);
    if (k.ece_oraliq !== null) r.push(`sho'rlanish (ECe) ${[...new Set(k.ece_oraliq.map((v) => String(Number(v.toFixed(1)))))].join("\u2013")}`);
    return `${r.length ? r.join(", ") : "Raqamlar hisobga olinmadi"}, ${ob}.`;
  }

  function natijaChiz(d, tur) {
    const ul = $("ekinlar");
    // Ob-havosiz hisobda takroriy ekish asosiysi bilan bir xil chiqadi, takrorlanmaydi
    const ekinlar = d.ekinlar.filter((e) => d.iqlim.used || !e.takroriy);
    const chalaBor = ekinlar.some((e) => e.toliq_emas) && !ekinlar.every((e) => e.toliq_emas);
    const eski = new Map([...ul.children].map((li) => [li.dataset.kalit, { li, y: li.getBoundingClientRect() }]));
    const yangi = ekinlar.map((e) => {
      const kalit = e.ekin + (e.takroriy ? "|t" : ""), k = ekinKorinishi(e, chalaBor && e.toliq_emas);
      let li = eski.has(kalit) ? eski.get(kalit).li : null;
      if (!li) {
        li = document.createElement("li");
        li.className = "ekin";
        li.dataset.kalit = kalit;
        li.innerHTML = '<div class="ekin-bosh"><span class="ekin-nom"></span><span class="ekin-sinf"></span></div><div class="yol" aria-hidden="true"><i></i></div><span class="ekin-izoh"></span>';
      }
      li.dataset.sinf = k.sinf;
      li.querySelector(".ekin-nom").textContent = e.ekin_nom;
      li.querySelector(".ekin-sinf").textContent = k.nomi;
      li.querySelector(".ekin-izoh").textContent = k.izoh;
      return { li, joy: k.joy, eni: k.eni, kalit };
    });
    ul.replaceChildren(...yangi.map((y) => y.li));
    void ul.offsetWidth;                       // yangi belgilar 0 dan surilib borishi uchun
    yangi.forEach(({ li, joy, eni, kalit }) => {
      belgiQoy(li.querySelector(".yol i"), joy, eni);
      const e = eski.get(kalit);
      if (!e || sokin.matches) return;
      const y = li.getBoundingClientRect(), dx = e.y.left - y.left, dy = e.y.top - y.top;
      if (e.y.width && (dx || dy)) {
        li.animate([{ transform: `translate(${dx}px, ${dy}px)` }, { transform: "none" }], { duration: 450, easing: "cubic-bezier(.25,1,.4,1)" });
      }
    });
    $("manba").textContent = manbaMatni(d, tur);
    $("eslatmalar").replaceChildren(...d.eslatmalar.map((m) => { const li = document.createElement("li"); li.textContent = m; return li; }));
  }

  /* ---- Excel */
  $("excelTugma").onclick = () => $("excelFayl").click();
  $("excelFayl").onchange = async () => {
    const f = $("excelFayl").files[0], tugma = $("excelTugma");
    $("excelFayl").value = "";
    if (!f) return;
    const raqam = ++sorov;
    clearTimeout(kechikish);
    xatoYoz("");
    tugma.disabled = true;
    try {
      const q = new URLSearchParams();
      if (dalaTayyor()) { const [lat, lon] = markaz(nuqta); q.set("lat", lat); q.set("lon", lon); }
      const d = await fetch("/api/lab/excel?" + q, {
        method: "POST", body: f,
        headers: { "Content-Type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" },
      }).then(javob);
      if (raqam !== sorov) return;
      qatorlar = d.qatorlar;
      $("namuna").replaceChildren(...qatorlar.map((r, i) => new Option(`${r.nom || r.qator + "-qator"}${r.xato.length ? " (xato)" : ""}`, i)));
      document.body.dataset.tur = "excel";
      qadam(3);
      $("namunaMaydon").hidden = false;
      const birinchi = qatorlar.findIndex((r) => !r.xato.length);
      $("namuna").value = String(Math.max(0, birinchi));
      namunaChiz();
    } catch (x) {
      if (raqam === sorov) xatoYoz(x instanceof TypeError ? "Server javob bermadi. Internetni tekshiring" : x.message);
    } finally {
      tugma.disabled = false;
    }
  };

  function namunaChiz() {
    const r = qatorlar[Number($("namuna").value)];
    xatoYoz(r.xato.length ? `${r.qator}-qator: ${r.xato.join(". ")}` : "");
    if (r.xato.length) {
      $("ekinlar").replaceChildren(); $("eslatmalar").replaceChildren(); $("manba").textContent = "";
    } else {
      natijaChiz(r, "lab");
    }
  }
  $("namuna").onchange = namunaChiz;

  /* ---- Fon */
  const och = () => (document.documentElement.dataset.fon || (matchMedia("(prefers-color-scheme: light)").matches ? "och" : "qora")) === "och";
  const fonYozuv = () => { $("fonTugma").textContent = och() ? "Qora fon" : "Och fon"; };
  $("fonTugma").onclick = () => {
    const f = och() ? "qora" : "och";
    document.documentElement.dataset.fon = f;
    try { localStorage.setItem("dala_fon", f); } catch (e) { /* xotira yopiq */ }
    fonYozuv();
  };
  matchMedia("(prefers-color-scheme: light)").addEventListener("change", fonYozuv);
  fonYozuv();

  fetch("/api/lab/sozlama").then(javob).then((s) => { sozlama = s; raqamOzgardi(); }).catch(() => { /* shkalasiz ham ishlaydi, server o'zi tekshiradi */ });
  fetch("/api/geojson/uzbekistan").then(javob).then((g) => {
    const c = L.geoJSON(g, { interactive: false, style: { color: "#6ee7b7", weight: 1.5, fill: false } }).addTo(xarita);
    if (!nuqta.length && document.body.dataset.qadam === "1") xarita.fitBounds(c.getBounds());
  }).catch(() => { /* chegara chizig'i bo'lmasa ham xarita ishlaydi */ });
  shaklYangila();
}

if (typeof document !== "undefined") dalaSahifasi();
