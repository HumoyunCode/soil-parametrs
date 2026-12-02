"""Gibrid modelni portalga ulovchi qatlam (T08).

Tuproq (0-30 sm), EC va iqlimdan har ekin uchun omillarning mu qiymatlarini hisoblaydi
(`ekin_parametrlari`), Veto + Libix + WGM bilan agregatlaydi (`gibrid_model`) va natijani
API/frontend uchun dict qilib qaytaradi. `ekin_tavsiya.py` (kosinus) ga tegilmaydi.

Ma'lumot yo'q bo'lsa omil hisobdan chiqariladi (jim standart qiymat yo'q).
Lalmi yer: v1 da suv omili yo'q, shuning uchun ekinlar hisoblanmaydi.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional

import ekin_parametrlari
import ekin_tavsiya
import gibrid_model
import iqlim_model
import soil_service
from i18n_server import norm_lang, tr

TAKRORIY_EKIN = "makkajo'xori"
YAROQLI_CHEGARA = 50.0


def agregatsiya_parametrlari() -> Dict[str, Any]:
    """JSON dagi "agregatsiya" blokini o'qiydi va tekshiradi. Noto'g'ri bo'lsa ValueError."""
    blok = ekin_parametrlari.yukla().get("agregatsiya")
    if not isinstance(blok, dict):
        raise ValueError("'agregatsiya' bo'limi yo'q")

    def son(nom):
        v = blok.get(nom)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise ValueError(f"agregatsiya.{nom} son bo'lishi kerak: {v!r}")
        return float(v)

    gamma, eps = son("gamma"), son("eps")
    if not 0.0 <= gamma <= 1.0:
        raise ValueError(f"agregatsiya.gamma [0, 1] oralig'ida bo'lishi kerak: {gamma}")
    if not 0.0 < eps < 1.0:
        raise ValueError(f"agregatsiya.eps (0, 1) oralig'ida bo'lishi kerak: {eps}")
    if blok.get("vaznlar") != "teng":
        raise ValueError(f"agregatsiya.vaznlar faqat 'teng' bo'lishi mumkin: {blok.get('vaznlar')!r}")
    holat = blok.get("holat")
    return {"gamma": gamma, "eps": eps, "holat": holat if isinstance(holat, str) and holat.strip() else None}


def _chegaralar(ekin: str) -> dict:
    e = ekin_parametrlari.yukla()["ekinlar"][ekin]
    return {n: [e[n].get(h) for h in "abcd"] for n in ("ph", "harorat")}


def _ekin_nomi(ekin: str, takroriy: bool, lang: str) -> str:
    nom = tr("gib_crop_" + ekin, lang)
    return tr("gib_takroriy", lang, nom=nom) if takroriy else nom


def _yumaloq(x: Optional[float], n: int) -> Optional[float]:
    return None if x is None else round(x, n)


# omil -> kirish kaliti (q): omil "ma'lumot yo'q" bo'lishi uchun shu kirish None bo'lishi kerak
_OMIL_KIRISH = {"ph": "ph", "gumus": "soc_g_kg", "tekstura": "milliy_sinf", "ec": "ec",
                "harorat": "t_mavsum", "sovuqsiz": "sovuqsiz_kun", "issiqlik": "issiq_ulush"}


def _yoq_ajrat(mu: Dict[str, Optional[float]], q: Dict[str, Any], sovuq_sezgir, issiqlik_bor: bool = True) -> tuple:
    """(yoq_omillar, parametr_yoq). mu bo'yicha tartibda.

    yoq_omillar: kirish qiymati None (tuproq/EC/iqlim ma'lumoti yo'q). sovuqsiz faqat sovuq_sezgir is True
    ekinlarda hisoblanadi.
    parametr_yoq: kirish bor, lekin mu None (ekin parametri yoki manba yo'q). sovuq_sezgir is False bo'lsa
    sovuqsiz omili ekinga tegishli emas va ro'yxatlarga kirmaydi.
    issiqlik: ekinda `issiqlik` bloki null bo'lsa (issiqlik_bor False) har doim parametr_yoq; aks holda
    issiq_ulush None (eski fayl yoki iqlim yo'q) bo'lsa yoq_omillar.
    """
    yoq: List[str] = []
    parametr_yoq: List[str] = []
    for omil, kalit in _OMIL_KIRISH.items():
        if mu.get(omil) is not None:
            continue
        if omil == "issiqlik" and not ekin_parametrlari.issiqlik_yoqilgan():
            continue                      # omil sozlama bilan o'chirilgan: na yo'q, na parametr yo'q
        if omil == "sovuqsiz" and sovuq_sezgir is False:
            continue
        if omil == "issiqlik" and not issiqlik_bor:
            parametr_yoq.append(omil)
            continue
        if q.get(kalit) is None and (omil != "sovuqsiz" or sovuq_sezgir is True):
            yoq.append(omil)
        else:
            parametr_yoq.append(omil)
    return yoq, parametr_yoq


def _holat(natija: Dict[str, Any]) -> str:
    if natija["S"] is None:
        return "hisoblanmadi"
    if natija["K"] == 0:
        return "yaroqsiz"
    return "yaroqli" if natija["S"] >= YAROQLI_CHEGARA else "cheklangan"


def gibrid_tavsiya(layers, salinity, iqlim, yer_turi, lang="uz") -> Dict[str, Any]:
    """Gibrid model natijasi.

    layers - profile["layers"]; salinity - profile.get("salinity"); iqlim - IqlimProfil yoki None.
    """
    lang = norm_lang(lang)
    prm = agregatsiya_parametrlari()
    if yer_turi == "lalmi":
        return {"mavjud": False, "sabab": tr("gib_no_rainfed", lang)}

    p = ekin_tavsiya.profil_tayyorla(layers, 0, 30, lang=lang)
    soc = p.gumus * 10 / 1.724
    try:
        ec = soil_service.ec_from_salinity(salinity)
    except Exception:  # noqa: BLE001  (EC xatosi: omil tushiriladi)
        ec = None

    ekinlar = ekin_parametrlari.yukla()["ekinlar"]
    royxat = [(nom, False) for nom in ekinlar]
    royxat.append((TAKRORIY_EKIN, True))

    yozuvlar: List[Dict[str, Any]] = []
    for ekin, takroriy in royxat:
        oylar = ekin_parametrlari.harorat_oylari(ekin, takroriy)
        t_mavsum = iqlim_model.mavsum_harorati(iqlim, oylar) if iqlim else None
        isq_oylar = ekin_parametrlari.issiqlik_oylari(ekin, takroriy)
        isq_f = None
        if iqlim and isq_oylar and ekin_parametrlari.issiqlik_yoqilgan():
            isq_f = iqlim_model.issiqlik_ulushi(iqlim, isq_oylar, ekin_parametrlari.issiqlik_t_krit(ekin))
        q = {"ph": p.ph, "soc_g_kg": soc, "milliy_sinf": p.milliy_sinf, "ec": ec,
             "t_mavsum": t_mavsum, "sovuqsiz_kun": iqlim.sovuqsiz_kun if iqlim else None, "issiq_ulush": isq_f}
        mu = ekin_parametrlari.ekin_mu(ekin, q)

        bor = [k for k, v in mu.items() if v is not None]
        w = {k: 1.0 / len(bor) for k in bor}
        a = gibrid_model.agregat(mu, w, prm["gamma"], ekin_parametrlari.VETO, prm["eps"])

        yoq, parametr_yoq = _yoq_ajrat(mu, q, ekinlar[ekin].get("sovuq_sezgir"), isq_oylar is not None)

        yozuvlar.append({
            "ekin": ekin, "ekin_nom": _ekin_nomi(ekin, takroriy, lang), "takroriy": takroriy,
            "S": a["S"], "K": a["K"], "orin": None, "holat": None,
            "veto_sababi": a["veto_sababi"], "min_omil": a["min_omil"], "yoq_omillar": yoq, "parametr_yoq": parametr_yoq,
            "mu": {k: _yumaloq(v, 3) for k, v in mu.items()}, "t_mavsum": _yumaloq(t_mavsum, 2),
            "f_issiqlik": _yumaloq(isq_f, 4),
            "D": gibrid_model.teng_ball_kaliti({"ph": p.ph, "harorat": t_mavsum}, _chegaralar(ekin)),
        })

    tartibli = gibrid_model.tartiblash(yozuvlar)
    for i, r in enumerate(tartibli, 1):
        r["holat"] = _holat(r)
        r["orin"] = i if r["S"] is not None else None
        r["S"] = _yumaloq(r["S"], 1)
        r["D"] = _yumaloq(r["D"], 4)
        del r["K"]

    ogoh = list(p.ogohlantirishlar)
    if p.milliy_sinf in (1, 2, 3):
        ogoh.append(tr("gib_no_texture", lang))
    if ekin_parametrlari.yukla()["umumiy"].get("ec_usul") == "duxovniy" and ekin_parametrlari.ec_jadvaldan_tashqari(ec):
        ogoh.append(tr("gib_ec_out_of_table", lang))
    if iqlim:
        ogoh += list(iqlim.ogohlantirishlar)

    return {"mavjud": True, "gamma": prm["gamma"], "eps": prm["eps"], "holat_parametr": prm["holat"],
            "ekinlar": tartibli, "ogohlantirishlar": ogoh}
