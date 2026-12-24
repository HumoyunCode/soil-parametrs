import type { ExcelQator, KosinusJavob, LabJavob, Nuqta, OchiqJavob, Sozlama, YerJavob } from "./turlar.ts";

const UMUMIY_XATO = "Hisoblab bo'lmadi. Birozdan keyin qayta urinib ko'ring";

async function javob<T>(r: Response): Promise<T> {
  const d: unknown = await r.json().catch(() => null);
  if (r.ok && d) return d as T;
  const detail = d && typeof d === "object" && "detail" in d ? d.detail : null;
  throw new Error(typeof detail === "string" ? detail : UMUMIY_XATO);
}

const joyParam = ([lat, lon]: Nuqta) => ({ lat: lat.toFixed(5), lon: lon.toFixed(5) });

export const xatoMatni = (x: unknown): string =>
  x instanceof TypeError ? "Server javob bermadi. Internetni tekshiring" : x instanceof Error ? x.message : UMUMIY_XATO;

const tavsiya = <T>(p: Nuqta, model: string) => fetch("/api/recommend?" + new URLSearchParams({ ...joyParam(p), model })).then((r) => javob<T>(r));
export const ochiq = (p: Nuqta) => tavsiya<OchiqJavob>(p, "gibrid_v2");
export const gibridV1 = (p: Nuqta) => tavsiya<OchiqJavob>(p, "gibrid");
export const kosinus = (p: Nuqta) => tavsiya<KosinusJavob>(p, "kosinus");

const yubor = <T>(url: string, d: object) =>
  fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(d) }).then((r) => javob<T>(r));

export interface LabRaqamlari { ph: number | null; ec: number | null; ec_turi: string; esp: number | null; gumus: number | null; karbonat: number | null; gips: number | null; tekstura: number | null }
export const lab = ([lat, lon]: Nuqta, k: LabRaqamlari) => yubor<LabJavob>("/api/lab", { lat, lon, ...k });
export const yer = (nuqtalar: Nuqta[]) => yubor<YerJavob>("/api/yer", { nuqtalar });

export const excel = (p: Nuqta, f: File) =>
  fetch("/api/lab/excel?" + new URLSearchParams(joyParam(p)), {
    method: "POST", body: f, headers: { "Content-Type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" },
  }).then((r) => javob<{ qatorlar: ExcelQator[] }>(r));

export const sozlama = () => fetch("/api/lab/sozlama").then((r) => javob<Sozlama>(r));
export const xaritaKaliti = () => fetch("/api/xarita").then((r) => javob<{ mapbox: string | null }>(r)).then((d) => d.mapbox);
export const chegara = () => fetch("/api/geojson/uzbekistan").then((r) => javob<GeoJSON.GeoJsonObject>(r));

export async function joyQidir(nom: string): Promise<{ nom: string; joy: Nuqta }[]> {
  const q = new URLSearchParams({ q: nom, format: "jsonv2", countrycodes: "uz", limit: "6", "accept-language": "uz" });
  const r = await fetch("https://nominatim.openstreetmap.org/search?" + q);
  if (!r.ok) throw new Error(String(r.status));
  const d = await r.json() as { display_name: string; lat: string; lon: string }[];
  return d.map((j) => ({ nom: j.display_name, joy: [Number(j.lat), Number(j.lon)] }));
}
