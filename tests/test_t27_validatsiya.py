"""T27: tanlash, belgilar va metrikalar (tarmoqsiz, kichik soxta kirishlar)."""
import numpy as np
import pandas as pd
import pytest

from scripts import t27_validatsiya as t27


@pytest.mark.parametrize("label,ekin", [
    ("cotton", "g'o'za"), ("wheat-other", "kuzgi bug'doy"), ("wheat-maize", "kuzgi bug'doy"), ("rice-vegetables", "sholi"),
    ("carrots", "sabzi"), ("orchard", None), ("vegetables", None), ("fallow", None), ("cotton-rice", None), ("potato-maize", None)])
def test_belgi(label, ekin):
    assert t27.belgi_ekin(label) == ekin


def test_tanla_eski_fid_katak_va_kvota(monkeypatch):
    monkeypatch.setattr(t27, "KOPI", 5)
    y = [{"fid": i, "guruh": "fargona2017", "ekin": "g'o'za", "lat": 40.0011 + 0.01 * (i // 2), "lon": 71.0011} for i in range(40)]
    a = t27.tanla([dict(v) for v in y], {0, 1, 2})
    assert len(a) == 5 and not {0, 1, 2} & {v["fid"] for v in a}
    assert len({round(v["lat"], 4) for v in a}) == 5                 # bitta katakdan bitta
    assert [v["fid"] for v in a] == [v["fid"] for v in t27.tanla([dict(v) for v in y], {0, 1, 2})]
    assert all(v["blok"].startswith("fargona2017_") for v in a)


def test_ishlatilgan_ulushlar():
    fid, ulush = t27.ishlatilgan()
    assert len(fid) > 600 and sum(ulush.values()) == pytest.approx(1)
    assert ulush["mosh"] == 0 and ulush["g'o'za"] > ulush["beda"] > 0


def test_yaroqli_qator():
    S = np.array([[60, 40, 80.0], [np.nan, 70, 70], [30, 90, 90]])
    a, b = t27.yaroqli_qator(S, np.array([0, 0, 0]))
    assert (a[0], b[0]) == (1, 0.5) and np.isnan(a[1]) and (a[2], b[2]) == (0, 1)


def test_spearman_qator():
    A = np.array([[1, 2, 3.0], [1, 2, 3], [5, 5, 5], [1, np.nan, 2]])
    B = np.array([[10, 20, 30.0], [3, 2, 1], [1, 2, 3], [1, 2, 3]])
    r = t27.spearman_qator(A, B)
    assert r[0] == pytest.approx(1) and r[1] == pytest.approx(-1) and np.isnan(r[2]) and np.isnan(r[3])


def test_oraliq_blok_va_bosh():
    x = np.r_[np.zeros(50), np.ones(50)]
    r = t27.oraliq(x, ["a"] * 50 + ["b"] * 50)
    assert r["qiymat"] == 0.5 and r["bloklar"] == 2 and (r["q2.5"], r["q97.5"]) == (0, 1)
    assert t27.oraliq([np.nan], ["a"])["qiymat"] is None


def test_mezonlar():
    q = []
    for g in t27.GURUHLAR:
        past = 0.6 if g != "xorazm2015" else 0.4
        for k, m, s, lo in (("farq_yaroqli", "v2", "14", 0.0), ("nuqta_ichi", "v2", "14", past),
                            ("nuqta_ichi_farq", "v2-v1", "6", 0.01), ("spearman_gaez", "v2", "13", -0.1)):
            q.append({"guruh": g, "korsatkich": k, "model": m, "toplam": s, "q2.5": lo})
    assert t27.mezonlar(pd.DataFrame(q)) == {"M1": False, "M2": True, "M3": True, "M3_guruhlar": 4, "M4": True, "M5": False}
