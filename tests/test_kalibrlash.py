"""scripts/kalibrlash.py testlari. Haqiqiy T05 fayllari ishlatilmaydi: tmp_path da kichik soxta CSV lar."""
import csv
import json
import math
import random

import numpy as np
import pandas as pd
import pytest

import gibrid_model
import ekin_parametrlari as ep
from scripts import kalibrlash as kb

EKINLAR = kb.EKINLAR
MU_USTUN = ["id", "ekin", "takroriy", "t_mavsum", "mu_ph", "mu_gumus", "mu_tekstura", "mu_ec", "mu_harorat",
            "mu_sovuqsiz"]
LABELLAR = ["cotton", "wheat", "maize", "rice", "alfalfa", "wheat-other"]


def _yoz(yol, ustunlar, qatorlar):
    with open(yol, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(ustunlar)
        for q in qatorlar:
            w.writerow(["" if q.get(u) is None else q.get(u) for u in ustunlar])


def _natija_yoz(papka, nuqtalar, mu_qator, portal_qator):
    """nuqtalar: [{id, label_1, qism, blok, holat?, ph?}]"""
    ust = ["id", "lat", "lon", "yil", "label_1", "qism", "blok", "holat", "ph", "iqlim_holat"]
    _yoz(papka / "kirish.csv", ust, [{"holat": "ok", "ph": 7.5, **n} for n in nuqtalar])
    _yoz(papka / "mu.csv", MU_USTUN, mu_qator)
    _yoz(papka / "portal.csv", ["id", "ekin", "S_final", "orin", "iqlim_ishlatildi"], portal_qator)


def _sintetik(papka, har_qism=42, seed=1):
    """kalib va test: har qismda har label 6 tadan; mu tasodifiy, kuzatilgan ekin biroz yuqoriroq."""
    rng = random.Random(seed)
    nuqtalar, mu, portal = [], [], []
    for qism in ("kalib", "test"):
        for i in range(har_qism):
            id_ = f"{qism[0].upper()}{i:03d}"
            label = LABELLAR[i % len(LABELLAR)]
            nuqtalar.append({"id": id_, "label_1": label, "qism": qism, "blok": f"{qism}_{i // 4}"})
            kuz = kb.LABEL_EKIN[label]
            for ekin in EKINLAR:
                bonus = 0.25 if ekin == kuz else 0.0
                f = lambda: round(min(1.0, rng.random() * 0.75 + bonus), 4)  # noqa: E731
                mu.append({"id": id_, "ekin": ekin, "takroriy": 0, "t_mavsum": None, "mu_ph": f(), "mu_gumus": f(),
                           "mu_tekstura": f(), "mu_ec": f(), "mu_harorat": None, "mu_sovuqsiz": None})
            for nom in ("Kuzgi bug'doy", "G'o'za (paxta)", "Makkajo'xori (don)", "Kartoshka", "Mosh (takroriy)"):
                portal.append({"id": id_, "ekin": nom, "S_final": round(rng.random(), 3), "orin": 1,
                               "iqlim_ishlatildi": 0})
    _natija_yoz(papka, nuqtalar, mu, portal)
    return nuqtalar


def _df(nuqtalar):
    """nuqtalar: [(id, kuzatilgan, {ekin: S})] -> uzun jadval (model = 'gibrid', D yo'q)."""
    q = []
    for id_, kuz, ballar in nuqtalar:
        for ekin in EKINLAR:
            q.append({"id": id_, "qism": "test", "blok": id_, "kuzatilgan": kuz, "model": "gibrid", "ekin": ekin,
                      "S": ballar.get(ekin), "D": None})
    d = pd.DataFrame(q)
    d["S"] = pd.to_numeric(d["S"]).astype(float)
    d["D"] = pd.to_numeric(d["D"]).astype(float)
    return d


# 1. label moslash
def test_label_moslash_va_meta(tmp_path):
    _sintetik(tmp_path)
    ust = ["id", "lat", "lon", "yil", "label_1", "qism", "blok", "holat", "ph", "iqlim_holat"]
    qator = list(csv.DictReader(open(tmp_path / "kirish.csv", encoding="utf-8")))
    qator[0]["label_1"] = "unknown"
    qator[1]["label_1"] = "wheat-other"
    qator[2]["label_1"] = "orchard"
    _yoz(tmp_path / "kirish.csv", ust, qator)
    nuqtalar, chiqarilgan, _, _ = kb.nuqtalarni_yig(str(tmp_path))
    kuz = {n["id"]: n["kuzatilgan"] for n in nuqtalar}
    assert qator[0]["id"] not in kuz
    assert kuz[qator[1]["id"]] == "kuzgi bug'doy" and qator[2]["id"] not in kuz   # orchard chiqariladi (T10)
    sabab = {"label_1=unknown": 1, "olma_chiqarilgan": 1}
    assert chiqarilgan == sabab
    meta = kb.ishga_tushir(str(tmp_path), str(tmp_path / "c"), bootstrap=5)
    assert meta["chiqarilgan"] == sabab
    assert json.load(open(tmp_path / "c" / "meta.json", encoding="utf-8"))["chiqarilgan"] == sabab
    assert meta["nuqtalar_soni"]["kalib"] + meta["nuqtalar_soni"]["test"] == 82


# 1b. yil filtri
def test_yil_filtri_boshqa_yillarni_chiqaradi(tmp_path):
    _sintetik(tmp_path)
    ust = ["id", "lat", "lon", "yil", "label_1", "qism", "blok", "holat", "ph", "iqlim_holat"]
    qator = list(csv.DictReader(open(tmp_path / "kirish.csv", encoding="utf-8")))
    for i, q in enumerate(qator):
        q["yil"] = 2016 if i < 60 else 2017
    _yoz(tmp_path / "kirish.csv", ust, qator)
    hammasi, ch0, _, _ = kb.nuqtalarni_yig(str(tmp_path))
    nuqtalar, chiqarilgan, _, _ = kb.nuqtalarni_yig(str(tmp_path), 2016)
    assert len(hammasi) == 84 and ch0 == {}
    assert {n["id"] for n in nuqtalar} == {q["id"] for q in qator[:60]}
    assert chiqarilgan == {"yil_filtri": 24}
    meta = kb.ishga_tushir(str(tmp_path), str(tmp_path / "c"), bootstrap=5, yil=2016)
    assert meta["yil_filtri"] == 2016
    assert json.load(open(tmp_path / "c" / "meta.json", encoding="utf-8"))["yil_filtri"] == 2016
    assert kb.ishga_tushir(str(tmp_path), str(tmp_path / "d"), bootstrap=5)["yil_filtri"] is None


# 2. gibrid = agregat
def test_gibrid_agregatga_teng():
    mu = {"ph": 1.0, "gumus": 0.9, "tekstura": 0.8}
    w = {k: 1 / 3 for k in mu}
    kutilgan = gibrid_model.agregat(mu, w, 0.5, ep.VETO, 0.05)["S"]
    assert kb.modellar_S(mu, 0.5, 0.05)["gibrid"] == pytest.approx(kutilgan, abs=1e-9)
    assert kb.modellar_S(mu, 0.5, 0.05)["libix"] == pytest.approx(
        gibrid_model.agregat(mu, w, 1.0, ep.VETO, 0.05)["S"], abs=1e-9)


# 3. veto
def test_veto_ph_nol():
    s = kb.modellar_S({"ph": 0.0, "gumus": 0.9, "tekstura": 0.8}, 0.5, 0.05)
    assert s["gibrid"] == s["libix"] == s["wgm"] == s["storie"] == 0.0
    assert s["saw"] > 0


# 4. yo'q omil
def test_yoq_omil_vaznlar_uchdan():
    mu = {"ph": 0.9, "gumus": 0.8, "tekstura": 0.7, "ec": None, "harorat": None, "sovuqsiz": None}
    w = kb.teng_vaznlar(mu)
    assert set(w) == {"ph", "gumus", "tekstura"} and all(v == pytest.approx(1 / 3) for v in w.values())
    s = kb.modellar_S(mu, 0.3, 0.05)
    assert s["gibrid"] == pytest.approx(gibrid_model.agregat({k: mu[k] for k in w}, w, 0.3, ep.VETO, 0.05)["S"])
    assert all(v is None for v in kb.modellar_S({k: None for k in kb.OMILLAR}, 0.5, 0.05).values())


# 5. SAW, Storie
def test_saw_storie():
    s = kb.modellar_S({"ph": 0.5, "gumus": 1.0}, 0.5, 0.05)
    assert s["saw"] == pytest.approx(75.0) and s["storie"] == pytest.approx(50.0)


# 6. AUC mukammal
def test_auc_mukammal():
    nuq = [(f"a{i}", "g'o'za", {"g'o'za": 90.0}) for i in range(5)] + \
          [(f"b{i}", "sholi", {"g'o'za": 10.0 + i}) for i in range(6)]
    m = kb.metrikalar(_df(nuq), "gibrid")
    assert m["auc"]["g'o'za"] == pytest.approx(1.0)


# 7. AUC teng ballar
def test_auc_teng_ballar():
    nuq = [(f"a{i}", "g'o'za", {"g'o'za": 70.0}) for i in range(5)] + \
          [(f"b{i}", "sholi", {"g'o'za": 70.0}) for i in range(6)]
    assert kb.metrikalar(_df(nuq), "gibrid")["auc"]["g'o'za"] == pytest.approx(0.5)


# 8. AUC kam namuna
def test_auc_kam_namuna_makroga_kirmaydi():
    nuq = [(f"a{i}", "g'o'za", {"g'o'za": 90.0, "sholi": 10.0}) for i in range(5)] + \
          [(f"b{i}", "sholi", {"g'o'za": 10.0, "sholi": 90.0}) for i in range(3)] + \
          [(f"c{i}", "beda", {"g'o'za": 20.0, "sholi": 30.0}) for i in range(6)]
    m = kb.metrikalar(_df(nuq), "gibrid")
    assert m["auc"]["sholi"] is None and m["auc_n"]["sholi"][0] == 3
    assert m["auc"]["g'o'za"] == pytest.approx(1.0)
    assert m["auc_makro"] == pytest.approx(m["auc"]["g'o'za"])  # beda ham <5 (ballar yo'q): faqat g'o'za


# 9. yaroqli va ortiqcha
def test_yaroqli_va_ortiqcha():
    nuq = [("p1", "g'o'za", {"g'o'za": 60.0, "kuzgi bug'doy": 70.0, "makkajo'xori": 55.0, "sholi": 10.0}),
           ("p2", "g'o'za", {"g'o'za": 40.0, "kuzgi bug'doy": 10.0, "makkajo'xori": 20.0})]
    m = kb.metrikalar(_df(nuq), "gibrid")
    assert m["yaroqli_ulush"] == pytest.approx(0.5)
    assert m["ortiqcha_yaroqli"] == pytest.approx(1.0)
    assert m["n"] == 2


# 10. top3_teng
def test_top3_teng():
    nuq = [("p1", "g'o'za", {e: 80.0 for e in EKINLAR[:5]})]
    m = kb.metrikalar(_df(nuq), "gibrid")
    assert m["top3_teng"] == pytest.approx(0.6)
    assert m["teng_soni"] == 5


# 11. γ tanlash teng holatda
def test_gamma_tanlash_teng_holat():
    q = [{"gamma": 0.2, "nuqta_ichi": 0.600, "yaroqli_ulush": 0.8},
         {"gamma": 0.5, "nuqta_ichi": 0.603, "yaroqli_ulush": 0.8},
         {"gamma": 0.9, "nuqta_ichi": 0.500, "yaroqli_ulush": 0.9}]
    assert kb.gamma_tanla(q) == 0.2
    q[1]["yaroqli_ulush"] = 0.85          # nuqta_ichi teng, yaroqli kattasi
    assert kb.gamma_tanla(q) == 0.5
    q[1]["nuqta_ichi"] = 0.61             # nuqta_ichi aniq yuqori
    q[0]["yaroqli_ulush"] = 0.99
    assert kb.gamma_tanla(q) == 0.5


# 12. kosinus nomlari
def test_kosinus_nomlari(tmp_path):
    assert kb.portal_ekin_nomi("Kuzgi bug'doy") == "kuzgi bug'doy"
    assert kb.portal_ekin_nomi("G'o'za (paxta)") == "g'o'za"
    assert kb.portal_ekin_nomi("Mosh (takroriy)") is None
    with pytest.raises(ValueError):
        kb.portal_ekin_nomi("Qovun")
    _sintetik(tmp_path, har_qism=7)
    with open(tmp_path / "portal.csv", "a", encoding="utf-8") as f:
        f.write("F999,Qovun,0.5,1,0\n")
    with pytest.raises(ValueError):
        kb.nuqtalarni_yig(str(tmp_path))


# 13. bootstrap takrorlanuvchan
def test_bootstrap_takrorlanuvchan(tmp_path):
    _sintetik(tmp_path)
    nuq, *_ = kb.nuqtalarni_yig(str(tmp_path))
    test = kb.ballar_df([n for n in nuq if n["qism"] == "test"], 0.3, 0.05)
    a = kb.bootstrap_hisobla(test, kb.MODELLAR, 30, seed=7)
    b = kb.bootstrap_hisobla(test, kb.MODELLAR, 30, seed=7)
    c = kb.bootstrap_hisobla(test, kb.MODELLAR, 30, seed=8)
    for m in kb.MODELLAR:
        assert np.array_equal(a[m]["auc"], b[m]["auc"], equal_nan=True)
        assert kb._oraliq(a[m]["auc"]) == kb._oraliq(b[m]["auc"])
    assert not np.array_equal(a["gibrid"]["auc"], c["gibrid"]["auc"], equal_nan=True)
    kb.ishga_tushir(str(tmp_path), str(tmp_path / "x"), bootstrap=20, seed=3)
    kb.ishga_tushir(str(tmp_path), str(tmp_path / "y"), bootstrap=20, seed=3)
    assert (tmp_path / "x" / "modellar_test.csv").read_text(encoding="utf-8") == \
           (tmp_path / "y" / "modellar_test.csv").read_text(encoding="utf-8")


# 14. kalib/test ajratish
def test_gamma_test_qatorlariga_bogliq_emas(tmp_path):
    _sintetik(tmp_path)
    nuq, *_ = kb.nuqtalarni_yig(str(tmp_path))
    g1, tor1, _ = kb.kalibrla(nuq, 0.05)
    rng = random.Random(99)
    for n in nuq:
        if n["qism"] == "test":
            n["kuzatilgan"] = rng.choice(EKINLAR)
            for ekin in EKINLAR:
                n["mu"][ekin] = {k: (None if v is None else round(rng.random(), 4)) for k, v in n["mu"][ekin].items()}
    g2, tor2, _ = kb.kalibrla(nuq, 0.05)
    assert g1 == g2 and tor1 == tor2


# Chiqish fayllari: format
def test_chiqish_fayllari(tmp_path):
    _sintetik(tmp_path)
    meta = kb.ishga_tushir(str(tmp_path), str(tmp_path / "c"), bootstrap=10)
    for f in ("ballar.csv", "gamma_tori.csv", "eps_tekshiruv.csv", "modellar_test.csv", "auc_ekinlar.csv",
              "nuqta_ichi_ekinlar.csv", "farqlar.csv", "meta.json"):
        assert (tmp_path / "c" / f).exists()
    ballar = list(csv.DictReader(open(tmp_path / "c" / "ballar.csv", encoding="utf-8")))
    assert list(ballar[0]) == kb.BALLAR_USTUNLAR
    kos = [q for q in ballar if q["model"] == "kosinus" and q["ekin"] == "sholi"]
    assert kos and all(q["S"] == "" for q in kos)     # portalda sholi yo'q -> bo'sh katak
    assert len(list(csv.DictReader(open(tmp_path / "c" / "gamma_tori.csv", encoding="utf-8")))) == 21
    assert meta["iqlim_bor_soni"] == 0 and meta["mu_ec_bor_soni"] == 84
    assert math.isclose(meta["gamma"] * 20, round(meta["gamma"] * 20))


# Umumiy to'plam: gibrid - kosinus faqat ikkala modelda ham S bor nuqta va ekinlarda
def _ikki_model_df(qatorlar):
    """qatorlar: [(id, kuzatilgan, ekin, S_gibrid, S_kosinus)] -> uzun jadval (ikki model)."""
    q = []
    for id_, kuz, ekin, sg, sk in qatorlar:
        for model, s in (("gibrid", sg), ("kosinus", sk)):
            q.append({"id": id_, "qism": "test", "blok": id_, "kuzatilgan": kuz, "model": model, "ekin": ekin,
                      "S": s, "D": None})
    d = pd.DataFrame(q)
    d["S"] = pd.to_numeric(d["S"]).astype(float)
    d["D"] = pd.to_numeric(d["D"]).astype(float)
    return d


def test_umumiy_farq_faqat_ikkala_modelda_s_bor_katakda():
    qat = []
    for i in range(6):   # g'o'za kuzatilgan: hamma 4 ekin ikkala modelda bor
        qat += [(f"a{i}", "g'o'za", "g'o'za", 90.0, 80.0), (f"a{i}", "g'o'za", "kartoshka", 10.0 + i, 20.0 + i)]
    for i in range(6):   # kuzgi bug'doy kuzatilgan
        qat += [(f"b{i}", "kuzgi bug'doy", "g'o'za", 20.0 + i, 15.0 + i),
                (f"b{i}", "kuzgi bug'doy", "kuzgi bug'doy", 85.0, 70.0)]
    qat.append(("a0", "g'o'za", "kuzgi bug'doy", 99.0, None))      # kosinusda S yo'q -> ikkala modelda ham chiqadi
    qat.append(("s0", "sholi", "g'o'za", 70.0, 70.0))               # kuzatilgan ekin ro'yxatda emas -> nuqta chiqadi
    qat.append(("a0", "g'o'za", "sholi", 95.0, 95.0))               # ekin ro'yxatda emas -> chiqadi
    df = _ikki_model_df(qat)
    u = kb.umumiy_df(df)
    assert set(u["id"]) == {f"a{i}" for i in range(6)} | {f"b{i}" for i in range(6)}
    assert set(u["ekin"]) <= set(kb.UMUMIY_EKINLAR)
    hujayra = u[(u["id"] == "a0") & (u["ekin"] == "kuzgi bug'doy")]
    assert len(hujayra) == 2 and hujayra["S"].isna().all()           # gibrid S = 99 ham olib tashlangan

    ml = {m: kb.metrikalar(u, m) for m in ("gibrid", "kosinus")}
    qator = [{"model": m, "toplam": "umumiy", **{k: ml[m][k] for k in ("yaroqli_ulush", "auc_makro", "nuqta_ichi")}}
             for m in ml]
    farq = {f["metrika"]: f for f in kb.farq_qatorlari(qator, None, "gibrid", "kosinus", "umumiy")}
    assert farq["auc_makro"]["farq"] == pytest.approx(ml["gibrid"]["auc_makro"] - ml["kosinus"]["auc_makro"])
    assert farq["yaroqli_ulush"]["toplam"] == "umumiy"
    assert ml["gibrid"]["n"] == ml["kosinus"]["n"] == 12


def test_umumiy_chiqish_fayllari(tmp_path):
    _sintetik(tmp_path)
    meta = kb.ishga_tushir(str(tmp_path), str(tmp_path / "c"), bootstrap=10)
    um = list(csv.DictReader(open(tmp_path / "c" / "modellar_umumiy.csv", encoding="utf-8")))
    assert "top3" not in um[0] and "top3_teng" not in um[0]
    assert {q["toplam"] for q in um} == {"umumiy"} and len(um) == 7
    farq = list(csv.DictReader(open(tmp_path / "c" / "farqlar.csv", encoding="utf-8")))
    assert {(q["juft"], q["toplam"]) for q in farq} == {("gibrid-kosinus", "umumiy"), ("gibrid-wgm", "toliq"),
                                                                    ("gibrid-chastota", "toliq"), ("kosinus-chastota", "umumiy")}
    tq = list(csv.DictReader(open(tmp_path / "c" / "modellar_test.csv", encoding="utf-8")))
    assert {q["toplam"] for q in tq} == {"toliq"}
    assert meta["umumiy"]["nuqtalar_soni"] == 28        # sintetik: test qismida cotton, wheat, maize, wheat-other


# ---------------------------------------------------------------------------
# T10: nuqta ichidagi metrika (spetsifikatsiya jadvali, 1-11)
# ---------------------------------------------------------------------------

def _ichi(nuq):
    return kb.metrikalar(_df(nuq), "gibrid")


def test_t10_1_mukammal():
    m = _ichi([("p", "g'o'za", {"g'o'za": 90.0, "sholi": 50.0, "beda": 60.0})])
    assert m["nuqta_ichi"] == pytest.approx(1.0)


def test_t10_2_teng():
    m = _ichi([("p", "g'o'za", {"g'o'za": 80.0, "sholi": 80.0, "beda": 80.0})])
    assert m["nuqta_ichi"] == pytest.approx(0.5)


def test_t10_3_eng_past():
    m = _ichi([("p", "g'o'za", {"g'o'za": 10.0, "sholi": 50.0, "beda": 60.0})])
    assert m["nuqta_ichi"] == pytest.approx(0.0)


def test_t10_4_teng_chegarasi():
    m = _ichi([("p", "g'o'za", {"g'o'za": 80.3, "sholi": 80.0})])
    assert m["nuqta_ichi"] == pytest.approx(0.5)            # farq 0.3 < TENG_FARQ
    m = _ichi([("p", "g'o'za", {"g'o'za": 80.5, "sholi": 80.0})])
    assert m["nuqta_ichi"] == pytest.approx(1.0)            # farq = TENG_FARQ -> teng emas
    assert kb.TENG_FARQ == 0.5


def test_t10_5_aralash():
    m = _ichi([("p", "g'o'za", {"g'o'za": 70.0, "sholi": 50.0, "beda": 70.0, "kartoshka": 90.0})])
    assert m["nuqta_ichi"] == pytest.approx((1 + 0.5 + 0) / 3)


def test_t10_6_so_yoq():
    m = _ichi([("p", "g'o'za", {"sholi": 50.0, "beda": 60.0})])
    assert math.isnan(m["nuqta_ichi"]) and m["n"] == 0


def test_t10_7_boshqa_ekin_yoq():
    m = _ichi([("p", "g'o'za", {"g'o'za": 90.0})])
    assert math.isnan(m["nuqta_ichi"])
    # J bo'sh nuqta o'rtachaga kirmaydi
    m = _ichi([("p", "g'o'za", {"g'o'za": 90.0}), ("q", "sholi", {"sholi": 90.0, "beda": 10.0})])
    assert m["nuqta_ichi"] == pytest.approx(1.0)


def test_t10_8_gozasiz():
    m = _ichi([("p", "g'o'za", {"g'o'za": 10.0, "sholi": 50.0}),
               ("q", "kuzgi bug'doy", {"kuzgi bug'doy": 90.0, "sholi": 50.0})])
    assert m["nuqta_ichi"] == pytest.approx(0.5)
    assert m["nuqta_ichi_gozasiz"] == pytest.approx(1.0)
    n_g, c_g = m["nuqta_ichi_ekin"]["g'o'za"]
    n_b, c_b = m["nuqta_ichi_ekin"]["kuzgi bug'doy"]
    assert (n_g, c_g, n_b, c_b) == (1, 0.0, 1, 1.0)
    assert m["nuqta_ichi_ekin"]["beda"] == (0, None)


def test_t10_9_gamma_tanlash():
    q = [{"gamma": 0.3, "nuqta_ichi": 0.60, "yaroqli_ulush": 0.9},
         {"gamma": 0.7, "nuqta_ichi": 0.62, "yaroqli_ulush": 0.5}]
    assert kb.gamma_tanla(q) == 0.7


def test_t10_10_olma_yoq():
    ekinlar = ep.yukla()["ekinlar"]
    assert len(ekinlar) == 6 and "olma" not in ekinlar
    assert "olma" not in kb.EKINLAR


def test_t10_11_orchard(tmp_path):
    _sintetik(tmp_path)
    ust = ["id", "lat", "lon", "yil", "label_1", "qism", "blok", "holat", "ph", "iqlim_holat"]
    qator = list(csv.DictReader(open(tmp_path / "kirish.csv", encoding="utf-8")))
    qator[0]["label_1"] = "orchard"
    _yoz(tmp_path / "kirish.csv", ust, qator)
    nuqtalar, chiqarilgan, _, _ = kb.nuqtalarni_yig(str(tmp_path))
    assert qator[0]["id"] not in {n["id"] for n in nuqtalar}
    assert chiqarilgan == {"olma_chiqarilgan": 1}


def test_t10_chiqish_ustunlari_va_farqlar(tmp_path):
    _sintetik(tmp_path)
    kb.ishga_tushir(str(tmp_path), str(tmp_path / "c"), bootstrap=10)
    tq = list(csv.DictReader(open(tmp_path / "c" / "modellar_test.csv", encoding="utf-8")))
    for u in ("nuqta_ichi", "nuqta_ichi_q2.5", "nuqta_ichi_q97.5", "nuqta_ichi_gozasiz"):
        assert u in tq[0] and tq[0][u] != ""
    ic = list(csv.DictReader(open(tmp_path / "c" / "nuqta_ichi_ekinlar.csv", encoding="utf-8")))
    assert list(ic[0]) == ["toplam", "model", "ekin", "n", "nuqta_ichi"]
    assert {q["toplam"] for q in ic} == {"toliq", "umumiy"} and len(ic) == 2 * 7 * len(kb.EKINLAR)
    farq = list(csv.DictReader(open(tmp_path / "c" / "farqlar.csv", encoding="utf-8")))
    assert {(q["juft"], q["toplam"], q["metrika"]) for q in farq if q["metrika"] == "nuqta_ichi"} == \
           {("gibrid-kosinus", "umumiy", "nuqta_ichi"), ("gibrid-wgm", "toliq", "nuqta_ichi"),
            ("gibrid-chastota", "toliq", "nuqta_ichi"), ("kosinus-chastota", "umumiy", "nuqta_ichi")}
    gt = list(csv.DictReader(open(tmp_path / "c" / "gamma_tori.csv", encoding="utf-8")))
    assert "nuqta_ichi" in gt[0] and gt[0]["nuqta_ichi"] != ""


# ---------------------------------------------------------------------------
# T11: bazaviy model "chastota"
# ---------------------------------------------------------------------------

def _nq(id_, qism, kuz):
    return {"id": id_, "qism": qism, "blok": id_, "kuzatilgan": kuz, "ph": None, "mu": {}, "t_mavsum": {}, "kosinus": {}}


def _chastota_S(nuqtalar):
    d = kb.ballar_df(nuqtalar, 0.5, 0.05, ("chastota",))
    return {(q["id"], q["ekin"]): q["S"] for q in d.to_dict("records")}


def test_t11_1_ulushlar():
    kalib = [_nq(f"g{i}", "kalib", "g'o'za") for i in range(3)] + [_nq("b0", "kalib", "kuzgi bug'doy")]
    p = kb.chastota_ulushlar(kalib)
    assert p["g'o'za"] == pytest.approx(0.75) and p["kuzgi bug'doy"] == pytest.approx(0.25)
    assert all(p[e] == 0.0 for e in EKINLAR if e not in ("g'o'za", "kuzgi bug'doy"))   # 0 (None emas)
    S = _chastota_S(kalib)
    assert S[("g0", "g'o'za")] == pytest.approx(75.0) and S[("g0", "sholi")] == 0.0
    assert kb.chastota_ulushlar([_nq("t", "test", "g'o'za")]) == {e: None for e in EKINLAR}   # kalib yo'q: to'qima yo'q


def test_t11_2_test_malumoti_ishlatilmaydi():
    kalib = [_nq(f"g{i}", "kalib", "g'o'za") for i in range(3)] + [_nq("b0", "kalib", "kuzgi bug'doy")]
    a = _chastota_S(kalib + [_nq("t1", "test", "sholi"), _nq("t2", "test", "beda")])
    b = _chastota_S(kalib + [_nq("t1", "test", "g'o'za"), _nq("t2", "test", "kartoshka")])
    assert [v for (i, e), v in a.items() if i == "t1"] == [v for (i, e), v in b.items() if i == "t1"]
    assert kb.chastota_ulushlar(kalib + [_nq("t1", "test", "sholi")]) == kb.chastota_ulushlar(kalib)


def test_t11_3_nuqta_ichida():
    nuq = [_nq(f"k{i}", "kalib", "kuzgi bug'doy") for i in range(4)] + [_nq("t", "test", "kuzgi bug'doy")]
    d = kb.ballar_df(nuq, 0.5, 0.05, ("chastota",))
    m = kb.metrikalar(d[d["qism"] == "test"], "chastota")
    assert m["nuqta_ichi"] == pytest.approx(1.0)       # bug'doy 100, qolganlari 0


def test_t11_4_farq(tmp_path):
    _sintetik(tmp_path)
    meta = kb.ishga_tushir(str(tmp_path), str(tmp_path / "c"), bootstrap=10)
    tq = {q["model"]: q for q in csv.DictReader(open(tmp_path / "c" / "modellar_test.csv", encoding="utf-8"))}
    uq = {q["model"]: q for q in csv.DictReader(open(tmp_path / "c" / "modellar_umumiy.csv", encoding="utf-8"))}
    farq = {(q["juft"], q["toplam"], q["metrika"]): q
            for q in csv.DictReader(open(tmp_path / "c" / "farqlar.csv", encoding="utf-8"))}
    for juft, toplam, jad, a, b in (("gibrid-chastota", "toliq", tq, "gibrid", "chastota"),
                                    ("kosinus-chastota", "umumiy", uq, "kosinus", "chastota")):
        for metrika in ("nuqta_ichi", "auc_makro"):
            q = farq[(juft, toplam, metrika)]
            qol = float(jad[a][metrika]) - float(jad[b][metrika])          # qo'lda: ikki modelning ayirmasi
            assert float(q["farq"]) == pytest.approx(qol, abs=1e-9)
            assert q["q2.5"] != "" and q["q97.5"] != ""                    # bootstrap oralig'i
        assert (juft, toplam, "yaroqli_ulush") not in farq
    # chastota_ulushlar meta.json da: kalib qismidagi ulushlar, yig'indi 1
    ul = json.load(open(tmp_path / "c" / "meta.json", encoding="utf-8"))["chastota_ulushlar"]
    assert set(ul) == set(EKINLAR) and sum(ul.values()) == pytest.approx(1.0)
    assert ul == meta["chastota_ulushlar"] and "chastota" in tq and "chastota" in uq


def test_gamma_qolda(tmp_path):
    _sintetik(tmp_path)
    m = kb.ishga_tushir(str(tmp_path), str(tmp_path / "q"), bootstrap=5, gamma_qolda=0.0)
    assert m["gamma"] == 0.0 and m["gamma_qolda"] is True
    assert json.load(open(tmp_path / "q" / "meta.json", encoding="utf-8"))["gamma_qolda"] is True
    m1 = kb.ishga_tushir(str(tmp_path), str(tmp_path / "w"), bootstrap=5, gamma_qolda=0.75)
    assert m1["gamma"] == 0.75
    assert kb.ishga_tushir(str(tmp_path), str(tmp_path / "e"), bootstrap=5)["gamma_qolda"] is False
    with pytest.raises(ValueError):
        kb.ishga_tushir(str(tmp_path), str(tmp_path / "r"), bootstrap=5, gamma_qolda=1.5)


def test_teng_chegarasi_c():
    S = np.array([[80.0, 78.0]])
    obs = np.array([0])
    assert kb.nuqta_ichi_c(S, obs)[0] == 1.0                  # standart 0.5
    assert kb.nuqta_ichi_c(S, obs, 0.5)[0] == 1.0
    assert kb.nuqta_ichi_c(S, obs, 5)[0] == 0.5
    assert kb.TENG_FARQ == 0.5                                 # tartiblash chegarasi o'zgarmagan


def test_teng_sezgirlik_csv(tmp_path):
    _sintetik(tmp_path)
    kb.ishga_tushir(str(tmp_path), str(tmp_path / "c"), bootstrap=5, tenglar=(0.5, 5.0))
    tez = list(csv.DictReader(open(tmp_path / "c" / "teng_sezgirlik.csv", encoding="utf-8")))
    assert list(tez[0].keys()) == ["teng", "model", "toplam", "nuqta_ichi", "q2.5", "q97.5"]
    assert {r["teng"] for r in tez} == {"0.5", "5.0"}
    assert len(tez) == 2 * 2 * len(kb.MODELLAR)
    # teng = 0.5 asosiy hisob bilan mos
    asos = {r["model"]: r["nuqta_ichi"] for r in csv.DictReader(open(tmp_path / "c" / "modellar_test.csv", encoding="utf-8"))}
    for r in tez:
        if r["teng"] == "0.5" and r["toplam"] == "toliq":
            assert float(r["nuqta_ichi"]) == pytest.approx(float(asos[r["model"]]))
    with pytest.raises(ValueError):
        kb.ishga_tushir(str(tmp_path), str(tmp_path / "z"), bootstrap=5, tenglar=(0,))


def test_t14_10_ko_p_yil(tmp_path):
    _sintetik(tmp_path)
    ust = ["id", "lat", "lon", "yil", "label_1", "qism", "blok", "holat", "ph", "iqlim_holat"]
    qator = list(csv.DictReader(open(tmp_path / "kirish.csv", encoding="utf-8")))
    for i, q in enumerate(qator):
        q["yil"] = 2015 + i % 4                      # 2015, 2016, 2017, 2018 navbatma
    _yoz(tmp_path / "kirish.csv", ust, qator)
    id_ = lambda yillar: {q["id"] for i, q in enumerate(qator) if 2015 + i % 4 in yillar}  # noqa: E731
    n3, ch3, _, _ = kb.nuqtalarni_yig(str(tmp_path), [2015, 2016, 2017])
    assert {n["id"] for n in n3} == id_({2015, 2016, 2017}) and ch3 == {"yil_filtri": 21}
    n2, _, _, _ = kb.nuqtalarni_yig(str(tmp_path), (2015, 2016))
    assert {n["id"] for n in n2} == id_({2015, 2016})
    n1, _, _, _ = kb.nuqtalarni_yig(str(tmp_path), 2016)           # bitta int ham ishlaydi
    assert {n["id"] for n in n1} == id_({2016})
    meta = kb.ishga_tushir(str(tmp_path), str(tmp_path / "c"), bootstrap=5, yil=[2015, 2016, 2017])
    assert meta["yil_filtri"] == [2015, 2016, 2017]
    assert kb.ishga_tushir(str(tmp_path), str(tmp_path / "d"), bootstrap=5, yil=[2016])["yil_filtri"] == 2016


def test_t14_mu_fayl_va_issiqlik_ustuni(tmp_path):
    _sintetik(tmp_path)                                    # mu.csv da mu_issiqlik ustuni yo'q (eski format)
    nuqtalar, _, _, _ = kb.nuqtalarni_yig(str(tmp_path))
    assert all(v["issiqlik"] is None for n in nuqtalar for v in n["mu"].values())
    assert kb.OMILLAR == ep.OMILLAR and "issiqlik" in kb.OMILLAR
    # --mu: boshqa fayl o'qiladi; mu_issiqlik ustuni bo'lsa omilga kiradi
    mu = list(csv.DictReader(open(tmp_path / "mu.csv", encoding="utf-8")))
    for q in mu:
        q["mu_issiqlik"] = 0.5
    yangi = tmp_path / "mu_yangi.csv"
    _yoz(yangi, list(mu[0].keys()), mu)
    n2, _, _, _ = kb.nuqtalarni_yig(str(tmp_path), None, str(yangi), issiqlik=True)   # T15: --issiqlik kerak
    assert all(v["issiqlik"] == 0.5 for n in n2 for v in n["mu"].values())
    meta = kb.ishga_tushir(str(tmp_path), str(tmp_path / "c"), bootstrap=5, mu_yol=str(yangi), issiqlik=True)
    assert meta["mu_fayl"] == "mu_yangi.csv"
    assert kb.ishga_tushir(str(tmp_path), str(tmp_path / "d"), bootstrap=5)["mu_fayl"] == "mu.csv"
