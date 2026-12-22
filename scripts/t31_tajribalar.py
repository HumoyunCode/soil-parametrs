"""T31: nashr etilgan dala tajribalarida v2.1 balli va haqiqiy hosil (docs/topshiriqlar/T31_nashr_tajribalari.md).

Tajriba ichida pH, harorat va boshqa omillar bir xil deb olinadi, ball faqat EC bo'yicha o'zgaradi.
Ishga tushirish: python -m scripts.t31_tajribalar
"""
import csv
import json
import sys
from itertools import combinations
from pathlib import Path

import numpy as np

ILDIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ILDIZ))
import gibrid_model  # noqa: E402
import gibrid_v2  # noqa: E402

FAYL = ILDIZ / "data" / "t31_tajribalar.json"
KERAKLI_TAJRIBA, BOOTSTRAP, URUG = 8, 1000, 31


def ec_qiymat(v, koef):
    """Mavsum boshi va oxiri bo'lsa o'rtacha, aks holda bori. Ikkalasi ham yo'q bo'lsa None."""
    bor = [x for x in (v["ec_bosh"], v["ec_oxir"]) if x is not None]
    return sum(bor) / len(bor) * koef if bor else None


def qatorlar(t):
    """[(ec, hosil, blok, aniq)]"""
    if "variantlar" in t:
        return [(ec_qiymat(v, t["ec_koef"]), v["hosil"], v["blok"], True) for v in t["variantlar"]]
    with open(ILDIZ / t["nuqtalar"], encoding="utf-8", newline="") as f:
        return [(float(r["ece"]) * t["ec_koef"], float(r["nisbiy_hosil"]), None, r["aniq"] == "1")
                for r in csv.DictReader(f) if r["tajriba"] == t["id"]]


def ball_ec(ekin, ec):
    e = gibrid_v2.yukla()["ekinlar"][ekin]["ec"]
    return gibrid_v2.ball({"ec": gibrid_model.maas_hoffman(ec, e["t"], e["b"])})["S"]


def juft_moslik(q, ball):
    """(moslik ulushi, juftliklar soni, ballar teng bo'lganlar ulushi). Faqat bir blok ichida, EC va hosil farq qilsa."""
    s = []
    for (a, sa), (b, sb) in combinations(list(zip(q, ball)), 2):
        if a[2] == b[2] and a[0] != b[0] and a[1] != b[1]:
            s.append(0.5 if sa == sb else float((sa > sb) == (a[1] > b[1])))
    return (float(np.mean(s)), len(s), float(np.mean([x == 0.5 for x in s]))) if s else (None, 0, None)


def nisbiy(q):
    eng = {}
    for _, h, b, _ in q:
        eng[b] = max(eng.get(b, 0), h)
    return [h / eng[b] for _, h, b, _ in q]


def mae(q, mu):
    """mu None bo'lgan nuqtalar tashlanadi; qaytadi (MAE, n)."""
    d = [abs(m - y) for m, y in zip(mu, nisbiy(q)) if m is not None]
    return (float(np.mean(d)), len(d)) if d else (None, 0)


def hisobla(t, q=None):
    q = qatorlar(t) if q is None else q
    blok = gibrid_v2.yukla()["ekinlar"][t["ekin"]]["ec"]
    fao = [gibrid_model.maas_hoffman(x[0], blok["t"], blok["b"]) for x in q]
    dux = [gibrid_v2.ec_duxovniy(x[0], blok) for x in q]
    e1, n, teng = juft_moslik(q, [ball_ec(t["ekin"], x[0]) for x in q])
    # FAO va Duxovniy faqat ikkalasi ham bor nuqtalarda solishtiriladi
    um = [i for i, m in enumerate(dux) if m is not None]
    qu = nisbiy(q)
    umumiy = lambda m: float(np.mean([abs(m[i] - qu[i]) for i in um])) if um else None
    return {"id": t["id"], "ekin": t["ekin"], "n": len(q), "ec_min": min(x[0] for x in q), "ec_max": max(x[0] for x in q),
            "e1": e1, "juft": n, "teng": teng, "mae_fao": mae(q, fao)[0], "mae_fao_umumiy": umumiy(fao), "mae_dux": umumiy(dux),
            "ortiqcha_fao": float(np.mean([m - y for m, y in zip(fao, qu)]))}


def sinf_nisbati(x):
    """O'rtacha sho'r / kuchsiz sho'r hosil nisbati: (kuzatilgan, FAO, Duxovniy). Sinf o'rtasi 6 va 3 dS/m (D04).

    EC o'lchanmagan, shuning uchun bu E1 va E2 ga kirmaydi.
    """
    e = gibrid_v2.yukla()["ekinlar"][x["ekin"]]["ec"]
    fao = [gibrid_model.maas_hoffman(c, e["t"], e["b"]) for c in (6.0, 3.0)]
    dux = [gibrid_v2.ec_duxovniy(c, e) for c in (6.0, 3.0)]
    return x["hosil"]["ortacha"] / x["hosil"]["kuchsiz"], fao[0] / fao[1], None if None in dux else dux[0] / dux[1]


def bootstrap(e1):
    e1 = np.array(e1, float)
    r = np.random.default_rng(URUG).integers(0, len(e1), (BOOTSTRAP, len(e1)))
    return float(e1.mean()), tuple(float(x) for x in np.percentile(e1[r].mean(1), [2.5, 97.5]))


def xulosa(e1):
    m, (past, _) = bootstrap(e1)
    if len(e1) < KERAKLI_TAJRIBA:
        return "dalil yetarli emas"
    return "o'tdi" if past > 0.5 else "o'tmadi"


def main():
    d = json.loads(FAYL.read_text(encoding="utf-8"))
    f = lambda x: "—" if x is None else f"{x:.3f}"
    print("id ekin n ECe E1 juft teng | MAE FAO | umumiy nuqtalarda FAO / Duxovniy | FAO - hosil")
    natija = {}
    for t in d["tajribalar"]:
        r = natija[t["id"]] = {**hisobla(t), "guruh": t["guruh"]}
        print(r["id"], r["ekin"], r["n"], f"{r['ec_min']:.2f}-{r['ec_max']:.2f}", f(r["e1"]), r["juft"], f(r["teng"]), "|", f(r["mae_fao"]), "|", f(r["mae_fao_umumiy"]), "/", f(r["mae_dux"]), "|", f(r["ortiqcha_fao"]))
    for nom, g in (("asosiy", ("asosiy",)), ("asosiy + shartli", ("asosiy", "shartli"))):
        e = [r["e1"] for r in natija.values() if r["guruh"] in g]
        m, oraliq = bootstrap(e)
        print(f"{nom}: {len(e)} tajriba, E1 = {m:.3f} ({oraliq[0]:.3f}-{oraliq[1]:.3f}) -> {xulosa(e) if g == ("asosiy",) else "xulosa chiqarilmaydi (o'lchangan ECe tasdiqlanmagan)"}")
    print("sezgirlik:")
    T = {t["id"]: t for t in d["tajribalar"]}
    for nom, t, sh in (("P1 EC=0 nuqtalarsiz", "P1", lambda x: x[0] > 0.05), ("P1 hosili nol 2 dalasiz", "P1", lambda x: x[1] > 0),
                       ("P2 yopiq nuqtalarsiz", "P2", lambda x: x[3])):
        r = hisobla(T[t], [x for x in qatorlar(T[t]) if sh(x)])
        print(" ", nom, r["n"], f(r["e1"]), f(r["mae_fao_umumiy"]), f(r["mae_dux"]))
    for k in (1.0, 2.0, 3.0):
        r = hisobla({**T["J1"], "ec_koef": k})
        print("  J1 koeffitsiyent", k, f(r["e1"]), f(r["mae_fao"]))
    q = qatorlar(T["P2"])
    for a, b in ((4, 5), (5, 7.7), (7.7, 12)):
        y = [x[1] for x in q if a <= x[0] < b]
        print(f"  P2 ECe {a}-{b}: n={len(y)} nisbiy hosil o'rtacha {np.mean(y):.2f}")
    r = hisobla(T["BG1"], [x for x in qatorlar(T["BG1"]) if x[0] < 12])
    print("  BG1 ECe < 12", r["n"], f(r["e1"]), f(r["mae_fao_umumiy"]), f(r["mae_dux"]))
    print("sinf bo'yicha (EC o'lchanmagan, hisobga kirmaydi): o'rtacha/kuchsiz hosil nisbati, FAO, Duxovniy")
    for x in d["sinf_boyicha"]["qatorlar"]:
        print(" ", x["ekin"], x["joy"], *(f(v) for v in sinf_nisbati(x)))


if __name__ == "__main__":
    main()
