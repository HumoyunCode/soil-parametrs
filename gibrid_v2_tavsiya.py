"""Gibrid model v2 ni portalga ulovchi qatlam (docs/MODEL.md v2.1).

Natija uch qism: ball va cheklovchi omil; "yaxshilash mumkin" (organik uglerod); ogohlantirishlar (tekstura, suv, sho'r).
Ikkinchi va uchinchi qism ballni o'zgartirmaydi.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

import ekin_tavsiya
import gibrid_model
import gibrid_v2
import gibrid_v3
import iqlim_model
import soil_service
from i18n_server import norm_lang, tr

OGIR_SINFLAR = (6, 7)       # og'ir qumoq, gil
YENGIL_SINFLAR = (1, 2, 3)  # qum, yengil qumloq, qumloq
SUV_SHARTLI = "sholi"


def _yum(x: Optional[float], n: int) -> Optional[float]:
    return None if x is None else round(x, n)


def _holat(S: Optional[float], K) -> str:
    if S is None:
        return "hisoblanmadi"
    if K == 0:
        return "yaroqsiz"
    return "yaroqli" if S >= 50 else "cheklangan"


def _yoq_ajrat(mu: dict, q: dict, e: dict, oylar) -> tuple:
    """(kirish ma'lumoti yo'q omillar, ekin parametri yo'q omillar). Sovuqqa sezgir bo'lmagan ekinda sovuqsiz omili yo'q."""
    yoq: List[str] = []
    prm: List[str] = []
    for k in gibrid_v2.OMILLAR:
        if mu[k] is not None:
            continue
        if k == "sovuqsiz":
            if e["sovuq"]["sezgir"] is False:
                continue
            bor = e["sovuq"]["sezgir"] is True and e["sovuq"]["gmin"] is not None
        elif k == "harorat":
            bor = bool(oylar)
        else:
            bor = e[k] is not None
        (yoq if bor and q[gibrid_v2.KIRISH[k]] is None else prm).append(k)
    return yoq, prm


def _sabab(omil: Optional[str], q: dict, e: dict, lang: str) -> Optional[str]:
    """Cheklovchi omil oddiy so'z bilan. Yo'nalish kirish qiymatidan: pH 7 dan, harorat maqbul oraliqdan."""
    if omil is None:
        return None
    if omil == "ph":
        omil = "ph_yuqori" if q["ph"] > 7.0 else "ph_past"
    elif omil == "harorat":
        omil = "salqin" if q["t_mavsum"] < e["harorat"]["b"] else "issiq"
    return tr("gib2_sabab_" + omil, lang)


def _izohlar(ekin: str, e: dict, oc: Optional[float], milliy_sinf: Optional[int], lang: str) -> tuple:
    yaxshilash, ogoh = [], []
    if e["oc"] is not None and oc is not None and oc < e["oc"]["b90"]:
        yaxshilash.append(tr("gib2_oc_kam", lang, oc=f"{oc:.2f}", chegara=e["oc"]["b90"]))
    noqulay = (e["tekstura"] or {}).get("noqulay")
    if noqulay == "ogir" and milliy_sinf in OGIR_SINFLAR:
        ogoh.append(tr("gib2_ogir", lang))
    if noqulay == "yengil" and milliy_sinf in YENGIL_SINFLAR:
        ogoh.append(tr("gib2_yengil", lang))
    if ekin == SUV_SHARTLI:
        ogoh.append(tr("gib2_suv", lang))
    return yaxshilash, ogoh


def ekinlar_hisobi(ph, ec, esp, iqlim, oc=None, milliy_sinf=None, lang="uz", qoshimcha=None) -> List[Dict[str, Any]]:
    """Hamma ekin balli, tartiblangan. Yo'q qiymat None.

    qoshimcha: {"karbonat": %, "gips": %} berilsa laboratoriya modeli (gibrid_v3), aks holda v2.
    """
    yozuvlar = []
    for ekin, e in gibrid_v2.yukla()["ekinlar"].items():
        for takroriy in ((False, True) if e["harorat"]["oylar_takroriy"] else (False,)):
            oylar = gibrid_v2.oylar(ekin, takroriy)
            t = iqlim_model.mavsum_harorati(iqlim, oylar) if iqlim and oylar else None
            q = {"ph": ph, "ec": ec, "esp": esp, "t_mavsum": t, "sovuqsiz_kun": iqlim.sovuqsiz_kun if iqlim else None}
            mu = gibrid_v2.ekin_mu(ekin, q)
            yoq, prm = _yoq_ajrat(mu, q, e, oylar)
            if qoshimcha is not None:
                mu3, yoq3, prm3 = gibrid_v3.qoshimcha_mu(ekin, qoshimcha)
                mu.update(mu3)
                yoq, prm = yoq + yoq3, prm + prm3
            a = gibrid_v2.ball(mu, omillar=gibrid_v3.OMILLAR)
            yaxshilash, ogoh = _izohlar(ekin, e, oc, milliy_sinf, lang)
            nom = tr("gib_crop_" + ekin, lang)
            cheklovchi = a["min_omil"] if a["min_omil"] and mu[a["min_omil"]] < 1.0 else None
            yozuvlar.append({
                "ekin": ekin, "ekin_nom": tr("gib_takroriy", lang, nom=nom) if takroriy else nom, "takroriy": takroriy,
                "S": a["S"], "D": None if a["wgm"] is None else -a["wgm"], "K": a["K"],
                "veto_sababi": a["veto_sababi"], "min_omil": cheklovchi, "sabab": _sabab(cheklovchi, q, e, lang), "yoq_omillar": yoq, "parametr_yoq": prm,
                "toliq_emas": any(mu[k] is None for k in gibrid_v2.ASOSIY),
                "mu": {k: _yum(v, 3) for k, v in mu.items()}, "t_mavsum": _yum(t, 2),
                "oylar_holati": e["harorat"]["oylar_holati"],
                "ec_duxovniy": _yum(gibrid_v2.ec_duxovniy(ec, e["ec"]), 3) if ec is not None and ec > gibrid_v2.EC_SHORLANMAGAN else None,
                "yaxshilash": yaxshilash, "ogoh": ogoh,
            })

    # Teng ballarda (farq < 0.5) WGM kattasi yuqori: tartiblash D ning o'sishi bo'yicha, D = -WGM
    tartibli = gibrid_model.tartiblash(yozuvlar)
    for i, r in enumerate(tartibli, 1):
        r["orin"] = i if r["S"] is not None else None
        r["S"] = _yum(r["S"], 1)
        r["holat"] = _holat(r["S"], r.pop("K"))      # holat va sinf ko'rsatilgan (yaxlitlangan) ball bo'yicha
        r["sinf"] = gibrid_v2.sinf(r["S"])
        r["wgm"] = None if r["D"] is None else round(-r["D"], 4)
        del r["D"]
    return tartibli

def gibrid_v2_tavsiya(layers, salinity, iqlim, yer_turi, lang="uz") -> Dict[str, Any]:
    lang = norm_lang(lang)
    if yer_turi == "lalmi":
        return {"mavjud": False, "sabab": tr("gib_no_rainfed", lang)}
    d = gibrid_v2.yukla()
    p = ekin_tavsiya.profil_tayyorla(layers, 0, 30, lang=lang)
    oc = p.gumus / 1.724            # profil gumusni SOC * 1.724 dan hisoblagan: OC, %
    ec, esp = soil_service.ec_from_salinity(salinity), soil_service.esp_from_salinity(salinity)

    tartibli = ekinlar_hisobi(p.ph, ec, esp, iqlim, oc, p.milliy_sinf, lang)
    ogohlar = list(p.ogohlantirishlar)
    if ec is not None and ec > gibrid_v2.EC_SHOR_YUVISH:
        ogohlar.append(tr("gib2_shor_yuvish", lang, ec=f"{ec:.1f}"))
    if iqlim:
        ogohlar += list(iqlim.ogohlantirishlar)
    ag = d["agregatsiya"]
    return {"mavjud": True, "versiya": d["versiya"], "gamma": ag["gamma"], "eps": ag["eps"], "holat_parametr": None,
            "ekinlar": tartibli, "ogohlantirishlar": ogohlar}
