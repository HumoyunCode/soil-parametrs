"""
Ommaviy hisob: CSV dagi nuqtalar uchun tuproq + EC + iqlim (kuzatilgan yil), yangi model omillarining
mu qiymatlari va eski portal modeli (kosinus) ballari.

    python scripts/ommaviy_hisob.py --kirish validatsiya/nuqtalar_fargona.csv --chiqish validatsiya/natija [--limit N] [--qayta]

Skript yakuniy S ni HISOBLAMAYDI: faqat kirish ma'lumotlari va mu qiymatlarini yozadi (kalibrlash T06 da).
Dastur modullari faqat import qilinadi, o'zgartirilmaydi. Ma'lumot yo'q bo'lsa qiymat None (CSV da bo'sh katak).
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import subprocess
import sys
from collections import Counter
from datetime import date
from typing import Any, Callable, Dict, List, Optional

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import ekin_parametrlari  # noqa: E402
import ekin_tavsiya  # noqa: E402
import iqlim_model  # noqa: E402
import soil_service  # noqa: E402
import weather_service  # noqa: E402

SOXTA_YOQ = "ma'lumot yo'q"
TAKRORIY_LABELLAR = ("wheat-maize", "potato-maize")

KIRISH_USTUNLAR = (
    ["id", "lat", "lon", "yil", "label_1", "qism", "blok", "holat", "ph", "gumus", "soc_g_kg", "milliy_sinf",
     "usda", "gil", "qum", "chang", "ec", "esp", "tuproq_manba", "iqlim_holat", "sovuqsiz_kun"]
    + [f"t{m:02d}" for m in range(1, 13)]
    + ["ogohlantirishlar", "portal_holat"]
)
MU_USTUNLAR = ["id", "ekin", "takroriy", "t_mavsum", "mu_ph", "mu_gumus", "mu_tekstura", "mu_ec", "mu_harorat",
               "mu_sovuqsiz", "mu_issiqlik", "f_issiqlik"]
PORTAL_USTUNLAR = ["id", "ekin", "S_final", "orin", "iqlim_ishlatildi"]


# ---------------------------------------------------------------------------
# Standart (haqiqiy) manbalar
# ---------------------------------------------------------------------------

def tuproq_standart(lat: float, lon: float) -> dict:
    return soil_service.get_cached_soil_profile(lat=lat, lon=lon)


def iqlim_standart(lat: float, lon: float, yil: int):
    """Kuzatilgan mavsum yili: (yil-1)-oktyabr ... yil-sentyabr. Xatolar chaqiruvchida ushlanadi."""
    agro = weather_service.get_agro_year(weather_service._cell(lat, lon), today=date(yil, 6, 1))
    return iqlim_model.profil_kuzatuv(agro, "sugoriladigan")


# ---------------------------------------------------------------------------
# Bitta nuqta
# ---------------------------------------------------------------------------

def _sabab(e: Exception) -> str:
    return getattr(e, "message", None) or str(e) or e.__class__.__name__


def nuqta_hisobla(nuqta: dict, tuproq_olish: Callable = tuproq_standart,
                  iqlim_olish: Callable = iqlim_standart) -> dict:
    """Qaytaradi: {"kirish": dict, "mu": [dict], "portal": [dict]}.

    holat "ok" bo'lmasa (ma'lumot yo'q) mu va portal bo'sh.
    """
    kirish: Dict[str, Any] = {
        "id": nuqta["id"], "lat": nuqta.get("lat"), "lon": nuqta.get("lon"), "yil": nuqta.get("yil"),
        "label_1": nuqta.get("label_1"), "qism": nuqta.get("qism"), "blok": nuqta.get("blok"),
        "holat": "ok", "iqlim_holat": None, "portal_holat": None,
    }
    out = {"kirish": kirish, "mu": [], "portal": []}

    # 1. Tuproq
    try:
        lat, lon = float(nuqta["lat"]), float(nuqta["lon"])
        profile = tuproq_olish(lat, lon)
        p = ekin_tavsiya.profil_tayyorla(profile["layers"], 0, 30)
    except Exception as e:  # noqa: BLE001  (bitta nuqta butun skriptni to'xtatmasin)
        kirish["holat"] = f"{SOXTA_YOQ} ({_sabab(e)})"
        return out

    try:
        ec = soil_service.ec_from_salinity(profile.get("salinity"))
    except Exception:  # noqa: BLE001  (EC xatosi: omil tushiriladi)
        ec = None
    try:
        esp = soil_service.esp_from_salinity(profile.get("salinity"))
    except Exception:  # noqa: BLE001
        esp = None
    soc = p.gumus * 10 / 1.724
    kirish.update(ph=p.ph, gumus=p.gumus, soc_g_kg=soc, milliy_sinf=p.milliy_sinf, usda=p.usda,
                  gil=p.gil, qum=p.qum, chang=p.chang, ec=ec, esp=esp, tuproq_manba=profile.get("source"))
    ogoh = list(p.ogohlantirishlar)

    # 2. Iqlim
    profil = None
    try:
        profil = iqlim_olish(lat, lon, int(nuqta["yil"]))
    except Exception as e:  # noqa: BLE001  (WeatherUnavailable, IqlimYetarliEmas va boshqalar)
        kirish["iqlim_holat"] = _sabab(e)
    if profil is not None:
        kirish["sovuqsiz_kun"] = profil.sovuqsiz_kun
        for m in range(1, 13):
            kirish[f"t{m:02d}"] = profil.oy_t[m - 1]
        ogoh += list(profil.ogohlantirishlar)
    kirish["ogohlantirishlar"] = ";".join(ogoh)

    # 3. Yangi model mu qiymatlari
    def mu_qatori(ekin: str, takroriy: bool) -> dict:
        oylar = ekin_parametrlari.harorat_oylari(ekin, takroriy=takroriy)
        t_mavsum = iqlim_model.mavsum_harorati(profil, oylar) if profil else None
        isq_oylar = ekin_parametrlari.issiqlik_oylari(ekin, takroriy)
        isq_f = None
        if profil is not None and isq_oylar and ekin_parametrlari.issiqlik_yoqilgan():
            isq_f = iqlim_model.issiqlik_ulushi(profil, isq_oylar, ekin_parametrlari.issiqlik_t_krit(ekin))
        q = {"ph": p.ph, "soc_g_kg": soc, "milliy_sinf": p.milliy_sinf, "ec": ec, "t_mavsum": t_mavsum,
             "sovuqsiz_kun": profil.sovuqsiz_kun if profil else None, "issiq_ulush": isq_f}
        mu = ekin_parametrlari.ekin_mu(ekin, q)
        return {"id": nuqta["id"], "ekin": ekin, "takroriy": int(takroriy), "t_mavsum": t_mavsum,
                "mu_ph": mu["ph"], "mu_gumus": mu["gumus"], "mu_tekstura": mu["tekstura"], "mu_ec": mu["ec"],
                "mu_harorat": mu["harorat"], "mu_sovuqsiz": mu["sovuqsiz"],
                "mu_issiqlik": mu["issiqlik"], "f_issiqlik": isq_f}

    for ekin in ekin_parametrlari.yukla()["ekinlar"]:
        out["mu"].append(mu_qatori(ekin, False))
        if ekin == "makkajo'xori" and nuqta.get("label_1") in TAKRORIY_LABELLAR:
            out["mu"].append(mu_qatori(ekin, True))

    # 4. Portal modeli (taqqoslash uchun)
    try:
        res = ekin_tavsiya.tavsiya_ber(profile["layers"], iqlim=profil, ec=ec, esp=esp)
        for orin, r in enumerate(res["natijalar_list"], 1):
            out["portal"].append({"id": nuqta["id"], "ekin": r["ekin"], "S_final": r["s_final"], "orin": orin,
                                  "iqlim_ishlatildi": r.get("iqlim_ishlatildi")})
    except Exception as e:  # noqa: BLE001
        kirish["portal_holat"] = _sabab(e)
        out["portal"] = []
    return out


# ---------------------------------------------------------------------------
# Kesh, yozish, meta
# ---------------------------------------------------------------------------

KESH_VERSIYA = 2  # keshda faqat tuproq va EC qismi (layers, salinity, source)


def _kesh_yol(chiqish: str, id_: str) -> str:
    xavfsiz = "".join(c if (c.isalnum() or c in "-_.") else "_" for c in str(id_))
    return os.path.join(chiqish, "kesh", f"{xavfsiz}.json")


def _keshdan(chiqish: str, id_: str) -> Optional[dict]:
    """Tuproq keshi. Eski format (versiya yo'q) o'chiriladi va None qaytadi."""
    yol = _kesh_yol(chiqish, id_)
    try:
        with open(yol, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("versiya") != KESH_VERSIYA or "layers" not in data:
        try:
            os.remove(yol)
        except OSError:
            pass
        return None
    return {"layers": data["layers"], "salinity": data.get("salinity"), "source": data.get("source")}


def _keshga(chiqish: str, id_: str, profile: dict) -> None:
    yol = _kesh_yol(chiqish, id_)
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    data = {"versiya": KESH_VERSIYA, "layers": profile["layers"], "salinity": profile.get("salinity"),
            "source": profile.get("source")}
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)


def _hujayra(v: Any) -> Any:
    if v is None:
        return ""
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, float):
        return "" if (math.isnan(v) or math.isinf(v)) else round(v, 4)
    return v


def csv_yoz(yol: str, ustunlar: List[str], qatorlar: List[dict]) -> None:
    with open(yol, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(ustunlar)
        for q in qatorlar:
            w.writerow([_hujayra(q.get(u)) for u in ustunlar])


def git_commit() -> Optional[str]:
    try:
        r = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True,
                           timeout=10)
        return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else None
    except Exception:  # noqa: BLE001
        return None


def meta_yasash(natijalar: List[dict]) -> dict:
    kirishlar = [n["kirish"] for n in natijalar]
    ok = [k for k in kirishlar if k["holat"] == "ok"]
    try:
        backend = soil_service.soil_backend()
    except Exception:  # noqa: BLE001
        backend = None
    return {
        "sana": date.today().isoformat(),
        "git_commit": git_commit(),
        "nuqtalar_soni": len(kirishlar),
        "ok_soni": len(ok),
        "holatlar": dict(Counter(k["holat"] for k in kirishlar)),
        "iqlim_bor_soni": sum(1 for k in ok if not k.get("iqlim_holat")),
        "parametrlar_versiya": ekin_parametrlari.yukla().get("versiya"),
        "soil_backend": backend,
    }


def nuqtalarni_oqi(yol: str) -> List[dict]:
    with open(yol, "r", encoding="utf-8-sig", newline="") as f:
        return [dict(q) for q in csv.DictReader(f)]


def ishga_tushir(kirish: str, chiqish: str, limit: Optional[int] = None, qayta: bool = False,
                 tuproq_olish: Callable = tuproq_standart, iqlim_olish: Callable = iqlim_standart) -> dict:
    nuqtalar = nuqtalarni_oqi(kirish)
    if limit is not None:
        nuqtalar = nuqtalar[:limit]
    os.makedirs(chiqish, exist_ok=True)

    natijalar: List[dict] = []
    for nuqta in nuqtalar:
        id_ = nuqta["id"]

        def keshli_tuproq(lat: float, lon: float, _id=id_) -> dict:
            if not qayta:
                kesh = _keshdan(chiqish, _id)
                if kesh is not None:
                    return kesh
            profile = tuproq_olish(lat, lon)
            # Keshga faqat profil_tayyorla dan o'tgan tuproq yoziladi (xatoli nuqta keyingi safar qayta uriniladi).
            ekin_tavsiya.profil_tayyorla(profile["layers"], 0, 30)
            _keshga(chiqish, _id, profile)
            return profile

        # Iqlim, mu va portal har safar keshdagi (yoki yangi) tuproqdan qayta hisoblanadi.
        natijalar.append(nuqta_hisobla(nuqta, keshli_tuproq, iqlim_olish))

    csv_yoz(os.path.join(chiqish, "kirish.csv"), KIRISH_USTUNLAR, [n["kirish"] for n in natijalar])
    csv_yoz(os.path.join(chiqish, "mu.csv"), MU_USTUNLAR, [q for n in natijalar for q in n["mu"]])
    csv_yoz(os.path.join(chiqish, "portal.csv"), PORTAL_USTUNLAR, [q for n in natijalar for q in n["portal"]])
    meta = meta_yasash(natijalar)
    with open(os.path.join(chiqish, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    return meta


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Ommaviy hisob: tuproq + EC + iqlim -> mu va portal ballari")
    ap.add_argument("--kirish", required=True)
    ap.add_argument("--chiqish", required=True)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--qayta", action="store_true", help="tuproq keshini e'tiborsiz qoldirib, tuproqni qayta so'rash")
    a = ap.parse_args(argv)
    meta = ishga_tushir(a.kirish, a.chiqish, a.limit, a.qayta)
    print(f"Nuqtalar: {meta['nuqtalar_soni']}, ok: {meta['ok_soni']}, iqlim bilan: {meta['iqlim_bor_soni']}")
    for sabab, soni in meta["holatlar"].items():
        if sabab != "ok":
            print(f"  {soni} ta: {sabab}")
    print(f"Natijalar: {a.chiqish}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
