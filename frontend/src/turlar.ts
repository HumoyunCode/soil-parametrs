/** Server javoblari (main.py, laboratoriya.py, gibrid_v2_tavsiya.py). Yo'q qiymat doim null. */
export type Nuqta = [number, number];              // [kenglik, uzunlik]
export type Sinf = "S1" | "S2" | "S3" | "N";
export type Omil = "ph" | "ec" | "esp" | "harorat" | "sovuqsiz" | "karbonat" | "gips";
export type Manba = "ochiq" | "lab" | "excel";

export interface Ekin {
  ekin: string;
  ekin_nom: string;
  takroriy: boolean;
  S: number | null;
  sinf: Sinf | null;
  sabab: string | null;
  min_omil: Omil | null;
  yoq_omillar: string[];
  parametr_yoq: string[];
  toliq_emas: boolean;
  /** karbonat va gips faqat laboratoriya modelida (v3) bor. */
  mu: Partial<Record<Omil, number | null>>;
  unumdorlik?: { S: number; sinf: Sinf } | null;
  t_mavsum: number | null;
  yaxshilash: string[];
  ogoh: string[];
  oraliq?: { S: [number, number]; sinf: [Sinf, Sinf] } | null;
}

export interface Kirish {
  ph: number | null;
  ec: number | null;
  ec_turi: string;
  ece_oraliq: [number, number] | null;
  esp: number | null;
  gumus: number | null;
  karbonat: number | null;
  gips: number | null;
  tekstura_nom: string | null;
}

/** Dala suv yoki tik yonbag'irga tushganmi. holat null: ma'lumot yo'q. */
export interface YerJavob {
  holat: "suv" | "tog" | "qisman" | "yaroqli" | null;
  xabar: string | null;
}

export interface LabJavob {
  kirish: Kirish;
  iqlim: { used: boolean; davr: string | null };
  ekinlar: Ekin[];
  eslatmalar: string[];
  lat?: number | null;
  lon?: number | null;
}

export interface ExcelQator extends LabJavob {
  nom: string | null;
  qator: number;
  xato: string[];
}

export interface OchiqJavob {
  iqlim: { used: boolean; message: string; info: { davr: string; sovuqsiz_kun: number | null } | null };
  profile: { ph: number | null };
  salinity: { ec_0_30?: number | null; esp_0_30?: number | null; manba?: string } | null;
  gibrid: { ekinlar?: Ekin[] };
  warnings: string[];
}

export interface KosinusJavob { crop_suitability: { ekin: string; percent: number | null }[] }

export interface Sozlama {
  chegaralar: Record<string, [number, number]>;
  ec_turlari: Record<string, { koef: [number, number] | null }>;
}

/** Ikkala manba uchun bir xil natija: sahifa faqat shuni chizadi. */
export interface Natija {
  manba: Manba;
  ekinlar: Ekin[];
  eslatmalar: string[];
  davr: string | null;
  sovuqsizKun: number | null;
  ph: number | null;
  ece: [number, number] | null;
  esp: number | null;
  gumus: number | null;
  karbonat: number | null;
  gips: number | null;
  teksturaNomi: string | null;
  tuproqManba: string;
  ecManba: string;
  joy: Nuqta | null;
}
