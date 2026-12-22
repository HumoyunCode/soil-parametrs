"""T20: GAEZ v5 (sug'oriladigan, yuqori input, HILM, 2001-2020, AgERA5) bilan validatsiya nuqtalarida solishtirish.

    python scripts/t20_gaez.py [--chiqish validatsiya/natija_t20] [--t19 validatsiya/natija_t19] [--qayta]

Ochiq bucket: gs://fao-gismgr-gaez-v5-data (HTTP range, rasterio /vsicurl/). Faqat nuqta qiymatlari o'qiladi.
Qatlamlar (RES05, 30 arc-sekund): SXX30AS (SI, int16 0..10000, SI/100 = 0..100) va YCX30AS (hosil, float32, kg/ha;
qatlam ta'rifi hujjatdan tasdiqlanmagan, Humoyun ko'rsatmasi bo'yicha olindi). Nodata (-9) va manfiy qiymatlar None.
Ekin kodlari (CROP-RES05): g'o'za COT, kuzgi bug'doy WHE (GAEZ da bug'doy kuzgi/bahorgi ajratilmagan), makkajo'xori MZE,
sholi RCW (wetland), kartoshka WPO, beda ALF.

Hosil ekinlar aro mutlaq (kg/ha) solishtirilmaydi: nisbiy hosil = 100 * hosil / (shu ekin hosilining 95-persentili,
barcha validatsiya nuqtalari bo'yicha). Bu normallash tanlovi hisobotda aytiladi.
Metrika: kalibrlash.py dagi nuqta_ichi (teng ball chegarasi 0.5), faqat test qismi, blok-bootstrap (1000, seed 42).
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from datetime import date
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from scripts import kalibrlash as kb  # noqa: E402

BASE = "https://storage.googleapis.com/fao-gismgr-gaez-v5-data/DATA/GAEZ-V5/MAPSET/"
KOD = {"g'o'za": "COT", "kuzgi bug'doy": "WHE", "makkajo'xori": "MZE", "sholi": "RCW", "kartoshka": "WPO", "beda": "ALF"}
QATLAM = {"si": "SXX30AS", "hosil": "YCX30AS"}
SLUGLAR = [("f2015", "Farg'ona 2015"), ("f2016", "Farg'ona 2016"), ("xorazm2015", "Xorazm 2015"),
           ("samarqand2016", "Samarqand 2016")]
TOR4 = ("g'o'za", "kuzgi bug'doy", "makkajo'xori", "beda")   # Farg'onada SI bir xil chiqadi deb aytilgan ekinlar
BOOT, SEED = 1000, 42


def url(qatlam: str, kod: str) -> str:
    ms = f"RES05-{QATLAM[qatlam]}"
    return f"/vsicurl/{BASE}{ms}/GAEZ-V5.{ms}.HP0120.AGERA5.HIST.{kod}.HILM.tif"


def oqi_gaez(nuqtalar: List[dict]) -> List[dict]:
    """nuqtalar = [{slug, id, lat, lon}] -> [{slug, id, ekin, si_x100, hosil}] (None = nodata)."""
    import rasterio
    coords = [(n["lon"], n["lat"]) for n in nuqtalar]
    qiym: Dict[tuple, Optional[float]] = {}
    for ekin, kod in KOD.items():
        for q in QATLAM:
            with rasterio.open(url(q, kod)) as s:
                v = [float(x[0]) for x in s.sample(coords)]
                nd = s.nodata
            for n, x in zip(nuqtalar, v):
                qiym[(n["slug"], n["id"], ekin, q)] = None if (x == nd or x < 0 or np.isnan(x)) else x
    return [{"slug": n["slug"], "id": n["id"], "ekin": e, "si_x100": qiym[(n["slug"], n["id"], e, "si")],
             "hosil": qiym[(n["slug"], n["id"], e, "hosil")]} for n in nuqtalar for e in KOD]


def _oqi(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def nuqtalar_royxati(t19: str) -> List[dict]:
    out = []
    for slug, _ in SLUGLAR:
        idlar = {r["id"] for r in _oqi(os.path.join(t19, "baza", slug, "t06", "ballar.csv"))}
        for k in _oqi(os.path.join(t19, "baza", slug, "kirish.csv")):
            if k["id"] in idlar:
                out.append({"slug": slug, "id": k["id"], "lat": float(k["lat"]), "lon": float(k["lon"])})
    return out


def gaez_df(gaez: pd.DataFrame, p95: Dict[str, float], idlar_qism: pd.DataFrame, slug: str) -> pd.DataFrame:
    """ballar.csv ko'rinishidagi qatorlar: model gaez_si va gaez_hosil."""
    g = gaez[gaez["slug"] == slug]
    qat = []
    for _, r in g.iterrows():
        if r["id"] not in idlar_qism.index:
            continue
        m = idlar_qism.loc[r["id"]]
        si = None if pd.isna(r["si_x100"]) else r["si_x100"] / 100.0
        h = None if pd.isna(r["hosil"]) else 100.0 * r["hosil"] / p95[r["ekin"]]
        for model, s in (("gaez_si", si), ("gaez_hosil", h)):
            qat.append({"id": r["id"], "qism": m["qism"], "blok": m["blok"], "kuzatilgan": m["kuzatilgan"],
                        "model": model, "ekin": r["ekin"], "S": s, "D": None})
    return pd.DataFrame(qat, columns=kb.BALLAR_USTUNLAR + ["D"])


def tahlil(t19: str, gaez: pd.DataFrame, p95: Dict[str, float]) -> tuple:
    ich, spe, teng = [], [], []
    for slug, hudud in SLUGLAR:
        bal = {}
        for v, model in (("baza", "gibrid"), ("A", "gibrid"), ("baza", "chastota")):
            d = pd.read_csv(os.path.join(t19, v, slug, "t06", "ballar.csv"))
            d = d[d["model"] == model].copy()
            d["model"] = {"baza": "gibrid_eski", "A": "gibrid_A"}[v] if model == "gibrid" else "chastota"
            bal[d["model"].iloc[0]] = d
        asos = pd.concat(bal.values(), ignore_index=True)
        qism = asos.drop_duplicates("id").set_index("id")[["qism", "blok", "kuzatilgan"]]
        gz = gaez_df(gaez, p95, qism, slug)
        for c in ("S", "D"):
            gz[c] = pd.to_numeric(gz[c]).astype(float)
        df = pd.concat([asos, gz], ignore_index=True)
        test = df[df["qism"] == "test"]
        modellar = ["gibrid_eski", "gibrid_A", "chastota", "gaez_si", "gaez_hosil"]
        idlar, namunalar = kb._namunalar(test, BOOT, SEED)
        nich, boot = {}, {}
        for m in modellar:
            S, _, obs, _ = kb._massivlar(test, m, idlar)
            nich[m] = kb._nuqta_ichi(S, obs)
            boot[m] = np.array([kb._nuqta_ichi(S[ix], obs[ix]) for ix in namunalar])
            lo, hi = kb._oraliq(boot[m])
            ich.append({"hudud": hudud, "model": m, "n_test": len(idlar), "nuqta_ichi": nich[m], "q2.5": lo, "q97.5": hi})
        for a, b in (("gibrid_eski", "gaez_si"), ("gibrid_A", "gaez_si"), ("gibrid_eski", "gaez_hosil"),
                     ("gibrid_A", "gaez_hosil"), ("gaez_si", "chastota"), ("gaez_hosil", "chastota")):
            lo, hi = kb._oraliq(boot[a] - boot[b])
            ich.append({"hudud": hudud, "model": f"{a}-{b}", "n_test": len(idlar), "nuqta_ichi": nich[a] - nich[b],
                        "q2.5": lo, "q97.5": hi})
        # barcha nuqtalarda: ekin ichida Spearman va SI tengligi
        S_si = df[df["model"] == "gaez_si"].pivot(index="id", columns="ekin", values="S")
        for ekin in KOD:
            for m in ("gibrid_eski", "gibrid_A"):
                a = df[(df["model"] == m) & (df["ekin"] == ekin)].set_index("id")["S"]
                for ql in ("gaez_si", "gaez_hosil"):
                    b = df[(df["model"] == ql) & (df["ekin"] == ekin)].set_index("id")["S"]
                    j = pd.concat([a, b], axis=1, keys=["a", "b"]).dropna()
                    ok = len(j) > 2 and j["a"].nunique() > 1 and j["b"].nunique() > 1
                    spe.append({"hudud": hudud, "ekin": ekin, "model": m, "gaez": ql, "n": len(j),
                                "spearman": float(j["a"].rank().corr(j["b"].rank())) if ok else None})
        s6 = S_si.dropna()
        s4 = s6[list(TOR4)]
        teng.append({"hudud": hudud, "n_nuqta": len(s6),
                     "ulush_4_ekin_SI_teng(<0.5)": float(((s4.max(axis=1) - s4.min(axis=1)) < 0.5).mean()),
                     "ulush_6_ekin_SI_oraliq<2": float(((s6.max(axis=1) - s6.min(axis=1)) < 2).mean()),
                     "SI_o'rtacha": {e: float(s6[e].mean()) for e in KOD}})
    return ich, spe, teng


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--chiqish", default="validatsiya/natija_t20")
    ap.add_argument("--t19", default="validatsiya/natija_t19")
    ap.add_argument("--qayta", action="store_true", help="GAEZ keshini qayta yuklash")
    a = ap.parse_args(argv)
    os.makedirs(a.chiqish, exist_ok=True)
    kesh = os.path.join(a.chiqish, "gaez_nuqtalar.csv")
    if a.qayta or not os.path.exists(kesh):
        nq = nuqtalar_royxati(a.t19)
        pd.DataFrame(oqi_gaez(nq)).to_csv(kesh, index=False)
    gaez = pd.read_csv(kesh, dtype={"id": str})
    gaez["id"] = gaez["id"].astype(str)
    p95 = {e: float(np.nanpercentile(g["hosil"], 95)) for e, g in gaez.groupby("ekin")}
    ich, spe, teng = tahlil(a.t19, gaez, p95)
    pd.DataFrame(ich).to_csv(os.path.join(a.chiqish, "nuqta_ichi_gaez.csv"), index=False)
    pd.DataFrame(spe).to_csv(os.path.join(a.chiqish, "spearman_gaez.csv"), index=False)
    with open(os.path.join(a.chiqish, "meta.json"), "w", encoding="utf-8") as f:
        json.dump({"sana": date.today().isoformat(), "qatlamlar": QATLAM, "kodlar": KOD, "hosil_p95_kg_ga": p95,
                   "si_teng": teng, "bootstrap": BOOT, "seed": SEED, "manba": "gs://fao-gismgr-gaez-v5-data, HILM, HP0120, AGERA5, HIST"},
                  f, ensure_ascii=False, indent=1)
    print(f"Tayyor: {a.chiqish}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
