"""Ekin parametrlari yuklovchisi va omillarning a'zolik (mu) qiymatlari.

Parametrlar `data/ekin_parametrlari.json` dan o'qiladi (har bir qiymatda manba bor).
Ma'lumot yo'q bo'lsa mu = None: omil hisobdan chiqariladi, jim standart yo'q.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import gibrid_model
from iqlim_model import ISSIQ_CHEGARALAR

_BAZA = Path(__file__).resolve().parent
STANDART_YOL = "data/ekin_parametrlari.json"

VETO = {"ph", "ec", "harorat"}
# Modeldagi omillar (T14: issiqlik qo'shildi, veto EMAS)
OMILLAR = ("ph", "gumus", "tekstura", "ec", "harorat", "sovuqsiz", "issiqlik")

EC_USULLAR = ("duxovniy", "fao")
EC_JADVAL_CHEGARASI = 16.0  # dS/m: Duxovniy (2004) 9.26-jadvali 8-16 sinfgacha


def _xato(ekin, maydon, sabab):
    return ValueError(f"{ekin}: {maydon}: {sabab}")


def _tekshir(data):
    ekinlar = data.get("ekinlar")
    if not isinstance(ekinlar, dict) or not ekinlar:
        raise ValueError("'ekinlar' bo'limi yo'q yoki bo'sh")
    umumiy = data.get("umumiy") or {}
    if "issiqlik_yoqilgan" in umumiy and not isinstance(umumiy["issiqlik_yoqilgan"], bool):
        yoq = umumiy["issiqlik_yoqilgan"]
        raise ValueError(f"umumiy.issiqlik_yoqilgan faqat bool bo'lishi kerak: {yoq!r}")
    usul = (data.get("umumiy") or {}).get("ec_usul")
    if usul is not None and usul not in EC_USULLAR:
        raise ValueError(f"umumiy.ec_usul faqat {EC_USULLAR} dan biri bo'lishi kerak: {usul!r}")
    for ekin, e in ekinlar.items():
        for kalit in ("ph", "harorat", "ec", "gmin"):
            if kalit not in e:
                raise _xato(ekin, kalit, "kalit yo'q")
        for kalit in ("ph", "harorat", "ec"):
            manba = e[kalit].get("manba")
            if not isinstance(manba, str) or not manba.strip():
                raise _xato(ekin, f"{kalit}.manba", "manba bo'sh")
        isq = e.get("issiqlik")
        if isq is not None:
            if not isinstance(isq, dict):
                raise _xato(ekin, "issiqlik", f"dict yoki null bo'lishi kerak: {isq!r}")
            tk = isq.get("t_krit")
            if isinstance(tk, bool) or tk not in ISSIQ_CHEGARALAR:
                raise _xato(ekin, "issiqlik.t_krit", f"{ISSIQ_CHEGARALAR} dan biri bo'lishi kerak: {tk!r}")
            for kalit in ("oylar", "takroriy_oylar"):
                if kalit not in isq and kalit == "oylar":
                    raise _xato(ekin, "issiqlik.oylar", "kalit yo'q")
                for oy in isq.get(kalit, []):
                    if isinstance(oy, bool) or not isinstance(oy, int) or not 1 <= oy <= 12:
                        raise _xato(ekin, f"issiqlik.{kalit}", f"oy 1..12 oralig'ida emas: {oy!r}")
                if kalit in isq and not isq[kalit]:
                    raise _xato(ekin, f"issiqlik.{kalit}", "bo'sh ro'yxat")
            if not isinstance(isq.get("manba"), str) or not isq["manba"].strip():
                raise _xato(ekin, "issiqlik.manba", "manba bo'sh")
        dx = e["ec"].get("duxovniy")
        if usul == "duxovniy" and dx is None:
            raise _xato(ekin, "ec.duxovniy", "ec_usul 'duxovniy', lekin ro'yxat yo'q")
        if dx is not None and (
                not isinstance(dx, list) or len(dx) != 3
                or any(isinstance(v, bool) or not isinstance(v, (int, float)) or v <= 0 for v in dx)):
            raise _xato(ekin, "ec.duxovniy", f"3 ta musbat son bo'lishi kerak: {dx!r}")
        if "faqat_veto" in e["ph"] and not isinstance(e["ph"]["faqat_veto"], bool):
            raise _xato(ekin, "ph.faqat_veto", f"bool bo'lishi kerak: {e['ph']['faqat_veto']!r}")
        for kalit in ("ph", "harorat"):
            qiym = [e[kalit].get(h) for h in "abcd"]
            bor = [v for v in qiym if v is not None]
            if bor != sorted(bor):
                raise _xato(ekin, kalit, f"a <= b <= c <= d buzilgan: {qiym}")
        for kalit in ("oylar", "oylar_takroriy"):
            for oy in e["harorat"].get(kalit, []):
                if not isinstance(oy, int) or not 1 <= oy <= 12:
                    raise _xato(ekin, f"harorat.{kalit}", f"oy 1..12 oralig'ida emas: {oy}")


@lru_cache(maxsize=None)
def _yukla(abs_yol: str) -> dict:
    with open(abs_yol, encoding="utf-8") as f:
        data = json.load(f)
    _tekshir(data)
    return data


def yukla(path=STANDART_YOL) -> dict:
    """JSON ni o'qiydi va tekshiradi. Natija keshlanadi (bir marta o'qiladi).

    Nisbiy yo'l loyiha papkasiga nisbatan olinadi.
    """
    p = Path(path)
    if not p.is_absolute():
        p = _BAZA / p
    return _yukla(str(p))


def gumus_foiz(soc_g_kg):
    """gumus % = SOC (g/kg) * 1.724 / 10."""
    if soc_g_kg is None:
        return None
    return soc_g_kg * 1.724 / 10.0


def mu_gumus(gumus_foiz):
    """Gumus jadvali: gumus <= chegara bo'lgan birinchi qator; chegara null = undan katta."""
    if gumus_foiz is None:
        return None
    for chegara, ball in yukla()["umumiy"]["gumus"]["jadval_yuqori_chegara_koeff"]:
        if chegara is None or gumus_foiz <= chegara:
            return ball
    return None


def mu_tekstura(milliy_sinf):
    """Milliy tekstura sinfi (1..7) bali. 1-3 uchun manbada ball yo'q -> None."""
    if milliy_sinf is None:
        return None
    jadval = yukla()["umumiy"]["tekstura"]["milliy_sinf_ball"]
    kalit = str(int(milliy_sinf))
    if kalit not in jadval:
        raise ValueError(f"noma'lum milliy tekstura sinfi: {milliy_sinf}")
    return jadval[kalit]


def harorat_oylari(ekin, takroriy=False):
    """takroriy=True va 'oylar_takroriy' bo'lsa o'shani, aks holda 'oylar'ni qaytaradi."""
    h = yukla()["ekinlar"][ekin]["harorat"]
    if takroriy and h.get("oylar_takroriy"):
        return list(h["oylar_takroriy"])
    return list(h["oylar"])


def _mu_ph(x, ph):
    """pH a'zoligi. `faqat_veto` true bo'lsa: pH <= a yoki pH >= d -> 0, aks holda 1 (b, c ishlatilmaydi)."""
    if ph.get("faqat_veto") is True:
        a, d = ph.get("a"), ph.get("d")
        if x is None or a is None or d is None:
            return None
        return 0.0 if (x <= a or x >= d) else 1.0
    return gibrid_model.trapetsiya(x, ph.get("a"), ph.get("b"), ph.get("c"), ph.get("d"))


def _mu_ec(x, ec, usul, nuqtalar=(2, 3, 6, 12)):
    """EC a'zoligi. usul "duxovniy": mintaqaviy jadval (D04, sho'r yuvilmagan), bo'lakli chiziqli;
    aks holda Maas-Hoffman (FAO 56). Har bir koeffitsiyent min(k, 1.0) bilan cheklanadi."""
    if usul != "duxovniy":
        return gibrid_model.maas_hoffman(x, ec.get("t"), ec.get("b"))
    if x is None:
        return None
    k = [min(v, 1.0) for v in ec["duxovniy"]]
    y = [1.0] + k            # nuqtalar: EC 2, 3, 6, 12 dagi qiymatlar
    if x <= nuqtalar[0]:
        return 1.0
    if x >= nuqtalar[-1]:
        return k[-1]
    for i in range(len(nuqtalar) - 1):
        x0, x1 = nuqtalar[i], nuqtalar[i + 1]
        if x < x1:
            return y[i] + (y[i + 1] - y[i]) * (x - x0) / (x1 - x0)
    return k[-1]


def _mu_issiqlik(f, blok):
    """mu = 1 - f. Blok yo'q (null) yoki f yo'q (None) bo'lsa None."""
    if blok is None or f is None:
        return None
    return 1.0 - min(max(f, 0.0), 1.0)


def ec_jadvaldan_tashqari(ec):
    """EC > 16 dS/m bo'lsa True (D04 jadvalidan tashqari; qiymat oxirgi sinf bilan cheklanadi)."""
    return ec is not None and ec > EC_JADVAL_CHEGARASI


def issiqlik_yoqilgan():
    """Issiqlik stressi omili asosiy modelda yoqilganmi (umumiy.issiqlik_yoqilgan; kalit yo'q bo'lsa False)."""
    return (yukla().get("umumiy") or {}).get("issiqlik_yoqilgan", False) is True


def issiqlik_blok(ekin):
    """Ekinning `issiqlik` bloki (dict) yoki None (parametr yo'q)."""
    return yukla()["ekinlar"][ekin].get("issiqlik")


def issiqlik_oylari(ekin, takroriy=False):
    """Issiqlik stressi uchun muhim oylar; takroriy=True va 'takroriy_oylar' bo'lsa o'shani. Blok yo'q bo'lsa None."""
    b = issiqlik_blok(ekin)
    if b is None:
        return None
    if takroriy and b.get("takroriy_oylar"):
        return list(b["takroriy_oylar"])
    return list(b["oylar"])


def issiqlik_t_krit(ekin):
    b = issiqlik_blok(ekin)
    return None if b is None else b["t_krit"]


def ekin_mu(ekin, q, takroriy=False):
    """Ekin uchun omillarning mu qiymatlari. Noma'lum ekin -> KeyError.

    q = {"ph", "soc_g_kg", "milliy_sinf", "ec", "t_mavsum", "sovuqsiz_kun", "issiq_ulush"} (None bo'lishi mumkin).
    issiq_ulush = f, muhim oylarda Tmax > T_krit bo'lgan kunlar ulushi; mu_issiqlik = 1 - f (veto emas).
    Ekinda `issiqlik` bloki null bo'lsa mu_issiqlik None (parametr yo'q).
    umumiy.issiqlik_yoqilgan false (standart) bo'lsa omil hisoblanmaydi: mu_issiqlik None.
    `takroriy` bu funksiyada hisobga olinmaydi: mavsum harorati (t_mavsum) chaqiruvchi
    tomonidan `harorat_oylari(ekin, takroriy)` oylari bo'yicha hisoblanadi.
    """
    e = yukla()["ekinlar"][ekin]
    ph, h, ec = e["ph"], e["harorat"], e["ec"]

    sovuqsiz = None
    if e.get("sovuq_sezgir") is True and e.get("gmin") is not None:
        gmin = e["gmin"]
        sovuqsiz = gibrid_model.osuvchi(q.get("sovuqsiz_kun"), 0.5 * gmin, gmin)

    return {
        "ph": _mu_ph(q.get("ph"), ph),
        "gumus": mu_gumus(gumus_foiz(q.get("soc_g_kg"))),
        "tekstura": mu_tekstura(q.get("milliy_sinf")),
        "ec": _mu_ec(q.get("ec"), ec, yukla()["umumiy"].get("ec_usul")),
        "harorat": gibrid_model.trapetsiya(q.get("t_mavsum"), h.get("a"), h.get("b"), h.get("c"), h.get("d")),
        "sovuqsiz": sovuqsiz,
        "issiqlik": _mu_issiqlik(q.get("issiq_ulush"), e.get("issiqlik")) if issiqlik_yoqilgan() else None,
    }
