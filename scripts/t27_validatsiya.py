"""T27: gibrid v2 ni ko'rilmagan Remelgado nuqtalarida va GAEZ v5 bilan tekshirish.

Bayonnoma (natijadan oldin yozilgan): docs/topshiriqlar/T27_validatsiya.md.

    python scripts/t27_validatsiya.py --shp <CAWa_CropType_samples.shp> [--chiqish validatsiya/natija_t27]

Nuqta kirishlari (kirish.csv) va GAEZ qiymatlari (gaez.csv) keshlanadi; --qayta ikkalasini yangilaydi.
"""
import argparse
import collections
import csv
import glob
import json
import logging
import math
import os
import random
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import ekin_parametrlari  # noqa: E402
import gibrid_model  # noqa: E402
import gibrid_tavsiya  # noqa: E402
import gibrid_v2  # noqa: E402
from scripts import kalibrlash as kb, ommaviy_hisob as oh, t20_gaez as t20  # noqa: E402

GURUHLAR = {"qashqadaryo2018": ("Kashkadarya", "2018"), "fargona2017": ("Fergana", "2017"),
            "fargona2018": ("Fergana", "2018"), "samarqand2016": ("Samarkand", "2016"), "xorazm2015": ("Khorezm", "2015")}
ASOSIY = "qashqadaryo2018"
KOPI, KATAK, SEED, BOOT = 150, 0.0025, 42, 1000
EKIN14 = list(gibrid_v2.yukla()["ekinlar"])
EKIN6 = list(kb.EKINLAR)
EKIN4 = list(kb.UMUMIY_EKINLAR)
MODELLAR14 = ("v2", "gamma_0", "gamma_05", "khiddir", "storie", "chastota")


def belgi_ekin(label):
    """label_1 -> ekilgan ekin (bayonnoma bo'yicha) yoki None."""
    if label == "wheat" or label.startswith("wheat-"):
        return "kuzgi bug'doy"
    return {"cotton": "g'o'za", "cotton-other": "g'o'za", "maize": "makkajo'xori", "rice": "sholi",
            "rice-vegetables": "sholi", "alfalfa": "beda", "carrots": "sabzi"}.get(label)


def ishlatilgan():
    """Avvalgi nuqtalar: (fid to'plami, ekin ulushlari)."""
    fid, soni = set(), collections.Counter()
    for f in glob.glob(os.path.join(ROOT, "validatsiya", "nuqtalar_*.csv")):
        for q in csv.DictReader(open(f, encoding="utf-8-sig")):
            if q.get("fid"):
                fid.add(int(q["fid"]))
                if q["ekin"] in EKIN14:
                    soni[q["ekin"]] += 1
    jami = sum(soni.values())
    return fid, {e: soni[e] / jami for e in EKIN14}


def tanla(yozuvlar, chiqar):
    """yozuvlar: [{fid, guruh, ekin, lat, lon}] -> tanlangan nuqtalar (katak bo'yicha yagona, ekin kvotasi, blok)."""
    rng, out = random.Random(SEED), []
    for g in GURUHLAR:
        for ekin in EKIN14:
            xs = [y for y in yozuvlar if y["guruh"] == g and y["ekin"] == ekin and y["fid"] not in chiqar]
            rng.shuffle(xs)
            kataklar, olingan = set(), []
            for y in xs:
                k = (math.floor(y["lat"] / KATAK), math.floor(y["lon"] / KATAK))
                if k not in kataklar and len(olingan) < KOPI:
                    kataklar.add(k)
                    olingan.append(y)
            out += olingan
    for y in out:
        kx = 111.32 * math.cos(math.radians(40.0))
        y["blok"] = f"{y['guruh']}_{math.floor(y['lon'] * kx / 10)}_{math.floor(y['lat'] * 110.95 / 10)}"
    return out


def shp_oqi(shp):
    import shapefile
    from shapely.geometry import shape
    teskari, out = {v: k for k, v in GURUHLAR.items()}, []
    with shapefile.Reader(shp) as r:
        for i, sr in enumerate(r.iterShapeRecords()):
            g, ekin = teskari.get((sr.record["region"], str(sr.record["year"]))), belgi_ekin(sr.record["label_1"])
            if g is None or ekin is None:
                continue
            p = shape(sr.shape.__geo_interface__).representative_point()
            out.append({"fid": i, "guruh": g, "ekin": ekin, "label_1": sr.record["label_1"],
                        "yil": int(sr.record["year"]), "lat": round(p.y, 6), "lon": round(p.x, 6)})
    return out


def hisobla(nuqtalar):
    """Tuproq, EC, ESP, iqlim (v2 kirishlari), v1 va kosinus ballari. Tuproq 4 oqimda, qolgani ketma-ket."""
    def tuproq(n):
        try:
            return oh.tuproq_standart(n["lat"], n["lon"])
        except Exception as e:  # noqa: BLE001  (nuqta chiqariladi, sabab yoziladi)
            return e
    with ThreadPoolExecutor(4) as ex:
        profillar = list(ex.map(tuproq, nuqtalar))
    prm, chiq = gibrid_tavsiya.agregatsiya_parametrlari(), []
    for n, pr in zip(nuqtalar, profillar):
        def olish(lat, lon, _pr=pr):
            if isinstance(_pr, Exception):
                raise _pr
            return _pr
        r = oh.nuqta_hisobla(dict(n, id=str(n["fid"])), tuproq_olish=olish)
        k = r["kirish"]
        q = dict(n, holat=k["holat"], iqlim_holat=k["iqlim_holat"])
        q.update({x: k.get(x) for x in ["ph", "soc_g_kg", "milliy_sinf", "ec", "esp", "sovuqsiz_kun"] + [f"t{m:02d}" for m in range(1, 13)]})
        for m in r["mu"]:
            if not m["takroriy"]:
                mu = {o: m[f"mu_{o}"] for o in kb.OMILLAR}
                bor = [o for o in mu if mu[o] is not None]
                q["v1_" + m["ekin"]] = gibrid_model.agregat(mu, {o: 1 / len(bor) for o in bor}, prm["gamma"],
                                                            ekin_parametrlari.VETO, prm["eps"])["S"]
        for p in r["portal"]:
            e = kb.portal_ekin_nomi(p["ekin"])
            if e in EKIN4 and p["S_final"] is not None and not p["ekin"].lower().endswith("(takroriy)"):
                q["kosinus_" + e] = 100 * p["S_final"]
        chiq.append(q)
    return pd.DataFrame(chiq)


def _none(v):
    return None if v is None or (isinstance(v, float) and math.isnan(v)) else v


def v2_mu(r, e):
    """kirish.csv qatori (dict) va ekin -> v2 mu."""
    oy = gibrid_v2.oylar(e)
    ts = [_none(r[f"t{m:02d}"]) for m in oy] if oy else [None]
    q = {k: _none(r[k]) for k in ("ph", "ec", "esp", "sovuqsiz_kun")}
    q["t_mavsum"] = None if None in ts else sum(ts) / len(ts)
    return gibrid_v2.ekin_mu(e, q)


def v2_ballari(df):
    """{model: DataFrame[ekin]} v2 va taqqoslash modellari; oxirida to'liq emas belgisi."""
    out = {m: [] for m in ("v2", "gamma_0", "gamma_05", "khiddir", "storie")}
    toliq = []
    for r in df.to_dict("records"):
        qat, tq = {m: {} for m in out}, {}
        for e in EKIN14:
            mu = v2_mu(r, e)
            tq[e] = all(mu[k] is not None for k in gibrid_v2.ASOSIY)
            qat["v2"][e] = gibrid_v2.ball(mu)["S"]
            for m, s in gibrid_v2.taqqoslash(mu).items():
                qat[m][e] = s
        for m in out:
            out[m].append(qat[m])
        toliq.append(tq)
    return {m: pd.DataFrame(v, columns=EKIN14).astype(float) for m, v in out.items()}, pd.DataFrame(toliq, columns=EKIN14)


def cheklovchi(df):
    """Har nuqta va ekin uchun cheklovchi omil (hamma mu = 1 bo'lsa "yo'q")."""
    qat = []
    for r in df.to_dict("records"):
        d = {}
        for e in EKIN14:
            mu = v2_mu(r, e)
            a = gibrid_v2.ball(mu)
            d[e] = a["min_omil"] if a["min_omil"] and mu[a["min_omil"]] < 1 else "yo'q"
        qat.append(d)
    return pd.DataFrame(qat, columns=EKIN14)


def gaez_oqi(df):
    import rasterio
    kod = dict(t20.KOD)
    t24 = json.load(open(os.path.join(ROOT, "data", "yangi_ekinlar_t24.json"), encoding="utf-8"))["ekinlar"]
    kod.update({e: r["gaez_v5_kod"] for e, r in t24.items() if r["gaez_v5_kod"]})
    xy = list(zip(df["lon"], df["lat"]))

    def bitta(e):
        with rasterio.open(t20.url("si", kod[e])) as s:
            v = np.array([float(x[0]) for x in s.sample(xy)])
            return e, np.where((v == s.nodata) | (v < 0), np.nan, v / 100.0)
    with ThreadPoolExecutor(4) as ex:
        return pd.DataFrame(dict(ex.map(bitta, [e for e in EKIN14 if e in kod])), index=df.index)


# ---------------------------------------------------------------- metrikalar
def yaroqli_qator(S, obs):
    """(ekilgan ekin S >= 50, boshqa ekinlarda S >= 50 ulushi) har nuqta uchun; ball yo'q -> NaN."""
    a, b = np.full(len(obs), np.nan), np.full(len(obs), np.nan)
    for i, o in enumerate(obs):
        bosh = np.delete(S[i], o)
        bosh = bosh[~np.isnan(bosh)]
        if not np.isnan(S[i, o]) and len(bosh):
            a[i], b[i] = S[i, o] >= 50, np.mean(bosh >= 50)
    return a, b


def spearman_qator(A, B):
    """Har nuqtada ekinlar bo'yicha Spearman (o'rtacha rang); 3 tadan kam juft yoki o'zgarmas qator -> NaN."""
    out = np.full(len(A), np.nan)
    for i in range(len(A)):
        ok = ~np.isnan(A[i]) & ~np.isnan(B[i])
        a, b = pd.Series(A[i][ok]).rank(), pd.Series(B[i][ok]).rank()
        if ok.sum() >= 3 and a.nunique() > 1 and b.nunique() > 1:
            out[i] = a.corr(b)
    return out


def oraliq(x, blok):
    """Nuqta qiymatlari o'rtachasi va blok-bootstrap 95 % oralig'i."""
    x, blok = np.asarray(x, float), np.asarray(blok)
    ok = ~np.isnan(x)
    if not ok.any():
        return {"n": 0, "qiymat": None, "q2.5": None, "q97.5": None}
    kod, nomlar = pd.factorize(blok[ok])
    yig, soni = np.bincount(kod, x[ok]), np.bincount(kod)
    ix = np.random.default_rng(SEED).integers(0, len(nomlar), (BOOT, len(nomlar)))
    b = yig[ix].sum(1) / soni[ix].sum(1)
    return {"n": int(ok.sum()), "bloklar": len(nomlar), "qiymat": float(x[ok].mean()),
            "q2.5": float(np.percentile(b, 2.5)), "q97.5": float(np.percentile(b, 97.5))}


def tahlil(df, ballar, toliq, gaez, ulush):
    qat = []
    for g in GURUHLAR:
        m = (df["guruh"] == g).to_numpy()
        ekin, blok = df["ekin"].to_numpy()[m], df["blok"].to_numpy()[m]

        def qosh(korsatkich, model, toplam, x, _g=g, _b=blok):
            qat.append({"guruh": _g, "korsatkich": korsatkich, "model": model, "toplam": toplam, **oraliq(x, _b)})

        def ichi(S, ekinlar):
            c, ok = np.full(len(ekin), np.nan), np.isin(ekin, ekinlar)
            c[ok] = kb.nuqta_ichi_c(S[ok], np.array([ekinlar.index(e) for e in ekin[ok]], dtype=int))
            return c

        S14 = {k: v.to_numpy()[m] for k, v in ballar.items()}
        S14["chastota"] = np.tile([100 * ulush[e] for e in EKIN14], (m.sum(), 1))
        obs = np.array([EKIN14.index(e) for e in ekin])
        a, b = yaroqli_qator(S14["v2"], obs)
        qosh("yaroqli", "v2", "14", a)
        qosh("yaroqli_boshqa", "v2", "14", b)
        qosh("farq_yaroqli", "v2", "14", a - b)
        for k in MODELLAR14:
            qosh("nuqta_ichi", k, "14", ichi(S14[k], EKIN14))
        c = ichi(S14["v2"], EKIN14)
        for e in EKIN14:
            if (ekin == e).any():
                qosh("nuqta_ichi_ekin", "v2", e, np.where(ekin == e, c, np.nan))
        qat.append({"guruh": g, "korsatkich": "nuqta_ichi_makro", "model": "v2", "toplam": "14", "n": int(len(c)),
                    "qiymat": float(np.mean([np.nanmean(c[ekin == e]) for e in set(ekin) if not np.isnan(c[ekin == e]).all()]))})
        St = np.where(toliq.to_numpy()[m], S14["v2"], np.nan)
        qosh("nuqta_ichi", "v2", "faqat to'liq", ichi(St, EKIN14))

        j6 = [EKIN14.index(e) for e in EKIN6]
        s6 = {"v2": S14["v2"][:, j6], "chastota": S14["chastota"][:, j6],
              "v1": df.loc[m, ["v1_" + e for e in EKIN6]].to_numpy(float), "gaez": gaez.loc[m, EKIN6].to_numpy(float)}
        c6 = {k: ichi(v, EKIN6) for k, v in s6.items()}
        for k, v in c6.items():
            qosh("nuqta_ichi", k, "6", v)
        for k in ("v1", "gaez", "chastota"):
            qosh("nuqta_ichi_farq", f"v2-{k}", "6", c6["v2"] - c6[k])
        j4 = [EKIN14.index(e) for e in EKIN4]
        k4, v4 = ichi(df.loc[m, ["kosinus_" + e for e in EKIN4]].to_numpy(float), EKIN4), ichi(S14["v2"][:, j4], EKIN4)
        qosh("nuqta_ichi", "kosinus", "4", k4)
        qosh("nuqta_ichi", "v2", "4", v4)
        qosh("nuqta_ichi_farq", "v2-kosinus", "4", v4 - k4)

        e13 = [e for e in EKIN14 if e in gaez.columns]
        G = gaez.loc[m, e13].to_numpy(float)
        qosh("spearman_gaez", "v2", "13", spearman_qator(S14["v2"][:, [EKIN14.index(e) for e in e13]], G))
        qosh("spearman_gaez", "v1", "6", spearman_qator(s6["v1"], s6["gaez"]))
        qosh("spearman_gaez", "v2", "6", spearman_qator(s6["v2"], s6["gaez"]))
    return pd.DataFrame(qat)


def qoshimcha(df, S, gaez):
    """Bayonnomadan KEYIN qo'shilgan tahlil (sabab izlash uchun, mezon emas).

    farq70/farq90: farq_yaroqli boshqa chegaralarda; doimiy: hamma nuqtada bir xil tartib (guruh o'rtacha balli) bilan
    nuqta_ichi; cheklovchi omil va sinflar ulushi; EC, pH medianasi.
    """
    out, omil = {}, cheklovchi(df)
    for g in GURUHLAR:
        m = (df["guruh"] == g).to_numpy()
        X, ekin, blok = S.to_numpy()[m], df["ekin"].to_numpy()[m], df["blok"].to_numpy()[m]
        obs = np.array([EKIN14.index(e) for e in ekin])
        r = {"ph_mediana": float(df.loc[m, "ph"].median()), "ec_mediana": float(df.loc[m, "ec"].median()),
             "ec_q90": float(df.loc[m, "ec"].quantile(0.9))}
        for ch in (70, 90):
            d = [(X[i, o] >= ch) - np.nanmean(np.delete(X[i], o) >= ch) for i, o in enumerate(obs)]
            r[f"farq_yaroqli_{ch}"] = oraliq(d, blok)
        r["nuqta_ichi_doimiy_tartib"] = oraliq(kb.nuqta_ichi_c(np.tile(np.nanmean(X, axis=0), (len(X), 1)), obs), blok)
        r["ortacha_ball"] = {e: round(float(np.nanmean(X[:, j])), 1) for j, e in enumerate(EKIN14)}
        r["ortacha_gaez"] = {e: round(float(v), 1) for e, v in gaez[m].mean().items()}
        r["sinflar"] = {k: round(float(np.mean([gibrid_v2.sinf(x) == k for x in X.ravel() if not np.isnan(x)])), 3) for k in ("S1", "S2", "S3", "N")}
        c = collections.Counter(omil.to_numpy()[m].ravel())
        r["cheklovchi_omil"] = {str(k): round(v / sum(c.values()), 3) for k, v in c.most_common()}
        out[g] = r
    return out


def mezonlar(t):
    def ol(g, k, m, s):
        return t[(t.guruh == g) & (t.korsatkich == k) & (t.model == m) & (t.toplam == s)].iloc[0]
    m1, m2 = ol(ASOSIY, "farq_yaroqli", "v2", "14"), ol(ASOSIY, "nuqta_ichi", "v2", "14")
    m4, m5 = ol(ASOSIY, "nuqta_ichi_farq", "v2-v1", "6"), ol(ASOSIY, "spearman_gaez", "v2", "13")
    soni = sum(ol(g, "nuqta_ichi", "v2", "14")["q2.5"] > 0.5 for g in GURUHLAR)
    return {"M1": bool(m1["q2.5"] > 0), "M2": bool(m2["q2.5"] > 0.5), "M3": bool(soni >= 3), "M3_guruhlar": int(soni),
            "M4": bool(m4["q2.5"] > 0), "M5": bool(m5["q2.5"] > 0)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shp", required=True)
    ap.add_argument("--chiqish", default="validatsiya/natija_t27")
    ap.add_argument("--qayta", action="store_true")
    a = ap.parse_args(argv)
    logging.disable(logging.INFO)
    os.makedirs(a.chiqish, exist_ok=True)
    kirish, gz = os.path.join(a.chiqish, "kirish.csv"), os.path.join(a.chiqish, "gaez.csv")
    fid, ulush = ishlatilgan()
    if a.qayta or not os.path.exists(kirish):
        hisobla(tanla(shp_oqi(a.shp), fid)).to_csv(kirish, index=False)
    df = pd.read_csv(kirish)
    if a.qayta or not os.path.exists(gz):
        gaez_oqi(df).to_csv(gz, index=False)
    gaez = pd.read_csv(gz)
    print(df.groupby(["guruh", "ekin"]).size().unstack(fill_value=0).to_string())
    print("holat:", dict(df["holat"].value_counts()), "| iqlim xatosi:", int(df["iqlim_holat"].notna().sum()))
    ok = (df["holat"] == "ok").to_numpy()
    df, gaez = df[ok].reset_index(drop=True), gaez[ok].reset_index(drop=True)
    ballar, toliq = v2_ballari(df)
    t = tahlil(df, ballar, toliq, gaez, ulush)
    t.to_csv(os.path.join(a.chiqish, "natija.csv"), index=False)
    pd.concat([df[["fid", "guruh", "ekin", "blok", "ph", "ec", "esp"]], ballar["v2"].round(2)], axis=1).to_csv(
        os.path.join(a.chiqish, "ballar_v2.csv"), index=False)
    mz = mezonlar(t)
    json.dump({"mezonlar": mz, "commit": oh.git_commit(), "seed": SEED, "bootstrap": BOOT, "versiya": gibrid_v2.yukla()["versiya"]},
              open(os.path.join(a.chiqish, "meta.json"), "w", encoding="utf-8"), indent=1)
    qs = qoshimcha(df, ballar["v2"], gaez)
    json.dump(qs, open(os.path.join(a.chiqish, "qoshimcha.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(t.round(3).to_string())
    print(mz)
    return 0


if __name__ == "__main__":
    sys.exit(main())
