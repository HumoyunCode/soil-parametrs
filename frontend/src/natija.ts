/** Server natijasini ekranga tayyorlash. Bu yerda moslik hisoblanmaydi, faqat guruhlanadi va matnga o'giriladi. */
import { davrMatni, oraliqMatni, vergul } from "./matn.ts";
import type { Ekin, KosinusJavob, LabJavob, Natija, Nuqta, OchiqJavob, Omil, Sinf } from "./turlar.ts";

export const SINF_NOMI: Record<Sinf, string> = { S1: "Juda mos", S2: "Mos", S3: "Kam mos", N: "Mos emas" };
const SINFLAR: Sinf[] = ["S1", "S2", "S3", "N"];

export function ochiqdan(d: OchiqJavob, joy: Nuqta): Natija {
  const ec = d.salinity?.ec_0_30 ?? null, manba = d.salinity?.manba ?? "HWSD v2.0";
  return {
    manba: "ochiq", ekinlar: d.gibrid.ekinlar ?? [],
    eslatmalar: d.iqlim.used ? [...d.warnings] : [d.iqlim.message, ...d.warnings],
    davr: d.iqlim.used && d.iqlim.info ? d.iqlim.info.davr : null, sovuqsizKun: d.iqlim.info?.sovuqsiz_kun ?? null,
    ph: d.profile.ph, ece: ec === null ? null : [ec, ec], esp: d.salinity?.esp_0_30 ?? null,
    gumus: null, karbonat: null, gips: null, teksturaNomi: null,
    tuproqManba: "SoilGrids 2.0, 0–30 sm", ecManba: ec === null ? "ma'lumot yo'q" : manba, joy,
  };
}

const TUR_NOMI: Record<string, string> = { ece: "ECe", "1:1": "EC 1:1", "1:5": "EC 1:5", quruq: "quruq qoldiq, %", bilmayman: "turi noma'lum" };

export function labdan(d: LabJavob, joy: Nuqta | null, manba: "lab" | "excel"): Natija {
  const k = d.kirish;
  return {
    manba, ekinlar: d.ekinlar, eslatmalar: d.eslatmalar, davr: d.iqlim.used ? d.iqlim.davr : null, sovuqsizKun: null,
    ph: k.ph, ece: k.ece_oraliq, esp: k.esp, gumus: k.gumus, karbonat: k.karbonat, gips: k.gips, teksturaNomi: k.tekstura_nom, tuproqManba: "laboratoriya tahlili",
    ecManba: k.ec === null ? "kiritilmagan" : `${vergul(k.ec, 3)} (${TUR_NOMI[k.ec_turi] ?? k.ec_turi})`,
    joy: d.lat != null && d.lon != null ? [d.lat, d.lon] : joy,
  };
}

/** Laboratoriya raqamlari bir qatorda: foydalanuvchi to'g'ri ko'chirganini ko'radi. */
export function kirishMatni(n: Natija): string {
  const r: string[] = [];
  if (n.ph !== null) r.push(`pH ${vergul(n.ph, 2)}`);
  if (n.ece !== null) r.push(`sho'rlanish (ECe) ${oraliqMatni(n.ece)}`);
  if (n.esp !== null) r.push(`natriy ${vergul(n.esp)} %`);
  if (n.gumus !== null) r.push(`gumus ${vergul(n.gumus, 2)} %`);
  if (n.karbonat !== null) r.push(`karbonat ${vergul(n.karbonat)} %`);
  if (n.gips !== null) r.push(`gips ${vergul(n.gips)} %`);
  if (n.teksturaNomi) r.push(n.teksturaNomi);
  return r.length ? r.join(", ") : "Raqamlar hisobga olinmadi";
}

export interface EkinKorinishi { ekin: Ekin; nom: string; izoh: string }
export interface Guruh { sinf: Sinf | null; nomi: string; soni: number; sodda: EkinKorinishi[]; izohli: EkinKorinishi[] }

const boshHarf = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

function ekinIzohi(e: Ekin): string {
  if (e.S === null) return "ma'lumot yetarli emas";
  const r: string[] = [];
  // Juda mos ekinda kichik chegirma sababi chalg'itadi, u ilmiy ko'rinishda bor
  if (e.sabab && e.sinf !== "S1") r.push(e.sabab);
  const yaxshi = e.oraliq?.sinf[1];
  if (yaxshi && yaxshi !== e.oraliq!.sinf[0]) r.push(`"${SINF_NOMI[yaxshi]}" bo'lishi ham mumkin`);
  return [...r, ...e.ogoh].join("; ");
}

/**
 * Sinflar bo'yicha guruhlar. EC oralig'i bo'lsa server ekinni sho'rroq chegara bo'yicha beradi, ya'ni yomonroq sinfda turadi.
 * Asosiy va takroriy ekish bitta sinfda bo'lsa bir marta yoziladi. Ob-havosiz hisobda takroriy ekish alohida ma'no bermaydi.
 */
export function guruhla(n: Natija): Guruh[] {
  const ekinlar = n.ekinlar.filter((e) => n.davr !== null || !e.takroriy);
  return [...SINFLAR, null].map((sinf) => {
    const shu = ekinlar.filter((e) => e.sinf === sinf);
    const k = shu.filter((e) => !e.takroriy || !shu.some((b) => b.ekin === e.ekin && !b.takroriy))
      .map((e) => ({ ekin: e, nom: e.ekin_nom, izoh: ekinIzohi(e) }));
    return {
      sinf, nomi: sinf ? SINF_NOMI[sinf] : "Hisoblanmadi", soni: k.length,
      sodda: k.filter((x) => !x.izoh), izohli: k.filter((x) => x.izoh),
    };
  }).filter((g) => g.soni > 0);
}

export function sarlavha(g: Guruh[]): string {
  const eng = g.find((x) => x.sinf !== null && x.sinf !== "N");
  return eng ? `Bu yerga ${eng.soni} ekin ${eng.nomi.toLowerCase()}` : "Mos ekin topilmadi";
}

/** Mos ekinlar uchun maslahatlar. Hamma ekinga tegishli bo'lmasa, ekinlar nomi (3 tagacha) yoki soni yoziladi. */
export function maslahatlar(n: Natija): string[] {
  const mos = n.ekinlar.filter((e) => !e.takroriy && (e.sinf === "S1" || e.sinf === "S2"));
  const kim = new Map<string, string[]>();
  for (const e of mos) {
    for (const m of new Set(e.yaxshilash.map((x) => boshHarf(x.replace(/\s*\([^)]*\)/g, ""))))) {
      kim.set(m, [...(kim.get(m) ?? []), e.ekin_nom]);
    }
  }
  return [...kim].map(([m, e]) => `${m}.${e.length === mos.length ? "" : e.length > 3 ? ` Bu ${mos.length} mos ekindan ${e.length} tasiga tegishli.` : ` Bu quyidagilar uchun: ${e.join(", ")}.`}`);
}

const UNUM_NOMI: Record<Sinf, string> = { S1: "Yetarli", S2: "O'rtacha", S3: "Past", N: "Juda past" };

/** Gumus mos ekinlarga qanchalik yetishi. Moslik balliga qo'shilmaydi. */
export function unumdorlik(n: Natija): string[] {
  const mos = n.ekinlar.filter((e) => !e.takroriy && e.unumdorlik && (e.sinf === "S1" || e.sinf === "S2"));
  return SINFLAR.map((s) => [s, mos.filter((e) => e.unumdorlik!.sinf === s).map((e) => e.ekin_nom)] as const)
    .filter(([, e]) => e.length).map(([s, e]) => `${UNUM_NOMI[s]}: ${e.join(", ")}`);
}

/* ------------------------------------------------------------ Ilmiy ko'rinish */
export function ballMatni(e: Ekin): string {
  if (e.S === null) return "hisoblanmadi";
  const s = e.oraliq ? e.oraliq.sinf : [e.sinf, e.sinf];
  return `${oraliqMatni(e.oraliq ? e.oraliq.S : [e.S, e.S])} ball, ${[...new Set(s)].join("\u2013")}`;
}

const OMIL_NOMI: Record<Omil, string> = {
  ph: "pH", ec: "Sho'rlanish (ECe)", harorat: "Mavsum harorati", sovuqsiz: "Sovuqsiz davr", esp: "Natriy (ESP)",
  karbonat: "Karbonat (CaCO₃)", gips: "Gips",
};

export interface OmilQatori { nomi: string; qiymat: string; moslik: string }

export function omillar(n: Natija, e: Ekin): OmilQatori[] {
  const q: Record<Omil, string | null> = {
    ph: n.ph === null ? null : vergul(n.ph, 2), ec: n.ece && `${oraliqMatni(n.ece)} dS/m`, esp: n.esp === null ? null : `${vergul(n.esp)} %`,
    harorat: e.t_mavsum === null ? null : `${vergul(e.t_mavsum)} °C`, sovuqsiz: n.sovuqsizKun === null ? null : `${vergul(n.sovuqsizKun, 0)} kun`,
    karbonat: n.karbonat === null ? null : `${vergul(n.karbonat)} %`, gips: n.gips === null ? null : `${vergul(n.gips)} %`,
  };
  const r = (Object.keys(OMIL_NOMI) as Omil[]).filter((o) => e.mu[o] !== undefined).map((o) => {
    const mu = e.mu[o] ?? null;
    return {
      nomi: OMIL_NOMI[o], qiymat: q[o] ?? (mu === null ? "ma'lumot yo'q" : "bor"),
      moslik: mu !== null ? mu.toFixed(3).replace(".", ",") : e.parametr_yoq.includes(o) ? "chegara yo'q" : "hisobda yo'q",
    };
  });
  if (e.unumdorlik && n.gumus !== null) r.push({ nomi: "Gumus (unumdorlik, alohida ball)", qiymat: `${vergul(n.gumus, 2)} %`, moslik: (e.unumdorlik.S / 100).toFixed(3).replace(".", ",") });
  return r;
}

export function omilIzohi(n: Natija, e: Ekin): string {
  const r = [e.S === null ? "Ball hisoblanmadi: ma'lumot yetarli emas."
    : e.min_omil ? `Ballni eng past omil belgilaydi: ${OMIL_NOMI[e.min_omil]}.` : "Cheklovchi omil topilmadi."];
  if (n.ece && n.ece[0] !== n.ece[1]) r.push("Moslik sho'rlanish oralig'ining yuqori chegarasi bo'yicha.");
  if (e.parametr_yoq.length) r.push("\"Chegara yo'q\": bu ekin uchun manbali chegara topilmagan, omil hisobdan chiqarilgan.");
  return r.join(" ");
}

/** Kosinus modelidagi nomlar. Mosh yo'q: kosinusda u faqat takroriy ekish uchun, taqqoslab bo'lmaydi. */
const KOSINUS_NOMI: Record<string, string> = {
  "kuzgi bug'doy": "Kuzgi bug'doy", "g'o'za": "G'o'za (paxta)", "makkajo'xori": "Makkajo'xori (don)", kartoshka: "Kartoshka",
  soya: "Soya", kungaboqar: "Kungaboqar", sabzi: "Sabzi",
};

export interface ModelQatori { nom: string; v2: number | null; v1: number | null; kosinus: number | null }

export function solishtir(v2: Ekin[], v1: Ekin[], kos: KosinusJavob["crop_suitability"]): ModelQatori[] {
  return v2.filter((e) => !e.takroriy).map((e) => ({
    nom: e.ekin_nom, v2: e.S, v1: v1.find((x) => x.ekin === e.ekin && !x.takroriy)?.S ?? null,
    kosinus: kos.find((x) => x.ekin === KOSINUS_NOMI[e.ekin])?.percent ?? null,
  })).filter((r) => r.v1 !== null || r.kosinus !== null);
}

export function manbalar(n: Natija): [string, string][] {
  return [
    ["Tuproq", n.tuproqManba], ["Sho'rlanish", n.ecManba],
    ["Ob-havo", n.davr ? `ERA5-Land, ${davrMatni(n.davr)}` : "ma'lumot yo'q"],
    ["Suv va qiyalik", "ESA WorldCover 2021; Copernicus DEM GLO-90 (© DLR, Airbus, EU, ESA)"],
    ["Nuqta", n.joy ? n.joy.map((x) => vergul(x, 5)).join("; ") : "belgilanmagan"],
  ];
}

export function csv(n: Natija): string {
  const omil = Object.keys(OMIL_NOMI) as Omil[];
  const q = (x: unknown) => (x === null || x === undefined ? "" : /[",\n]/.test(String(x)) ? `"${String(x).replace(/"/g, '""')}"` : String(x));
  const bosh = ["ekin", "ball", "ball_yuqori", "sinf", "sinf_yuqori", "cheklovchi", ...omil.map((o) => `mu_${o}`), "unumdorlik", "manba", "lat", "lon", "davr"];
  const qator = n.ekinlar.map((e) => [e.ekin_nom, e.S, e.oraliq?.S[1] ?? e.S, e.sinf, e.oraliq?.sinf[1] ?? e.sinf, e.min_omil,
    ...omil.map((o) => e.mu[o]), e.unumdorlik?.S, n.manba, n.joy?.[0], n.joy?.[1], n.davr]);
  return "\ufeff" + [bosh, ...qator].map((r) => r.map(q).join(",")).join("\r\n") + "\r\n";
}
