"use strict";
(() => {
  // src/api.ts
  var UMUMIY_XATO = "Hisoblab bo'lmadi. Birozdan keyin qayta urinib ko'ring";
  async function javob(r) {
    const d = await r.json().catch(() => null);
    if (r.ok && d) return d;
    const detail = d && typeof d === "object" && "detail" in d ? d.detail : null;
    throw new Error(typeof detail === "string" ? detail : UMUMIY_XATO);
  }
  var joyParam = ([lat, lon]) => ({ lat: lat.toFixed(5), lon: lon.toFixed(5) });
  var xatoMatni = (x) => x instanceof TypeError ? "Server javob bermadi. Internetni tekshiring" : x instanceof Error ? x.message : UMUMIY_XATO;
  var tavsiya = (p, model) => fetch("/api/recommend?" + new URLSearchParams({ ...joyParam(p), model })).then((r) => javob(r));
  var ochiq = (p) => tavsiya(p, "gibrid_v2");
  var gibridV1 = (p) => tavsiya(p, "gibrid");
  var kosinus = (p) => tavsiya(p, "kosinus");
  var yubor = (url, d) => fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(d) }).then((r) => javob(r));
  var lab = ([lat, lon], k) => yubor("/api/lab", { lat, lon, ...k });
  var yer = (nuqtalar) => yubor("/api/yer", { nuqtalar });
  var excel = (p, f) => fetch("/api/lab/excel?" + new URLSearchParams(joyParam(p)), {
    method: "POST",
    body: f,
    headers: { "Content-Type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" }
  }).then((r) => javob(r));
  var sozlama = () => fetch("/api/lab/sozlama").then((r) => javob(r));
  var xaritaKaliti = () => fetch("/api/xarita").then((r) => javob(r)).then((d) => d.mapbox);
  var chegara = () => fetch("/api/geojson/uzbekistan").then((r) => javob(r));
  async function joyQidir(nom) {
    const q = new URLSearchParams({ q: nom, format: "jsonv2", countrycodes: "uz", limit: "6", "accept-language": "uz" });
    const r = await fetch("https://nominatim.openstreetmap.org/search?" + q);
    if (!r.ok) throw new Error(String(r.status));
    const d = await r.json();
    return d.map((j) => ({ nom: j.display_name, joy: [Number(j.lat), Number(j.lon)] }));
  }

  // src/geo.ts
  var YER_R = 63710088e-1;
  function metrga(n) {
    const r = Math.PI / 180, lat0 = n.reduce((s, p) => s + p[0], 0) / n.length, lon0 = n[0][1];
    return n.map((p) => [(p[1] - lon0) * r * YER_R * Math.cos(lat0 * r), (p[0] - lat0) * r * YER_R]);
  }
  function maydonGa(n) {
    if (n.length < 3) return 0;
    const m = metrga(n);
    let s = 0;
    m.forEach((p, i) => {
      const q = m[(i + 1) % m.length];
      s += p[0] * q[1] - q[0] * p[1];
    });
    return Math.abs(s) / 2 / 1e4;
  }
  function markaz(n) {
    const [lat0, lon0] = n[0];
    let s = 0, a = 0, b = 0;
    n.forEach((p, i) => {
      const q = n[(i + 1) % n.length];
      const x1 = p[1] - lon0, y1 = p[0] - lat0, x2 = q[1] - lon0, y2 = q[0] - lat0, k = x1 * y2 - x2 * y1;
      s += k;
      a += (y1 + y2) * k;
      b += (x1 + x2) * k;
    });
    if (Math.abs(s) < 1e-14) {
      return [n.reduce((t, p) => t + p[0], 0) / n.length, n.reduce((t, p) => t + p[1], 0) / n.length];
    }
    return [lat0 + a / (3 * s), lon0 + b / (3 * s)];
  }
  function kesishadi(n) {
    const yon = (a, b, c) => Math.sign((b[1] - a[1]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[1] - a[1]));
    const k = n.length;
    for (let i = 0; i < k; i++) {
      for (let j = i + 2; j < k; j++) {
        if (i === 0 && j === k - 1) continue;
        const a = n[i], b = n[i + 1], c = n[j], d = n[(j + 1) % k];
        if (yon(a, b, c) * yon(a, b, d) < 0 && yon(c, d, a) * yon(c, d, b) < 0) return true;
      }
    }
    return false;
  }
  var dalaTayyor = (n) => n.length > 2 && !kesishadi(n) && maydonGa(n) > 1e-4;

  // src/matn.ts
  function sonOqi(matn) {
    const s = matn.trim().replace(",", ".");
    if (!s) return null;
    return /^\d*\.?\d+$|^\d+\.$/.test(s) ? Number(s) : NaN;
  }
  var vergul = (x, xona = 1) => String(Number(x.toFixed(xona))).replace(".", ",");
  var oraliqMatni = (o, xona = 1) => [...new Set(o.map((v) => vergul(v, xona)))].join("–");
  function gektar(n) {
    const ga = maydonGa(n);
    return ga < 0.01 ? "0,01 gektardan kichik" : `${vergul(ga, ga < 10 ? 2 : ga < 100 ? 1 : 0)} gektar`;
  }
  var QOL_GAPI = "Xaritani suring. Belgilash uchun xaritadagi ko'rsatkichni bosing";
  function gapMatni(n) {
    if (n.length === 0) return "Xaritada dalangizning bir burchagini bosing";
    if (n.length < 3) return "Keyingi burchakni bosing";
    if (kesishadi(n)) return 'Chiziqlar kesishib qoldi. Burchakni suring yoki "Orqaga" ni bosing';
    return `${gektar(n)}. Yana burchak qo'shing yoki "Tayyor" ni bosing`;
  }
  var ekinJoyiEmas = (y) => y?.holat === "suv" || y?.holat === "tog";
  var yerMatni = (y) => !y?.xabar ? "" : ekinJoyiEmas(y) ? `${y.xabar} Bu yerda ekin ekilsa, tuproq tahlilini laboratoriya bo'limida kiriting.` : y.xabar;
  var davrMatni = (davr) => davr.replace(/(\d{4})-(\d{2})/g, "$2.$1").replace(/ - /g, " – ");

  // src/natija.ts
  var SINF_NOMI = { S1: "Juda mos", S2: "Mos", S3: "Kam mos", N: "Mos emas" };
  var SINFLAR = ["S1", "S2", "S3", "N"];
  function ochiqdan(d, joy) {
    const ec = d.salinity?.ec_0_30 ?? null, manba = d.salinity?.manba ?? "HWSD v2.0";
    return {
      manba: "ochiq",
      ekinlar: d.gibrid.ekinlar ?? [],
      eslatmalar: d.iqlim.used ? [...d.warnings] : [d.iqlim.message, ...d.warnings],
      davr: d.iqlim.used && d.iqlim.info ? d.iqlim.info.davr : null,
      sovuqsizKun: d.iqlim.info?.sovuqsiz_kun ?? null,
      ph: d.profile.ph,
      ece: ec === null ? null : [ec, ec],
      esp: d.salinity?.esp_0_30 ?? null,
      gumus: null,
      karbonat: null,
      gips: null,
      teksturaNomi: null,
      tuproqManba: "SoilGrids 2.0, 0–30 sm",
      ecManba: ec === null ? "ma'lumot yo'q" : manba,
      joy
    };
  }
  var TUR_NOMI = { ece: "ECe", "1:1": "EC 1:1", "1:5": "EC 1:5", quruq: "quruq qoldiq, %", bilmayman: "turi noma'lum" };
  function labdan(d, joy, manba) {
    const k = d.kirish;
    return {
      manba,
      ekinlar: d.ekinlar,
      eslatmalar: d.eslatmalar,
      davr: d.iqlim.used ? d.iqlim.davr : null,
      sovuqsizKun: null,
      ph: k.ph,
      ece: k.ece_oraliq,
      esp: k.esp,
      gumus: k.gumus,
      karbonat: k.karbonat,
      gips: k.gips,
      teksturaNomi: k.tekstura_nom,
      tuproqManba: "laboratoriya tahlili",
      ecManba: k.ec === null ? "kiritilmagan" : `${vergul(k.ec, 3)} (${TUR_NOMI[k.ec_turi] ?? k.ec_turi})`,
      joy: d.lat != null && d.lon != null ? [d.lat, d.lon] : joy
    };
  }
  function kirishMatni(n) {
    const r = [];
    if (n.ph !== null) r.push(`pH ${vergul(n.ph, 2)}`);
    if (n.ece !== null) r.push(`sho'rlanish (ECe) ${oraliqMatni(n.ece)}`);
    if (n.esp !== null) r.push(`natriy ${vergul(n.esp)} %`);
    if (n.gumus !== null) r.push(`gumus ${vergul(n.gumus, 2)} %`);
    if (n.karbonat !== null) r.push(`karbonat ${vergul(n.karbonat)} %`);
    if (n.gips !== null) r.push(`gips ${vergul(n.gips)} %`);
    if (n.teksturaNomi) r.push(n.teksturaNomi);
    return r.length ? r.join(", ") : "Raqamlar hisobga olinmadi";
  }
  var boshHarf = (s) => s.charAt(0).toUpperCase() + s.slice(1);
  function ekinIzohi(e) {
    if (e.S === null) return "ma'lumot yetarli emas";
    const r = [];
    if (e.sabab && e.sinf !== "S1") r.push(e.sabab);
    const yaxshi = e.oraliq?.sinf[1];
    if (yaxshi && yaxshi !== e.oraliq.sinf[0]) r.push(`"${SINF_NOMI[yaxshi]}" bo'lishi ham mumkin`);
    return [...r, ...e.ogoh].join("; ");
  }
  function guruhla(n) {
    const ekinlar = n.ekinlar.filter((e) => n.davr !== null || !e.takroriy);
    return [...SINFLAR, null].map((sinf) => {
      const shu = ekinlar.filter((e) => e.sinf === sinf);
      const k = shu.filter((e) => !e.takroriy || !shu.some((b) => b.ekin === e.ekin && !b.takroriy)).map((e) => ({ ekin: e, nom: e.ekin_nom, izoh: ekinIzohi(e) }));
      return {
        sinf,
        nomi: sinf ? SINF_NOMI[sinf] : "Hisoblanmadi",
        soni: k.length,
        sodda: k.filter((x) => !x.izoh),
        izohli: k.filter((x) => x.izoh)
      };
    }).filter((g) => g.soni > 0);
  }
  function sarlavha(g) {
    const eng = g.find((x) => x.sinf !== null && x.sinf !== "N");
    return eng ? `Bu yerga ${eng.soni} ekin ${eng.nomi.toLowerCase()}` : "Mos ekin topilmadi";
  }
  function maslahatlar(n) {
    const mos = n.ekinlar.filter((e) => !e.takroriy && (e.sinf === "S1" || e.sinf === "S2"));
    const kim = /* @__PURE__ */ new Map();
    for (const e of mos) {
      for (const m of new Set(e.yaxshilash.map((x) => boshHarf(x.replace(/\s*\([^)]*\)/g, ""))))) {
        kim.set(m, [...kim.get(m) ?? [], e.ekin_nom]);
      }
    }
    return [...kim].map(([m, e]) => `${m}.${e.length === mos.length ? "" : e.length > 3 ? ` Bu ${mos.length} mos ekindan ${e.length} tasiga tegishli.` : ` Bu quyidagilar uchun: ${e.join(", ")}.`}`);
  }
  var UNUM_NOMI = { S1: "Yetarli", S2: "O'rtacha", S3: "Past", N: "Juda past" };
  function unumdorlik(n) {
    const mos = n.ekinlar.filter((e) => !e.takroriy && e.unumdorlik && (e.sinf === "S1" || e.sinf === "S2"));
    return SINFLAR.map((s) => [s, mos.filter((e) => e.unumdorlik.sinf === s).map((e) => e.ekin_nom)]).filter(([, e]) => e.length).map(([s, e]) => `${UNUM_NOMI[s]}: ${e.join(", ")}`);
  }
  function ballMatni(e) {
    if (e.S === null) return "hisoblanmadi";
    const s = e.oraliq ? e.oraliq.sinf : [e.sinf, e.sinf];
    return `${oraliqMatni(e.oraliq ? e.oraliq.S : [e.S, e.S])} ball, ${[...new Set(s)].join("–")}`;
  }
  var OMIL_NOMI = {
    ph: "pH",
    ec: "Sho'rlanish (ECe)",
    harorat: "Mavsum harorati",
    sovuqsiz: "Sovuqsiz davr",
    esp: "Natriy (ESP)",
    karbonat: "Karbonat (CaCO₃)",
    gips: "Gips"
  };
  function omillar(n, e) {
    const q = {
      ph: n.ph === null ? null : vergul(n.ph, 2),
      ec: n.ece && `${oraliqMatni(n.ece)} dS/m`,
      esp: n.esp === null ? null : `${vergul(n.esp)} %`,
      harorat: e.t_mavsum === null ? null : `${vergul(e.t_mavsum)} °C`,
      sovuqsiz: n.sovuqsizKun === null ? null : `${vergul(n.sovuqsizKun, 0)} kun`,
      karbonat: n.karbonat === null ? null : `${vergul(n.karbonat)} %`,
      gips: n.gips === null ? null : `${vergul(n.gips)} %`
    };
    const r = Object.keys(OMIL_NOMI).filter((o) => e.mu[o] !== void 0).map((o) => {
      const mu = e.mu[o] ?? null;
      return {
        nomi: OMIL_NOMI[o],
        qiymat: q[o] ?? (mu === null ? "ma'lumot yo'q" : "bor"),
        moslik: mu !== null ? mu.toFixed(3).replace(".", ",") : e.parametr_yoq.includes(o) ? "chegara yo'q" : "hisobda yo'q"
      };
    });
    if (e.unumdorlik && n.gumus !== null) r.push({ nomi: "Gumus (unumdorlik, alohida ball)", qiymat: `${vergul(n.gumus, 2)} %`, moslik: (e.unumdorlik.S / 100).toFixed(3).replace(".", ",") });
    return r;
  }
  function omilIzohi(n, e) {
    const r = [e.S === null ? "Ball hisoblanmadi: ma'lumot yetarli emas." : e.min_omil ? `Ballni eng past omil belgilaydi: ${OMIL_NOMI[e.min_omil]}.` : "Cheklovchi omil topilmadi."];
    if (n.ece && n.ece[0] !== n.ece[1]) r.push("Moslik sho'rlanish oralig'ining yuqori chegarasi bo'yicha.");
    if (e.parametr_yoq.length) r.push(`"Chegara yo'q": bu ekin uchun manbali chegara topilmagan, omil hisobdan chiqarilgan.`);
    return r.join(" ");
  }
  var KOSINUS_NOMI = {
    "kuzgi bug'doy": "Kuzgi bug'doy",
    "g'o'za": "G'o'za (paxta)",
    "makkajo'xori": "Makkajo'xori (don)",
    kartoshka: "Kartoshka",
    soya: "Soya",
    kungaboqar: "Kungaboqar",
    sabzi: "Sabzi"
  };
  function solishtir(v2, v1, kos) {
    return v2.filter((e) => !e.takroriy).map((e) => ({
      nom: e.ekin_nom,
      v2: e.S,
      v1: v1.find((x) => x.ekin === e.ekin && !x.takroriy)?.S ?? null,
      kosinus: kos.find((x) => x.ekin === KOSINUS_NOMI[e.ekin])?.percent ?? null
    })).filter((r) => r.v1 !== null || r.kosinus !== null);
  }
  function manbalar(n) {
    return [
      ["Tuproq", n.tuproqManba],
      ["Sho'rlanish", n.ecManba],
      ["Ob-havo", n.davr ? `ERA5-Land, ${davrMatni(n.davr)}` : "ma'lumot yo'q"],
      ["Suv va qiyalik", "ESA WorldCover 2021; Copernicus DEM GLO-90 (© DLR, Airbus, EU, ESA)"],
      ["Nuqta", n.joy ? n.joy.map((x) => vergul(x, 5)).join("; ") : "belgilanmagan"]
    ];
  }
  function csv(n) {
    const omil = Object.keys(OMIL_NOMI);
    const q = (x) => x === null || x === void 0 ? "" : /[",\n]/.test(String(x)) ? `"${String(x).replace(/"/g, '""')}"` : String(x);
    const bosh = ["ekin", "ball", "ball_yuqori", "sinf", "sinf_yuqori", "cheklovchi", ...omil.map((o) => `mu_${o}`), "unumdorlik", "manba", "lat", "lon", "davr"];
    const qator = n.ekinlar.map((e) => [
      e.ekin_nom,
      e.S,
      e.oraliq?.S[1] ?? e.S,
      e.sinf,
      e.oraliq?.sinf[1] ?? e.sinf,
      e.min_omil,
      ...omil.map((o) => e.mu[o]),
      e.unumdorlik?.S,
      n.manba,
      n.joy?.[0],
      n.joy?.[1],
      n.davr
    ]);
    return "\uFEFF" + [bosh, ...qator].map((r) => r.map(q).join(",")).join("\r\n") + "\r\n";
  }

  // src/qatlam.ts
  var mapboxUrl = (kalit2) => `https://api.mapbox.com/styles/v1/mapbox/satellite-streets-v12/tiles/512/{z}/{x}/{y}{r}?access_token=${encodeURIComponent(kalit2)}`;
  var tiniqlik = (z, tiniqEkran) => tiniqEkran && z >= 15 ? "@2x" : "";
  function zaxira(otish, chegara2 = 3) {
    let n = 0;
    return { xato: () => {
      if (++n === chegara2) otish();
    }, yuklandi: () => {
      if (n < chegara2) n = 0;
    } };
  }

  // src/xarita.ts
  var ESRI = "https://server.arcgisonline.com/ArcGIS/rest/services/";
  var ENG_YAQIN_RASM = 17;
  var havola = (url, matn) => `<a href="${url}" target="_blank" rel="noopener">${matn}</a>`;
  var MAPBOX_MANBA = [
    havola("https://www.mapbox.com/about/maps", "&copy; Mapbox"),
    havola("https://www.openstreetmap.org/copyright", "&copy; OpenStreetMap"),
    havola("https://www.maxar.com/", "&copy; Maxar"),
    havola("https://apps.mapbox.com/feedback/", "Improve this map")
  ].join(" ");
  var DalaXaritasi = class {
    xarita;
    nuqta = [];
    /** Bosilganda burchak qo'yiladimi. Ikki marta bosib yaqinlashtirish shu paytda o'chadi, aks holda ortiqcha burchak qo'yilardi. */
    _chizish = true;
    get chizish() {
      return this._chizish;
    }
    set chizish(x) {
      this._chizish = x;
      if (x) this.xarita.doubleClickZoom.disable();
      else this.xarita.doubleClickZoom.enable();
    }
    belgilar = [];
    shakl;
    sokin = matchMedia("(prefers-reduced-motion: reduce)");
    ozgardi;
    constructor(id, ozgardi) {
      this.ozgardi = ozgardi;
      this.xarita = L.map(id, {
        center: [41.3775, 64.5883],
        zoom: 6,
        minZoom: 5,
        maxZoom: 19,
        maxBounds: [[36, 54], [46.5, 74.5]],
        zoomControl: false,
        doubleClickZoom: false
      });
      this.xarita.attributionControl.setPrefix(false);
      L.control.zoom({ position: "topright", zoomInTitle: "Yaqinlashtirish", zoomOutTitle: "Uzoqlashtirish" }).addTo(this.xarita);
      this.shakl = L.polygon([], { color: "#ffffff", weight: 3, fillColor: "#10b981", fillOpacity: 0.28, interactive: false }).addTo(this.xarita);
      this.xarita.on("click", (e) => {
        if (!this.chizish || this.nuqta.length >= 60) return;
        this.nuqta.push([e.latlng.lat, e.latlng.lng]);
        this.chiz();
        this.ozgardi(true);
      });
    }
    /** Asosiy xarita Mapbox. Kalit bo'lmasa yoki plitkalar kelmasa Esri. */
    fon(kalit2) {
      if (!kalit2) {
        this.esri();
        return;
      }
      const logo = new L.Control({ position: "bottomleft" });
      logo.onAdd = () => {
        const a = L.DomUtil.create("a", "mapbox-logo");
        a.href = "https://www.mapbox.com/";
        a.target = "_blank";
        a.rel = "noopener";
        a.setAttribute("aria-label", "Mapbox");
        return a;
      };
      const olcham = { tileSize: 512, zoomOffset: -1, maxZoom: 19, attribution: MAPBOX_MANBA, r: ({ z }) => tiniqlik(z, L.Browser.retina) };
      const qatlam = L.tileLayer(mapboxUrl(kalit2), olcham);
      const { xato, yuklandi } = zaxira(() => {
        qatlam.remove();
        logo.remove();
        this.esri();
      });
      qatlam.on("tileerror", xato).on("tileload", yuklandi).addTo(this.xarita);
      logo.addTo(this.xarita);
    }
    esri() {
      const olcham = { maxNativeZoom: ENG_YAQIN_RASM, maxZoom: 19 };
      L.tileLayer(`${ESRI}World_Imagery/MapServer/tile/{z}/{y}/{x}`, { ...olcham, attribution: "Rasm: Esri World Imagery. Qidiruv: &copy; OpenStreetMap" }).addTo(this.xarita);
      L.tileLayer(`${ESRI}Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}`, olcham).addTo(this.xarita);
    }
    qoy(n) {
      this.nuqta = n;
      this.chiz();
      this.ozgardi(true);
    }
    bichim() {
      const yomon = this.nuqta.length > 2 && kesishadi(this.nuqta);
      this.shakl.setLatLngs(this.nuqta);
      this.shakl.setStyle({ color: yomon ? "#fb7185" : "#ffffff", fillColor: yomon ? "#fb7185" : "#10b981" });
    }
    chiz() {
      this.belgilar.forEach((b) => b.remove());
      this.belgilar = this.nuqta.map((p, i) => {
        const b = L.marker(p, {
          draggable: true,
          title: `${i + 1}-burchak`,
          alt: `${i + 1}-burchak`,
          icon: L.divIcon({ className: "burchak", iconSize: [22, 22] })
        }).addTo(this.xarita);
        b.on("drag", () => {
          const q = b.getLatLng();
          this.nuqta[i] = [q.lat, q.lng];
          this.bichim();
          this.ozgardi(false);
        });
        b.on("dragend", () => this.ozgardi(true));
        return b;
      });
      this.bichim();
    }
    uchib(p, z) {
      if (this.sokin.matches) this.xarita.setView(p, z);
      else this.xarita.flyTo(p, z, { duration: 1.2 });
    }
    /** Dalani ko'rinadigan joyga sig'diradi. tepa, past, ong: ustidagi oyna va tugmalar yopib turgan joy, px. */
    dalagaMosla(tepa = 0, past = 0, ong = 0) {
      this.xarita.invalidateSize({ animate: false });
      if (this.nuqta.length < 2) return;
      this.xarita.fitBounds(L.latLngBounds(this.nuqta), { paddingTopLeft: [24, 24 + tepa], paddingBottomRight: [24 + ong, 24 + past], maxZoom: 18, animate: false });
    }
  };

  // src/sahifa.ts
  var $ = (id) => document.getElementById(id);
  var tana = document.body.dataset;
  var telefon = matchMedia("(max-width: 899px)");
  function el(teg, matn = "", sinf = "") {
    const e = document.createElement(teg);
    if (matn) e.textContent = matn;
    if (sinf) e.className = sinf;
    return e;
  }
  var sozlama2 = null;
  var natija = null;
  var qatorlar = [];
  var sorov = 0;
  var kechikish = 0;
  var taqqosKaliti = "";
  var dala = new DalaXaritasi("xarita", dalaOzgardi);
  xaritaKaliti().catch(() => null).then((k) => dala.fon(k));
  var xatoYoz = (matn) => {
    $("xato").textContent = matn;
    $("xato").hidden = !matn;
  };
  var kechiktir = (f) => {
    clearTimeout(kechikish);
    kechikish = window.setTimeout(f, 450);
  };
  function dalaYoz() {
    const n = dala.nuqta, tayyor = dalaTayyor(n);
    if (!tayyor) rejim("chizish");
    $("sarlavha1").textContent = tana.dala === "tayyor" ? "Dalangiz belgilandi" : "Dalangizni belgilang";
    $("gap").textContent = tana.dala === "tayyor" ? `${gektar(n)}. ${tana.asbob === "belgi" ? "Burchakni surib tuzating" : "Tuzatish uchun xaritadagi ko'rsatkichni bosing"}` : tana.asbob === "qol" ? QOL_GAPI : gapMatni(n);
    $("dalaYozuv").textContent = tayyor ? `Dalangiz: ${gektar(n)}` : "Dala belgilanmagan";
    $("orqaga").disabled = $("boshidan").disabled = n.length === 0;
    $("tayyor").disabled = !tayyor;
  }
  function rejim(r) {
    tana.dala = r;
    dala.chizish = r === "chizish" && tana.asbob === "belgi";
  }
  function asbob(a) {
    tana.asbob = a;
    $("qolTugma").setAttribute("aria-pressed", String(a === "qol"));
    $("belgiTugma").setAttribute("aria-pressed", String(a === "belgi"));
    rejim(tana.dala);
    dalaYoz();
  }
  $("qolTugma").onclick = () => asbob("qol");
  $("belgiTugma").onclick = () => asbob("belgi");
  document.addEventListener("keydown", (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey || e.target.closest("input, select, textarea")) return;
    const k = e.key.toLowerCase();
    if (k === "h") asbob("qol");
    else if (k === "v") asbob("belgi");
  });
  var yerKaliti = "";
  var yerJavobi = Promise.resolve(null);
  var yerYoz = (y) => {
    $("yer").textContent = yerMatni(y);
    $("yer").hidden = !yerMatni(y);
  };
  function yerTekshir() {
    const k = JSON.stringify(dala.nuqta);
    if (k !== yerKaliti) {
      yerKaliti = k;
      yerJavobi = yer(dala.nuqta).catch(() => null).then((y) => {
        if (yerKaliti === k) {
          yerYoz(y);
          if (!y) yerKaliti = "";
        }
        return y;
      });
    }
    return yerJavobi;
  }
  function dalaOzgardi(tugadi) {
    dalaYoz();
    if (JSON.stringify(dala.nuqta) !== yerKaliti) {
      yerKaliti = "";
      yerYoz(null);
    }
    if (tugadi && tana.dala === "tayyor") void yerTekshir();
    if (tugadi && tana.qadam === "3" && natija && natija.manba !== "excel" && dalaTayyor(dala.nuqta)) {
      const m = natija.manba;
      kechiktir(() => {
        if (dalaTayyor(dala.nuqta)) void hisobla(m, null, true);
      });
    }
  }
  var pastOyna = () => telefon.matches && tana.qadam === "1" ? $("yon").offsetHeight : 0;
  function dalagaMosla() {
    if (!telefon.matches) dala.dalagaMosla(60, 0, 50);
    else if (tana.qadam === "1") dala.dalagaMosla(60, pastOyna(), 50);
    else dala.dalagaMosla(0, 24);
  }
  new ResizeObserver(() => document.body.style.setProperty("--oyna", `${pastOyna()}px`)).observe($("yon"));
  $("orqaga").onclick = () => dala.qoy(dala.nuqta.slice(0, -1));
  $("boshidan").onclick = () => {
    asbob("belgi");
    dala.qoy([]);
  };
  $("tayyor").onclick = () => {
    rejim("tayyor");
    asbob("qol");
    void yerTekshir();
    dalagaMosla();
    $("sarlavha1").focus({ preventScroll: true });
  };
  $("ozgartir").onclick = () => {
    rejim("chizish");
    asbob("belgi");
  };
  $("boshqaDala").onclick = () => {
    sorov++;
    clearTimeout(kechikish);
    natija = null;
    qadam(1);
    asbob("belgi");
    dala.qoy([]);
  };
  function gapAyt(matn) {
    const g = $("gap");
    g.textContent = matn;
    g.classList.remove("silkin");
    void g.offsetWidth;
    g.classList.add("silkin");
  }
  $("menTurgan").onclick = () => {
    if (!navigator.geolocation) {
      gapAyt("Bu qurilma joyni aniqlay olmaydi. Joy nomini yozib qidiring");
      return;
    }
    $("gap").textContent = "Joyingiz aniqlanmoqda…";
    navigator.geolocation.getCurrentPosition(
      (p) => {
        dala.uchib([p.coords.latitude, p.coords.longitude], 17);
        dalaYoz();
      },
      (e) => gapAyt(e.code === 1 ? "Joyni aniqlashga ruxsat berilmadi. Joy nomini yozib qidiring" : "Joy aniqlanmadi. Joy nomini yozib qidiring"),
      { enableHighAccuracy: true, timeout: 15e3 }
    );
  };
  $("qidiruv").onsubmit = async (e) => {
    e.preventDefault();
    const nom = $("joyNomi").value.trim(), ul = $("topilgan");
    if (nom.length < 2) return;
    const yoz = (matn) => {
      ul.replaceChildren(el("li", matn));
      ul.hidden = false;
    };
    yoz("Qidirilmoqda…");
    try {
      const joylar = await joyQidir(nom);
      if (!joylar.length) {
        yoz("Topilmadi. Boshqacha yozib ko'ring yoki xaritani suring");
        return;
      }
      ul.replaceChildren(...joylar.map((j) => {
        const li = el("li"), b = el("button", j.nom);
        b.type = "button";
        b.onclick = () => {
          ul.hidden = true;
          dala.uchib(j.joy, 15);
        };
        li.append(b);
        return li;
      }));
    } catch {
      yoz("Qidiruv ishlamadi. Internetni tekshiring yoki xaritani suring");
    }
  };
  $("joyNomi").oninput = () => {
    $("topilgan").hidden = true;
  };
  dala.xarita.on("movestart click", () => {
    $("topilgan").hidden = true;
  });
  function qadam(n) {
    tana.qadam = String(n);
    xatoYoz("");
    dalaYoz();
    const lab2 = n === 2 || n === 3 && natija?.manba !== "ochiq";
    $("ochiqTab").setAttribute("aria-pressed", String(!lab2));
    $("labTab").setAttribute("aria-pressed", String(lab2));
    if (telefon.matches) {
      window.scrollTo(0, 0);
      dalagaMosla();
    } else dala.xarita.invalidateSize();
    $(n === 3 && tana.korinish === "ilmiy" ? "sarlavhaIlmiy" : `sarlavha${n}`).focus({ preventScroll: true });
  }
  var ochiqqa = (e) => void hisobla("ochiq", e.currentTarget);
  var labga = () => {
    sorov++;
    qadam(2);
    $("ph").focus({ preventScroll: true });
  };
  $("ochiqTugma").onclick = $("ochiqTab").onclick = ochiqqa;
  $("labTugma").onclick = $("labTab").onclick = $("labgaOt").onclick = $("raqamgaQayt").onclick = labga;
  $("dalagaQayt").onclick = $("almashtir").onclick = () => {
    sorov++;
    qadam(1);
  };
  var MAYDONLAR = ["ph", "ec", "esp", "gumus", "karbonat", "gips"];
  var SHKALA = { ph: [4, 10], ec: [0, 16] };
  var qiymat = (id) => sonOqi($(id).value);
  var ecTuri = () => $("ecTuri").value;
  function shkalaSur(id, o) {
    const uch = SHKALA[id];
    if (!uch) return;
    const s = $(`${id}Shkala`), i = s.firstElementChild, [a, b] = uch;
    s.classList.toggle("bor", o !== null);
    if (!o) return;
    const [p, q] = o.map((x) => Math.max(0, Math.min(100, (x - a) / (b - a) * 100)));
    i.style.left = `${p}%`;
    i.style.width = `calc(18px + ${q - p}%)`;
  }
  function maydonTekshir(id, majbur = false) {
    const x = qiymat(id), tur = ecTuri(), iz = $(`${id}Izoh`);
    const ch = id === "ec" && tur === "quruq" ? [0, 100] : sozlama2?.chegaralar[id];
    let xato = "";
    if (Number.isNaN(x)) xato = "Faqat raqam yozing, masalan 7,9";
    else if (x !== null && ch && (x < ch[0] || x > ch[1])) xato = `${ch[0]} dan ${ch[1]} gacha bo'lishi kerak. Vergulni tekshiring`;
    const korsat = Boolean(xato) && (majbur || Number.isNaN(x) || (x ?? 0) > (ch ? ch[1] : Infinity));
    $(`${id}Maydon`).classList.toggle("yomon", korsat);
    $(id).setAttribute("aria-invalid", String(korsat));
    iz.textContent = korsat ? xato : iz.dataset.asl ?? "";
    let joy = xato || x === null ? null : [x, x];
    if (id === "ec" && joy && x !== null) {
      const k = sozlama2?.ec_turlari[tur]?.koef;
      joy = k ? [x * k[0], x * k[1]] : null;
      if (!joy && sozlama2) iz.textContent = "Bu turda sho'rlanish hisobga olinmaydi";
      else if (joy && joy[0] !== joy[1]) iz.textContent = `ECe da ${oraliqMatni(joy)}`;
    }
    shkalaSur(id, joy);
    return { x, xato };
  }
  function raqamOzgardi() {
    const m = MAYDONLAR.map((id) => maydonTekshir(id));
    xatoYoz("");
    clearTimeout(kechikish);
    if (tana.qadam === "3" && natija?.manba === "lab" && m.every((x) => !x.xato) && (m[0].x !== null || m[1].x !== null)) kechiktir(() => void hisobla("lab", null, true));
  }
  for (const id of MAYDONLAR) {
    $(id).oninput = raqamOzgardi;
    $(id).onblur = () => maydonTekshir(id, true);
  }
  $("ecTuri").onchange = $("tekstura").onchange = raqamOzgardi;
  $("raqamlar").onsubmit = (e) => {
    e.preventDefault();
    clearTimeout(kechikish);
    const m = MAYDONLAR.map((id) => maydonTekshir(id, true)), yomon = m.findIndex((x) => x.xato);
    if (yomon >= 0) {
      $(MAYDONLAR[yomon]).focus();
      return;
    }
    if (m[0].x === null && m[1].x === null) {
      xatoYoz("pH yoki sho'rlanishdan kamida bittasini yozing");
      $("ph").focus();
      return;
    }
    void hisobla("lab", $("hisobla"));
  };
  async function yubor2(f, tugma) {
    if (!dalaTayyor(dala.nuqta)) {
      qadam(1);
      gapAyt(gapMatni(dala.nuqta));
      return;
    }
    const raqam = ++sorov;
    clearTimeout(kechikish);
    xatoYoz("");
    $("natija").classList.add("kutish");
    if (tugma) {
      tugma.disabled = true;
      tugma.classList.add("band");
    }
    try {
      const chiz = await f(markaz(dala.nuqta));
      if (raqam === sorov) chiz();
    } catch (x) {
      if (raqam === sorov) xatoYoz(xatoMatni(x));
    } finally {
      if (raqam === sorov) $("natija").classList.remove("kutish");
      if (tugma) {
        tugma.disabled = false;
        tugma.classList.remove("band");
      }
    }
  }
  var hisobla = (manba, tugma, jonli = false) => yubor2(async (joy) => {
    if (manba === "ochiq" && ekinJoyiEmas(await yerTekshir())) return () => qadam(2);
    const n = manba === "ochiq" ? ochiqdan(await ochiq(joy), joy) : labdan(await lab(joy, {
      ph: qiymat("ph"),
      ec: qiymat("ec"),
      ec_turi: ecTuri(),
      esp: qiymat("esp"),
      gumus: qiymat("gumus"),
      karbonat: qiymat("karbonat"),
      gips: qiymat("gips"),
      tekstura: Number($("tekstura").value) || null
    }), joy, "lab");
    return () => {
      $("namunaMaydon").hidden = true;
      natijaChiz(n);
      if (!jonli) qadam(3);
    };
  }, tugma);
  var kalit = (e) => e.ekin + (e.takroriy ? "|t" : "");
  function ekinTugma(k) {
    const li = el("li"), b = el("button", "", !k.izoh ? "ekin" : k.izoh.length > 26 ? "ekin izohli uzun" : "ekin izohli");
    b.type = "button";
    b.title = "Batafsil";
    b.append(el("span", k.nom, "ekin-nom"));
    if (k.izoh) b.append(el("span", k.izoh, "ekin-izoh"));
    b.onclick = () => {
      $("ekinTanla").value = kalit(k.ekin);
      omilChiz();
      korinish("ilmiy");
      $("sarlavhaIlmiy").focus();
    };
    li.append(b);
    return li;
  }
  function guruhChiz(g) {
    const s = el("section", "", "guruh"), bosh = el("div", "", "guruh-bosh");
    s.dataset.sinf = g.sinf ?? "";
    bosh.append(el("h2", g.nomi), el("span", `${g.soni} ekin`));
    s.append(bosh);
    for (const [royxat, sinf] of [[g.sodda, "katak"], [g.izohli, "qatorlar"]]) {
      if (!royxat.length) continue;
      const ul = el("ul", "", sinf);
      ul.append(...royxat.map(ekinTugma));
      s.append(ul);
    }
    return s;
  }
  function natijaChiz(n) {
    natija = n;
    tana.manba = n.manba;
    const g = guruhla(n), m = maslahatlar(n), u = unumdorlik(n);
    $("belgi").textContent = n.manba === "ochiq" ? "Taxminiy: ochiq xaritalardan" : "Laboratoriya tahlili asosida";
    $("sarlavha3").textContent = sarlavha(g);
    $("kirishMatni").textContent = kirishMatni(n);
    $("kirishMatni").hidden = n.manba === "ochiq";
    $("tanlang").hidden = !g.some((x) => x.sinf === "S1" || x.sinf === "S2");
    $("eslatmalar").replaceChildren(...n.eslatmalar.map((x) => el("li", x)));
    $("guruhlar").replaceChildren(...g.map(guruhChiz));
    $("unum").hidden = !u.length;
    $("unumMatni").textContent = n.gumus === null ? "" : `Gumus ${vergul(n.gumus, 2)} %. Shu yerga mos ekinlar uchun:`;
    $("unumRoyxat").replaceChildren(...u.map((x) => el("li", x)));
    $("v3Izoh").hidden = n.manba === "ochiq";
    $("maslahat").hidden = !m.length;
    $("maslahatRoyxat").replaceChildren(...m.map((x) => el("li", x)));
    const tanla = $("ekinTanla"), eski = tanla.value;
    tanla.replaceChildren(...n.ekinlar.map((e) => new Option(`${e.ekin_nom}: ${ballMatni(e)}`, kalit(e))));
    if (n.ekinlar.some((e) => kalit(e) === eski)) tanla.value = eski;
    omilChiz();
    $("manbalar").replaceChildren(...manbalar(n).map(([a, b]) => {
      const d = el("div");
      d.append(el("dt", a), el("dd", b));
      return d;
    }));
    $("taqqos").hidden = true;
    taqqosKaliti = "";
    if (tana.korinish === "ilmiy") void taqqosla();
  }
  function qatorYoz(tbody, qator) {
    tbody.replaceChildren(...qator.map(([bosh, ...k]) => {
      const tr = el("tr"), th = el("th", bosh);
      th.scope = "row";
      tr.append(th, ...k.map((x) => el("td", x)));
      return tr;
    }));
  }
  function omilChiz() {
    const e = natija?.ekinlar.find((x) => kalit(x) === $("ekinTanla").value);
    if (!natija || !e) return;
    qatorYoz($("omillar"), omillar(natija, e).map((o) => [o.nomi, o.qiymat, o.moslik]));
    $("omilIzoh").textContent = [omilIzohi(natija, e), ...e.ogoh.map((x) => x.charAt(0).toUpperCase() + x.slice(1) + ".")].join(" ");
  }
  $("ekinTanla").onchange = omilChiz;
  async function taqqosla() {
    const n = natija;
    if (!n || n.manba !== "ochiq" || !n.joy || taqqosKaliti === String(n.joy)) return;
    const k = taqqosKaliti = String(n.joy);
    try {
      const [v1, kos] = await Promise.all([gibridV1(n.joy), kosinus(n.joy)]);
      if (natija !== n) return;
      const b = (x) => x === null ? "–" : x.toFixed(1).replace(".", ",");
      qatorYoz($("modellar"), solishtir(n.ekinlar, v1.gibrid.ekinlar ?? [], kos.crop_suitability).map((r) => [r.nom, b(r.v2), b(r.v1), b(r.kosinus)]));
      $("taqqos").hidden = false;
    } catch {
      if (taqqosKaliti === k) taqqosKaliti = "";
    }
  }
  function korinish(k) {
    tana.korinish = k;
    $("oddiyTugma").setAttribute("aria-pressed", String(k === "oddiy"));
    $("ilmiyTugma").setAttribute("aria-pressed", String(k === "ilmiy"));
    if (k === "ilmiy") void taqqosla();
  }
  for (const k of ["oddiy", "ilmiy"]) $(`${k}Tugma`).onclick = () => korinish(k);
  $("csvTugma").onclick = () => {
    if (!natija) return;
    const a = el("a"), u = URL.createObjectURL(new Blob([csv(natija)], { type: "text/csv;charset=utf-8" }));
    a.href = u;
    a.download = `mos_ekin_${natija.joy ? natija.joy.map((x) => x.toFixed(4)).join("_") : "natija"}.csv`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(u), 1e3);
  };
  $("excelTugma").onclick = () => $("excelFayl").click();
  $("excelFayl").onchange = () => {
    const kir = $("excelFayl"), f = kir.files?.[0];
    kir.value = "";
    if (!f) return;
    void yubor2(async (joy) => {
      const d = await excel(joy, f);
      return () => {
        qatorlar = d.qatorlar;
        const tanla = $("namuna"), birinchi = qatorlar.findIndex((r) => !r.xato.length);
        tanla.replaceChildren(...qatorlar.map((r, i) => new Option(`${r.nom || `${r.qator}-qator`}${r.xato.length ? " (xato)" : ""}`, String(i))));
        tanla.value = String(Math.max(0, birinchi));
        if (birinchi < 0) {
          const r = qatorlar[0];
          xatoYoz(r ? `${r.qator}-qator: ${r.xato.join(". ")}` : "Faylda namuna topilmadi");
          return;
        }
        natijaChiz(labdan(qatorlar[birinchi], joy, "excel"));
        $("namunaMaydon").hidden = false;
        qadam(3);
      };
    }, $("excelTugma"));
  };
  $("namuna").onchange = () => {
    const r = qatorlar[Number($("namuna").value)];
    xatoYoz(r.xato.length ? `${r.qator}-qator: ${r.xato.join(". ")}` : "");
    $("natijaIchi").hidden = r.xato.length > 0;
    if (!r.xato.length) natijaChiz(labdan(r, dalaTayyor(dala.nuqta) ? markaz(dala.nuqta) : null, "excel"));
  };
  var ochFon = matchMedia("(prefers-color-scheme: light)");
  var och = () => (document.documentElement.dataset.fon ?? (ochFon.matches ? "och" : "qora")) === "och";
  var fonTugmalar = document.querySelectorAll(".fon-tugma");
  var fonYozuv = () => fonTugmalar.forEach((b) => {
    b.textContent = och() ? "Qora fon" : "Och fon";
  });
  fonTugmalar.forEach((b) => {
    b.onclick = () => {
      const f = och() ? "qora" : "och";
      document.documentElement.dataset.fon = f;
      try {
        localStorage.setItem("dala_fon", f);
      } catch {
      }
      fonYozuv();
    };
  });
  ochFon.addEventListener("change", fonYozuv);
  fonYozuv();
  korinish(new URLSearchParams(location.search).get("korinish") === "ilmiy" ? "ilmiy" : "oddiy");
  dalaYoz();
  sozlama().then((s) => {
    sozlama2 = s;
    raqamOzgardi();
  }).catch(() => {
  });
  chegara().then((g) => {
    const c = L.geoJSON(g, { interactive: false, style: { color: "#6ee7b7", weight: 1.5, fill: false } }).addTo(dala.xarita);
    if (!dala.nuqta.length && tana.qadam === "1") dala.xarita.fitBounds(c.getBounds(), { paddingBottomRight: [0, pastOyna()] });
  }).catch(() => {
  });
})();
