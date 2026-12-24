/* frontend/src dagi sof funksiyalar (Node 22.18+ TypeScript'ni o'zi o'qiydi). Ishga tushirish: node tests/js/run_dala_tests.js */
"use strict";
const assert = require("assert");
const path = require("path");
const src = path.join(__dirname, "..", "..", "frontend", "src");
const d = Object.assign({}, ...["geo.ts", "matn.ts", "natija.ts", "qatlam.ts"].map((f) => require(path.join(src, f))));

const ekin = (o) => ({
  ekin: "g'o'za", ekin_nom: "G'o'za (paxta)", takroriy: false, S: 93.3, sinf: "S1", sabab: null, min_omil: null, yoq_omillar: [], parametr_yoq: [],
  toliq_emas: false, mu: { ph: 1, ec: 1, esp: null, harorat: 1, sovuqsiz: null }, t_mavsum: 28, yaxshilash: [], ogoh: [], ...o,
});
const natija = (ekinlar, o) => ({
  manba: "ochiq", ekinlar, eslatmalar: [], davr: "2025-10 - 2026-09", sovuqsizKun: 201, ph: 7.4, ece: [1, 1], esp: 2,
  gumus: null, karbonat: null, gips: null, teksturaNomi: null, tuproqManba: "t", ecManba: "e", joy: [39.85, 64.35], ...o,
});

const kv = [[41, 65], [41, 65.001], [41.001, 65.001], [41.001, 65]];
const tests = {
  "yer: suv va tog'da laboratoriyaga yo'naltiradi, qismanda faqat xabar"() {
    const m = (holat, xabar) => d.yerMatni({ holat, xabar });
    assert(m("suv", "Suv.").startsWith("Suv. ") && m("tog", "Tog'.").includes("laboratoriya"));
    assert.deepStrictEqual([m("qisman", "Q."), m("yaroqli", null), m(null, null), d.yerMatni(null)], ["Q.", "", "", ""]);
    assert.deepStrictEqual(["suv", "tog", "qisman", "yaroqli", null].map((holat) => d.ekinJoyiEmas({ holat })), [true, true, false, false, false]);
  },
  "natija: kiritilgan qo'shimcha xossalar ko'rinadi"() {
    assert.strictEqual(d.kirishMatni(natija([], { gumus: 1.25, teksturaNomi: "og'ir qumoq" })), "pH 7,4, sho'rlanish (ECe) 1, natriy 2 %, gumus 1,25 %, og'ir qumoq");
    assert(d.kirishMatni(natija([], { karbonat: 15, gips: 1.5 })).endsWith("karbonat 15 %, gips 1,5 %"));
  },
  "v3: karbonat, gips qatorlari va unumdorlik faqat laboratoriyada"() {
    const nomlar = (e, n) => d.omillar(n, e).map((o) => o.nomi).join("|");
    const v2 = ekin({}), u = (sinf) => ({ S: 41.9, sinf });
    const v3 = ekin({ mu: { ...v2.mu, karbonat: 0.6, gips: null }, unumdorlik: u("N") });
    assert(!/Karbonat|Gips|Gumus/.test(nomlar(v2, natija([v2]))));
    const n = natija([v3, ekin({ ekin_nom: "Arpa", unumdorlik: u("S2") }), ekin({ ekin_nom: "Soya", sinf: "S3", unumdorlik: u("N") })], { manba: "lab", karbonat: 15, gumus: 0.95 });
    const q = d.omillar(n, v3);
    assert.deepStrictEqual(q.slice(-3).map((o) => [o.qiymat, o.moslik]), [["15 %", "0,600"], ["ma'lumot yo'q", "hisobda yo'q"], ["0,95 %", "0,419"]]);
    assert.deepStrictEqual(d.unumdorlik(n), ["O'rtacha: Arpa", "Juda past: G'o'za (paxta)"]);
    assert.deepStrictEqual(d.unumdorlik(natija([v2])), []);
  },
  "xarita: Mapbox manzili va tiniqlik"() {
    const u = d.mapboxUrl("pk.a&b");
    assert(u.includes("/tiles/512/{z}/{x}/{y}{r}?access_token=pk.a%26b"));
    assert.deepStrictEqual([d.tiniqlik(14, true), d.tiniqlik(15, true), d.tiniqlik(18, false)], ["", "@2x", ""]);
  },
  "xarita: ketma-ket 3 xatoda bir marta Esri'ga o'tadi"() {
    let n = 0;
    const z = d.zaxira(() => { n++; });
    z.xato(); z.xato(); z.yuklandi(); z.xato(); z.xato();
    assert.strictEqual(n, 0);
    z.xato(); z.yuklandi(); z.xato(); z.xato(); z.xato();
    assert.strictEqual(n, 1);
  },
  "maydon: 0.001 x 0.001 daraja, 41 kenglikda"() {
    const m = Math.PI / 180 * 6371008.8 * 0.001, ga = m * m * Math.cos(41.0005 * Math.PI / 180) / 10000;
    assert(Math.abs(d.maydonGa(kv) - ga) < 1e-6);
    assert(Math.abs(d.maydonGa([...kv].reverse()) - ga) < 1e-6);
    assert.strictEqual(d.maydonGa(kv.slice(0, 2)), 0);
  },
  "markaz: kvadrat, uchburchak va yuzasiz chiziq"() {
    const yaqin = (a, b) => a.forEach((x, i) => assert(Math.abs(x - b[i]) < 1e-9, `${a} != ${b}`));
    yaqin(d.markaz(kv), [41.0005, 65.0005]);
    yaqin(d.markaz([[40, 65], [40, 65.03], [40.03, 65]]), [40.01, 65.01]);
    yaqin(d.markaz([[40, 65], [40.01, 65.01], [40.02, 65.02]]), [40.01, 65.01]);
  },
  "kesishish: papiloncha ha, kvadrat va uchburchak yo'q"() {
    assert.strictEqual(d.kesishadi(kv), false);
    assert.strictEqual(d.kesishadi(kv.slice(0, 3)), false);
    assert.strictEqual(d.kesishadi([kv[0], kv[2], kv[1], kv[3]]), true);
  },
  "raqam o'qish: vergul, bo'sh, noto'g'ri yozuv"() {
    assert.strictEqual(d.sonOqi("7,9"), 7.9);
    assert.strictEqual(d.sonOqi(" 7. "), 7);
    assert.strictEqual(d.sonOqi(""), null);
    ["abc", "7,9,1", "-1", "1e3", "."].forEach((s) => assert(Number.isNaN(d.sonOqi(s)), s));
  },
  "gap matni bosqichlari"() {
    assert(/bir burchagini/.test(d.gapMatni([])));
    assert(/Keyingi/.test(d.gapMatni(kv.slice(0, 2))));
    assert(/0,93 gektar/.test(d.gapMatni(kv)));
    assert(/kesishib/.test(d.gapMatni([kv[0], kv[2], kv[1], kv[3]])));
  },
  "davr matni"() {
    assert.strictEqual(d.davrMatni("2025-10 - 2026-09"), "10.2025\u00a0\u2013\u00a009.2026");
  },
  "tayyor dala: kesishgan yoki yuzasiz shakl emas"() {
    assert.strictEqual(d.dalaTayyor(kv), true);
    [kv.slice(0, 2), [kv[0], kv[2], kv[1], kv[3]], [[40, 65], [40.01, 65.01], [40.02, 65.02]]].forEach((n) => assert.strictEqual(d.dalaTayyor(n), false));
  },
  "sonlar vergul bilan, oraliq bitta songa tushsa bitta yoziladi"() {
    assert.deepStrictEqual([d.vergul(93.3), d.vergul(8), d.vergul(64.35137, 5)], ["93,3", "8", "64,35137"]);
    assert.deepStrictEqual([d.oraliqMatni([4.2, 7.98]), d.oraliqMatni([1, 1])], ["4,2\u20138", "1"]);
  },
  "guruh: shartli va shartsiz ekinlar, asosiy va takroriy"() {
    const mk = ekin({ ekin: "makka", ekin_nom: "Makka" }), kar = ekin({ ekin: "kartoshka", ekin_nom: "Kartoshka", S: 82, sinf: "S2", sabab: "yer ishqoriy" });
    const g = d.guruhla(natija([
      mk, { ...mk, takroriy: true, ekin_nom: "Makka (takroriy)" }, ekin({ ekin: "sholi", ekin_nom: "Sholi", sabab: "yer ishqoriy", ogoh: ["faqat suv yetarli bo'lsa"] }),
      kar, { ...kar, takroriy: true, ekin_nom: "Kartoshka (takroriy)", S: 48.1, sinf: "N", sabab: "mavsum issiq" }]));
    assert.deepStrictEqual(g.map((x) => [x.sinf, x.soni]), [["S1", 2], ["S2", 1], ["N", 1]]);
    assert.deepStrictEqual(g[0].sodda.map((x) => x.nom), ["Makka"]);
    assert.deepStrictEqual(g[0].izohli.map((x) => x.izoh), ["faqat suv yetarli bo'lsa"]);      // juda mosda kichik sabab yozilmaydi
    assert.deepStrictEqual([g[1].izohli[0].izoh, g[2].izohli[0].nom], ["yer ishqoriy", "Kartoshka (takroriy)"]);
    assert.strictEqual(d.sarlavha(g), "Bu yerga 2 ekin juda mos");
  },
  "guruh: ob-havosiz takroriy ekish chiqmaydi, ball yo'q ekin alohida"() {
    const g = d.guruhla(natija([ekin({ takroriy: true, sinf: "N" }), ekin({ S: null, sinf: null })], { davr: null }));
    assert.deepStrictEqual(g.map((x) => [x.sinf, x.nomi, x.soni]), [[null, "Hisoblanmadi", 1]]);
    assert(!/\d/.test(g[0].izohli[0].izoh));
    assert.strictEqual(d.sarlavha(g), "Mos ekin topilmadi");
  },
  "EC oralig'i: yomonroq sinfda turadi, yaxshisi ham aytiladi"() {
    const e = ekin({ S: 56.3, sinf: "S3", sabab: "yer sho'r", min_omil: "ec", oraliq: { S: [56.3, 83.9], sinf: ["S3", "S2"] } });
    const n = natija([e], { manba: "lab", ece: [4.2, 7.98] }), g = d.guruhla(n);
    assert.deepStrictEqual([g[0].sinf, g[0].izohli[0].izoh], ["S3", "yer sho'r; \"Mos\" bo'lishi ham mumkin"]);
    assert.strictEqual(d.ballMatni(e), "56,3\u201383,9 ball, S3\u2013S2");
    assert(/yuqori chegarasi/.test(d.omilIzohi(n, e)));
    assert.strictEqual(d.kirishMatni(n), "pH 7,4, sho'rlanish (ECe) 4,2\u20138, natriy 2 %");
  },
  "maslahat: qavs ichi olinadi, hammaga tegishli bo'lmasa ekin yoziladi"() {
    const y = (c) => [`organik modda kam (uglerod 0.56 %, yaxshi daraja ${c} % dan): organik o'g'it foydali`];
    const a = ekin({ yaxshilash: y("1.2") }), b = ekin({ ekin: "soya", ekin_nom: "Soya", yaxshilash: y("0.8") }), v = ekin({ ekin: "mosh", ekin_nom: "Mosh" });
    assert.deepStrictEqual(d.maslahatlar(natija([a, b])), ["Organik modda kam: organik o'g'it foydali."]);
    assert.deepStrictEqual(d.maslahatlar(natija([a, b, v])), ["Organik modda kam: organik o'g'it foydali. Bu quyidagilar uchun: G'o'za (paxta), Soya."]);
    assert(/Bu 5 mos ekindan 4 tasiga tegishli\.$/.test(d.maslahatlar(natija([a, b, a, b, v]))[0]));
    assert.deepStrictEqual(d.maslahatlar(natija([ekin({ sinf: "N", yaxshilash: y("1") })])), []);
  },
  "omillar: yo'q qiymat va yo'q chegara farqlanadi"() {
    const e = ekin({ parametr_yoq: ["esp"], mu: { ph: 0.933, ec: null, esp: null, harorat: 1, sovuqsiz: 1 } });
    const q = Object.fromEntries(d.omillar(natija([e], { ece: null, sovuqsizKun: null }), e).map((o) => [o.nomi, [o.qiymat, o.moslik]]));
    assert.deepStrictEqual(q["pH"], ["7,4", "0,933"]);
    assert.deepStrictEqual(q["Sho'rlanish (ECe)"], ["ma'lumot yo'q", "hisobda yo'q"]);
    assert.deepStrictEqual(q["Natriy (ESP)"], ["2 %", "chegara yo'q"]);
    assert.deepStrictEqual(q["Sovuqsiz davr"], ["bor", "1,000"]);
  },
  "taqqoslash: faqat boshqa modelda ham bor ekinlar"() {
    const v2 = [ekin(), ekin({ ekin: "soya", ekin_nom: "Soya", S: 100 }), ekin({ ekin: "mosh", ekin_nom: "Mosh" }), ekin({ takroriy: true })];
    assert.deepStrictEqual(d.solishtir(v2, [ekin({ S: 87 })], [{ ekin: "Soya", percent: 65.8 }, { ekin: "Mosh (takroriy)", percent: 84.8 }]), [
      { nom: "G'o'za (paxta)", v2: 93.3, v1: 87, kosinus: null }, { nom: "Soya", v2: 100, v1: null, kosinus: 65.8 }]);
  },
  "CSV: bo'sh qiymat bo'sh qoladi"() {
    const q = d.csv(natija([ekin({ S: null, sinf: null })])).split("\r\n");
    assert.strictEqual(q[0].split(",").length, q[1].split(",").length);
    assert(q[1].startsWith("G'o'za (paxta),,,,,,1,1,1,,,,,,ochiq,39.85,64.35,"), q[1]);
  },
};
let yiqildi = 0;
for (const [nom, f] of Object.entries(tests)) {
  try { f(); console.log("ok   " + nom); } catch (e) { yiqildi++; console.log("XATO " + nom + "\n" + e.stack); }
}
console.log(`${Object.keys(tests).length - yiqildi} o'tdi, ${yiqildi} yiqildi`);
process.exitCode = yiqildi ? 1 : 0;      // process.exit() Windows'da yopilishda ba'zan qulaydi
