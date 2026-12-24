"""Gibrid model v2 yadrosi (docs/MODEL.md v2.1): S = 100 * K * min(mu'), gamma = 1.

Ball omillari: pH, ECe, ESP, mavsum harorati, sovuqsiz davr. Organik uglerod va tekstura ballga kirmaydi.
Parametrlar: data/ekin_parametrlari_v2.json. Qiymat yoki parametr yo'q bo'lsa omil None (standart qiymat yo'q).
v1 (gibrid_model.py, ekin_parametrlari.py) taqqoslash uchun o'zgarmaydi.
"""
import json
import math
from functools import lru_cache
from pathlib import Path

import gibrid_model

YOL = Path(__file__).resolve().parent / "data" / "ekin_parametrlari_v2.json"
OMILLAR = ("ph", "ec", "esp", "harorat", "sovuqsiz")
ASOSIY = ("ph", "ec", "harorat")        # bittasi yo'q bo'lsa "ma'lumot to'liq emas"
VETO = frozenset({"ec", "harorat"})
KIRISH = {"ph": "ph", "ec": "ec", "esp": "esp", "harorat": "t_mavsum", "sovuqsiz": "sovuqsiz_kun"}
EC_SHOR_YUVISH = 8.0                    # D04: 8-16 dS/m sinfi
EC_SHORLANMAGAN = 2.0                   # D04: 0-2 dS/m sinfi
EC_DUXOVNIY_OXIRI = 16.0
DUXOVNIY_NUQTALAR = (2.0, 3.0, 6.0, 12.0)


@lru_cache(maxsize=1)
def yukla():
    return json.loads(YOL.read_text(encoding="utf-8"))


def chiziqli(x, nuqtalar):
    """Bo'lakli chiziqli interpolyatsiya; chekkadan tashqarida chekka qiymati. nuqtalar: [(x, y)], x o'suvchi."""
    if x <= nuqtalar[0][0]:
        return nuqtalar[0][1]
    for (x0, y0), (x1, y1) in zip(nuqtalar, nuqtalar[1:]):
        if x <= x1:
            y = y0 + (y1 - y0) * (x - x0) / (x1 - x0)
            return min(max(y, min(y0, y1)), max(y0, y1))     # yaxlitlash xatosi [0, 1] dan chiqarmasin
    return nuqtalar[-1][1]


def mu_ph(x, blok):
    if x is None or blok is None:
        return None
    n = blok["nuqtalar"]
    if blok["tur"] == "trapetsiya":
        return gibrid_model.trapetsiya(x, *n)
    n_s3, s3_s2, s2_s1, s1_s2, s2_s3, s3_n = n
    orta = (s2_s1 + s1_s2) / 2
    yuqori = 7.0 if s1_s2 > 7.0 else orta
    past = min(orta, yuqori)
    egri = [(n_s3 - 0.1, 0.1), (n_s3, 0.5), (s3_s2, 0.7), (s2_s1, 0.9), (past, 1.0)]
    if yuqori > past:
        egri.append((yuqori, 1.0))
    return chiziqli(x, egri + [(s1_s2, 0.9), (s2_s3, 0.7), (s3_n, 0.5), (s3_n + 0.1, 0.1)])


def mu_esp(x, blok):
    if x is None or blok is None:
        return None
    return chiziqli(x, [(0.5 * blok["b90"], 1.0), (blok["b90"], 0.9), (blok["b70"], 0.7), (blok["b50"], 0.5), (100.0, 0.1)])


def ec_duxovniy(ec, blok):
    """Mintaqaviy qiymat (faqat ko'rsatish uchun). Ekin jadvalda yo'q yoki EC > 16 bo'lsa None."""
    if ec is None or not blok.get("duxovniy") or ec > EC_DUXOVNIY_OXIRI:
        return None
    return chiziqli(ec, list(zip(DUXOVNIY_NUQTALAR, [1.0] + [min(k, 1.0) for k in blok["duxovniy"]])))


def oylar(ekin, takroriy=False):
    h = yukla()["ekinlar"][ekin]["harorat"]
    return h["oylar_takroriy"] if takroriy else h["oylar"]


def ekin_mu(ekin, q):
    """q: ph, ec, esp, t_mavsum, sovuqsiz_kun (None bo'lishi mumkin). Noma'lum ekin -> KeyError."""
    e = yukla()["ekinlar"][ekin]
    h, s = e["harorat"], e["sovuq"]
    sovuqsiz = None
    if s["sezgir"] is True and s["gmin"] is not None:
        sovuqsiz = gibrid_model.osuvchi(q.get("sovuqsiz_kun"), 0.5 * s["gmin"], s["gmin"])
    return {
        "ph": mu_ph(q.get("ph"), e["ph"]),
        "ec": gibrid_model.maas_hoffman(q.get("ec"), e["ec"]["t"], e["ec"]["b"]),
        "esp": mu_esp(q.get("esp"), e["esp"]),
        "harorat": gibrid_model.trapetsiya(q.get("t_mavsum"), h["a"], h["b"], h["c"], h["d"]),
        "sovuqsiz": sovuqsiz,
    }


def ball(mu, gamma=None, omillar=OMILLAR):
    """gibrid_model.agregat natijasi, teng vaznlar bilan. gamma berilmasa JSON dagi (1.0). omillar: v3 da kengroq."""
    a = yukla()["agregatsiya"]
    bor = [k for k in omillar if mu.get(k) is not None]
    return gibrid_model.agregat(mu, {k: 1.0 / len(bor) for k in bor}, a["gamma"] if gamma is None else gamma, VETO, a["eps"])


def sinf(S):
    """GAEZ v4 reyting nuqtalari: S1 >= 90, S2 >= 70, S3 >= 50, aks holda N."""
    if S is None:
        return None
    return "S1" if S >= 90 else "S2" if S >= 70 else "S3" if S >= 50 else "N"


def taqqoslash(mu):
    """Taqqoslash modellari (tavsiyada ishlatilmaydi): gamma 0 va 0.5, Khiddir, Storie. Omil yo'q bo'lsa None."""
    asos = ball(mu)
    if asos["S"] is None:
        return {"gamma_0": None, "gamma_05": None, "khiddir": None, "storie": None}
    if asos["K"] == 0:
        return {"gamma_0": 0.0, "gamma_05": 0.0, "khiddir": 0.0, "storie": 0.0}
    eps = yukla()["agregatsiya"]["eps"]
    v = sorted(m if k in VETO else max(m, eps) for k, m in mu.items() if m is not None)
    return {"gamma_0": ball(mu, 0.0)["S"], "gamma_05": ball(mu, 0.5)["S"],
            "khiddir": 100.0 * v[0] * math.sqrt(math.prod(v[1:])), "storie": 100.0 * math.prod(v)}
