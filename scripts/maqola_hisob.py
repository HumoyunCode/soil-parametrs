"""
Maqola uchun hisob: nuqtalar ro'yxati bo'yicha ekin tavsiyasi, baza usullar bilan solishtirish, sezgirlik, rasmlar.

    python scripts/maqola_hisob.py --nuqtalar docs/maqola/nuqtalar.csv --mavsum 2026 --chiqish results

Dastur modullari (ekin_tavsiya, iqlim_model, soil_service, weather_service) O'ZGARTIRILMAYDI, faqat chaqiriladi.
Mantiq main.py dagi get_recommendation (davr=kuzatuv) bilan bir xil, lekin HTTP ishlatilmaydi.
Hech qanday qiymat to'qilmaydi: ma'lumot yo'q bo'lsa nuqta "ma'lumot yo'q (<sabab>)" deb belgilanadi.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import json
import math
import os
import subprocess
import sys
from datetime import date
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import numpy as np  # noqa: E402

import ekin_tavsiya  # noqa: E402
import iqlim_model  # noqa: E402
import soil_service  # noqa: E402
import weather_service  # noqa: E402

SOXTA_YOQ = "ma'lumot yo'q"
OBHAVO_YOQ = "ob-havo ma'lumotlari yuklanmadi"

EC_QIYMATLAR = (1.0, 2.0, 4.0, 8.0)
GAMMA_QIYMATLAR = (0.2, 0.3, 0.5)
VAZN_KALITLAR = ("ph", "gumus", "tekstura", "ec", "harorat", "sovuqsiz", "suv")
VAZN_KOEF = (0.8, 1.2)
BAZA_USULLAR = ("kos_oddiy", "vazn_yigindi", "libix_sof")
BAZA_NOMI = {
    "kos_oddiy": "Oddiy kosinus",
    "vazn_yigindi": "Vaznli yig'indi",
    "libix_sof": "Sof Libix",
}
MU_USTUNLAR = ("mu_ph", "mu_gumus", "mu_tekstura", "mu_ec", "mu_harorat", "mu_sovuqsiz", "mu_suv",
               "mu_bdod", "mu_azot")
TENG_TOL = 1e-9


# ---------------------------------------------------------------------------
# Yordamchi: Spirmen, baza usullar
# ---------------------------------------------------------------------------

def spirmen(a: List[float], b: List[float]) -> Optional[float]:
    """Spirmen ρ: o'rtacha rank (pandas rank(method='average')) ustida Pirson. Variatsiya 0 yoki n<2 -> None."""
    import pandas as pd

    if len(a) != len(b):
        raise ValueError("ro'yxat uzunliklari teng emas")
    if len(a) < 2:
        return None
    ra = pd.Series(a, dtype=float).rank(method="average").to_numpy()
    rb = pd.Series(b, dtype=float).rank(method="average").to_numpy()
    da, db = ra - ra.mean(), rb - rb.mean()
    maxraj = math.sqrt(float((da * da).sum()) * float((db * db).sum()))
    if maxraj == 0.0:
        return None
    return float((da * db).sum()) / maxraj


def mu_va_vaznlar(n) -> Tuple[List[str], List[float], List[float]]:
    """EkinNatija dan haqiqatda ishlatilgan omillar, mu va normallangan vaznlar (ekinni_ball dagidek qayta tiklanadi)."""
    nomlar = ["ph", "gumus", "tekstura"]
    mu = [n.mu_ph, n.mu_gumus, n.mu_tekstura]
    if n.mu_ec is not None:
        nomlar.append("ec")
        mu.append(n.mu_ec)
    if n.iqlim_ishlatildi:
        nomlar.append("harorat")
        mu.append(n.mu_harorat)
        if n.mu_sovuqsiz is not None:
            nomlar.append("sovuqsiz")
            mu.append(n.mu_sovuqsiz)
        nomlar.append("suv")
        mu.append(n.mu_suv)
        asos = ekin_tavsiya.IQLIM_VAZNLAR
    else:
        asos = ekin_tavsiya.VAZNLAR
    for k, m in (("bdod", n.mu_bdod), ("azot", n.mu_azot)):  # B omillari (faqat Sim_w)
        if m is not None:
            nomlar.append(k)
            mu.append(m)
    yig = sum(asos[k] for k in nomlar)
    w = [asos[k] / yig for k in nomlar]
    return nomlar, mu, w


def _a_soni(nomlar: List[str]) -> int:
    """A omillari soni (B omillari bdod/azot ro'yxat oxirida)."""
    return sum(1 for k in nomlar if k not in ekin_tavsiya.B_OMILLAR)


def baza_usullar(mu: List[float], w: List[float], a_soni: Optional[int] = None) -> Dict[str, float]:
    """3 ta baza usul: oddiy kosinus (vaznsiz, ideal [1..1]), vaznli yig'indi, sof Libix.
    Libix minimumi faqat A omillaridan (mu[:a_soni]; bdod/azot oxirida, platformadagi Λ bilan bir xil). None -> hammasi."""
    teng = [1.0] * len(mu)
    return {
        "kos_oddiy": ekin_tavsiya.vaznli_kosinus(list(mu), teng),
        "vazn_yigindi": float(sum(wi * mi for wi, mi in zip(w, mu))),
        "libix_sof": float(min(mu if a_soni is None else mu[:a_soni])),
    }


def _orinlar(qiymatlar: List[float]) -> List[int]:
    """Kamayish tartibida o'rin (teng qiymatlar bir xil o'rin: 'min' usuli)."""
    import pandas as pd

    return [int(x) for x in pd.Series(qiymatlar, dtype=float).rank(method="min", ascending=False)]


# ---------------------------------------------------------------------------
# Sezgirlik: vaznlarni vaqtincha o'zgartirish
# ---------------------------------------------------------------------------

@contextlib.contextmanager
def vazn_ozgartir(kalit: str, koef: float) -> Iterator[None]:
    """VAZNLAR va IQLIM_VAZNLAR dagi `kalit` vaznini koef ga ko'paytiradi; chiqishda (istisnoda ham) tiklaydi.
    Normallashni ekin_tavsiya o'zi qiladi."""
    asl_v = dict(ekin_tavsiya.VAZNLAR)
    asl_i = dict(ekin_tavsiya.IQLIM_VAZNLAR)
    try:
        if kalit in ekin_tavsiya.VAZNLAR:
            ekin_tavsiya.VAZNLAR[kalit] = asl_v[kalit] * koef
        if kalit in ekin_tavsiya.IQLIM_VAZNLAR:
            ekin_tavsiya.IQLIM_VAZNLAR[kalit] = asl_i[kalit] * koef
        yield
    finally:
        ekin_tavsiya.VAZNLAR.clear()
        ekin_tavsiya.VAZNLAR.update(asl_v)
        ekin_tavsiya.IQLIM_VAZNLAR.clear()
        ekin_tavsiya.IQLIM_VAZNLAR.update(asl_i)


# ---------------------------------------------------------------------------
# Ma'lumot olish (almashtiriladigan funksiyalar)
# ---------------------------------------------------------------------------

def yer_turini_tozala(s: str) -> str:
    """"sug'oriladigan" -> "sugoriladigan" (apostrof variantlari olib tashlanadi)."""
    s = (s or "").strip().lower()
    for ch in ("'", "ʻ", "ʼ", "’", "‘", "`"):
        s = s.replace(ch, "")
    return s


def tuproq_standart(lat: float, lon: float) -> dict:
    return soil_service.get_cached_soil_profile(lat=lat, lon=lon)


def ec_standart(profile: dict) -> Optional[float]:
    return soil_service.ec_from_salinity(profile.get("salinity"))


def iqlim_standart(lat: float, lon: float, yer_turi: str, mavsum: int):
    """Qaytaradi (iqlim_profil, agro). WeatherUnavailable / IqlimYetarliEmas ko'tarilishi mumkin."""
    agro = weather_service.get_agro_year(weather_service._cell(lat, lon), today=date(mavsum, 6, 1))
    return iqlim_model.profil_kuzatuv(agro, yer_turi), agro


# ---------------------------------------------------------------------------
# Bitta nuqta va ko'p nuqta
# ---------------------------------------------------------------------------

def ichida_standart(lon: float, lat: float) -> bool:
    """main.is_inside_uzbekistan (kech import: main faqat kerak bo'lganda yuklanadi)."""
    import main as _main
    return _main.is_inside_uzbekistan(lon, lat)


def nuqta_hisobla(nuqta: dict, mavsum: int,
                  tuproq_olish: Callable = tuproq_standart,
                  ec_olish: Callable = ec_standart,
                  iqlim_olish: Callable = iqlim_standart,
                  ichida_tekshir: Callable = ichida_standart) -> dict:
    """main.get_recommendation (davr=kuzatuv) mantiqi. Natija dict: holat 'ok' yoki "ma'lumot yo'q (<sabab>)"."""
    lat, lon = float(nuqta["lat"]), float(nuqta["lon"])
    yer_turi = yer_turini_tozala(nuqta.get("yer_turi", ""))
    rec: Dict[str, Any] = {
        "id": nuqta["id"], "lat": lat, "lon": lon, "hudud": nuqta.get("hudud", ""),
        "yer_turi": yer_turi, "izoh": nuqta.get("izoh", ""),
        "holat": "ok", "iqlim_davr": None, "iqlim_sabab": None, "ec": None,
        "profil_dict": None, "natijalar": [], "natijalar_list": [], "ogohlantirishlar": [],
        "salinity": None, "_layers": None, "_iqlim": None, "gamma": ekin_tavsiya.GAMMA,
        "tuproq_manba": None,
    }
    if not ichida_tekshir(lon, lat):
        rec["holat"] = f"{SOXTA_YOQ} (O'zbekiston hududidan tashqarida)"
        return rec
    try:
        profile = tuproq_olish(lat, lon)
    except (soil_service.NoSoilDataError, soil_service.SoilGridsUnavailable) as e:
        rec["holat"] = f"{SOXTA_YOQ} ({getattr(e, 'message', None) or str(e)})"
        return rec
    except Exception as e:  # noqa: BLE001  (bitta nuqta butun skriptni to'xtatmasin)
        rec["holat"] = f"{SOXTA_YOQ} (tuproq xatosi: {e})"
        return rec
    rec["tuproq_manba"] = profile.get("source")

    try:
        ec = ec_olish(profile)
    except Exception:  # noqa: BLE001  (EC xatosi: omil tushiriladi)
        ec = None
    try:
        esp = soil_service.esp_from_salinity(profile.get("salinity"))
    except Exception:  # noqa: BLE001  (ESP xatosi: omil tushiriladi)
        esp = None
    iqlim = None
    try:
        iqlim, _agro = iqlim_olish(lat, lon, yer_turi, mavsum)
    except weather_service.WeatherUnavailable as e:
        rec["iqlim_sabab"] = e.message
    except iqlim_model.IqlimYetarliEmas as e:
        rec["iqlim_sabab"] = str(e)
    except Exception as e:  # noqa: BLE001
        rec["iqlim_sabab"] = str(e)

    try:
        res = ekin_tavsiya.tavsiya_ber(profile["layers"], iqlim=iqlim, ec=ec, esp=esp)
    except ValueError as e:
        rec["holat"] = f"{SOXTA_YOQ} (tavsiyani hisoblab bo'lmadi: {e})"
        return rec

    if iqlim is not None and not any(c.get("iqlim_ishlatildi") for c in res["natijalar_list"]):
        rec["iqlim_sabab"] = "ekin mavsumi oylarida ob-havo yo'q: " + ", ".join(
            str(m) for m in iqlim.yetishmaydigan_oylar())
        iqlim = None
        res = ekin_tavsiya.tavsiya_ber(profile["layers"], iqlim=None, ec=ec, esp=esp)

    rec["iqlim_davr"] = iqlim.davr if iqlim is not None else None
    rec["ec"] = ec
    rec["esp"] = esp
    rec["profil_dict"] = res["profil_dict"]
    rec["natijalar"] = res["natijalar"]
    rec["natijalar_list"] = res["natijalar_list"]
    rec["ogohlantirishlar"] = list(res["profil"].ogohlantirishlar) + (iqlim.ogohlantirishlar if iqlim else [])
    rec["salinity"] = profile.get("salinity")
    rec["gamma"] = res["gamma"]
    rec["_layers"] = profile["layers"]
    rec["_iqlim"] = iqlim
    return rec


def sezgirlik_hisobla(rec: dict) -> List[dict]:
    """Bitta (ok) nuqta uchun sezgirlik qatorlari. Asos = rec ning standart natijasi."""
    if rec["holat"] != "ok":
        return []
    asos = rec["natijalar"]
    asos_s = {n.ekin: n.s_final for n in asos}
    asos_top = asos[0].ekin
    nomlar = list(asos_s)
    qatorlar: List[dict] = []

    def qosh(ssenariy: str, parametr: str, qiymat: float, res_natijalar) -> None:
        s = {n.ekin: n.s_final for n in res_natijalar}
        rho = spirmen([asos_s[k] for k in nomlar], [s[k] for k in nomlar])
        yangi = res_natijalar[0].ekin
        qatorlar.append({
            "nuqta": rec["id"], "ssenariy": ssenariy, "parametr": parametr, "qiymat": qiymat,
            "spirmen_rho": rho, "top1_ozgardi": "ha" if yangi != asos_top else "yo'q", "yangi_top1": yangi,
        })

    L, iq, ec0, esp0 = rec["_layers"], rec["_iqlim"], rec["ec"], rec.get("esp")
    for v in EC_QIYMATLAR:
        qosh("EC", "ec_dS_m", v, ekin_tavsiya.tavsiya_ber(L, iqlim=iq, ec=v, esp=esp0)["natijalar"])
    for g in GAMMA_QIYMATLAR:
        qosh("gamma", "gamma", g, ekin_tavsiya.tavsiya_ber(L, gamma=g, iqlim=iq, ec=ec0, esp=esp0)["natijalar"])
    for k in VAZN_KALITLAR:
        for koef in VAZN_KOEF:
            with vazn_ozgartir(k, koef):
                res = ekin_tavsiya.tavsiya_ber(L, iqlim=iq, ec=ec0, esp=esp0)["natijalar"]
            qosh("vazn", k, koef, res)
    return qatorlar


def hammasini_hisobla(nuqtalar: List[dict], mavsum: int, **fn) -> List[dict]:
    """Ko'p nuqta. tuproq_olish / ec_olish / iqlim_olish parametr orqali almashtiriladi."""
    return [nuqta_hisobla(n, mavsum, **fn) for n in nuqtalar]


# ---------------------------------------------------------------------------
# Jadvallar
# ---------------------------------------------------------------------------

def reyting_qatorlari(rec: dict) -> List[dict]:
    if rec["holat"] != "ok":
        return []
    natijalar = rec["natijalar"]
    baza = []
    for n in natijalar:
        nomlar, mu, w = mu_va_vaznlar(n)
        baza.append(baza_usullar(mu, w, _a_soni(nomlar)))
    orin = {u: _orinlar([b[u] for b in baza]) for u in BAZA_USULLAR}
    qatorlar = []
    for i, (n, b) in enumerate(zip(natijalar, baza)):
        q = {
            "nuqta": rec["id"], "ekin": n.ekin, "orin": i + 1, "s_final": n.s_final, "sim": n.sim,
            "libix": n.libix, "k_hard": n.k_hard, "holat": n.status,
            "mu_ph": n.mu_ph, "mu_gumus": n.mu_gumus, "mu_tekstura": n.mu_tekstura, "mu_ec": n.mu_ec,
            "mu_harorat": n.mu_harorat, "mu_sovuqsiz": n.mu_sovuqsiz, "mu_suv": n.mu_suv,
            "mu_bdod": n.mu_bdod, "mu_azot": n.mu_azot,
            "iqlim_ishlatildi": n.iqlim_ishlatildi,
        }
        for u in BAZA_USULLAR:
            q[u] = b[u]
        for u in BAZA_USULLAR:
            q["orin_" + u] = orin[u][i]
        qatorlar.append(q)
    return qatorlar


def nuqta_qatori(rec: dict) -> dict:
    """jadval_nuqtalar.csv qatori."""
    q: Dict[str, Any] = {
        "id": rec["id"], "lat": rec["lat"], "lon": rec["lon"], "hudud": rec["hudud"], "yer_turi": rec["yer_turi"],
        "ph": None, "gumus": None, "tekstura": None, "ec": None,
        "esp": None, "saline_share_pct": None, "bdod": None, "azot": None, "milliy_sinf": None,
        "iqlim_davri": None, "nuqta_holati": rec["holat"], "top1_ekin": None, "top1_holat": None, "teng_soni": None,
    }
    for u in BAZA_USULLAR:
        q["rho_" + u] = None
        q["top1_mos_" + u] = None
    if rec["holat"] != "ok":
        return q
    p = rec["profil_dict"]
    q["ph"], q["gumus"] = p["ph"], p["gumus"]
    q["tekstura"] = f"{p.get('milliy_nom', '')} ({p['usda']})"
    q["ec"] = rec["ec"]
    q["esp"] = rec.get("esp")
    q["saline_share_pct"] = (rec.get("salinity") or {}).get("saline_share_pct")
    q["bdod"], q["azot"], q["milliy_sinf"] = p.get("bdod"), p.get("azot"), p.get("milliy_sinf")
    q["iqlim_davri"] = rec["iqlim_davr"] if rec["iqlim_davr"] else OBHAVO_YOQ
    natijalar = rec["natijalar"]
    top = natijalar[0]
    q["top1_ekin"], q["top1_holat"] = top.ekin, top.status
    s = [n.s_final for n in natijalar]
    q["teng_soni"] = sum(1 for v in s if abs(v - top.s_final) <= TENG_TOL)
    baza = [baza_usullar(mu, w, _a_soni(nom)) for nom, mu, w in map(mu_va_vaznlar, natijalar)]
    for u in BAZA_USULLAR:
        vals = [b[u] for b in baza]
        q["rho_" + u] = spirmen(s, vals)
        q["top1_mos_" + u] = "ha" if vals[0] >= max(vals) - TENG_TOL else "yo'q"
    return q


REYTING_USTUNLAR = (["nuqta", "ekin", "orin", "s_final", "sim", "libix", "k_hard", "holat"] + list(MU_USTUNLAR)
                    + ["iqlim_ishlatildi"] + list(BAZA_USULLAR) + ["orin_" + u for u in BAZA_USULLAR])
NUQTA_USTUNLAR = (["id", "lat", "lon", "hudud", "yer_turi", "ph", "gumus", "tekstura", "ec", "esp",
                   "saline_share_pct", "bdod", "azot", "milliy_sinf", "iqlim_davri",
                   "nuqta_holati", "top1_ekin", "top1_holat", "teng_soni"]
                  + ["rho_" + u for u in BAZA_USULLAR] + ["top1_mos_" + u for u in BAZA_USULLAR])
SEZGIRLIK_USTUNLAR = ["nuqta", "ssenariy", "parametr", "qiymat", "spirmen_rho", "top1_ozgardi", "yangi_top1"]


def _hujayra(v: Any) -> Any:
    if v is None:
        return ""
    if isinstance(v, float):
        return "" if math.isnan(v) else round(v, 6)
    if isinstance(v, bool):
        return "ha" if v else "yo'q"
    return v


def csv_yoz(yol: str, ustunlar: List[str], qatorlar: List[dict]) -> None:
    with open(yol, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(ustunlar)
        for q in qatorlar:
            w.writerow([_hujayra(q.get(u)) for u in ustunlar])


def xom_yoz(papka: str, rec: dict) -> None:
    os.makedirs(papka, exist_ok=True)
    data = {
        "id": rec["id"], "lat": rec["lat"], "lon": rec["lon"], "hudud": rec["hudud"], "yer_turi": rec["yer_turi"],
        "holat": rec["holat"], "profil_dict": rec["profil_dict"], "natijalar_list": rec["natijalar_list"],
        "ec": rec["ec"], "salinity": rec["salinity"], "gamma": rec["gamma"],
        "iqlim_davri": rec["iqlim_davr"],
        "iqlim_izoh": None if rec["iqlim_davr"] else (OBHAVO_YOQ if rec["holat"] == "ok" else None),
        "iqlim_sabab": rec["iqlim_sabab"], "ogohlantirishlar": rec["ogohlantirishlar"],
    }
    with open(os.path.join(papka, f"{rec['id']}.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def git_commit() -> Optional[str]:
    try:
        r = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True,
                           timeout=10)
        return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else None
    except Exception:  # noqa: BLE001
        return None


RUXSAT_MANBALAR = ("isric_raster", "isric_live")


def _ortacha(vals: List[Optional[float]]) -> Optional[float]:
    v = [x for x in vals if x is not None and not (isinstance(x, float) and math.isnan(x))]
    return round(sum(v) / len(v), 4) if v else None


def umumiy_yasash(recs: List[dict], sezgirlik_qatorlari: Optional[List[dict]] = None) -> dict:
    ok = [r for r in recs if r["holat"] == "ok"]
    qatorlar = [nuqta_qatori(r) for r in ok]
    u_blok: Dict[str, Any] = {"nuqtalar": len(ok), "teng_top1_nuqtalar": sum(1 for q in qatorlar if (q["teng_soni"] or 0) > 1)}
    for u in BAZA_USULLAR:
        rholar = [q["rho_" + u] for q in qatorlar]
        valid = [x for x in rholar if x is not None and not (isinstance(x, float) and math.isnan(x))]
        u_blok[f"rho_{u}_ortacha"] = _ortacha(rholar)
        u_blok[f"rho_{u}_min"] = round(min(valid), 4) if valid else None
        u_blok[f"top1_mos_{u}_soni"] = sum(1 for q in qatorlar if q["top1_mos_" + u] == "ha")
    if sezgirlik_qatorlari is not None:
        sez: Dict[str, Any] = {}
        for ss in dict.fromkeys(q["ssenariy"] for q in sezgirlik_qatorlari):
            qs = [q for q in sezgirlik_qatorlari if q["ssenariy"] == ss]
            rl = [q["spirmen_rho"] for q in qs if q["spirmen_rho"] is not None
                  and not (isinstance(q["spirmen_rho"], float) and math.isnan(q["spirmen_rho"]))]
            sez[ss] = {"rho_min": round(min(rl), 4) if rl else None,
                       "top1_ozgardi_soni": sum(1 for q in qs if q["top1_ozgardi"] == "ha"),
                       "qatorlar": len(qs)}
        u_blok["sezgirlik"] = sez
    return u_blok


def meta_yasash(recs: List[dict], mavsum: int, sezgirlik_qatorlari: Optional[List[dict]] = None) -> dict:
    ok_recs = [r for r in recs if r["holat"] == "ok"]
    manbalar: Dict[str, int] = {}
    for r in ok_recs:
        k = r.get("tuproq_manba") or "noma'lum"
        manbalar[k] = manbalar.get(k, 0) + 1
    fayllar = []
    for y in (mavsum - 1, mavsum):
        yol = os.path.join(weather_service.CLIMATE_DIR, weather_service.RECENT_FILENAME_FMT.format(year=y))
        fayllar.append({"fayl": os.path.basename(yol), "mavjud": os.path.exists(yol)})
    return {
        "sana": date.today().isoformat(),
        "mavsum": mavsum,
        "SOIL_BACKEND": soil_service.soil_backend(),
        "GAMMA": ekin_tavsiya.GAMMA,
        "VAZNLAR": dict(ekin_tavsiya.VAZNLAR),
        "IQLIM_VAZNLAR": dict(ekin_tavsiya.IQLIM_VAZNLAR),
        "nuqtalar_soni": len(recs),
        "malumot_yoq_nuqtalar": [{"id": r["id"], "sabab": r["holat"]} for r in recs if r["holat"] != "ok"],
        "obhavosiz_nuqtalar": [{"id": r["id"], "sabab": r["iqlim_sabab"]} for r in recs
                               if r["holat"] == "ok" and not r["iqlim_davr"]],
        "iqlim_fayllari": fayllar,
        "tuproq_manbalari": manbalar,
        "taqiqlangan_manba_nuqtalar": [r["id"] for r in ok_recs if r.get("tuproq_manba") not in RUXSAT_MANBALAR],
        "umumiy": umumiy_yasash(recs, sezgirlik_qatorlari),
        "git_commit": git_commit(),
    }


# ---------------------------------------------------------------------------
# Rasmlar
# ---------------------------------------------------------------------------

def _uzb_halqalar() -> List[List[List[float]]]:
    """O'zbekiston chegarasi (main.py ishlatadigan static/data/uzbekistan.geojson) tashqi halqalari."""
    yol = os.path.join(ROOT, "static", "data", "uzbekistan.geojson")
    if not os.path.exists(yol):
        return []
    with open(yol, "r", encoding="utf-8") as f:
        geom = json.load(f).get("geometry", {})
    c = geom.get("coordinates", [])
    if geom.get("type") == "MultiPolygon":
        return [poly[0] for poly in c if poly]
    return [c[0]] if c else []


def rasmlar_chiz(recs: List[dict], papka: str) -> List[str]:
    """PNG, 300 dpi. matplotlib yo'q bo'lsa ogohlantiradi va [] qaytaradi."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("OGOHLANTIRISH: matplotlib o'rnatilmagan (pip install -r requirements-dev.txt) - rasmlar chizilmadi.",
              file=sys.stderr)
        return []
    os.makedirs(papka, exist_ok=True)
    yozilgan: List[str] = []
    ok = [r for r in recs if r["holat"] == "ok"]

    # a) nuqtalar xaritasi
    fig, ax = plt.subplots(figsize=(7, 5))
    for halqa in _uzb_halqalar():
        ax.plot([p[0] for p in halqa], [p[1] for p in halqa], color="gray", lw=0.8)
    for r in recs:
        ax.scatter(r["lon"], r["lat"], c="tab:blue" if r["holat"] == "ok" else "tab:red", s=25, zorder=3)
        ax.annotate(str(r["id"]), (r["lon"], r["lat"]), textcoords="offset points", xytext=(3, 3), fontsize=8)
    ax.set_xlabel("Uzunlik (lon, °)")
    ax.set_ylabel("Kenglik (lat, °)")
    ax.set_title("Tadqiqot nuqtalari")
    ax.set_aspect("equal", adjustable="datalim")
    yol = os.path.join(papka, "nuqtalar_xaritasi.png")
    fig.savefig(yol, dpi=300, bbox_inches="tight")
    plt.close(fig)
    yozilgan.append(yol)

    if ok:
        # b) heatmap
        ekinlar = [n.ekin for n in ok[0]["natijalar"]]
        data = np.array([[{n.ekin: n.s_final for n in r["natijalar"]}.get(e, np.nan) for e in ekinlar] for r in ok])
        fig, ax = plt.subplots(figsize=(1.0 + 1.1 * len(ekinlar), 1.5 + 0.45 * len(ok)))
        im = ax.imshow(data, vmin=0, vmax=1, cmap="YlGn", aspect="auto")
        ax.set_xticks(range(len(ekinlar)))
        ax.set_xticklabels(ekinlar, rotation=45, ha="right")
        ax.set_yticks(range(len(ok)))
        ax.set_yticklabels([str(r["id"]) for r in ok])
        for i in range(data.shape[0]):
            for j in range(data.shape[1]):
                if not np.isnan(data[i, j]):
                    ax.text(j, i, f"{data[i, j]:.2f}", ha="center", va="center", fontsize=7)
        ax.set_xlabel("Ekin")
        ax.set_ylabel("Nuqta")
        ax.set_title("Moslik indeksi S_final")
        fig.colorbar(im, ax=ax, label="S_final")
        yol = os.path.join(papka, "heatmap_s_final.png")
        fig.savefig(yol, dpi=300, bbox_inches="tight")
        plt.close(fig)
        yozilgan.append(yol)

        # c) radar: Top-1 S_final eng katta va eng kichik nuqtalar
        eng_katta = max(ok, key=lambda r: r["natijalar"][0].s_final)
        eng_kichik = min(ok, key=lambda r: r["natijalar"][0].s_final)
        tanlov = [("Eng yuqori Top-1", eng_katta)] + ([("Eng past Top-1", eng_kichik)] if eng_kichik is not eng_katta else [])
        fig, axes = plt.subplots(1, len(tanlov), subplot_kw={"projection": "polar"},
                                 figsize=(5.5 * len(tanlov), 5), squeeze=False)
        nom_uz = {"ph": "pH", "gumus": "Gumus", "tekstura": "Tekstura", "ec": "Sho'rlanish (EC)",
                  "harorat": "Harorat", "sovuqsiz": "Sovuqsiz davr", "suv": "Suv",
                  "bdod": "Zichlik (bdod)", "azot": "Azot"}
        for ax, (sarlavha, r) in zip(axes[0], tanlov):
            n = r["natijalar"][0]
            nomlar, mu, _ = mu_va_vaznlar(n)
            m = len(nomlar)
            burchak = [2 * math.pi * i / m for i in range(m)]
            ax.plot(burchak + burchak[:1], [1.0] * m + [1.0], color="gray", ls="--", lw=1, label="Ideal (1)")
            ax.plot(burchak + burchak[:1], mu + mu[:1], color="tab:green", lw=2, label=n.ekin)
            ax.fill(burchak + burchak[:1], mu + mu[:1], color="tab:green", alpha=0.25)
            ax.set_xticks(burchak)
            ax.set_xticklabels([nom_uz[k] for k in nomlar], fontsize=8)
            ax.set_ylim(0, 1.05)
            ax.set_title(f"{sarlavha}: nuqta {r['id']}, {n.ekin}\nS_final = {n.s_final:.3f}", fontsize=10)
            ax.legend(loc="lower right", fontsize=7, bbox_to_anchor=(1.2, -0.1))
        yol = os.path.join(papka, "radar_top1.png")
        fig.savefig(yol, dpi=300, bbox_inches="tight")
        plt.close(fig)
        yozilgan.append(yol)
    return yozilgan


# ---------------------------------------------------------------------------
# Kirish / chiqish
# ---------------------------------------------------------------------------

def nuqtalarni_oqi(yol: str) -> List[dict]:
    with open(yol, "r", encoding="utf-8-sig", newline="") as f:
        return [dict(q) for q in csv.DictReader(f)]


def natijalarni_yoz(recs: List[dict], mavsum: int, chiqish: str, rasm: bool = True) -> dict:
    os.makedirs(chiqish, exist_ok=True)
    for r in recs:
        xom_yoz(os.path.join(chiqish, "xom"), r)
    reyting = [q for r in recs for q in reyting_qatorlari(r)]
    sezgirlik = [q for r in recs for q in sezgirlik_hisobla(r)]
    csv_yoz(os.path.join(chiqish, "jadval_reyting.csv"), REYTING_USTUNLAR, reyting)
    csv_yoz(os.path.join(chiqish, "jadval_nuqtalar.csv"), NUQTA_USTUNLAR, [nuqta_qatori(r) for r in recs])
    csv_yoz(os.path.join(chiqish, "jadval_sezgirlik.csv"), SEZGIRLIK_USTUNLAR, sezgirlik)
    meta = meta_yasash(recs, mavsum, sezgirlik)
    rasmlar = rasmlar_chiz(recs, os.path.join(chiqish, "rasm")) if rasm else []
    meta["rasmlar"] = [os.path.basename(x) for x in rasmlar]
    with open(os.path.join(chiqish, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    return meta


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Maqola uchun nuqtalar bo'yicha hisob")
    ap.add_argument("--nuqtalar", default="docs/maqola/nuqtalar.csv")
    ap.add_argument("--mavsum", type=int, required=True, help="mavsum yili Y: (Y-1)-oktyabr ... Y-sentyabr")
    ap.add_argument("--chiqish", default="results")
    a = ap.parse_args(argv)
    nuqtalar = nuqtalarni_oqi(a.nuqtalar)
    recs = hammasini_hisobla(nuqtalar, a.mavsum)
    meta = natijalarni_yoz(recs, a.mavsum, a.chiqish)
    ok = [r for r in recs if r["holat"] == "ok"]
    iq = sum(1 for r in ok if r["iqlim_davr"])
    print(f"Nuqtalar: {len(recs)}, hisoblandi: {len(ok)}, ma'lumot yo'q: {len(recs) - len(ok)}, "
          f"iqlim bilan: {iq}, ob-havosiz: {len(ok) - iq}")
    for r in recs:
        if r["holat"] != "ok":
            print(f"  nuqta {r['id']}: {r['holat']}")
        elif not r["iqlim_davr"]:
            print(f"  nuqta {r['id']}: {OBHAVO_YOQ} ({r['iqlim_sabab']})")
    um = meta["umumiy"]
    print("rho ortacha: " + ", ".join(f"{u}={um[f'rho_{u}_ortacha']}" for u in BAZA_USULLAR)
          + "; top1 mos: " + ", ".join(f"{u}={um[f'top1_mos_{u}_soni']}/{um['nuqtalar']}" for u in BAZA_USULLAR))
    print(f"Rasmlar: {meta['rasmlar'] or 'yo`q'}; natijalar: {a.chiqish}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
