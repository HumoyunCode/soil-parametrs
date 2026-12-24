/**
 * "Mos ekin" sahifasi (T32): 1) dala, 2) laboratoriya raqamlari, 3) natija (oddiy va ilmiy).
 * Hisob serverda. Yig'ish: frontend/ ichida `npm run yig` -> static/js/dala.js.
 */
import * as api from "./api.ts";
import { dalaTayyor, markaz } from "./geo.ts";
import { ekinJoyiEmas, gapMatni, gektar, oraliqMatni, QOL_GAPI, sonOqi, vergul, yerMatni } from "./matn.ts";
import { ballMatni, csv, guruhla, kirishMatni, labdan, manbalar, maslahatlar, ochiqdan, omilIzohi, omillar, sarlavha, solishtir, unumdorlik } from "./natija.ts";
import type { EkinKorinishi, Guruh } from "./natija.ts";
import type { Ekin, ExcelQator, Manba, Natija, Nuqta, Sozlama, YerJavob } from "./turlar.ts";
import { DalaXaritasi } from "./xarita.ts";

const $ = <T extends HTMLElement = HTMLElement>(id: string): T => document.getElementById(id) as T;
const tana = document.body.dataset;
const telefon = matchMedia("(max-width: 899px)");

function el<K extends keyof HTMLElementTagNameMap>(teg: K, matn = "", sinf = ""): HTMLElementTagNameMap[K] {
  const e = document.createElement(teg);
  if (matn) e.textContent = matn;
  if (sinf) e.className = sinf;
  return e;
}

let sozlama: Sozlama | null = null, natija: Natija | null = null, qatorlar: ExcelQator[] = [];
let sorov = 0, kechikish = 0, taqqosKaliti = "";
const dala = new DalaXaritasi("xarita", dalaOzgardi);
api.xaritaKaliti().catch(() => null).then((k) => dala.fon(k));

const xatoYoz = (matn: string) => { $("xato").textContent = matn; $("xato").hidden = !matn; };
const kechiktir = (f: () => void) => { clearTimeout(kechikish); kechikish = window.setTimeout(f, 450); };

/* ------------------------------------------------------------ 1-qadam: dala */
function dalaYoz(): void {
  const n = dala.nuqta, tayyor = dalaTayyor(n);
  if (!tayyor) rejim("chizish");
  $("sarlavha1").textContent = tana.dala === "tayyor" ? "Dalangiz belgilandi" : "Dalangizni belgilang";
  $("gap").textContent = tana.dala === "tayyor"
    ? `${gektar(n)}. ${tana.asbob === "belgi" ? "Burchakni surib tuzating" : "Tuzatish uchun xaritadagi ko'rsatkichni bosing"}`
    : tana.asbob === "qol" ? QOL_GAPI : gapMatni(n);
  $("dalaYozuv").textContent = tayyor ? `Dalangiz: ${gektar(n)}` : "Dala belgilanmagan";
  $<HTMLButtonElement>("orqaga").disabled = $<HTMLButtonElement>("boshidan").disabled = n.length === 0;
  $<HTMLButtonElement>("tayyor").disabled = !tayyor;
}

function rejim(r: "chizish" | "tayyor"): void { tana.dala = r; dala.chizish = r === "chizish" && tana.asbob === "belgi"; }

/** qol: faqat xarita suriladi. belgi: burchak qo'yiladi va suriladi. */
function asbob(a: "qol" | "belgi"): void {
  tana.asbob = a;
  $("qolTugma").setAttribute("aria-pressed", String(a === "qol"));
  $("belgiTugma").setAttribute("aria-pressed", String(a === "belgi"));
  rejim(tana.dala as "chizish" | "tayyor");
  dalaYoz();
}
$("qolTugma").onclick = () => asbob("qol");
$("belgiTugma").onclick = () => asbob("belgi");
document.addEventListener("keydown", (e) => {
  if (e.ctrlKey || e.metaKey || e.altKey || (e.target as HTMLElement).closest("input, select, textarea")) return;
  const k = e.key.toLowerCase();
  if (k === "h") asbob("qol"); else if (k === "v") asbob("belgi");
});

let yerKaliti = "", yerJavobi: Promise<YerJavob | null> = Promise.resolve(null);
const yerYoz = (y: YerJavob | null) => { $("yer").textContent = yerMatni(y); $("yer").hidden = !yerMatni(y); };

/** Dala suv yoki tog'ga tushganini serverdan so'raydi (bir dala uchun bir marta). Javob kelmasa null: hisob to'xtamaydi. */
function yerTekshir(): Promise<YerJavob | null> {
  const k = JSON.stringify(dala.nuqta);
  if (k !== yerKaliti) {
    yerKaliti = k;
    yerJavobi = api.yer(dala.nuqta).catch(() => null).then((y) => {
      if (yerKaliti === k) { yerYoz(y); if (!y) yerKaliti = ""; }
      return y;
    });
  }
  return yerJavobi;
}

function dalaOzgardi(tugadi: boolean): void {
  dalaYoz();
  if (JSON.stringify(dala.nuqta) !== yerKaliti) { yerKaliti = ""; yerYoz(null); }
  if (tugadi && tana.dala === "tayyor") void yerTekshir();
  // Kompyuterda natija xarita yonida turadi: dala o'zgarsa natija ham yangilanadi
  if (tugadi && tana.qadam === "3" && natija && natija.manba !== "excel" && dalaTayyor(dala.nuqta)) {
    const m = natija.manba;
    kechiktir(() => { if (dalaTayyor(dala.nuqta)) void hisobla(m, null, true); });
  }
}

const pastOyna = () => (telefon.matches && tana.qadam === "1" ? $("yon").offsetHeight : 0);
/** Telefonda: 1-qadamda tepada qidiruv, pastda oyna; natijada pastda varaqning yumaloq cheti xaritani yopadi. */
function dalagaMosla(): void {
  if (!telefon.matches) dala.dalagaMosla(60, 0, 50);
  else if (tana.qadam === "1") dala.dalagaMosla(60, pastOyna(), 50);
  else dala.dalagaMosla(0, 24);
}
new ResizeObserver(() => document.body.style.setProperty("--oyna", `${pastOyna()}px`)).observe($("yon"));      // xarita manbasi yozuvi oyna ustida tursin

$("orqaga").onclick = () => dala.qoy(dala.nuqta.slice(0, -1));
$("boshidan").onclick = () => { asbob("belgi"); dala.qoy([]); };
$("tayyor").onclick = () => { rejim("tayyor"); asbob("qol"); void yerTekshir(); dalagaMosla(); $("sarlavha1").focus({ preventScroll: true }); };
$("ozgartir").onclick = () => { rejim("chizish"); asbob("belgi"); };
$("boshqaDala").onclick = () => { sorov++; clearTimeout(kechikish); natija = null; qadam(1); asbob("belgi"); dala.qoy([]); };

function gapAyt(matn: string): void {
  const g = $("gap");
  g.textContent = matn;
  g.classList.remove("silkin");
  void g.offsetWidth;            // animatsiya qaytadan boshlanishi uchun
  g.classList.add("silkin");
}

$("menTurgan").onclick = () => {
  if (!navigator.geolocation) { gapAyt("Bu qurilma joyni aniqlay olmaydi. Joy nomini yozib qidiring"); return; }
  $("gap").textContent = "Joyingiz aniqlanmoqda…";
  navigator.geolocation.getCurrentPosition(
    (p) => { dala.uchib([p.coords.latitude, p.coords.longitude], 17); dalaYoz(); },
    (e) => gapAyt(e.code === 1 ? "Joyni aniqlashga ruxsat berilmadi. Joy nomini yozib qidiring" : "Joy aniqlanmadi. Joy nomini yozib qidiring"),
    { enableHighAccuracy: true, timeout: 15000 });
};

$("qidiruv").onsubmit = async (e) => {
  e.preventDefault();
  const nom = $<HTMLInputElement>("joyNomi").value.trim(), ul = $("topilgan");
  if (nom.length < 2) return;
  const yoz = (matn: string) => { ul.replaceChildren(el("li", matn)); ul.hidden = false; };
  yoz("Qidirilmoqda…");
  try {
    const joylar = await api.joyQidir(nom);
    if (!joylar.length) { yoz("Topilmadi. Boshqacha yozib ko'ring yoki xaritani suring"); return; }
    ul.replaceChildren(...joylar.map((j) => {
      const li = el("li"), b = el("button", j.nom);
      b.type = "button";
      b.onclick = () => { ul.hidden = true; dala.uchib(j.joy, 15); };
      li.append(b);
      return li;
    }));
  } catch {
    yoz("Qidiruv ishlamadi. Internetni tekshiring yoki xaritani suring");
  }
};
$("joyNomi").oninput = () => { $("topilgan").hidden = true; };
dala.xarita.on("movestart click", () => { $("topilgan").hidden = true; });

/* ------------------------------------------------------------ Qadamlar */
function qadam(n: 1 | 2 | 3): void {
  tana.qadam = String(n);
  xatoYoz("");
  dalaYoz();
  const lab = n === 2 || (n === 3 && natija?.manba !== "ochiq");
  $("ochiqTab").setAttribute("aria-pressed", String(!lab));
  $("labTab").setAttribute("aria-pressed", String(lab));
  if (telefon.matches) { window.scrollTo(0, 0); dalagaMosla(); } else dala.xarita.invalidateSize();
  $(n === 3 && tana.korinish === "ilmiy" ? "sarlavhaIlmiy" : `sarlavha${n}`).focus({ preventScroll: true });
}

const ochiqqa = (e: Event) => void hisobla("ochiq", e.currentTarget as HTMLButtonElement);
const labga = () => { sorov++; qadam(2); $("ph").focus({ preventScroll: true }); };
$("ochiqTugma").onclick = $("ochiqTab").onclick = ochiqqa;
$("labTugma").onclick = $("labTab").onclick = $("labgaOt").onclick = $("raqamgaQayt").onclick = labga;
$("dalagaQayt").onclick = $("almashtir").onclick = () => { sorov++; qadam(1); };

/* ------------------------------------------------------------ 2-qadam: laboratoriya raqamlari */
type Maydon = "ph" | "ec" | "esp" | "gumus" | "karbonat" | "gips";
const MAYDONLAR: Maydon[] = ["ph", "ec", "esp", "gumus", "karbonat", "gips"];
const SHKALA: Partial<Record<Maydon, [number, number]>> = { ph: [4, 10], ec: [0, 16] };     // shkala uchlari, faqat ko'rinish uchun
const qiymat = (id: Maydon) => sonOqi($<HTMLInputElement>(id).value);
const ecTuri = () => $<HTMLSelectElement>("ecTuri").value;

/** Oraliq bo'lsa belgi cho'ziladi, null bo'lsa yashirinadi. */
function shkalaSur(id: Maydon, o: [number, number] | null): void {
  const uch = SHKALA[id];
  if (!uch) return;
  const s = $(`${id}Shkala`), i = s.firstElementChild as HTMLElement, [a, b] = uch;
  s.classList.toggle("bor", o !== null);
  if (!o) return;
  const [p, q] = o.map((x) => Math.max(0, Math.min(100, (x - a) / (b - a) * 100)));
  i.style.left = `${p}%`;
  i.style.width = `calc(18px + ${q - p}%)`;
}

/** Maydon qiymati va xatosi. Xato matni yozib bo'lingach (majbur) yoki aniq xatoda chiqadi. */
function maydonTekshir(id: Maydon, majbur = false): { x: number | null; xato: string } {
  const x = qiymat(id), tur = ecTuri(), iz = $(`${id}Izoh`);
  const ch: [number, number] | undefined = id === "ec" && tur === "quruq" ? [0, 100] : sozlama?.chegaralar[id];
  let xato = "";
  if (Number.isNaN(x)) xato = "Faqat raqam yozing, masalan 7,9";
  else if (x !== null && ch && (x < ch[0] || x > ch[1])) xato = `${ch[0]} dan ${ch[1]} gacha bo'lishi kerak. Vergulni tekshiring`;
  const korsat = Boolean(xato) && (majbur || Number.isNaN(x) || (x ?? 0) > (ch ? ch[1] : Infinity));
  $(`${id}Maydon`).classList.toggle("yomon", korsat);
  $(id).setAttribute("aria-invalid", String(korsat));
  iz.textContent = korsat ? xato : iz.dataset.asl ?? "";
  let joy: [number, number] | null = xato || x === null ? null : [x, x];
  if (id === "ec" && joy && x !== null) {
    const k = sozlama?.ec_turlari[tur]?.koef;
    joy = k ? [x * k[0], x * k[1]] : null;      // turi noma'lum bo'lsa shkalada joyi ham noma'lum
    if (!joy && sozlama) iz.textContent = "Bu turda sho'rlanish hisobga olinmaydi";
    else if (joy && joy[0] !== joy[1]) iz.textContent = `ECe da ${oraliqMatni(joy)}`;
  }
  shkalaSur(id, joy);
  return { x, xato };
}

function raqamOzgardi(): void {
  const m = MAYDONLAR.map((id) => maydonTekshir(id));
  xatoYoz("");
  clearTimeout(kechikish);
  // Natija ko'rinib tursa (kompyuter), raqam o'zgarishi bilan natija ham yangilanadi
  if (tana.qadam === "3" && natija?.manba === "lab" && m.every((x) => !x.xato) && (m[0].x !== null || m[1].x !== null)) kechiktir(() => void hisobla("lab", null, true));
}
for (const id of MAYDONLAR) { $(id).oninput = raqamOzgardi; $(id).onblur = () => maydonTekshir(id, true); }
$("ecTuri").onchange = $("tekstura").onchange = raqamOzgardi;

$("raqamlar").onsubmit = (e) => {
  e.preventDefault();
  clearTimeout(kechikish);
  const m = MAYDONLAR.map((id) => maydonTekshir(id, true)), yomon = m.findIndex((x) => x.xato);
  if (yomon >= 0) { $(MAYDONLAR[yomon]).focus(); return; }
  if (m[0].x === null && m[1].x === null) { xatoYoz("pH yoki sho'rlanishdan kamida bittasini yozing"); $("ph").focus(); return; }
  void hisobla("lab", $<HTMLButtonElement>("hisobla"));
};

/* ------------------------------------------------------------ Server */
/** Bir vaqtda faqat oxirgi so'rov natijasi chiziladi. jonli: qadam almashmaydi. */
async function yubor(f: (joy: Nuqta) => Promise<() => void>, tugma: HTMLButtonElement | null): Promise<void> {
  if (!dalaTayyor(dala.nuqta)) { qadam(1); gapAyt(gapMatni(dala.nuqta)); return; }
  const raqam = ++sorov;
  clearTimeout(kechikish);
  xatoYoz("");
  $("natija").classList.add("kutish");
  if (tugma) { tugma.disabled = true; tugma.classList.add("band"); }
  try {
    const chiz = await f(markaz(dala.nuqta));
    if (raqam === sorov) chiz();
  } catch (x) {
    if (raqam === sorov) xatoYoz(api.xatoMatni(x));
  } finally {
    if (raqam === sorov) $("natija").classList.remove("kutish");
    if (tugma) { tugma.disabled = false; tugma.classList.remove("band"); }
  }
}

const hisobla = (manba: Manba, tugma: HTMLButtonElement | null, jonli = false) => yubor(async (joy) => {
  if (manba === "ochiq" && ekinJoyiEmas(await yerTekshir())) return () => qadam(2);      // sababi #yer da yozilgan
  const n = manba === "ochiq" ? ochiqdan(await api.ochiq(joy), joy) : labdan(await api.lab(joy, {
    ph: qiymat("ph"), ec: qiymat("ec"), ec_turi: ecTuri(), esp: qiymat("esp"), gumus: qiymat("gumus"), karbonat: qiymat("karbonat"), gips: qiymat("gips"),
    tekstura: Number($<HTMLSelectElement>("tekstura").value) || null,
  }), joy, "lab");
  return () => { $("namunaMaydon").hidden = true; natijaChiz(n); if (!jonli) qadam(3); };
}, tugma);

/* ------------------------------------------------------------ 3-qadam: natija */
const kalit = (e: Ekin) => e.ekin + (e.takroriy ? "|t" : "");

function ekinTugma(k: EkinKorinishi): HTMLElement {
  const li = el("li"), b = el("button", "", !k.izoh ? "ekin" : k.izoh.length > 26 ? "ekin izohli uzun" : "ekin izohli");
  b.type = "button";
  b.title = "Batafsil";
  b.append(el("span", k.nom, "ekin-nom"));
  if (k.izoh) b.append(el("span", k.izoh, "ekin-izoh"));
  b.onclick = () => { $<HTMLSelectElement>("ekinTanla").value = kalit(k.ekin); omilChiz(); korinish("ilmiy"); $("sarlavhaIlmiy").focus(); };
  li.append(b);
  return li;
}

function guruhChiz(g: Guruh): HTMLElement {
  const s = el("section", "", "guruh"), bosh = el("div", "", "guruh-bosh");
  s.dataset.sinf = g.sinf ?? "";
  bosh.append(el("h2", g.nomi), el("span", `${g.soni} ekin`));
  s.append(bosh);
  for (const [royxat, sinf] of [[g.sodda, "katak"], [g.izohli, "qatorlar"]] as const) {
    if (!royxat.length) continue;
    const ul = el("ul", "", sinf);
    ul.append(...royxat.map(ekinTugma));
    s.append(ul);
  }
  return s;
}

function natijaChiz(n: Natija): void {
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
  // Ilmiy
  const tanla = $<HTMLSelectElement>("ekinTanla"), eski = tanla.value;
  tanla.replaceChildren(...n.ekinlar.map((e) => new Option(`${e.ekin_nom}: ${ballMatni(e)}`, kalit(e))));
  if (n.ekinlar.some((e) => kalit(e) === eski)) tanla.value = eski;
  omilChiz();
  $("manbalar").replaceChildren(...manbalar(n).map(([a, b]) => { const d = el("div"); d.append(el("dt", a), el("dd", b)); return d; }));
  $("taqqos").hidden = true;
  taqqosKaliti = "";
  if (tana.korinish === "ilmiy") void taqqosla();
}

function qatorYoz(tbody: HTMLElement, qator: string[][]): void {
  tbody.replaceChildren(...qator.map(([bosh, ...k]) => {
    const tr = el("tr"), th = el("th", bosh);
    th.scope = "row";
    tr.append(th, ...k.map((x) => el("td", x)));
    return tr;
  }));
}

function omilChiz(): void {
  const e = natija?.ekinlar.find((x) => kalit(x) === $<HTMLSelectElement>("ekinTanla").value);
  if (!natija || !e) return;
  qatorYoz($("omillar"), omillar(natija, e).map((o) => [o.nomi, o.qiymat, o.moslik]));
  $("omilIzoh").textContent = [omilIzohi(natija, e), ...e.ogoh.map((x) => x.charAt(0).toUpperCase() + x.slice(1) + ".")].join(" ");
}
$("ekinTanla").onchange = omilChiz;

/** v1 va kosinus faqat ochiq xarita ma'lumoti bilan hisoblanadi, shuning uchun laboratoriyada taqqoslash yo'q. */
async function taqqosla(): Promise<void> {
  const n = natija;
  if (!n || n.manba !== "ochiq" || !n.joy || taqqosKaliti === String(n.joy)) return;
  const k = taqqosKaliti = String(n.joy);
  try {
    const [v1, kos] = await Promise.all([api.gibridV1(n.joy), api.kosinus(n.joy)]);
    if (natija !== n) return;
    const b = (x: number | null) => (x === null ? "\u2013" : x.toFixed(1).replace(".", ","));
    qatorYoz($("modellar"), solishtir(n.ekinlar, v1.gibrid.ekinlar ?? [], kos.crop_suitability).map((r) => [r.nom, b(r.v2), b(r.v1), b(r.kosinus)]));
    $("taqqos").hidden = false;
  } catch {
    if (taqqosKaliti === k) taqqosKaliti = "";      // keyingi ochilishda qayta uriniladi
  }
}

function korinish(k: "oddiy" | "ilmiy"): void {
  tana.korinish = k;
  $("oddiyTugma").setAttribute("aria-pressed", String(k === "oddiy"));
  $("ilmiyTugma").setAttribute("aria-pressed", String(k === "ilmiy"));
  if (k === "ilmiy") void taqqosla();
}
for (const k of ["oddiy", "ilmiy"] as const) $(`${k}Tugma`).onclick = () => korinish(k);

$("csvTugma").onclick = () => {
  if (!natija) return;
  const a = el("a"), u = URL.createObjectURL(new Blob([csv(natija)], { type: "text/csv;charset=utf-8" }));
  a.href = u;
  a.download = `mos_ekin_${natija.joy ? natija.joy.map((x) => x.toFixed(4)).join("_") : "natija"}.csv`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(u), 1000);
};

/* ------------------------------------------------------------ Excel */
$("excelTugma").onclick = () => $("excelFayl").click();
$("excelFayl").onchange = () => {
  const kir = $<HTMLInputElement>("excelFayl"), f = kir.files?.[0];
  kir.value = "";
  if (!f) return;
  void yubor(async (joy) => {
    const d = await api.excel(joy, f);
    return () => {
      qatorlar = d.qatorlar;
      const tanla = $<HTMLSelectElement>("namuna"), birinchi = qatorlar.findIndex((r) => !r.xato.length);
      tanla.replaceChildren(...qatorlar.map((r, i) => new Option(`${r.nom || `${r.qator}-qator`}${r.xato.length ? " (xato)" : ""}`, String(i))));
      tanla.value = String(Math.max(0, birinchi));
      if (birinchi < 0) { const r = qatorlar[0]; xatoYoz(r ? `${r.qator}-qator: ${r.xato.join(". ")}` : "Faylda namuna topilmadi"); return; }
      natijaChiz(labdan(qatorlar[birinchi], joy, "excel"));
      $("namunaMaydon").hidden = false;
      qadam(3);
    };
  }, $<HTMLButtonElement>("excelTugma"));
};
$("namuna").onchange = () => {
  const r = qatorlar[Number($<HTMLSelectElement>("namuna").value)];
  xatoYoz(r.xato.length ? `${r.qator}-qator: ${r.xato.join(". ")}` : "");
  $("natijaIchi").hidden = r.xato.length > 0;
  if (!r.xato.length) natijaChiz(labdan(r, dalaTayyor(dala.nuqta) ? markaz(dala.nuqta) : null, "excel"));
};

/* ------------------------------------------------------------ Fon va boshlash */
const ochFon = matchMedia("(prefers-color-scheme: light)");
const och = () => (document.documentElement.dataset.fon ?? (ochFon.matches ? "och" : "qora")) === "och";
const fonTugmalar = document.querySelectorAll<HTMLButtonElement>(".fon-tugma");
const fonYozuv = () => fonTugmalar.forEach((b) => { b.textContent = och() ? "Qora fon" : "Och fon"; });
fonTugmalar.forEach((b) => {
  b.onclick = () => {
    const f = och() ? "qora" : "och";
    document.documentElement.dataset.fon = f;
    try { localStorage.setItem("dala_fon", f); } catch { /* xotira yopiq */ }
    fonYozuv();
  };
});
ochFon.addEventListener("change", fonYozuv);
fonYozuv();

korinish(new URLSearchParams(location.search).get("korinish") === "ilmiy" ? "ilmiy" : "oddiy");
dalaYoz();
api.sozlama().then((s) => { sozlama = s; raqamOzgardi(); }).catch(() => { /* shkalasiz ham ishlaydi, server o'zi tekshiradi */ });
api.chegara().then((g) => {
  const c = L.geoJSON(g, { interactive: false, style: { color: "#6ee7b7", weight: 1.5, fill: false } }).addTo(dala.xarita);
  if (!dala.nuqta.length && tana.qadam === "1") dala.xarita.fitBounds(c.getBounds(), { paddingBottomRight: [0, pastOyna()] });
}).catch(() => { /* chegara chizig'i bo'lmasa ham xarita ishlaydi */ });
