"""Gibrid model yadrosi: Veto + Libix + WGM (docs/MODEL.md).

Hamma funksiyalar sof: I/O, tarmoq va global holat yo'q.
Ma'lumot yo'q bo'lsa qiymat None bo'ladi va hisobdan chiqariladi (jim standart yo'q).
"""
from __future__ import annotations

import math


def trapetsiya(x, a, b, c, d):
    """Trapetsiya a'zolik funksiyasi. x yoki chegaralardan biri None bo'lsa None."""
    if x is None or a is None or b is None or c is None or d is None:
        return None
    if b <= x <= c:
        return 1.0
    if x <= a or x >= d:
        return 0.0
    if x < b:
        return (x - a) / (b - a)  # x > a va x < b, demak b > a
    return (d - x) / (d - c)      # x > c va x < d, demak d > c


def osuvchi(x, a, b):
    """O'suvchi a'zolik: x<=a -> 0, x>=b -> 1, oraliqda chiziqli."""
    if x is None or a is None or b is None:
        return None
    if x <= a:
        return 0.0
    if x >= b:
        return 1.0
    return (x - a) / (b - a)


def maas_hoffman(ec, t, b):
    """Maas-Hoffman sho'rlanishga chidamlilik: ec<=t -> 1, aks holda max(0, 1-b*(ec-t)/100)."""
    if ec is None or t is None or b is None:
        return None
    if ec <= t:
        return 1.0
    return max(0.0, 1.0 - b * (ec - t) / 100.0)


def agregat(mu, w, gamma, veto, eps=0.05):
    """Veto + Libix + WGM agregatsiyasi.

    S = 100 * K * min(mu')^gamma * WGM^(1-gamma).
    """
    if not 0.0 <= gamma <= 1.0:
        raise ValueError(f"gamma [0, 1] oralig'ida bo'lishi kerak: {gamma}")
    for nom, v in w.items():
        if v < 0:
            raise ValueError(f"vazn manfiy bo'lmasligi kerak: {nom}={v}")
    for nom, m in mu.items():
        if m is None:
            continue  # ma'lumot yo'q: vazn bo'lmasa ham jim o'tkaziladi
        if nom not in w:
            raise ValueError(f"omil uchun vazn berilmagan: {nom}")
        if not 0.0 <= m <= 1.0:
            raise ValueError(f"mu [0, 1] oralig'ida bo'lishi kerak: {nom}={m}")

    # Faqat mu bor omillar; tartib w dagi tartib bo'yicha.
    mavjud = [k for k in w if mu.get(k) is not None]
    yoq = [k for k in w if mu.get(k) is None]
    yoq += [k for k, m in mu.items() if m is None and k not in w]

    natija = {
        "S": None,
        "K": None,
        "veto_sababi": None,
        "min_omil": None,
        "wgm": None,
        "vaznlar": {},
        "yoq_omillar": yoq,
    }
    if not mavjud:
        return natija

    jami = sum(w[k] for k in mavjud)
    if jami <= 0:
        raise ValueError("mavjud omillarning vazni yig'indisi 0: normallab bo'lmaydi")
    vaznlar = {k: w[k] / jami for k in mavjud}
    natija["vaznlar"] = vaznlar

    # Veto: birinchi mu = 0 bo'lgan veto omili.
    for k in mavjud:
        if k in veto and mu[k] == 0:
            natija.update(S=0.0, K=0, veto_sababi=k, min_omil=k)
            return natija

    mup = {k: (mu[k] if k in veto else max(mu[k], eps)) for k in mavjud}
    min_omil = min(mavjud, key=lambda k: mup[k])
    min_mu = mup[min_omil]
    wgm = math.exp(sum(vaznlar[k] * math.log(mup[k]) for k in mavjud))
    S = 100.0 * min_mu ** gamma * wgm ** (1.0 - gamma)

    natija.update(S=S, K=1, min_omil=min_omil, wgm=wgm)
    return natija


def teng_ball_kaliti(qiymatlar, chegaralar):
    """D = o'rtacha(|x - m| / (c - b)), m = (b + c)/2.

    Faqat x bor va c > b bo'lgan omillar olinadi. Hech biri mos kelmasa None.
    """
    d_lar = []
    for nom, x in qiymatlar.items():
        if x is None or nom not in chegaralar:
            continue
        _, b, c, _ = chegaralar[nom]
        if b is None or c is None or not c > b:
            continue
        m = (b + c) / 2.0
        d_lar.append(abs(x - m) / (c - b))
    if not d_lar:
        return None
    return sum(d_lar) / len(d_lar)


def tartiblash(natijalar, farq=0.5):
    """Ekinlarni S kamayish tartibida joylaydi.

    Guruh boshining S qiymati bilan farqi < farq bo'lgan ekinlar bir guruhga kiradi;
    farq >= farq bo'lsa yangi guruh boshlanadi. Guruh ichida D o'sish tartibida
    turadi (D None bo'lsa guruh oxirida).
    S None bo'lganlar oxirida, kiritish tartibini saqlagan holda turadi.
    """
    bor = [r for r in natijalar if r.get("S") is not None]
    yoq = [r for r in natijalar if r.get("S") is None]
    bor.sort(key=lambda r: -r["S"])

    def d_kalit(r):
        d = r.get("D")
        return (d is None, d if d is not None else 0.0)

    chiqish = []
    guruh = []
    for r in bor:
        if guruh and guruh[0]["S"] - r["S"] >= farq:
            chiqish.extend(sorted(guruh, key=d_kalit))
            guruh = []
        guruh.append(r)
    chiqish.extend(sorted(guruh, key=d_kalit))
    return chiqish + yoq
