import { kesishadi, maydonGa } from "./geo.ts";
import type { Nuqta, YerJavob } from "./turlar.ts";

/** "7,9" -> 7.9; bo'sh -> null; son bo'lmasa NaN. */
export function sonOqi(matn: string): number | null {
  const s = matn.trim().replace(",", ".");
  if (!s) return null;
  return /^\d*\.?\d+$|^\d+\.$/.test(s) ? Number(s) : NaN;
}

/** 93.3 -> "93,3". Berilgan xonagacha yaxlitlanadi, ortiqcha nol yozilmaydi. */
export const vergul = (x: number, xona = 1): string => String(Number(x.toFixed(xona))).replace(".", ",");

/** [4.2, 7.98] -> "4,2–8"; ikki chegarasi bir xil ko'rinsa bitta son. */
export const oraliqMatni = (o: [number, number], xona = 1): string => [...new Set(o.map((v) => vergul(v, xona)))].join("\u2013");

export function gektar(n: Nuqta[]): string {
  const ga = maydonGa(n);
  return ga < 0.01 ? "0,01 gektardan kichik" : `${vergul(ga, ga < 10 ? 2 : ga < 100 ? 1 : 0)} gektar`;
}

/** Qo'l asbobi: xarita suriladi, burchak qo'yilmaydi. */
export const QOL_GAPI = "Xaritani suring. Belgilash uchun xaritadagi ko'rsatkichni bosing";

export function gapMatni(n: Nuqta[]): string {
  if (n.length === 0) return "Xaritada dalangizning bir burchagini bosing";
  if (n.length < 3) return "Keyingi burchakni bosing";
  if (kesishadi(n)) return "Chiziqlar kesishib qoldi. Burchakni suring yoki \"Orqaga\" ni bosing";
  return `${gektar(n)}. Yana burchak qo'shing yoki "Tayyor" ni bosing`;
}

/** Dalaning ko'p qismi suv yoki tik yonbag'ir: ochiq xaritadan tavsiya berilmaydi, laboratoriya yo'li ochiq qoladi. */
export const ekinJoyiEmas = (y: YerJavob | null): boolean => y?.holat === "suv" || y?.holat === "tog";

export const yerMatni = (y: YerJavob | null): string =>
  !y?.xabar ? "" : ekinJoyiEmas(y) ? `${y.xabar} Bu yerda ekin ekilsa, tuproq tahlilini laboratoriya bo'limida kiriting.` : y.xabar;

/** "2025-10 - 2026-09" -> "10.2025 – 09.2026" (qator oxirida bo'linmaydi). */
export const davrMatni = (davr: string): string =>
  davr.replace(/(\d{4})-(\d{2})/g, "$2.$1").replace(/ - /g, "\u00a0\u2013\u00a0");
