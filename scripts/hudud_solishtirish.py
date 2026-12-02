"""T16: hududlar bo'yicha kontrast jadvallari (faqat mavjud natijalar yig'iladi, yangi metrika yo'q).

Har guruh = (nom, natija papkasi, yil filtri, kalibrlash natija papkasi). Chiqish: bitta papkaga 5 ta csv.

python scripts/hudud_solishtirish.py                      # standart 4 guruh (Farg'ona 2015, 2016, Xorazm 2015, Samarqand 2016)
python scripts/hudud_solishtirish.py --guruh "Nom|natija|2015|natija/t06_v131_2015" ...

Kirish nuqtalari = kalibrlash ishlatgan nuqtalar (kalib + test; `kalibrlash.nuqtalarni_yig`).
S = gibrid ball (kalibrlash `ballar.csv`), faol omillar bo'yicha (issiqlik o'chiq).
`min_omil`: nuqtada eng kichik mu li omil; teng bo'lsa har bir teng omil sanaladi; eng kichik mu = 1 bo'lsa "hech biri".
Veto soni: shu ekin uchun veto omillaridan (ph, ec, harorat) birining mu = 0 bo'lgan nuqtalar.
"""
import argparse
import csv
import json
import os
import sys
from typing import Dict, List, Optional, Sequence

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import ekin_parametrlari  # noqa: E402
from scripts import kalibrlash as kb  # noqa: E402
from scripts import ommaviy_hisob  # noqa: E402

N = "validatsiya/natija"
STANDART_GURUHLAR = [
    ("Farg'ona 2015", N, "2015", f"{N}/t06_v131_2015"),
    ("Farg'ona 2016", N, "2016", f"{N}/t06_v131_2016"),
    ("Xorazm 2015", "validatsiya/natija_xorazm", "2015", "validatsiya/natija_xorazm/t06_v131"),
    ("Samarqand 2016", "validatsiya/natija_samarqand", "2016", "validatsiya/natija_samarqand/t06_v131"),
]
KIRISH_KOSATKICH = [("ec", "ec"), ("esp", "esp"), ("ph", "ph"), ("soc_g_kg", "soc_g_kg"), ("milliy_sinf", "milliy_sinf")]
TENGLAR = (0.5, 2.0)
HECH = "hech biri"

KIRISH_U = ["hudud", "korsatkich", "n", "none_soni", "min", "q25", "median", "q75", "max"]
MU_U = ["hudud", "ekin", "omil", "n", "none_soni", "median", "min", "ulush_mu_lt_0.5"]
S_U = ["hudud", "ekin", "n", "median", "q25", "q75", "ulush_S_lt_50", "veto_soni"]
CHEK_U = ["hudud", "ekin", "min_omil", "soni", "ulush", "n_nuqta"]
METRIKA_U = ["hudud", "toplam", "model", "teng", "nuqta_ichi", "nuqta_ichi_q2.5", "nuqta_ichi_q97.5",
             "auc_makro", "auc_q2.5", "auc_q97.5", "n_test_nuqta", "kalib_soni", "test_soni", "gamma"]


def _oqi(yol: str) -> List[dict]:
    with open(yol, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _f(s) -> Optional[float]:
    if isinstance(s, (int, float)) and not isinstance(s, bool):
        return float(s)
    return kb._son(s)


def _stat(x: Sequence[float]) -> dict:
    """min, q25, median, q75, max (chiziqli interpolatsiya); bo'sh bo'lsa None."""
    if len(x) == 0:
        return {"min": None, "q25": None, "median": None, "q75": None, "max": None}
    a = np.asarray(x, dtype=float)
    return {"min": float(a.min()), "q25": float(np.percentile(a, 25)), "median": float(np.median(a)),
            "q75": float(np.percentile(a, 75)), "max": float(a.max())}


def kirish_taqsimot(nom: str, kirish_qator: List[dict], idlar: set) -> List[dict]:
    qatorlar = [q for q in kirish_qator if q["id"] in idlar]
    out = []
    for ustun, belgi in KIRISH_KOSATKICH:
        v = [_f(q.get(ustun)) for q in qatorlar]
        bor = [x for x in v if x is not None]
        out.append({"hudud": nom, "korsatkich": belgi, "n": len(bor), "none_soni": len(v) - len(bor), **_stat(bor)})
    return out


def mu_taqsimot(nom: str, nuqtalar: List[dict]) -> List[dict]:
    out = []
    for ekin in kb.EKINLAR:
        for omil in kb.OMILLAR:
            v = [n["mu"][ekin][omil] for n in nuqtalar if ekin in n["mu"]]
            bor = [x for x in v if x is not None]
            st = _stat(bor)
            out.append({"hudud": nom, "ekin": ekin, "omil": omil, "n": len(bor), "none_soni": len(v) - len(bor),
                        "median": st["median"], "min": st["min"],
                        "ulush_mu_lt_0.5": (sum(x < 0.5 for x in bor) / len(bor)) if bor else None})
    return out


def s_taqsimot(nom: str, ballar_qator: List[dict], nuqtalar: List[dict]) -> List[dict]:
    """ballar_qator: ballar.csv qatorlari (model, ekin, S, id). veto: mu dan (ekin_parametrlari.VETO)."""
    idlar = {n["id"] for n in nuqtalar}
    out = []
    for ekin in kb.EKINLAR:
        s = [_f(q["S"]) for q in ballar_qator if q["model"] == "gibrid" and q["ekin"] == ekin and q["id"] in idlar]
        s = [x for x in s if x is not None]
        st = _stat(s)
        veto = sum(1 for n in nuqtalar if ekin in n["mu"]
                   and any(n["mu"][ekin].get(o) == 0 for o in ekin_parametrlari.VETO))
        out.append({"hudud": nom, "ekin": ekin, "n": len(s), "median": st["median"], "q25": st["q25"],
                    "q75": st["q75"], "ulush_S_lt_50": (sum(x < 50 for x in s) / len(s)) if s else None,
                    "veto_soni": veto})
    return out


def cheklovchi(nom: str, nuqtalar: List[dict]) -> List[dict]:
    out = []
    for ekin in kb.EKINLAR:
        mulist = [n["mu"][ekin] for n in nuqtalar if ekin in n["mu"]]
        sana: Dict[str, int] = {}
        n_nuqta = 0
        for mu in mulist:
            bor = {k: v for k, v in mu.items() if v is not None}
            if not bor:
                continue                                  # hech bir omil yo'q: sanalmaydi
            n_nuqta += 1
            m = min(bor.values())
            if m >= 1.0:
                sana[HECH] = sana.get(HECH, 0) + 1
            else:
                for k, v in bor.items():
                    if v == m:
                        sana[k] = sana.get(k, 0) + 1
        for omil in list(kb.OMILLAR) + [HECH]:
            if sana.get(omil):
                out.append({"hudud": nom, "ekin": ekin, "min_omil": omil, "soni": sana[omil],
                            "ulush": sana[omil] / n_nuqta, "n_nuqta": n_nuqta})
    return out


def _tanla(qatorlar: List[dict], **shart) -> Optional[dict]:
    for q in qatorlar:
        if all(str(q.get(k)) == str(v) for k, v in shart.items()):
            return q
    return None


def metrikalar(nom: str, kalib_papka: str) -> List[dict]:
    """Mavjud kalibrlash natijalaridan: nuqta_ichi (teng 0.5 va 2, 95% oraliq), auc_makro, gibrid - chastota."""
    with open(os.path.join(kalib_papka, "meta.json"), encoding="utf-8") as f:
        meta = json.load(f)
    teng = _oqi(os.path.join(kalib_papka, "teng_sezgirlik.csv"))
    modellar = _oqi(os.path.join(kalib_papka, "modellar_test.csv")) + _oqi(os.path.join(kalib_papka, "modellar_umumiy.csv"))
    farqlar = _oqi(os.path.join(kalib_papka, "farqlar.csv"))
    out = []
    umumiy = {"kalib_soni": meta["nuqtalar_soni"]["kalib"], "test_soni": meta["nuqtalar_soni"]["test"],
              "gamma": meta["gamma"]}
    for toplam in ("toliq", "umumiy"):
        for model in ("gibrid", "chastota"):
            m = _tanla(modellar, model=model, toplam=toplam)
            if m is None:
                continue
            for t in TENGLAR:
                r = next((x for x in teng if x["model"] == model and x["toplam"] == toplam
                          and abs(float(x["teng"]) - t) < 1e-9), None)
                out.append({"hudud": nom, "toplam": toplam, "model": model, "teng": t,
                            "nuqta_ichi": _f(r["nuqta_ichi"]) if r else None,
                            "nuqta_ichi_q2.5": _f(r["q2.5"]) if r else None,
                            "nuqta_ichi_q97.5": _f(r["q97.5"]) if r else None,
                            "auc_makro": _f(m["auc_makro"]), "auc_q2.5": _f(m["auc_q2.5"]),
                            "auc_q97.5": _f(m["auc_q97.5"]), "n_test_nuqta": m["n"], **umumiy})
    # gibrid - chastota: farqlar.csv (teng 0.5; "toliq" to'plam)
    fn = _tanla(farqlar, juft="gibrid-chastota", toplam="toliq", metrika="nuqta_ichi")
    fa = _tanla(farqlar, juft="gibrid-chastota", toplam="toliq", metrika="auc_makro")
    if fn or fa:
        out.append({"hudud": nom, "toplam": "toliq", "model": "gibrid-chastota", "teng": TENGLAR[0],
                    "nuqta_ichi": _f(fn["farq"]) if fn else None,
                    "nuqta_ichi_q2.5": _f(fn["q2.5"]) if fn else None,
                    "nuqta_ichi_q97.5": _f(fn["q97.5"]) if fn else None,
                    "auc_makro": _f(fa["farq"]) if fa else None,
                    "auc_q2.5": _f(fa["q2.5"]) if fa else None, "auc_q97.5": _f(fa["q97.5"]) if fa else None,
                    "n_test_nuqta": None, **umumiy})
    return out


def yig(guruhlar: Sequence[tuple], chiqish: str) -> dict:
    os.makedirs(chiqish, exist_ok=True)
    kir, mu, s, chek, met = [], [], [], [], []
    for nom, natija, yil, kalib_papka in guruhlar:
        nuqtalar, _, _, _ = kb.nuqtalarni_yig(natija, int(yil) if yil else None)
        idlar = {n["id"] for n in nuqtalar}
        kir += kirish_taqsimot(nom, _oqi(os.path.join(natija, "kirish.csv")), idlar)
        mu += mu_taqsimot(nom, nuqtalar)
        s += s_taqsimot(nom, _oqi(os.path.join(kalib_papka, "ballar.csv")), nuqtalar)
        chek += cheklovchi(nom, nuqtalar)
        met += metrikalar(nom, kalib_papka)
    yoz = ommaviy_hisob.csv_yoz
    yoz(os.path.join(chiqish, "kirish_taqsimot.csv"), KIRISH_U, kir)
    yoz(os.path.join(chiqish, "mu_taqsimot.csv"), MU_U, mu)
    yoz(os.path.join(chiqish, "S_taqsimot.csv"), S_U, s)
    yoz(os.path.join(chiqish, "cheklovchi.csv"), CHEK_U, chek)
    yoz(os.path.join(chiqish, "metrikalar.csv"), METRIKA_U, met)
    return {"kirish": kir, "mu": mu, "S": s, "cheklovchi": chek, "metrikalar": met}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--guruh", action="append", default=None, metavar="NOM|NATIJA|YIL|KALIB",
                    help="guruh (takrorlash mumkin); YIL bo'sh bo'lsa filtrsiz. Berilmasa standart 4 guruh")
    ap.add_argument("--chiqish", default="validatsiya/natija_hududlar")
    a = ap.parse_args(argv)
    guruhlar = STANDART_GURUHLAR if not a.guruh else [tuple(g.split("|")) for g in a.guruh]
    if any(len(g) != 4 for g in guruhlar):
        ap.error("--guruh NOM|NATIJA|YIL|KALIB ko'rinishida bo'lishi kerak")
    yig(guruhlar, a.chiqish)
    print(f"Natijalar: {a.chiqish}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
