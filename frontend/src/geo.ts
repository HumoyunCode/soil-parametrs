import type { Nuqta } from "./turlar.ts";

const YER_R = 6371008.8;   // Yerning o'rtacha radiusi, m

/** Burchaklarni metrga o'tkazadi (kichik maydon uchun mahalliy tekislik). */
function metrga(n: Nuqta[]): Nuqta[] {
  const r = Math.PI / 180, lat0 = n.reduce((s, p) => s + p[0], 0) / n.length, lon0 = n[0][1];
  return n.map((p) => [(p[1] - lon0) * r * YER_R * Math.cos(lat0 * r), (p[0] - lat0) * r * YER_R]);
}

export function maydonGa(n: Nuqta[]): number {
  if (n.length < 3) return 0;
  const m = metrga(n);
  let s = 0;
  m.forEach((p, i) => { const q = m[(i + 1) % m.length]; s += p[0] * q[1] - q[0] * p[1]; });
  return Math.abs(s) / 2 / 10000;
}

/** Shakl markazi (og'irlik markazi). Yuzasi 0 bo'lsa burchaklar o'rtachasi. */
export function markaz(n: Nuqta[]): Nuqta {
  const [lat0, lon0] = n[0];
  let s = 0, a = 0, b = 0;
  n.forEach((p, i) => {
    const q = n[(i + 1) % n.length];
    const x1 = p[1] - lon0, y1 = p[0] - lat0, x2 = q[1] - lon0, y2 = q[0] - lat0, k = x1 * y2 - x2 * y1;
    s += k; a += (y1 + y2) * k; b += (x1 + x2) * k;
  });
  if (Math.abs(s) < 1e-14) {
    return [n.reduce((t, p) => t + p[0], 0) / n.length, n.reduce((t, p) => t + p[1], 0) / n.length];
  }
  return [lat0 + a / (3 * s), lon0 + b / (3 * s)];
}

/** Dala chegarasi o'zini kesib o'tadimi (burchaklar noto'g'ri tartibda bosilgan). */
export function kesishadi(n: Nuqta[]): boolean {
  const yon = (a: Nuqta, b: Nuqta, c: Nuqta) => Math.sign((b[1] - a[1]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[1] - a[1]));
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

/** 1 m² dan kichik shakl dala emas (bir chiziqdagi nuqtalar yuzasi yaxlitlash xatosi bilan 0 dan sal katta chiqadi). */
export const dalaTayyor = (n: Nuqta[]): boolean => n.length > 2 && !kesishadi(n) && maydonGa(n) > 1e-4;
