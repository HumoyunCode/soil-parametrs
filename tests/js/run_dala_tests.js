/* static/js/dala.js sof funksiyalari. Ishga tushirish: node tests/js/run_dala_tests.js */
"use strict";
const assert = require("assert");
const path = require("path");
const d = require(path.join(__dirname, "..", "..", "static", "js", "dala.js"));

const kv = [[41, 65], [41, 65.001], [41.001, 65.001], [41.001, 65]];
const tests = {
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
    assert(/0\.9 gektar/.test(d.gapMatni(kv)));
    assert(/kesishib/.test(d.gapMatni([kv[0], kv[2], kv[1], kv[3]])));
  },
  "davr matni"() {
    assert.strictEqual(d.davrMatni("2025-10 - 2026-09"), "10.2025\u00a0\u2013\u00a009.2026");
  },
  "ekin: ball yo'q bo'lsa son ko'rsatilmaydi"() {
    const y = d.ekinKorinishi({ S: null, sinf: null, sabab: null });
    assert.strictEqual(y.sinf, "");
    assert(!/\d/.test(y.izoh));
    const b = d.ekinKorinishi({ S: 77.4, sinf: "S2", sabab: "yer sho'r" });
    assert.deepStrictEqual([b.nomi, b.joy, b.izoh], ["Mos", 77.4, "77 ball · yer sho'r"]);
    const o = d.ekinKorinishi({ S: 59.2, sinf: "S3", sabab: "yer sho'r", oraliq: { S: [59.2, 77.4], sinf: ["S3", "S2"] } });
    assert.deepStrictEqual([o.nomi, o.sinf, o.joy, Math.round(o.eni), o.izoh], ["Kam mos \u2013 Mos", "S3", 59.2, 18, "59\u201377 ball · yer sho'r"]);
    assert(/^89 ball/.test(d.ekinKorinishi({ S: 89.6, sinf: "S2", sabab: null }).izoh));
    assert.strictEqual(d.ekinKorinishi({ S: 0, sinf: "N", sabab: "yer sho'r" }).nomi, "Mos emas");
  },
};
let yiqildi = 0;
for (const [nom, f] of Object.entries(tests)) {
  try { f(); console.log("ok   " + nom); } catch (e) { yiqildi++; console.log("XATO " + nom + "\n" + e.stack); }
}
console.log(`${Object.keys(tests).length - yiqildi} o'tdi, ${yiqildi} yiqildi`);
process.exit(yiqildi ? 1 : 0);
