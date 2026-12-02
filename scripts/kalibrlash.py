"""
T06, T10, T11: gibrid modelda γ ni kalibrlash va 7 ta modelni test qismida solishtirish.

    python scripts/kalibrlash.py --natija validatsiya/natija --chiqish validatsiya/natija/t06 [--eps 0.05] [--bootstrap 1000] [--seed 42]

Faqat T05 CSV fayllarini (kirish.csv, mu.csv, portal.csv) o'qiydi, tarmoq va CDS ga murojaat qilmaydi.
Vaznlar teng (w_i = 1/|A|), kalibrlanmaydi. Dastur modullari (gibrid_model, ekin_parametrlari) faqat import qilinadi.
Ma'lumot yo'q bo'lsa qiymat None (CSV da bo'sh katak); jim standart qiymatlar yo'q.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
from collections import Counter
from datetime import date
from typing import Dict, List, Optional, Sequence

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import ekin_parametrlari  # noqa: E402
import gibrid_model  # noqa: E402
from scripts import ommaviy_hisob  # noqa: E402  (csv_yoz, git_commit)

EKINLAR = tuple(ekin_parametrlari.yukla()["ekinlar"])
OMILLAR = ekin_parametrlari.OMILLAR   # T14: omillar ro'yxati yagona joyda
ESKI_FAYLDA_YOQ_MUMKIN = ("issiqlik",)  # eski mu.csv (v1.3) da bu ustun yo'q: omil hisobdan chiqadi
SOZLAMA_OMILLARI = ("issiqlik",)         # umumiy.issiqlik_yoqilgan yoki --issiqlik bilan boshqariladigan omillar


def issiqlik_hisobda(issiqlik: bool = False) -> bool:
    """Issiqlik omili hisobga olinadimi: JSON sozlamasi yoqilgan yoki --issiqlik (faqat tajriba) berilgan."""
    return bool(issiqlik) or ekin_parametrlari.issiqlik_yoqilgan()


def faol_omillar(issiqlik: bool = False) -> tuple:
    """Hisobga olinadigan omillar (yagona joy): issiqlik faqat issiqlik_hisobda() True bo'lsa."""
    yoq = issiqlik_hisobda(issiqlik)
    return tuple(k for k in OMILLAR if yoq or k not in SOZLAMA_OMILLARI)
MODELLAR = ("kosinus", "libix", "wgm", "saw", "storie", "gibrid", "chastota")
HISOBLANADIGAN = ("libix", "wgm", "saw", "storie", "gibrid")  # mu dan hisoblanadigan modellar
# "chastota" (T11): tuproq va iqlimni ishlatmaydigan bazaviy model, S = 100 * p(ekin), p = kalib qismidagi uchrash ulushi

YAROQLI_CHEGARA = 50.0
TENG_FARQ = 0.5          # S farqi shundan kichik bo'lsa teng ball
MIN_NAMUNA = 5           # AUC uchun ijobiy va salbiy nuqtalarning eng kam soni
NUQTA_ICHI_TENGLIK = 0.005   # γ tanlashda nuqta_ichi "teng" deb sanaladigan farq
GOZA = "g'o'za"
GAMMA_TORI = [round(i * 0.05, 2) for i in range(21)]
EPS_TEKSHIRUV = (0.01, 0.05, 0.10)

# label_1 -> kuzatilgan ekin. Jadvalda yo'q label nuqtani chiqaradi.
LABEL_EKIN = {
    "cotton": "g'o'za",
    "wheat": "kuzgi bug'doy",
    "wheat-other": "kuzgi bug'doy",
    "maize": "makkajo'xori",
    "rice": "sholi",
    "alfalfa": "beda",
    "wheat-maize": "kuzgi bug'doy",   # asosiy ekin; takroriy makkajo'xori alohida hisoblanmaydi
    "potato-maize": "kuzgi bug'doy",
}
# Modelga kirmaydigan label lar -> meta.json dagi chiqarilish sababi (T10: olma ko'p yillik daraxt, model faqat dala ekinlari)
LABEL_CHIQARILADI = {"orchard": "olma_chiqarilgan"}

# portal.csv ekin nomlari (kichik harf, "(takroriy)" qo'shimchasisiz) -> modeldagi ekinlardan biri (EKINLAR)
PORTAL_EKIN = {
    "g'o'za (paxta)": "g'o'za",
    "kuzgi bug'doy": "kuzgi bug'doy",
    "makkajo'xori (don)": "makkajo'xori",
    "kartoshka": "kartoshka",
}
# Portalda bor, lekin modeldagi ekinlarga kirmaydigan ekinlar: tashlab yuboriladi.
PORTAL_TASHLANADI = {"mosh", "kungaboqar", "soya", "loviya", "sabzi", "yeryong'oq"}

BALLAR_USTUNLAR = ["id", "qism", "blok", "kuzatilgan", "model", "ekin", "S"]
GAMMA_USTUNLAR = ["gamma", "yaroqli_ulush", "nuqta_ichi", "auc_makro", "ortiqcha_yaroqli", "top1", "top3"]
EPS_USTUNLAR = ["eps"] + GAMMA_USTUNLAR[1:]
TEST_USTUNLAR = ["model", "toplam", "n", "yaroqli_ulush", "yaroqli_q2.5", "yaroqli_q97.5", "nuqta_ichi",
                 "nuqta_ichi_q2.5", "nuqta_ichi_q97.5", "nuqta_ichi_gozasiz", "auc_makro", "auc_q2.5",
                 "auc_q97.5", "ortiqcha_yaroqli", "top1", "top3", "top3_teng", "teng_soni"]
NUQTA_ICHI_EKIN_USTUNLAR = ["toplam", "model", "ekin", "n", "nuqta_ichi"]
AUC_USTUNLAR = ["model", "ekin", "n_ijobiy", "n_salbiy", "auc"]
TENG_USTUNLAR = ["teng", "model", "toplam", "nuqta_ichi", "q2.5", "q97.5"]
FARQ_USTUNLAR = ["juft", "toplam", "metrika", "farq", "q2.5", "q97.5"]
# Umumiy to'plam: portal baholay oladigan ekinlar (kartoshka kuzatilmagan, faqat "kuzatilmagan" ball sifatida qatnashadi)
UMUMIY_EKINLAR = ("g'o'za", "kuzgi bug'doy", "makkajo'xori", "kartoshka")
UMUMIY_USTUNLAR = [u for u in TEST_USTUNLAR if u not in ("top3", "top3_teng")]  # 4 ekinda Top-3 ma'nosiz


# ---------------------------------------------------------------------------
# Ma'lumotni yig'ish
# ---------------------------------------------------------------------------

def _son(s) -> Optional[float]:
    s = (s or "").strip()
    return float(s) if s else None


def _oqi(yol: str) -> List[dict]:
    with open(yol, "r", encoding="utf-8-sig", newline="") as f:
        return [dict(q) for q in csv.DictReader(f)]


def portal_ekin_nomi(nom: str) -> Optional[str]:
    """portal.csv dagi nomni modeldagi ekinlardan biriga moslaydi; tashlanadigan ekin uchun None; noma'lum nomda ValueError."""
    t = nom.strip().lower()
    for belgi in ("’", "‘", "ʻ", "ʼ", "`"):
        t = t.replace(belgi, "'")
    if t.endswith("(takroriy)"):
        t = t[: -len("(takroriy)")].strip()
    if t in PORTAL_EKIN:
        return PORTAL_EKIN[t]
    if t in PORTAL_TASHLANADI:
        return None
    raise ValueError(f"portal.csv dagi ekin nomi moslik jadvalida yo'q: {nom!r}")


def yillar_tuple(yil) -> Optional[tuple]:
    """None | int | [int, ...] -> None yoki yillar kortej (tartiblangan, takrorsiz)."""
    if yil is None:
        return None
    if isinstance(yil, (int, str)):
        yil = [yil]
    y = tuple(sorted({int(v) for v in yil}))
    return y or None


def nuqtalarni_yig(natija: str, yil=None, mu_yol: Optional[str] = None, issiqlik: bool = False) -> tuple:
    """kirish.csv, mu.csv, portal.csv -> (nuqtalar, chiqarilgan, iqlim_bor_soni, mu_ec_bor_soni).

    nuqta = {id, qism, blok, kuzatilgan, ph, mu{ekin:{omil:v}}, t_mavsum{ekin:v}, kosinus{ekin:S}}.
    yil (int yoki bir nechta yil) berilsa, kirish.csv dagi yil shulardan biriga teng bo'lmagan nuqtalar chiqariladi ("yil_filtri").
    mu_yol berilsa mu.csv o'rniga shu fayl o'qiladi (masalan, eski versiya mu_v13.csv).
    Faol bo'lmagan omil (faol_omillar) o'qilmaydi: mu da None bo'ladi, teng_vaznlar ga kirmaydi.
    """
    faol = faol_omillar(issiqlik)
    kirish = _oqi(os.path.join(natija, "kirish.csv"))
    yillar = yillar_tuple(yil)
    mu_q = _oqi(mu_yol or os.path.join(natija, "mu.csv"))
    portal_q = _oqi(os.path.join(natija, "portal.csv"))

    mu: Dict[str, Dict[str, dict]] = {}
    for q in mu_q:
        if q["takroriy"].strip() not in ("0", ""):
            continue
        if q["ekin"] not in EKINLAR:
            raise ValueError(f"mu.csv: noma'lum ekin: {q['ekin']!r}")
        mu.setdefault(q["id"], {})[q["ekin"]] = {
            "mu": {k: (None if k not in faol else
                       _son(q.get(f"mu_{k}") if k in ESKI_FAYLDA_YOQ_MUMKIN else q[f"mu_{k}"])) for k in OMILLAR},
            "t_mavsum": _son(q["t_mavsum"])}

    kosinus: Dict[str, Dict[str, float]] = {}
    for q in portal_q:
        ekin = portal_ekin_nomi(q["ekin"])
        if ekin is None:
            continue
        s = _son(q["S_final"])
        d = kosinus.setdefault(q["id"], {})
        if q["ekin"].strip().lower().endswith("(takroriy)") and ekin in d:
            continue  # asosiy mavsum bali bor: takroriy qator e'tiborga olinmaydi
        if s is not None:
            d[ekin] = s * 100.0

    chiqarilgan: Counter = Counter()
    nuqtalar = []
    iqlim_bor = 0
    ec_bor = 0
    for k in kirish:
        if yillar is not None and k.get("yil", "").strip() not in {str(v) for v in yillar}:
            chiqarilgan["yil_filtri"] += 1
            continue
        if k["holat"].strip() != "ok":
            chiqarilgan["holat_ok_emas"] += 1
            continue
        label = k["label_1"].strip()
        if label in LABEL_CHIQARILADI:
            chiqarilgan[LABEL_CHIQARILADI[label]] += 1
            continue
        ekin = LABEL_EKIN.get(label)
        if ekin is None:
            chiqarilgan[f"label_1={label}"] += 1
            continue
        if k["qism"] not in ("kalib", "test"):
            chiqarilgan[f"qism={k['qism']}"] += 1
            continue
        if k["id"] not in mu:
            chiqarilgan["mu_yoq"] += 1
            continue
        m = mu[k["id"]]
        iqlim_bor += any(v["mu"]["harorat"] is not None for v in m.values())
        ec_bor += any(v["mu"]["ec"] is not None for v in m.values())
        nuqtalar.append({
            "id": k["id"], "qism": k["qism"], "blok": k["blok"], "kuzatilgan": ekin, "ph": _son(k["ph"]),
            "mu": {e: v["mu"] for e, v in m.items()}, "t_mavsum": {e: v["t_mavsum"] for e, v in m.items()},
            "kosinus": kosinus.get(k["id"], {}),
        })
    return nuqtalar, dict(chiqarilgan), iqlim_bor, ec_bor


# ---------------------------------------------------------------------------
# Modellar
# ---------------------------------------------------------------------------

def teng_vaznlar(mu: dict) -> dict:
    """A = mu mavjud omillar; w_i = 1/|A|."""
    a = [k for k in OMILLAR if mu.get(k) is not None]
    return {k: 1.0 / len(a) for k in a}


def modellar_S(mu: dict, gamma: float, eps: float) -> dict:
    """Bitta nuqta va ekin uchun gibrid, libix, wgm, saw, storie ballari (0..100). A bo'sh bo'lsa hammasi None."""
    w = teng_vaznlar(mu)
    if not w:
        return {m: None for m in HISOBLANADIGAN}
    m = {k: mu[k] for k in w}
    veto = ekin_parametrlari.VETO

    def agr(g):
        return gibrid_model.agregat(m, w, g, veto, eps)["S"]

    return {
        "gibrid": agr(gamma),
        "libix": agr(1.0),
        "wgm": agr(0.0),
        "saw": 100.0 * sum(w[k] * m[k] for k in w),
        "storie": 100.0 * math.prod(m.values()),
    }


def _chegaralar(ekin: str) -> dict:
    e = ekin_parametrlari.yukla()["ekinlar"][ekin]
    return {n: [e[n].get(h) for h in "abcd"] for n in ("ph", "harorat")}


def chastota_ulushlar(nuqtalar: Sequence[dict]) -> Dict[str, Optional[float]]:
    """T11: p(ekin) = kalib qismida shu ekin kuzatilgan nuqtalar / kalib nuqtalari. Faqat qism = kalib ishlatiladi
    (test qismidagi kuzatilgan ekinlar hisobga kirmaydi). Kalibda uchramagan ekin uchun 0.0.
    Kalib nuqtalari umuman yo'q bo'lsa hamma p = None (to'qima qiymat yo'q)."""
    kalib = [n["kuzatilgan"] for n in nuqtalar if n["qism"] == "kalib"]
    if not kalib:
        return {e: None for e in EKINLAR}
    return {e: kalib.count(e) / len(kalib) for e in EKINLAR}


def ballar_df(nuqtalar: Sequence[dict], gamma: float, eps: float, modellar: Sequence[str] = MODELLAR) -> pd.DataFrame:
    """Uzun jadval: id, qism, blok, kuzatilgan, model, ekin, S, D (D faqat gibrid uchun, qolganida None).

    "chastota" modeli uchun p shu nuqtalar ro'yxatidagi qism = kalib nuqtalaridan olinadi."""
    qatorlar = []
    ulush = chastota_ulushlar(nuqtalar) if "chastota" in modellar else {}
    for n in nuqtalar:
        for ekin in EKINLAR:
            mu = n["mu"].get(ekin)
            s = modellar_S(mu, gamma, eps) if mu is not None else {m: None for m in HISOBLANADIGAN}
            s["kosinus"] = n["kosinus"].get(ekin)
            s["chastota"] = None if ulush.get(ekin) is None else 100.0 * ulush[ekin]
            d = None
            if "gibrid" in modellar and mu is not None:
                d = gibrid_model.teng_ball_kaliti({"ph": n["ph"], "harorat": n["t_mavsum"].get(ekin)},
                                                  _chegaralar(ekin))
            for model in modellar:
                qatorlar.append({"id": n["id"], "qism": n["qism"], "blok": n["blok"], "kuzatilgan": n["kuzatilgan"],
                                 "model": model, "ekin": ekin, "S": s[model],
                                 "D": d if model == "gibrid" else None})
    df = pd.DataFrame(qatorlar, columns=BALLAR_USTUNLAR + ["D"])
    df["S"] = pd.to_numeric(df["S"]).astype(float)
    df["D"] = pd.to_numeric(df["D"]).astype(float)
    return df


# ---------------------------------------------------------------------------
# Metrikalar
# ---------------------------------------------------------------------------

def _massivlar(df: pd.DataFrame, model: str, idlar: Optional[List[str]] = None) -> tuple:
    """(S[n,E], D[n,E], obs[n], idlar), E = len(EKINLAR): ekinlar EKINLAR tartibida, yo'q qiymat NaN."""
    if idlar is None:
        idlar = sorted(df["id"].unique())
    d = df[df["model"] == model]
    if d.empty:
        S = np.full((len(idlar), len(EKINLAR)), np.nan)
        D = S.copy()
    else:
        S = d.pivot(index="id", columns="ekin", values="S").reindex(index=idlar, columns=list(EKINLAR)).to_numpy(float)
        D = d.pivot(index="id", columns="ekin", values="D").reindex(index=idlar, columns=list(EKINLAR)).to_numpy(float)
    kuz = df.drop_duplicates("id").set_index("id")["kuzatilgan"].reindex(idlar)
    obs = np.array([EKINLAR.index(x) for x in kuz])
    return S, D, obs, idlar


def _urt_rank(x: np.ndarray) -> np.ndarray:
    """O'rtacha ranglar (1 dan), teng qiymatlar uchun o'rtacha."""
    _, inv, soni = np.unique(x, return_inverse=True, return_counts=True)
    oxiri = np.cumsum(soni)
    return (oxiri - (soni - 1) / 2.0)[inv]


def _auc_ekin(S: np.ndarray, obs: np.ndarray, j: int) -> tuple:
    """(auc yoki None, n_ijobiy, n_salbiy). Mann-Whitney, teng ballar 0.5."""
    yaroqli = ~np.isnan(S[:, j])
    ij = yaroqli & (obs == j)
    sal = yaroqli & (obs != j)
    n_ij, n_sal = int(ij.sum()), int(sal.sum())
    if n_ij < MIN_NAMUNA or n_sal < MIN_NAMUNA:
        return None, n_ij, n_sal
    r = _urt_rank(S[yaroqli, j])
    u = r[ij[yaroqli]].sum() - n_ij * (n_ij + 1) / 2.0
    return float(u / (n_ij * n_sal)), n_ij, n_sal


def _auc_lar(S: np.ndarray, obs: np.ndarray) -> dict:
    return {e: _auc_ekin(S, obs, j) for j, e in enumerate(EKINLAR)}


def _auc_makro(S: np.ndarray, obs: np.ndarray) -> float:
    qiym = [a for a, _, _ in _auc_lar(S, obs).values() if a is not None]
    return float(np.mean(qiym)) if qiym else float("nan")


def _yaroqli_ulush(S: np.ndarray, obs: np.ndarray) -> float:
    s_obs = S[np.arange(len(obs)), obs]
    v = ~np.isnan(s_obs)
    return float((s_obs[v] >= YAROQLI_CHEGARA).mean()) if v.any() else float("nan")


def nuqta_ichi_c(S: np.ndarray, obs: np.ndarray, teng: float = TENG_FARQ) -> np.ndarray:
    """Har nuqta uchun c_i (T10). S[n,E], obs[n] = kuzatilgan ekin indeksi.

    c_i = (#{j: S_o - S_j >= teng} + 0.5 * #{j: |S_o - S_j| < teng}) / |J|, teng standart TENG_FARQ (faqat metrika uchun),
    J = shu nuqtadagi boshqa ekinlar (S yo'q emas). S_o yo'q yoki J bo'sh bo'lsa nuqta chiqariladi (NaN).
    """
    c = np.full(len(obs), np.nan)
    for i in range(len(obs)):
        s_o = S[i, obs[i]]
        if np.isnan(s_o):
            continue
        boshqa = np.delete(S[i], obs[i])
        boshqa = boshqa[~np.isnan(boshqa)]
        if len(boshqa) == 0:
            continue
        farq = s_o - boshqa
        c[i] = (np.sum(farq >= teng) + 0.5 * np.sum(np.abs(farq) < teng)) / len(boshqa)
    return c


def _nuqta_ichi(S: np.ndarray, obs: np.ndarray, gozasiz: bool = False, teng: float = TENG_FARQ) -> float:
    """c_i larning o'rtachasi; gozasiz=True bo'lsa kuzatilgan ekini g'o'za bo'lgan nuqtalarsiz."""
    c = nuqta_ichi_c(S, obs, teng)
    if gozasiz:
        c = c[obs != EKINLAR.index(GOZA)]
    c = c[~np.isnan(c)]
    return float(c.mean()) if len(c) else float("nan")


def _nuqta_ichi_ekin(S: np.ndarray, obs: np.ndarray) -> dict:
    """{ekin: (n, c o'rtachasi yoki None)}: kuzatilgan ekin bo'yicha."""
    c = nuqta_ichi_c(S, obs)
    chiq = {}
    for j, e in enumerate(EKINLAR):
        v = c[(obs == j) & ~np.isnan(c)]
        chiq[e] = (int(len(v)), float(v.mean()) if len(v) else None)
    return chiq


def _guruhlar(ballar: List[float], farq: float = TENG_FARQ) -> List[tuple]:
    """S kamayish tartibida [(guruh hajmi, guruh boshi S)]: boshi bilan farqi < farq bo'lganlar bir guruh
    (gibrid_model.tartiblash dagi guruhlash bilan bir xil)."""
    chiq: List[list] = []
    for s in sorted(ballar, reverse=True):
        if chiq and chiq[-1][1] - s < farq:
            chiq[-1][0] += 1
        else:
            chiq.append([1, s])
    return [(n, b) for n, b in chiq]


def top3_teng_nuqta(ballar: List[float], s_obs: float, k: int = 3) -> float:
    """Teng ballar tasodifiy tartiblanganda kuzatilgan ekinning Top-k ichida bo'lish ehtimoli."""
    boshi = 0
    for hajm, bosh in _guruhlar(ballar):
        if s_obs <= bosh and bosh - s_obs < TENG_FARQ:
            return max(0, min(k, boshi + hajm) - boshi) / hajm
        boshi += hajm
    raise ValueError("kuzatilgan ekin ballari orasida emas")  # pragma: no cover


def metrikalar(df: pd.DataFrame, model: str) -> dict:
    """Bitta model uchun barcha metrikalar. S_obs yo'q (None) nuqtalar metrikaga kirmaydi."""
    S, D, obs, idlar = _massivlar(df, model)
    s_obs = S[np.arange(len(obs)), obs]
    bor = ~np.isnan(s_obs)
    n = int(bor.sum())

    auc = _auc_lar(S, obs)
    natija = {
        "n": n,
        "yaroqli_ulush": _yaroqli_ulush(S, obs),
        "nuqta_ichi": _nuqta_ichi(S, obs),
        "nuqta_ichi_gozasiz": _nuqta_ichi(S, obs, gozasiz=True),
        "nuqta_ichi_ekin": _nuqta_ichi_ekin(S, obs),
        "ortiqcha_yaroqli": float("nan"),
        "auc": {e: a for e, (a, _, _) in auc.items()},
        "auc_n": {e: (i, s) for e, (_, i, s) in auc.items()},
        "auc_makro": _auc_makro(S, obs),
        "top1": float("nan"), "top3": float("nan"), "top3_teng": float("nan"), "teng_soni": float("nan"),
    }
    if n == 0:
        return natija

    ortiqcha, t1, t3, t3t, teng = [], [], [], [], []
    for i in np.flatnonzero(bor):
        ballar = {EKINLAR[j]: S[i, j] for j in range(len(EKINLAR)) if not np.isnan(S[i, j])}
        kuz = EKINLAR[obs[i]]
        ortiqcha.append(sum(1 for e, s in ballar.items() if e != kuz and s >= YAROQLI_CHEGARA))
        tartib = gibrid_model.tartiblash([
            {"ekin": e, "S": s, "D": (None if np.isnan(D[i, EKINLAR.index(e)]) else float(D[i, EKINLAR.index(e)]))}
            for e, s in ballar.items()])
        nomlar = [r["ekin"] for r in tartib]
        t1.append(nomlar[0] == kuz)
        t3.append(kuz in nomlar[:3])
        t3t.append(top3_teng_nuqta(list(ballar.values()), ballar[kuz]))
        teng.append(_guruhlar(list(ballar.values()))[0][0])
    natija.update(ortiqcha_yaroqli=float(np.mean(ortiqcha)), top1=float(np.mean(t1)), top3=float(np.mean(t3)),
                  top3_teng=float(np.mean(t3t)), teng_soni=float(np.mean(teng)))
    return natija


# ---------------------------------------------------------------------------
# Kalibrlash
# ---------------------------------------------------------------------------

def gamma_tanla(qatorlar: List[dict]) -> float:
    """qatorlar: [{gamma, nuqta_ichi, yaroqli_ulush}]. Maqsad (T10): nuqta_ichi maksimum.

    nuqta_ichi farqi < 0.005 bo'lgan γ lar teng sanaladi (eng yuqorisi bilan solishtirib); ular orasida
    yaroqli_ulush kattasi, u ham teng bo'lsa kichik γ.
    """
    bor = [q for q in qatorlar if q["nuqta_ichi"] is not None and not math.isnan(q["nuqta_ichi"])]
    if not bor:
        raise ValueError("hech bir γ uchun nuqta_ichi hisoblanmadi (S_o yoki boshqa ekin ballari yo'q)")
    eng = max(q["nuqta_ichi"] for q in bor)
    nomzod = [q for q in bor if eng - q["nuqta_ichi"] < NUQTA_ICHI_TENGLIK]
    eng_y = max(q["yaroqli_ulush"] for q in nomzod)
    nomzod = [q for q in nomzod if eng_y - q["yaroqli_ulush"] < 1e-9]
    return min(q["gamma"] for q in nomzod)


def _kalib_qator(df: pd.DataFrame) -> dict:
    m = metrikalar(df, "gibrid")
    return {k: m[k] for k in ("yaroqli_ulush", "nuqta_ichi", "auc_makro", "ortiqcha_yaroqli", "top1", "top3")}


def kalibrla(nuqtalar: Sequence[dict], eps: float, gamma_qolda: Optional[float] = None) -> tuple:
    """Faqat qism = kalib nuqtalari ishlatiladi. -> (tanlangan gamma, gamma_tori qatorlari, eps_tekshiruv qatorlari)

    gamma_qolda berilsa, γ tanlanmaydi (tor faqat ma'lumot uchun hisoblanadi), shu qiymat ishlatiladi."""
    kalib = [n for n in nuqtalar if n["qism"] == "kalib"]
    if not kalib:
        raise ValueError("kalib qismida nuqta yo'q")
    tor = []
    for g in GAMMA_TORI:
        tor.append({"gamma": g, **_kalib_qator(ballar_df(kalib, g, eps, ("gibrid",)))})
    gamma = gamma_tanla(tor) if gamma_qolda is None else float(gamma_qolda)
    tek = [{"eps": e, **_kalib_qator(ballar_df(kalib, gamma, e, ("gibrid",)))} for e in EPS_TEKSHIRUV]
    return gamma, tor, tek


# ---------------------------------------------------------------------------
# Bootstrap (blok bo'yicha)
# ---------------------------------------------------------------------------

def _namunalar(df: pd.DataFrame, soni: int, seed: int) -> tuple:
    """Blok bootstrap namunalari: (idlar, [satr indekslari])."""
    idlar = sorted(df["id"].unique())
    blok = df.drop_duplicates("id").set_index("id")["blok"].reindex(idlar).to_numpy()
    bloklar = sorted(set(blok))
    qatorlar_blok = [np.flatnonzero(blok == b) for b in bloklar]
    rng = np.random.default_rng(seed)
    namunalar = [np.concatenate([qatorlar_blok[i] for i in rng.integers(0, len(bloklar), len(bloklar))])
                 for _ in range(soni)]
    return idlar, namunalar


def teng_sezgirlik(toplamlar: Dict[str, pd.DataFrame], tenglar: Sequence[float], soni: int, seed: int) -> List[dict]:
    """T-sezgirlik: teng ball chegarasi (faqat nuqta_ichi metrikasi uchun) bo'yicha nuqta_ichi.

    toplamlar = {"toliq": df, "umumiy": df}. Tartiblashdagi TENG_FARQ o'zgarmaydi.
    Bootstrap namunalari asosiy hisobdagi bilan bir xil (seed)."""
    qatorlar = []
    for toplam, df in toplamlar.items():
        if soni > 0:
            idlar, namunalar = _namunalar(df, soni, seed)
        else:
            idlar, namunalar = sorted(df["id"].unique()), []
        for model in MODELLAR:
            S, _, obs, _ = _massivlar(df, model, idlar)
            for teng in tenglar:
                q = {"teng": teng, "model": model, "toplam": toplam, "nuqta_ichi": _nuqta_ichi(S, obs, teng=teng),
                     "q2.5": None, "q97.5": None}
                if namunalar:
                    q["q2.5"], q["q97.5"] = _oraliq(np.array([_nuqta_ichi(S[ix], obs[ix], teng=teng) for ix in namunalar]))
                qatorlar.append(q)
    return qatorlar


def bootstrap_hisobla(df: pd.DataFrame, modellar: Sequence[str], soni: int, seed: int) -> Dict[str, dict]:
    """Bloklar qaytarib tanlanadi; hamma modellar uchun bir xil namunalar.

    -> {model: {"yaroqli": array(soni), "auc": array(soni), "nuqta_ichi": array(soni)}}  (aniqlanmagan qiymat NaN)
    """
    idlar, namunalar = _namunalar(df, soni, seed)

    chiq = {}
    for model in modellar:
        S, _, obs, _ = _massivlar(df, model, idlar)
        chiq[model] = {
            "yaroqli": np.array([_yaroqli_ulush(S[ix], obs[ix]) for ix in namunalar]),
            "auc": np.array([_auc_makro(S[ix], obs[ix]) for ix in namunalar]),
            "nuqta_ichi": np.array([_nuqta_ichi(S[ix], obs[ix]) for ix in namunalar]),
        }
    return chiq


def _oraliq(x: np.ndarray) -> tuple:
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return None, None
    return float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))


# ---------------------------------------------------------------------------
# Asosiy oqim
# ---------------------------------------------------------------------------

def umumiy_df(df: pd.DataFrame) -> pd.DataFrame:
    """Umumiy to'plam: faqat UMUMIY_EKINLAR va kuzatilgan ekini shu ro'yxatda bo'lgan nuqtalar.

    (nuqta, ekin) katagida modellardan birida S yo'q bo'lsa, shu katak hamma modelda olib tashlanadi (S = NaN),
    shunda modellar aynan bir xil nuqta va ekinlarda solishtiriladi.
    """
    d = df[df["ekin"].isin(UMUMIY_EKINLAR) & df["kuzatilgan"].isin(UMUMIY_EKINLAR)].copy()
    if d.empty:
        return d
    yoq = d["S"].isna().groupby([d["id"], d["ekin"]]).transform("any")
    d.loc[yoq, "S"] = np.nan
    return d


def model_qatorlari(df: pd.DataFrame, boot: Optional[dict], toplam: str) -> tuple:
    """-> (modellar qatorlari, auc_ekinlar qatorlari, nuqta_ichi_ekinlar qatorlari).
    Top-3 va top3_teng har doim hisoblanadi (chiqarish chaqiruvchida)."""
    qatorlar, auc_qator, ichi_qator = [], [], []
    for model in MODELLAR:
        m = metrikalar(df, model)
        q = {"model": model, "toplam": toplam,
             **{k: m[k] for k in ("n", "yaroqli_ulush", "nuqta_ichi", "nuqta_ichi_gozasiz", "auc_makro",
                                  "ortiqcha_yaroqli", "top1", "top3", "top3_teng", "teng_soni")}}
        if boot:
            q["yaroqli_q2.5"], q["yaroqli_q97.5"] = _oraliq(boot[model]["yaroqli"])
            q["auc_q2.5"], q["auc_q97.5"] = _oraliq(boot[model]["auc"])
            q["nuqta_ichi_q2.5"], q["nuqta_ichi_q97.5"] = _oraliq(boot[model]["nuqta_ichi"])
        qatorlar.append(q)
        for e in EKINLAR:
            i, sal = m["auc_n"][e]
            auc_qator.append({"model": model, "ekin": e, "n_ijobiy": i, "n_salbiy": sal, "auc": m["auc"][e]})
            n_e, c_e = m["nuqta_ichi_ekin"][e]
            ichi_qator.append({"toplam": toplam, "model": model, "ekin": e, "n": n_e, "nuqta_ichi": c_e})
    return qatorlar, auc_qator, ichi_qator


FARQ_METRIKALAR = (("yaroqli_ulush", "yaroqli"), ("auc_makro", "auc"), ("nuqta_ichi", "nuqta_ichi"))


def farq_qatorlari(qatorlar: List[dict], boot: Optional[dict], a: str, b: str, toplam: str,
                   metrikalar: Optional[Sequence[str]] = None) -> List[dict]:
    """a - b farqi (yaroqli_ulush, auc_makro va nuqta_ichi): nuqtaviy baho va bir xil bootstrap namunalarida 95% oraliq."""
    pa = next(q for q in qatorlar if q["model"] == a)
    pb = next(q for q in qatorlar if q["model"] == b)
    chiq = []
    for metrika, kalit in FARQ_METRIKALAR:
        if metrikalar is not None and metrika not in metrikalar:
            continue
        q = {"juft": f"{a}-{b}", "metrika": metrika, "farq": pa[metrika] - pb[metrika], "toplam": toplam}
        if boot:
            q["q2.5"], q["q97.5"] = _oraliq(boot[a][kalit] - boot[b][kalit])
        chiq.append(q)
    return chiq


def ogohlantirishlar(natija: str, mu_yol: Optional[str], issiqlik: bool = False) -> List[str]:
    """T15: xato emas, ogohlantirish (meta.json va konsolga chiqadi)."""
    xabarlar = []
    if not issiqlik_hisobda(issiqlik):
        mu_q = _oqi(mu_yol or os.path.join(natija, "mu.csv"))
        if any(_son(q.get("mu_issiqlik")) is not None for q in mu_q):
            xabarlar.append("mu faylida issiqlik qiymatlari bor, hisobga olinmadi")
    if mu_yol is None:
        meta_yol = os.path.join(natija, "meta.json")
        if os.path.exists(meta_yol):
            with open(meta_yol, encoding="utf-8") as f:
                v_fayl = json.load(f).get("parametrlar_versiya")
            v_joriy = ekin_parametrlari.yukla().get("versiya")
            if v_fayl != v_joriy:
                xabarlar.append(f"natija papkasidagi meta.json parametrlar_versiya={v_fayl!r}, "
                                f"joriy JSON versiyasi={v_joriy!r}: ommaviy_hisobni qayta yurgizing")
    return xabarlar


def ishga_tushir(natija: str, chiqish: str, eps: float = 0.05, bootstrap: int = 1000, seed: int = 42,
                 yil=None, gamma_qolda: Optional[float] = None,
                 tenglar: Sequence[float] = (TENG_FARQ,), mu_yol: Optional[str] = None,
                 issiqlik: bool = False) -> dict:
    if gamma_qolda is not None and not 0.0 <= gamma_qolda <= 1.0:
        raise ValueError(f"gamma [0, 1] oralig'ida bo'lishi kerak: {gamma_qolda}")
    if not tenglar or any(not x > 0 for x in tenglar):
        raise ValueError(f"teng qiymatlari musbat bo'lishi kerak: {list(tenglar)}")
    ogoh = ogohlantirishlar(natija, mu_yol, issiqlik)
    for x in ogoh:
        print(f"OGOHLANTIRISH: {x}", file=sys.stderr)
    nuqtalar, chiqarilgan, iqlim_bor, ec_bor = nuqtalarni_yig(natija, yil, mu_yol, issiqlik)
    yillar = yillar_tuple(yil)
    os.makedirs(chiqish, exist_ok=True)

    gamma, tor, tek = kalibrla(nuqtalar, eps, gamma_qolda)
    df = ballar_df(nuqtalar, gamma, eps)
    test = df[df["qism"] == "test"]
    if test.empty:
        raise ValueError("test qismida nuqta yo'q")
    umumiy = umumiy_df(test)
    if umumiy.empty:
        raise ValueError("umumiy to'plamda nuqta yo'q")

    boot = bootstrap_hisobla(test, MODELLAR, bootstrap, seed) if bootstrap > 0 else None
    boot_u = bootstrap_hisobla(umumiy, MODELLAR, bootstrap, seed) if bootstrap > 0 else None
    test_qator, auc_qator, ichi_test = model_qatorlari(test, boot, "toliq")
    umumiy_qator, _, ichi_umumiy = model_qatorlari(umumiy, boot_u, "umumiy")
    # gibrid - kosinus: umumiy to'plamda (bir xil nuqta va ekinlar); gibrid - WGM: to'liq to'plamda
    farq_qator = (farq_qatorlari(umumiy_qator, boot_u, "gibrid", "kosinus", "umumiy")
                  + farq_qatorlari(test_qator, boot, "gibrid", "wgm", "toliq")
                  # T11: bazaviy model bilan solishtirish (faqat farqlash metrikalari)
                  + farq_qatorlari(test_qator, boot, "gibrid", "chastota", "toliq", ("nuqta_ichi", "auc_makro"))
                  + farq_qatorlari(umumiy_qator, boot_u, "kosinus", "chastota", "umumiy", ("nuqta_ichi", "auc_makro")))

    yoz = ommaviy_hisob.csv_yoz
    yoz(os.path.join(chiqish, "ballar.csv"), BALLAR_USTUNLAR, df.replace({np.nan: None}).to_dict("records"))
    yoz(os.path.join(chiqish, "gamma_tori.csv"), GAMMA_USTUNLAR, tor)
    yoz(os.path.join(chiqish, "eps_tekshiruv.csv"), EPS_USTUNLAR, tek)
    yoz(os.path.join(chiqish, "modellar_test.csv"), TEST_USTUNLAR, test_qator)
    yoz(os.path.join(chiqish, "modellar_umumiy.csv"), UMUMIY_USTUNLAR, umumiy_qator)
    yoz(os.path.join(chiqish, "auc_ekinlar.csv"), AUC_USTUNLAR, auc_qator)
    yoz(os.path.join(chiqish, "nuqta_ichi_ekinlar.csv"), NUQTA_ICHI_EKIN_USTUNLAR, ichi_test + ichi_umumiy)
    yoz(os.path.join(chiqish, "farqlar.csv"), FARQ_USTUNLAR, farq_qator)
    yoz(os.path.join(chiqish, "teng_sezgirlik.csv"), TENG_USTUNLAR,
        teng_sezgirlik({"toliq": test, "umumiy": umumiy}, tenglar, bootstrap, seed))

    meta = {
        "sana": date.today().isoformat(),
        "git_commit": ommaviy_hisob.git_commit(),
        "gamma": gamma,
        "gamma_qolda": gamma_qolda is not None,
        "eps": eps,
        "nuqtalar_soni": {"kalib": sum(n["qism"] == "kalib" for n in nuqtalar),
                          "test": sum(n["qism"] == "test" for n in nuqtalar)},
        "umumiy": {"ekinlar": list(UMUMIY_EKINLAR), "nuqtalar_soni": int(umumiy["id"].nunique())},
        "chiqarilgan": chiqarilgan,
        "chastota_ulushlar": chastota_ulushlar(nuqtalar),
        "iqlim_bor_soni": iqlim_bor,
        "mu_ec_bor_soni": ec_bor,
        "seed": seed,
        "bootstrap": bootstrap,
        "yil_filtri": None if yillar is None else (yillar[0] if len(yillar) == 1 else list(yillar)),
        "mu_fayl": os.path.basename(mu_yol) if mu_yol else "mu.csv",
        "tenglar": list(tenglar),
        "issiqlik_hisobda": issiqlik_hisobda(issiqlik),
        "ogohlantirishlar": ogoh,
    }
    with open(os.path.join(chiqish, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    return meta


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="T06: γ kalibrlash va modellarni test qismida solishtirish")
    ap.add_argument("--natija", required=True, help="T05 natija papkasi (kirish.csv, mu.csv, portal.csv)")
    ap.add_argument("--chiqish", required=True)
    ap.add_argument("--eps", type=float, default=0.05)
    ap.add_argument("--bootstrap", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--yil", type=int, nargs="+", default=None,
                    help="faqat kirish.csv dagi yil shulardan biriga teng nuqtalar (ixtiyoriy; masalan --yil 2015 2016 2017)")
    ap.add_argument("--mu", default=None, help="mu.csv o'rniga shu fayl (ixtiyoriy; masalan eski versiya mu_v13.csv)")
    ap.add_argument("--teng", type=float, nargs="+", default=[TENG_FARQ],
                    help="nuqta_ichi uchun teng ball chegaralari (standart 0.5); tartiblashdagi TENG_FARQ o'zgarmaydi")
    ap.add_argument("--gamma", type=float, default=None,
                    help="ixtiyoriy: berilsa γ kalibrlanmaydi, shu qiymat ishlatiladi (meta.json: gamma_qolda=true)")
    ap.add_argument("--issiqlik", action="store_true",
                    help="faqat tajriba: issiqlik omilini JSON sozlamasidan qat'i nazar hisobga olish (masalan --mu mu_v14_farazi.csv)")
    a = ap.parse_args(argv)
    meta = ishga_tushir(a.natija, a.chiqish, a.eps, a.bootstrap, a.seed, a.yil, a.gamma, tuple(a.teng), a.mu,
                        a.issiqlik)
    print(f"gamma={meta['gamma']}, eps={meta['eps']}, nuqtalar={meta['nuqtalar_soni']}, "
          f"iqlim_bor={meta['iqlim_bor_soni']}")
    print(f"Natijalar: {a.chiqish}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
