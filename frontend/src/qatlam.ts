/** Mapbox sun'iy yo'ldosh rasmi, yo'l va joy nomlari bilan. 512 px plitka so'rov sonini 4 marta kamaytiradi. */
export const mapboxUrl = (kalit: string): string =>
  `https://api.mapbox.com/styles/v1/mapbox/satellite-streets-v12/tiles/512/{z}/{x}/{y}{r}?access_token=${encodeURIComponent(kalit)}`;

/** Ikki marta tiniq plitka 3 baravar og'ir, shuning uchun faqat dala ko'rinadigan yaqinlikda so'raladi. */
export const tiniqlik = (z: number, tiniqEkran: boolean): string => (tiniqEkran && z >= 15 ? "@2x" : "");

/** Ketma-ket `chegara` ta plitka kelmasa (limit tugadi, kalit yaroqsiz) `otish` bir marta chaqiriladi. */
export function zaxira(otish: () => void, chegara = 3): { xato: () => void; yuklandi: () => void } {
  let n = 0;
  return { xato: () => { if (++n === chegara) otish(); }, yuklandi: () => { if (n < chegara) n = 0; } };
}
