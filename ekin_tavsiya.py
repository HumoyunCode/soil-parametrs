# -*- coding: utf-8 -*-
"""
ekin_tavsiya.py - Tuproq ma'lumotlari asosida ekin moslik indeksini hisoblash moduli.

Model (PhD tadqiqoti uchun gibrid faziy-kosinus modeli):
    mu_i      = faziy a'zolik funksiyasi, [0, 1]   (i = pH, gumus, tekstura)
    K_hard    = 0, agar mu_pH = 0, aks holda 1
    Sim_w     = sum(w_i * mu_i) / ( sqrt(sum(w_i * mu_i^2)) * sqrt(sum(w_i)) )
    Lambda    = min(mu_i)
    S_final   = K_hard * Sim_w * Lambda^gamma
"""
from __future__ import annotations

import json
import math
import re
import sys
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Tuple, Any

import iqlim_model
from i18n_server import tr, norm_lang, crop_name

# =====================================================================
# 1. SOZLAMALAR (Maqola uchun asoslanadigan parametrlar)
# =====================================================================

# Qaysi chuqurlik oralig'i olinadi (sm). Qatlam qalinligi bo'yicha vaznli o'rtacha.
CHUQURLIK_DAN = 0
CHUQURLIK_GACHA = 30

# Parametr vaznlari (yig'indisi 1). A omillari (ph, gumus, tekstura, ec, iqlim) Libix va K_hard ga kiradi;
# B omillari (bdod, azot) FAQAT vaznli kosinus Sim_w ga kiradi (kichik vazn, Libix/K_hard ga kirmaydi).
B_OMILLAR = ("bdod", "azot")
VAZNLAR = {"ph": 0.27, "gumus": 0.225, "tekstura": 0.225, "ec": 0.18, "bdod": 0.05, "azot": 0.05}

# Iqlim qo'shilganda vaznlar (ekin uchun qo'llanmaydigan omil tushiriladi, qolganlari 1 ga keltiriladi).
# A omillari 0.90 (tuproq 0.54, iqlim 0.36), B omillari 0.10.
IQLIM_VAZNLAR = {"ph": 0.162, "gumus": 0.135, "tekstura": 0.135, "ec": 0.108,
                 "harorat": 0.18, "sovuqsiz": 0.072, "suv": 0.108, "bdod": 0.05, "azot": 0.05}
assert abs(sum(VAZNLAR.values()) - 1.0) < 1e-9
assert abs(sum(IQLIM_VAZNLAR.values()) - 1.0) < 1e-9

# Azot "yetarli" chegarasi, g/kg. Model farazi: platformadagi 'normal' chegarasi (soil_service.interpret_soil_parameters
# ham shu konstantadan foydalanadi); azot o'g'it bilan boshqariladi, shuning uchun faqat kichik vaznli B omili.
AZOT_OPT = 0.9

# Zichlik (bdod, g/sm3) chegaralari: milliy sinf guruhi -> (ideal, chegara).
# Manba: USDA NRCS (2008) Soil Quality Indicators: Bulk Density, 1-jadval.
BDOD_CHEGARA = {"qumli": (1.60, 1.80), "orta": (1.40, 1.65), "gilli": (1.10, 1.47)}
# Haqiqiy bo'lishi mumkin oraliq (undan tashqari -> qiymat yo'q deb olinadi)
BDOD_ORALIQ = (0.3, 2.7)
AZOT_ORALIQ = (0.0, 30.0)

# Libix kuchi
GAMMA = 0.3  # [0.2 ; 0.5]

# Gumus: x_crit = GUMUS_KRIT_NISBAT * x_opt
GUMUS_KRIT_NISBAT = 0.5

# Tekstura bali: optimal sinfdan sinf-masofa -> ball
TEKSTURA_BALL = {0: 1.0, 1: 0.6, 2: 0.2}  # 2 va undan uzoq = 0.2

# pH shu qiymatdan yuqori bo'lsa sho'rlanish xavfi haqida ogohlantirish beriladi
PH_SHORLANISH_OGOHLANTIRISH = 8.2

# Tekstura sinflari (yengildan og'irga). USDA sinfi -> milliy sinf raqami
MILLIY_SINF_NOMI = {
    1: "qum",
    2: "yengil qumloq",
    3: "qumloq",
    4: "yengil qumoq",
    5: "o'rta qumoq",
    6: "og'ir qumoq",
    7: "gil",
}
USDA_MILLIY = {
    "sand": 1,
    "loamy sand": 2,
    "sandy loam": 3,
    "sandy clay loam": 4,
    "loam": 5,
    "silt loam": 5,
    "silt": 5,
    "clay loam": 6,
    "silty clay loam": 6,
    "sandy clay": 7,
    "silty clay": 7,
    "clay": 7,
}

# pH absolyut chegarasi: optimal oraliqdan ±1 (model farazi).
PH_CHEKKA = 1.0

# Ekinlar. pH, gumus, tekstura: o'simlikshunoslik kitobidagi O'zbekiston ekinlari tuproq ehtiyojlari jadvali; EcoCrop faqat iqlim uchun.
#   ph     = (b, c): optimal oraliq; mu_pH = trapesiya(pH, b-PH_CHEKKA, b, c, c+PH_CHEKKA)
#   gumus  = x_opt   (jadvaldagi pastki chegara)
#   tekstura = optimal milliy sinflar to'plami
#   ec     = (t, b): Maas-Hoffman sho'rlanishga chidamlilik, t (dS/m) - bo'sag'a, b (%/dS/m) - qiyalik.
#   esp    = ESP chegarasi (%), qat'iy to'siq (faqat sezgir/yarim chidamli ekinlarda). Manba: FAO 29, 15-jadval.
#            Manba: Ayers & Westcot (1985), FAO 29, 4-jadval; Mosh va Kungaboqar uchun FAO 61 (Tanji & Kielen, 2002), A1.1-jadval.
EKINLAR: Dict[str, dict] = {
    "Kuzgi bug'doy": {"ph": (6.5, 7.5), "gumus": 1.2, "tekstura": {5, 6}, "ec": (6.0, 7.1), "esp": 40},
    "G'o'za (paxta)": {"ph": (6.8, 8.0), "gumus": 1.0, "tekstura": {5}, "ec": (7.7, 5.2)},
    "Makkajo'xori (don)": {"ph": (6.5, 7.5), "gumus": 1.5, "tekstura": {5}, "ec": (1.7, 12), "esp": 15},
    "Mosh (takroriy)": {"ph": (6.5, 7.8), "gumus": 0.8, "tekstura": {4, 5}, "ec": (1.8, 20.7), "esp": 15},
    "Yeryong'oq": {"ph": (6.0, 7.0), "gumus": 1.0, "tekstura": {2, 3, 4}, "ec": (3.2, 29), "esp": 15},
    "Loviya": {"ph": (6.2, 7.2), "gumus": 1.2, "tekstura": {5}, "ec": (1.0, 19), "esp": 15},
    "Soya": {"ph": (6.5, 7.5), "gumus": 1.5, "tekstura": {5}, "ec": (5.0, 20)},
    "Kungaboqar": {"ph": (6.5, 8.0), "gumus": 1.0, "tekstura": {4, 5}, "ec": (4.8, 5.0)},
    "Sabzi": {"ph": (6.0, 7.0), "gumus": 1.2, "tekstura": {3, 4}, "ec": (1.0, 14), "esp": 40},
    "Kartoshka": {"ph": (5.5, 6.5), "gumus": 1.5, "tekstura": {4, 5}, "ec": (1.7, 12)},
}

# =====================================================================
# 2. FAZIY A'ZOLIK FUNKSIYALARI
# =====================================================================


def trapesiya(x: float, a: float, b: float, c: float, d: float) -> float:
    """Ikki tomonlama chegaralangan parametr (pH). a<b<=c<d."""
    if not (a < b <= c < d):
        raise ValueError(f"Trapesiya chegaralari noto'g'ri: a={a}, b={b}, c={c}, d={d}")
    if x < a or x > d:
        return 0.0
    if x < b:
        return (x - a) / (b - a)
    if x <= c:
        return 1.0
    return (d - x) / (d - c)


def osuvchi(x: float, x_krit: float, x_opt: float) -> float:
    """O'suvchi parametr (gumus). x<=x_krit -> 0, x>=x_opt -> 1."""
    if not x_krit < x_opt:
        raise ValueError(f"x_krit < x_opt bo'lishi kerak: {x_krit}, {x_opt}")
    if x <= x_krit:
        return 0.0
    if x >= x_opt:
        return 1.0
    return (x - x_krit) / (x_opt - x_krit)


def mu_bdod(bdod: float, milliy_sinf: int) -> float:
    """Zichlik (g/sm3) omili. Sinf 1-3: ideal 1.60/chegara 1.80; 4-6: 1.40/1.65; 7: 1.10/1.47.
    bdod<=ideal -> 1; bdod>=chegara -> 0; oraliqda chiziqli. Manba: USDA NRCS (2008) Bulk Density, 1-jadval."""
    if milliy_sinf in (1, 2, 3):
        ideal, chegara = BDOD_CHEGARA["qumli"]
    elif milliy_sinf in (4, 5, 6):
        ideal, chegara = BDOD_CHEGARA["orta"]
    elif milliy_sinf == 7:
        ideal, chegara = BDOD_CHEGARA["gilli"]
    else:
        raise ValueError(f"milliy_sinf 1-7 bo'lishi kerak: {milliy_sinf}")
    if bdod <= ideal:
        return 1.0
    if bdod >= chegara:
        return 0.0
    return (chegara - bdod) / (chegara - ideal)


def mu_azot(n: float) -> float:
    """Azot (g/kg) omili: osuvchi(n, 0.5 * AZOT_OPT, AZOT_OPT). Model farazi (AZOT_OPT izohiga qarang)."""
    return osuvchi(n, 0.5 * AZOT_OPT, AZOT_OPT)


def mu_ec(ec: float, t: float, b: float) -> float:
    """Maas-Hoffman: EC<=t -> 1; t<EC<EC0 -> 1 - b*(EC-t)/100; EC>=EC0 (=t+100/b) -> 0. [0,1] ga qisiladi."""
    if ec <= t:
        return 1.0
    if ec >= t + 100.0 / b:      # aniq EC0: suzuvchi nuqta xatosi K_hard ni qoldirmasin
        return 0.0
    return max(0.0, min(1.0, 1.0 - b * (ec - t) / 100.0))


def vaznli_kosinus(mu: List[float], w: List[float]) -> float:
    """
    Vaznli kosinus o'xshashlik, ideal vektor R* = [1,...,1]:
        sum(w*mu*1) / ( sqrt(sum(w*mu^2)) * sqrt(sum(w*1^2)) )
    """
    if len(mu) != len(w):
        raise ValueError("mu va w uzunliklari teng emas")
    surat = sum(wi * mi for wi, mi in zip(w, mu))
    maxraj = math.sqrt(sum(wi * mi * mi for wi, mi in zip(w, mu))) * math.sqrt(sum(w))
    if maxraj == 0.0:
        return 0.0
    return min(1.0, surat / maxraj)  # suzuvchi nuqta xatosini kesish


# =====================================================================
# 3. TEKSTURA: USDA uchburchagi -> milliy sinf
# =====================================================================


def usda_sinf(qum: float, chang: float, gil: float) -> str:
    """USDA tekstura uchburchagi bo'yicha sinf (sand, silt, clay - %)."""
    sand, silt, clay = qum, chang, gil
    if silt + 1.5 * clay < 15:
        return "sand"
    if silt + 1.5 * clay >= 15 and silt + 2 * clay < 30:
        return "loamy sand"
    if (7 <= clay < 20 and sand > 52 and silt + 2 * clay >= 30) or (
        clay < 7 and silt < 50 and silt + 2 * clay >= 30
    ):
        return "sandy loam"
    if 7 <= clay < 27 and 28 <= silt < 50 and sand <= 52:
        return "loam"
    if (silt >= 50 and 12 <= clay < 27) or (50 <= silt < 80 and clay < 12):
        return "silt loam"
    if silt >= 80 and clay < 12:
        return "silt"
    if 20 <= clay < 35 and silt < 28 and sand > 45:
        return "sandy clay loam"
    if 27 <= clay < 40 and 20 < sand <= 45:
        return "clay loam"
    if 27 <= clay < 40 and sand <= 20:
        return "silty clay loam"
    if clay >= 35 and sand > 45:
        return "sandy clay"
    if clay >= 40 and silt >= 40:
        return "silty clay"
    if clay >= 40 and sand <= 45 and silt < 40:
        return "clay"
    raise ValueError(f"Tekstura sinfi aniqlanmadi: sand={sand}, silt={silt}, clay={clay}")


def tekstura_bali(sinf_raqami: int, optimal: set) -> float:
    masofa = min(abs(sinf_raqami - o) for o in optimal)
    return TEKSTURA_BALL.get(masofa, min(TEKSTURA_BALL.values()))


# =====================================================================
# 4. KIRISH MA'LUMOTLARINI O'QISH VA QATLAMLARNI BIRLASHTIRISH
# =====================================================================

_ALIAS = {
    "ph": ("phh2o", "ph", "pH"),
    "gumus": ("gumus", "humus"),
    "soc": ("soc",),
    "clay": ("clay", "gil", "loy"),
    "sand": ("sand", "qum"),
    "silt": ("silt", "chang"),
    "bdod": ("bdod",),
    "azot": ("nitrogen", "azot"),
}


def _chuqurlik(kalit) -> Tuple[float, float]:
    sonlar = re.findall(r"\d+(?:[.,]\d+)?", str(kalit))
    if len(sonlar) != 2:
        raise ValueError(f"Chuqurlik kaliti tushunarsiz: {kalit!r} (masalan '0-5 cm' yoki '0-5cm')")
    a, b = (float(s.replace(",", ".")) for s in sonlar)
    if not a < b:
        raise ValueError(f"Chuqurlik noto'g'ri: {kalit!r}")
    return a, b


def _qiymat(qatlam: dict, nom: str) -> Optional[float]:
    """Qatlamdan qiymatni ajratib oladi (oddiy son yoki dict {'value': ...} bo'lsa ham qabul qiladi)."""
    for k in _ALIAS[nom]:
        if k in qatlam and qatlam[k] is not None:
            val = qatlam[k]
            if isinstance(val, dict) and "value" in val:
                val = val["value"]
            try:
                v = float(val)
                if math.isnan(v):
                    return None
                return v
            except (ValueError, TypeError):
                continue
    return None


def _qatlamlar(tuproq) -> List[Tuple[float, float, dict]]:
    """dict {'0-5 cm': {...}} yoki list [{'depth': '0-5 cm', ...}] qabul qiladi."""
    chiqish = []
    if isinstance(tuproq, dict):
        for k, v in tuproq.items():
            a, b = _chuqurlik(k)
            chiqish.append((a, b, v))
    else:
        for v in tuproq:
            kalit = v.get("depth", v.get("chuqurlik"))
            a, b = _chuqurlik(kalit)
            chiqish.append((a, b, v))
    chiqish.sort(key=lambda t: t[0])
    return chiqish


def _b_qiymat(qatlam: dict, nom: str) -> Optional[float]:
    """B omili (bdod/azot) qiymati: yo'q, NaN, cheksiz yoki real oraliqdan tashqari -> None."""
    v = _qiymat(qatlam, nom)
    if v is None or not math.isfinite(v):
        return None
    lo, hi = BDOD_ORALIQ if nom == "bdod" else AZOT_ORALIQ
    return v if lo <= v <= hi else None


@dataclass
class Profil:
    ph: float
    gumus: float
    gil: float
    qum: float
    chang: float
    usda: str
    milliy_sinf: int
    ogohlantirishlar: List[str] = field(default_factory=list)
    ph_qatlamlar: Dict[str, float] = field(default_factory=dict)
    bdod: Optional[float] = None   # g/sm3, 0-30 sm vaznli o'rtacha (yo'q bo'lsa None)
    azot: Optional[float] = None   # g/kg, 0-30 sm vaznli o'rtacha (yo'q bo'lsa None)

    def to_dict(self, lang: str = "uz") -> Dict[str, Any]:
        return {
            "ph": round(self.ph, 2),
            "gumus": round(self.gumus, 2),
            "gil": round(self.gil, 1),
            "qum": round(self.qum, 1),
            "chang": round(self.chang, 1),
            "usda": self.usda,
            "milliy_sinf": self.milliy_sinf,
            "milliy_nom": (MILLIY_SINF_NOMI.get(self.milliy_sinf, "") if norm_lang(lang) == "uz"
                           else tr(f"tex_{self.milliy_sinf}", lang) if self.milliy_sinf in MILLIY_SINF_NOMI else ""),
            "ogohlantirishlar": self.ogohlantirishlar,
            "ph_qatlamlar": self.ph_qatlamlar,
            "bdod": None if self.bdod is None else round(self.bdod, 3),
            "azot": None if self.azot is None else round(self.azot, 3),
        }


def profil_tayyorla(tuproq, dan: float = CHUQURLIK_DAN, gacha: float = CHUQURLIK_GACHA,
                    lang: str = "uz") -> Profil:
    qatlamlar = [q for q in _qatlamlar(tuproq) if q[0] >= dan and q[1] <= gacha]
    if not qatlamlar:
        raise ValueError(f"{dan}-{gacha} sm oralig'ida qatlam topilmadi")
    # uzluksiz qoplanganini tekshirish
    joy = dan
    for a, b, _ in qatlamlar:
        if abs(a - joy) > 1e-9:
            raise ValueError(f"Qatlamlar orasida bo'shliq/ustma-ust tushish: {joy} sm dan {a} sm gacha")
        joy = b
    if abs(joy - gacha) > 1e-9:
        raise ValueError(f"Qatlamlar {gacha} sm gacha yetmaydi (oxirgisi {joy} sm)")

    ogoh: List[str] = []
    jami = gacha - dan
    yig = {"ph": 0.0, "gumus": 0.0, "clay": 0.0, "sand": 0.0, "silt": 0.0}
    b_yig = {"bdod": 0.0, "azot": 0.0}
    b_bor = {"bdod": True, "azot": True}  # barcha qatlamda qiymat bo'lsagina o'rtacha olinadi
    for a, b, q in qatlamlar:
        vazn = (b - a) / jami
        belgi = f"{a:g}-{b:g} {tr('sm', lang)}"
        v = {n: _qiymat(q, n) for n in ("ph", "gumus", "soc", "clay", "sand", "silt")}
        if v["gumus"] is None:
            if v["soc"] is None:
                raise ValueError(f"{a:g}-{b:g} sm: gumus ham, soc ham yo'q")
            # SOC (g/kg) -> gumus (%): soc/10 * 1.724 (Van Bemmelen koeffitsiyenti)
            v["gumus"] = v["soc"] / 10.0 * 1.724
            ogoh.append(tr("warn_soc", lang, belgi=belgi))
        belgi = f"{a:g}-{b:g} sm"  # ValueError matnlari o'zbekcha qoladi (main.py tilga qarab almashtiradi)
        for n in ("ph", "clay", "sand", "silt"):
            if v[n] is None:
                raise ValueError(f"{belgi}: '{n}' qiymati yo'q")
        if not 3.0 <= v["ph"] <= 11.0:
            raise ValueError(f"{belgi}: pH={v['ph']} real oraliqdan tashqarida (3-11)")
        if not 0.0 <= v["gumus"] <= 30.0:
            raise ValueError(f"{belgi}: gumus={v['gumus']} % real oraliqdan tashqarida")
        for n in ("clay", "sand", "silt"):
            if not 0.0 <= v[n] <= 100.0:
                raise ValueError(f"{belgi}: {n}={v[n]} 0-100 oralig'idan tashqarida")
        s = v["clay"] + v["sand"] + v["silt"]
        if abs(s - 100.0) > 10.0:
            raise ValueError(f"{belgi}: clay+sand+silt={s:.1f}, 100 ga yaqin emas")
        if abs(s - 100.0) > 2.0:
            ogoh.append(tr("warn_norm", lang, belgi=f"{a:g}-{b:g} {tr('sm', lang)}", s=s))
        for n in yig:
            yig[n] += vazn * v[n]
        for n in b_yig:
            bv = _b_qiymat(q, n)
            if bv is None:
                b_bor[n] = False
            else:
                b_yig[n] += vazn * bv

    # Birlashgan tekstura yig'indisini 100 ga keltirish
    s = yig["clay"] + yig["sand"] + yig["silt"]
    gil, qum, chang = (yig[n] * 100.0 / s for n in ("clay", "sand", "silt"))

    usda = usda_sinf(qum, chang, gil)
    ph_q = {}
    for a, b, q in qatlamlar:
        p = _qiymat(q, "ph")
        if p is not None:
            ph_q[f"{a:g}-{b:g}"] = p
    yuqori = [k for k, p in ph_q.items() if p > PH_SHORLANISH_OGOHLANTIRISH]
    if yuqori:
        ogoh.append(tr("warn_ph_profile", lang, lim=PH_SHORLANISH_OGOHLANTIRISH, layers=", ".join(yuqori)))
    bdod = b_yig["bdod"] if b_bor["bdod"] else None
    azot = b_yig["azot"] if b_bor["azot"] else None
    return Profil(yig["ph"], yig["gumus"], gil, qum, chang, usda, USDA_MILLIY[usda], ogoh, ph_q, bdod, azot)


# =====================================================================
# 5. EKINNI BAHOLASH
# =====================================================================


@dataclass
class EkinNatija:
    ekin: str
    mu_ph: float
    mu_gumus: float
    mu_tekstura: float
    k_hard: int
    sim: float
    libix: float
    s_final: float
    vaznli_ortacha: float  # diagnostika uchun (modelga kirmaydi)
    izoh: str = ""
    status: str = "suitable"  # optimal, moderate, low, rejected
    # Iqlim omillari (iqlim berilmasa None)
    mu_harorat: Optional[float] = None
    mu_sovuqsiz: Optional[float] = None
    mu_suv: Optional[float] = None
    t_mavsum: Optional[float] = None
    p_mavsum: Optional[float] = None
    iqlim_ishlatildi: bool = False
    mu_ec: Optional[float] = None
    esp_chegara: Optional[float] = None
    mu_bdod: Optional[float] = None
    mu_azot: Optional[float] = None
    korsatkichlar: Optional[Dict[str, Any]] = None  # C guruhi: faqat ko'rsatish uchun, ballga ta'sir qilmaydi

    def to_dict(self, lang: str = "uz") -> Dict[str, Any]:
        d = self._to_dict()
        if norm_lang(lang) != "uz":
            d["ekin_nom"] = crop_name(self.ekin, lang)  # ko'rsatish nomi; "ekin" ichki identifikator
        return d

    def _to_dict(self) -> Dict[str, Any]:
        return {
            "ekin": self.ekin,
            "mu_ph": round(self.mu_ph, 3),
            "mu_gumus": round(self.mu_gumus, 3),
            "mu_tekstura": round(self.mu_tekstura, 3),
            "k_hard": self.k_hard,
            "sim": round(self.sim, 3),
            "libix": round(self.libix, 3),
            "s_final": round(self.s_final, 3),
            "percent": round(self.s_final * 100.0, 1),
            "vaznli_ortacha": round(self.vaznli_ortacha, 3),
            "izoh": self.izoh,
            "status": self.status,
            "mu_harorat": None if self.mu_harorat is None else round(self.mu_harorat, 3),
            "mu_sovuqsiz": None if self.mu_sovuqsiz is None else round(self.mu_sovuqsiz, 3),
            "mu_suv": None if self.mu_suv is None else round(self.mu_suv, 3),
            "t_mavsum": None if self.t_mavsum is None else round(self.t_mavsum, 1),
            "p_mavsum": None if self.p_mavsum is None else round(self.p_mavsum, 0),
            "iqlim_ishlatildi": self.iqlim_ishlatildi,
            "mu_ec": None if self.mu_ec is None else round(self.mu_ec, 3),
            "esp_chegara": self.esp_chegara,
            "mu_bdod": None if self.mu_bdod is None else round(self.mu_bdod, 3),
            "mu_azot": None if self.mu_azot is None else round(self.mu_azot, 3),
            "korsatkichlar": self.korsatkichlar,
        }


def _vaznlar(nomlar: Optional[List[str]] = None) -> Tuple[List[str], List[float]]:
    nomlar = nomlar or ["ph", "gumus", "tekstura"]
    yig = sum(VAZNLAR[n] for n in nomlar)
    if yig <= 0:
        raise ValueError("Vaznlar yig'indisi musbat bo'lishi kerak")
    return nomlar, [VAZNLAR[n] / yig for n in nomlar]


def ishlatilgan_vaznlar(iqlim_bor: bool, ec_bor: bool, bdod_bor: bool = False,
                        azot_bor: bool = False) -> Dict[str, float]:
    """Haqiqatda ishlatiladigan vaznlar: yo'q omil (ec, bdod, azot) kalitisiz, yig'indisi 1 ga qayta normallangan.
    bdod_bor/azot_bor chaqiruvchi haqiqiy holatni uzatishi kerak (default False)."""
    asos = IQLIM_VAZNLAR if iqlim_bor else VAZNLAR
    bor = {"ec": ec_bor, "bdod": bdod_bor, "azot": azot_bor}
    v = {k: w for k, w in asos.items() if bor.get(k, True)}
    yig = sum(v.values())
    return {k: round(w / yig, 4) for k, w in v.items()}


def ekinni_ball(p: Profil, nom: str, talab: dict, gamma: float = GAMMA,
                iqlim: Optional["iqlim_model.IqlimProfil"] = None,
                ec: Optional[float] = None, esp: Optional[float] = None, lang: str = "uz") -> EkinNatija:
    ph_b, ph_c = talab["ph"]
    mu_ph = trapesiya(p.ph, ph_b - PH_CHEKKA, ph_b, ph_c, ph_c + PH_CHEKKA)
    x_opt = talab["gumus"]
    mu_g = osuvchi(p.gumus, GUMUS_KRIT_NISBAT * x_opt, x_opt)
    mu_t = tekstura_bali(p.milliy_sinf, talab["tekstura"])

    # Sho'rlanish: EC berilgan va ekinda "ec" bo'lsa; aks holda omil tushiriladi
    mu_e = None
    ec0 = None
    if ec is not None and "ec" in talab:
        t_ec, b_ec = talab["ec"]
        mu_e = mu_ec(ec, t_ec, b_ec)
        ec0 = t_ec + 100.0 / b_ec
    nomlar_t = ["ph", "gumus", "tekstura"] + (["ec"] if mu_e is not None else [])
    mu_t_list = [mu_ph, mu_g, mu_t] + ([mu_e] if mu_e is not None else [])

    # B omillari (faqat Sim_w ga kiradi); qiymat yo'q/NaN -> omil tushiriladi
    mu_b = None
    if p.bdod is not None and math.isfinite(p.bdod):
        mu_b = mu_bdod(p.bdod, p.milliy_sinf)
    mu_n = None
    if p.azot is not None and math.isfinite(p.azot):
        mu_n = mu_azot(p.azot)
    b_nomlar = (["bdod"] if mu_b is not None else []) + (["azot"] if mu_n is not None else [])
    b_mu = ([mu_b] if mu_b is not None else []) + ([mu_n] if mu_n is not None else [])

    iq = iqlim_model.iqlim_mulari(iqlim, nom) if iqlim is not None else None
    if iq is None:
        # iqlim berilmagan YOKI shu ekin mavsumi uchun ob-havo to'liq emas -> faqat tuproq (to'qima iqlim qiymati yo'q)
        nomlar_k = list(nomlar_t)
        mu = list(mu_t_list)
        mu_a = list(mu)  # A omillari (Libix uchun)
        nomlar_k += b_nomlar
        mu += b_mu
        _, w = _vaznlar(nomlar_k)
        k_hard = 0 if min(mu_ph, mu_e if mu_e is not None else 1.0) == 0.0 else 1
    else:
        nomlar_k = nomlar_t + ["harorat"]
        mu = mu_t_list + [iq["harorat"]]
        if iq["sovuqsiz"] is not None:
            nomlar_k.append("sovuqsiz")
            mu.append(iq["sovuqsiz"])
        nomlar_k.append("suv")
        mu.append(iq["suv"])
        mu_a = list(mu)  # A omillari (Libix uchun)
        nomlar_k += b_nomlar
        mu += b_mu
        yig = sum(IQLIM_VAZNLAR[n] for n in nomlar_k)
        w = [IQLIM_VAZNLAR[n] / yig for n in nomlar_k]
        # Qat'iy to'siqlar: pH, issiqlik yoki (sezgir ekinda) sovuqsiz davr 0 bo'lsa ekin rad etiladi
        qat_iy = [mu_ph, iq["harorat"]] + ([mu_e] if mu_e is not None else []) + ([iq["sovuqsiz"]] if iq["sovuqsiz"] is not None else [])
        k_hard = 0 if min(qat_iy) == 0.0 else 1

    # ESP: faqat qat'iy to'siq (mu, Sim, Libix va vaznlarga kirmaydi)
    esp_chegara = talab.get("esp")
    esp_rad = False
    if esp is not None and esp_chegara is not None:
        try:
            esp_rad = math.isfinite(esp) and esp > esp_chegara
        except TypeError:
            esp_rad = False
    if esp_rad:
        k_hard = 0

    sim = vaznli_kosinus(mu, w)
    libix = min(mu_a)  # B omillari Libix ga kirmaydi
    s = k_hard * sim * (libix ** gamma)
    ortacha = sum(wi * mi for wi, mi in zip(w, mu))

    omil_nomi = {k: tr("f_" + k, lang) for k in
                 ("ph", "gumus", "tekstura", "ec", "harorat", "sovuqsiz", "suv", "bdod", "azot")}
    izoh = ""
    if k_hard == 0:
        if mu_ph == 0.0:
            izoh = tr("izoh_ph", lang, ph=p.ph)
        elif mu_e == 0.0:
            izoh = tr("izoh_ec", lang, ec=ec, ec0=ec0)
        elif esp_rad:
            izoh = tr("izoh_esp", lang, esp=esp, lim=esp_chegara)
        elif iq is not None and iq["harorat"] == 0.0:
            izoh = tr("izoh_temp", lang, t=iq["t_mavsum"])
        else:
            izoh = tr("izoh_frost", lang)
        status = "rejected"
    else:
        i = mu_a.index(libix)  # "Cheklovchi omil" faqat A omillaridan
        if libix < 1.0:
            izoh = tr("izoh_limit", lang, omil=omil_nomi[nomlar_k[i]], mu=libix)
        else:
            izoh = tr("izoh_optimal", lang)

        if s >= 0.80:
            status = "optimal"
        elif s >= 0.50:
            status = "moderate"
        else:
            status = "low"

    if iqlim is not None and iq is None:
        izoh += tr("izoh_partial", lang)
    natija = EkinNatija(nom, mu_ph, mu_g, mu_t, k_hard, sim, libix, s, ortacha, izoh, status, mu_ec=mu_e,
                         esp_chegara=esp_chegara, mu_bdod=mu_b, mu_azot=mu_n)
    if iq is not None:
        natija.mu_harorat = iq["harorat"]
        natija.mu_sovuqsiz = iq["sovuqsiz"]
        natija.mu_suv = iq["suv"]
        natija.t_mavsum = iq["t_mavsum"]
        natija.p_mavsum = iq["p_mavsum"]
        natija.iqlim_ishlatildi = True
    if iqlim is not None:
        natija.korsatkichlar = iqlim_model.korsatkichlar(iqlim, nom, lang)
    return natija


def profil_qatlamdan(qatlam: dict, depth_label: str = "Qatlam", lang: str = "uz") -> Profil:
    """Yagona qatlam ma'lumotidan (masalan 0-5cm yoki 30-60cm) Profil obyektini tuzadi."""
    ogoh: List[str] = []
    v = {n: _qiymat(qatlam, n) for n in ("ph", "gumus", "soc", "clay", "sand", "silt")}
    if v["gumus"] is None:
        if v["soc"] is not None:
            v["gumus"] = v["soc"] / 10.0 * 1.724
            ogoh.append(f"{depth_label}: gumus yo'q, soc dan hisoblandi (soc/10*1.724)" if norm_lang(lang) == "uz"
                        else tr("warn_soc", lang, belgi=depth_label))
        else:
            raise ValueError(f"{depth_label}: gumus ham, soc ham yetishmaydi")
    if v["ph"] is None:
        raise ValueError(f"{depth_label}: pH qiymati yetishmaydi")
    for n in ("clay", "sand", "silt"):
        if v[n] is None:
            raise ValueError(f"{depth_label}: '{n}' qiymati yetishmaydi")

    if not 3.0 <= v["ph"] <= 11.0:
        raise ValueError(f"{depth_label}: pH={v['ph']} real oraliqdan tashqarida (3-11)")
    if not 0.0 <= v["gumus"] <= 30.0:
        raise ValueError(f"{depth_label}: gumus={v['gumus']} % real oraliqdan tashqarida")
    for n in ("clay", "sand", "silt"):
        if not 0.0 <= v[n] <= 100.0:
            raise ValueError(f"{depth_label}: {n}={v[n]} 0-100 oralig'idan tashqarida")

    s = v["clay"] + v["sand"] + v["silt"]
    if s <= 0 or abs(s - 100.0) > 10.0:
        raise ValueError(f"{depth_label}: clay+sand+silt={s:.1f}, 100 ga yaqin emas")
    if abs(s - 100.0) > 2.0:
        ogoh.append(f"{depth_label}: clay+sand+silt={s:.1f} (100 ga normallashtirildi)" if norm_lang(lang) == "uz"
                    else tr("warn_norm", lang, belgi=depth_label, s=s))

    gil, qum, chang = (v[n] * 100.0 / s for n in ("clay", "sand", "silt"))

    usda = usda_sinf(qum, chang, gil)
    milliy_sinf = USDA_MILLIY[usda]

    if v["ph"] > PH_SHORLANISH_OGOHLANTIRISH:
        ogoh.append(
            f"pH ({v['ph']:.2f}) > {PH_SHORLANISH_OGOHLANTIRISH} ({depth_label}). "
            "Ushbu qatlamda ishqoriy sho'rlanish xavfi mavjud!" if norm_lang(lang) == "uz"
            else tr("warn_ph_layer", lang, ph=v["ph"], lim=PH_SHORLANISH_OGOHLANTIRISH, belgi=depth_label)
        )
    return Profil(
        ph=v["ph"],
        gumus=v["gumus"],
        gil=gil,
        qum=qum,
        chang=chang,
        usda=usda,
        milliy_sinf=milliy_sinf,
        ogohlantirishlar=ogoh,
        ph_qatlamlar={depth_label: v["ph"]},
        bdod=_b_qiymat(qatlam, "bdod"),
        azot=_b_qiymat(qatlam, "azot"),
    )


def tavsiya_qatlam(qatlam: dict, depth_label: str = "Qatlam", gamma: float = GAMMA,
                   iqlim: Optional["iqlim_model.IqlimProfil"] = None,
                   ec: Optional[float] = None, esp: Optional[float] = None, lang: str = "uz") -> dict:
    """Alohida bitta chuqurlik qatlami uchun ekinlar mosligini hisoblaydi."""
    p = profil_qatlamdan(qatlam, depth_label, lang)
    ec_yaroqsiz = False
    if ec is not None:
        try:
            ec = float(ec)
        except (TypeError, ValueError):
            ec = float("nan")
        if math.isnan(ec) or math.isinf(ec) or ec < 0:
            ec, ec_yaroqsiz = None, True
    if ec is None:
        p.ogohlantirishlar.append(
            tr("warn_ec_invalid_layer" if ec_yaroqsiz else "warn_ec_missing_layer", lang)
            if norm_lang(lang) != "uz" else
            ("EC qiymati yaroqsiz (bu qatlamda modelga kirmagan)" if ec_yaroqsiz
             else "EC ma'lumoti yo'q (bu qatlamda modelga kirmagan)"))
    natijalar = [ekinni_ball(p, nom, t, gamma, iqlim, ec, esp, lang) for nom, t in EKINLAR.items()]
    natijalar.sort(key=lambda r: (r.s_final, r.libix, r.sim, r.vaznli_ortacha), reverse=True)
    return {
        "profil": p,
        "natijalar": natijalar,
        "gamma": gamma,
        "profil_dict": p.to_dict(lang),
        "natijalar_list": [r.to_dict(lang) for r in natijalar],
    }


def tavsiya_ber(tuproq, gamma: float = GAMMA, iqlim: Optional["iqlim_model.IqlimProfil"] = None,
                ec: Optional[float] = None, esp: Optional[float] = None, lang: str = "uz") -> dict:
    """Asosiy funksiya. tuproq - dasturdan olingan ma'lumot (dict yoki list).
    iqlim berilsa (iqlim_model.profil_yasash), harorat/sovuqsiz/suv omillari ham hisobga olinadi."""
    if not 0.0 <= gamma <= 1.0:
        raise ValueError("gamma [0, 1] oralig'ida bo'lishi kerak")
    ec_yaroqsiz = False
    if ec is not None:
        try:
            ec = float(ec)
        except (TypeError, ValueError):
            ec = float("nan")
        if math.isnan(ec) or math.isinf(ec) or ec < 0:
            ec, ec_yaroqsiz = None, True   # yaroqsiz EC: omil tushiriladi, istisno yo'q
    p = profil_tayyorla(tuproq, lang=lang)
    if ec is None:
        p.ogohlantirishlar.append(tr("warn_ec_invalid" if ec_yaroqsiz else "warn_ec_missing", lang))
    natijalar = [ekinni_ball(p, nom, t, gamma, iqlim, ec, esp, lang) for nom, t in EKINLAR.items()]
    natijalar.sort(key=lambda r: (r.s_final, r.libix, r.sim, r.vaznli_ortacha), reverse=True)
    return {
        "profil": p,
        "natijalar": natijalar,
        "gamma": gamma,
        # JSON API va frontend uchun qulay qism
        "profil_dict": p.to_dict(lang),
        "natijalar_list": [r.to_dict(lang) for r in natijalar],
    }


def natijani_chiqar(res: dict) -> None:
    p: Profil = res["profil"]
    print(f"\nTuproq profili ({CHUQURLIK_DAN}-{CHUQURLIK_GACHA} sm, qalinlik bo'yicha vaznli o'rtacha)")
    print(f"  pH = {p.ph:.2f} | gumus = {p.gumus:.2f} % | gil = {p.gil:.1f} % | "
          f"qum = {p.qum:.1f} % | chang = {p.chang:.1f} %")
    print(f"  Tekstura: {p.usda} -> {MILLIY_SINF_NOMI[p.milliy_sinf]} ({p.milliy_sinf}-sinf)")
    print(f"  gamma = {res['gamma']}, vaznlar = {VAZNLAR}\n")
    bosh = f"{'No':>2}  {'Ekin':<20} {'mu_pH':>6} {'mu_gum':>7} {'mu_tek':>7} {'K':>2} " \
           f"{'Sim':>6} {'Lambda':>7} {'S_final':>8}  Izoh"
    print(bosh)
    print("-" * len(bosh) + "-" * 30)
    for i, r in enumerate(res["natijalar"], 1):
        print(f"{i:>2}  {r.ekin:<20} {r.mu_ph:>6.2f} {r.mu_gumus:>7.2f} {r.mu_tekstura:>7.2f} "
              f"{r.k_hard:>2} {r.sim:>6.3f} {r.libix:>7.3f} {r.s_final:>8.3f}  {r.izoh}")
    if p.ogohlantirishlar:
        print("\nOgohlantirishlar:")
        for o in p.ogohlantirishlar:
            print("  -", o)
    print("\nEslatma: tavsiya pH, gumus, tekstura va (berilsa) EC bo'yicha. EC: HWSD v2.0 taxminiy, ~1 km. "
          "NPK va (iqlim berilmasa) iqlim hisobga olinmagan.")


# =====================================================================
# 6. O'Z-O'ZINI TEKSHIRISH
# =====================================================================

DEMO = {
    "0-5 cm":    {"phh2o": 8.0, "gumus": 1.4, "clay": 22, "sand": 30, "silt": 48},
    "5-15 cm":   {"phh2o": 8.1, "gumus": 1.2, "clay": 23, "sand": 29, "silt": 48},
    "15-30 cm":  {"phh2o": 8.1, "gumus": 0.9, "clay": 24, "sand": 28, "silt": 48},
    "30-60 cm":  {"phh2o": 8.3, "gumus": 0.6, "clay": 25, "sand": 27, "silt": 48},
    "60-100 cm": {"phh2o": 8.4, "gumus": 0.4, "clay": 26, "sand": 26, "silt": 48},
}


def _yaqin(a, b, tol=1e-9):
    return abs(a - b) <= tol


def sinov() -> None:
    import random

    # 1. Trapesiya
    assert _yaqin(trapesiya(5.8, 5.8, 6.8, 8.0, 9.0), 0.0)
    assert _yaqin(trapesiya(6.3, 5.8, 6.8, 8.0, 9.0), 0.5)
    assert _yaqin(trapesiya(7.0, 5.8, 6.8, 8.0, 9.0), 1.0)
    assert _yaqin(trapesiya(8.5, 5.8, 6.8, 8.0, 9.0), 0.5)
    assert _yaqin(trapesiya(9.1, 5.8, 6.8, 8.0, 9.0), 0.0)
    # 2. O'suvchi
    assert _yaqin(osuvchi(0.5, 0.5, 1.0), 0.0)
    assert _yaqin(osuvchi(0.75, 0.5, 1.0), 0.5)
    assert _yaqin(osuvchi(2.0, 0.5, 1.0), 1.0)
    # 3. Kosinus: qo'lda hisoblangan misollar
    assert _yaqin(vaznli_kosinus([0.2, 0.2, 0.2], [1/3] * 3), 1.0)
    assert _yaqin(vaznli_kosinus([1, 1, 0.2], [1/3] * 3), 2.2 / 3 / math.sqrt(2.04 / 3), 1e-12)
    assert vaznli_kosinus([0, 0, 0], [0.4, 0.3, 0.3]) == 0.0
    # 4. Kosinus har doim [0,1] ichida (tasodifiy tekshiruv)
    rnd = random.Random(1)
    for _ in range(20000):
        mu = [rnd.random() for _ in range(3)]
        w = [rnd.random() + 1e-6 for _ in range(3)]
        s = sum(w)
        w = [x / s for x in w]
        v = vaznli_kosinus(mu, w)
        assert 0.0 <= v <= 1.0
    # 5. USDA uchburchagi: butun to'r bo'yicha sinf aniqlanishi
    for qum in range(0, 101):
        for gil in range(0, 101 - qum):
            usda_sinf(qum, 100 - qum - gil, gil)
    assert usda_sinf(90, 5, 5) == "sand"
    assert usda_sinf(40, 40, 20) == "loam"
    assert usda_sinf(20, 65, 15) == "silt loam"
    assert usda_sinf(33, 34, 33) == "clay loam"
    assert usda_sinf(20, 20, 60) == "clay"
    assert usda_sinf(65, 25, 10) == "sandy loam"
    for sinf in USDA_MILLIY:  # xarita to'liqligi
        assert sinf in USDA_MILLIY
    # 6. Qatlamlarni birlashtirish: (7*5 + 8*10 + 8*15) / 30
    t = {
        "0-5 cm": {"phh2o": 7, "gumus": 1, "clay": 20, "sand": 40, "silt": 40},
        "5-15 cm": {"phh2o": 8, "gumus": 1, "clay": 20, "sand": 40, "silt": 40},
        "15-30 cm": {"phh2o": 8, "gumus": 1, "clay": 20, "sand": 40, "silt": 40},
    }
    p = profil_tayyorla(t)
    assert _yaqin(p.ph, (7 * 5 + 8 * 10 + 8 * 15) / 30, 1e-12)
    assert p.usda == "loam" and p.milliy_sinf == 5
    # 7. Qo'lda hisob: g'o'za, pH 8.5, gumus 0.75, silt loam
    t = {
        "0-5 cm": {"phh2o": 8.5, "gumus": 0.75, "clay": 15, "sand": 20, "silt": 65},
        "5-15 cm": {"phh2o": 8.5, "gumus": 0.75, "clay": 15, "sand": 20, "silt": 65},
        "15-30 cm": {"phh2o": 8.5, "gumus": 0.75, "clay": 15, "sand": 20, "silt": 65},
    }
    res = tavsiya_ber(t)
    g = next(r for r in res["natijalar"] if r.ekin.startswith("G'o'za"))
    mu = [0.5, 0.5, 1.0]
    w = [0.4, 0.3, 0.3]
    kutilgan = (sum(a * b for a, b in zip(w, mu)) / math.sqrt(sum(a * b * b for a, b in zip(w, mu)))) * 0.5 ** 0.3
    assert _yaqin(g.s_final, kutilgan, 1e-12), (g.s_final, kutilgan)
    # 8. Qat'iy to'siq: bug'doy pH 8.6 -> rad
    t2 = {k: dict(v, phh2o=8.6) for k, v in t.items()}
    b = next(r for r in tavsiya_ber(t2)["natijalar"] if r.ekin.startswith("Kuzgi"))
    assert b.k_hard == 0 and b.s_final == 0.0
    # 9. Hamma natijalar [0,1] va saralangan
    r = tavsiya_ber(DEMO)["natijalar"]
    assert all(0.0 <= x.s_final <= 1.0 for x in r)
    assert all(r[i].s_final >= r[i + 1].s_final for i in range(len(r) - 1))
    # 10. Xato kirishlar to'g'ri rad etiladi
    for yomon in (
        {"0-5 cm": {"phh2o": 7, "gumus": 1, "clay": 20, "sand": 40, "silt": 40}},  # 30 smgacha yetmaydi
        {"0-5 cm": {"phh2o": 15, "gumus": 1, "clay": 20, "sand": 40, "silt": 40},
         "5-15 cm": t["5-15 cm"], "15-30 cm": t["15-30 cm"]},  # pH=15
        {"0-5 cm": {"phh2o": 7, "gumus": 1, "clay": 50, "sand": 40, "silt": 40},
         "5-15 cm": t["5-15 cm"], "15-30 cm": t["15-30 cm"]},  # yig'indi 130
    ):
        try:
            tavsiya_ber(yomon)
        except ValueError:
            pass
        else:
            raise AssertionError("Xato kirish rad etilmadi")
    print("Barcha sinovlar muvaffaqiyatli o'tdi.")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        sinov()
    elif len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8") as f:
            natijani_chiqar(tavsiya_ber(json.load(f)))
    else:
        natijani_chiqar(tavsiya_ber(DEMO))
