# -*- coding: utf-8 -*-
"""Sho'rlanish (EC) omili: Maas-Hoffman a'zolik funksiyasi va uning modeldagi o'rni."""
import pytest

import ekin_tavsiya as et
import soil_service

LAYER = {"phh2o": 7.0, "gumus": 1.6, "clay": 20, "sand": 40, "silt": 40}
LAYERS = {"0-5 cm": LAYER, "5-15 cm": LAYER, "15-30 cm": LAYER}


def _get(res, nom):
    return next(r for r in res["natijalar"] if r.ekin == nom)


def _cos(mu, w):
    import math
    num = sum(a * b for a, b in zip(w, mu))
    den = math.sqrt(sum(a * b * b for a, b in zip(w, mu))) * math.sqrt(sum(w))
    return min(1.0, num / den)


def test_mu_ec_makkajoxori_oddiy():
    assert et.mu_ec(2.48, 1.7, 12) == pytest.approx(1 - 12 * 0.78 / 100)   # 0.9064


def test_mu_ec_chegaralar():
    t, b = 1.7, 12
    assert et.mu_ec(t, t, b) == 1.0 and et.mu_ec(0.0, t, b) == 1.0
    ec0 = t + 100 / b
    assert et.mu_ec(ec0, t, b) == pytest.approx(0.0, abs=1e-12)
    assert et.mu_ec(ec0 + 5, t, b) == 0.0


def test_ec_nol_bolsa_rad():
    ec0 = 1.7 + 100 / 12
    res = et.tavsiya_ber(LAYERS, ec=ec0 + 0.01)
    r = _get(res, "Makkajo'xori (don)")
    assert r.mu_ec == 0.0 and r.k_hard == 0 and r.s_final == 0.0 and r.status == "rejected"
    assert "Sho'rlanish" in r.izoh and "EC0" in r.izoh


def test_mosh_kungaboqar_ec_hisobga_olinadi():
    assert et.EKINLAR["Mosh (takroriy)"]["ec"] == (1.8, 20.7)
    assert et.EKINLAR["Kungaboqar"]["ec"] == (4.8, 5.0)
    a = et.tavsiya_ber(LAYERS, ec=4.8)
    assert _get(a, "Kungaboqar").mu_ec == 1.0
    assert _get(a, "Mosh (takroriy)").mu_ec == pytest.approx(1 - 20.7 * 3.0 / 100)
    assert _get(et.tavsiya_ber(LAYERS, ec=1.8), "Mosh (takroriy)").mu_ec == 1.0
    r = _get(et.tavsiya_ber(LAYERS, ec=24.8), "Kungaboqar")
    assert r.mu_ec == 0.0 and r.status == "rejected" and r.s_final == 0.0
    assert _get(et.tavsiya_ber(LAYERS, ec=None), "Kungaboqar").mu_ec is None


def test_ekinda_ec_kaliti_yoq_omil_tushiriladi(monkeypatch):
    talab = dict(et.EKINLAR["Kungaboqar"])
    talab.pop("ec")
    monkeypatch.setitem(et.EKINLAR, "Kungaboqar", talab)
    a = _get(et.tavsiya_ber(LAYERS, ec=6.0), "Kungaboqar")
    b = _get(et.tavsiya_ber(LAYERS, ec=None), "Kungaboqar")
    assert a.mu_ec is None
    assert a.s_final == pytest.approx(b.s_final, abs=1e-12)
    assert a.to_dict()["mu_ec"] is None


def test_ec_yoq_hamma_ekinda_none_va_ogohlantirish():
    res = et.tavsiya_ber(LAYERS)
    assert all(r.mu_ec is None for r in res["natijalar"])
    assert any("EC ma'lumoti yo'q (modelga kirmagan)" in o for o in res["profil"].ogohlantirishlar)
    # vaznlar qayta normallangan: EC siz eski (pH, gumus, tekstura) formula
    for r in res["natijalar"]:
        mu = [r.mu_ph, r.mu_gumus, r.mu_tekstura]
        k = 0 if r.mu_ph == 0 else 1
        exp = k * _cos(mu, [0.30, 0.25, 0.25]) * (min(mu) ** et.GAMMA)
        assert r.s_final == pytest.approx(exp, abs=1e-12)


def test_ec_bilan_vaznlar_va_libix():
    res = et.tavsiya_ber(LAYERS, ec=2.48)
    r = _get(res, "Makkajo'xori (don)")
    assert r.mu_ec == pytest.approx(0.9064)
    mu = [r.mu_ph, r.mu_gumus, r.mu_tekstura, r.mu_ec]
    exp = _cos(mu, [0.30, 0.25, 0.25, 0.20]) * (min(mu) ** et.GAMMA)
    assert r.s_final == pytest.approx(exp, abs=1e-12)
    assert not any("EC ma'lumoti yo'q" in o for o in res["profil"].ogohlantirishlar)


@pytest.mark.parametrize("bad", [-1.0, float("nan"), float("inf"), "abc"])
def test_yaroqsiz_ec_omilni_tushiradi(bad):
    res = et.tavsiya_ber(LAYERS, ec=bad)
    assert all(r.mu_ec is None for r in res["natijalar"])
    assert "EC qiymati yaroqsiz (modelga kirmagan)" in res["profil"].ogohlantirishlar
    ref = et.tavsiya_ber(LAYERS)
    assert [r.s_final for r in res["natijalar"]] == [r.s_final for r in ref["natijalar"]]


def test_ishlatilgan_vaznlar():
    v = et.ishlatilgan_vaznlar(False, False)
    assert "ec" not in v and sum(v.values()) == pytest.approx(1.0, abs=1e-3)
    assert et.ishlatilgan_vaznlar(False, True, True, True) == et.VAZNLAR
    w = et.ishlatilgan_vaznlar(True, False)
    assert "ec" not in w and "harorat" in w and sum(w.values()) == pytest.approx(1.0, abs=1e-3)
    assert et.ishlatilgan_vaznlar(True, True, True, True) == et.IQLIM_VAZNLAR


def test_tavsiya_qatlam_ecsiz():
    r = et.tavsiya_qatlam(LAYER, "0-5 cm")
    assert all(x.mu_ec is None for x in r["natijalar"])
    assert "EC ma'lumoti yo'q (bu qatlamda modelga kirmagan)" in r["profil"].ogohlantirishlar
    assert not any("faqat 0–30 sm" in o for o in r["profil"].ogohlantirishlar)


def test_tavsiya_qatlam_ec_bilan():
    r = et.tavsiya_qatlam(LAYER, "0-5 cm", ec=2.48)
    mk = _get(r, "Makkajo'xori (don)")
    assert mk.mu_ec == pytest.approx(0.9064)
    assert not any("EC" in o for o in r["profil"].ogohlantirishlar)


def test_tavsiya_qatlam_ec_nol_rad():
    r = et.tavsiya_qatlam(LAYER, "0-5 cm", ec=1.7 + 100 / 12 + 0.01)
    assert _get(r, "Makkajo'xori (don)").status == "rejected"


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -1.0, "abc"])
def test_tavsiya_qatlam_yaroqsiz_ec_tushiriladi(bad):
    r = et.tavsiya_qatlam(LAYER, "0-5 cm", ec=bad)
    assert all(x.mu_ec is None for x in r["natijalar"])
    assert "EC qiymati yaroqsiz (bu qatlamda modelga kirmagan)" in r["profil"].ogohlantirishlar
    assert not any("EC ma'lumoti yo'q" in o for o in r["profil"].ogohlantirishlar)


def test_ec_qatlam():
    import shorlanish as sh
    sal = {"ec_d1": 2.0, "ec_d2": 5.0}
    for lab in ("0-5cm", "0-5 cm", "5-15cm", "5-15 cm"):
        assert sh.ec_qatlam(sal, lab) == 2.0
    assert sh.ec_qatlam(sal, "15-30cm") == pytest.approx(4.0)
    assert sh.ec_qatlam(sal, "15-30 cm") == pytest.approx(4.0)
    part = {"ec_d1": 2.0, "ec_d2": None}
    assert sh.ec_qatlam(part, "15-30cm") is None and sh.ec_qatlam(part, "0-5cm") == 2.0
    assert sh.ec_qatlam(None, "0-5cm") is None
    assert sh.ec_qatlam(sal, "30-60cm") is None and sh.ec_qatlam(sal, "xyz") is None


def test_get_salinity_d1_d2():
    import shorlanish as sh
    r = sh.get_salinity(40.41103, 71.54507)
    if r is not None:
        assert "ec_d1" in r and "ec_d2" in r and "esp_d1" in r and "esp_d2" in r


def test_interpret_qatlam_ec_api():
    sal = {"available": True, "ec_0_30": 2.0, "ec_d1": 2.0, "ec_d2": 5.0}
    layers = {"0-5cm": LAYER, "5-15cm": LAYER, "15-30cm": LAYER, "30-60cm": LAYER}
    res = soil_service.interpret_soil_parameters(layers, ec=2.0, salinity=sal)["recommendations_by_depth"]
    assert res["0-5cm"]["ec"] == 2.0 and "HWSD" in res["0-5cm"]["ec_manba"]
    assert res["15-30cm"]["ec"] == pytest.approx(4.0)
    assert res["30-60cm"]["ec"] is None and res["30-60cm"]["ec_manba"] is None
    assert any("EC ma'lumoti yo'q" in w for w in res["30-60cm"]["warnings"])
    assert not any("EC" in w for w in res["0-5cm"]["warnings"])
    # 0-30 rejimi o'zgarmagan
    assert any(c["mu_ec"] is not None for c in res["0-30cm"]["crop_suitability"])


def test_vaznlar_yigindisi():
    assert sum(et.VAZNLAR.values()) == pytest.approx(1.0)
    assert sum(et.IQLIM_VAZNLAR.values()) == pytest.approx(1.0)


def test_ec_from_salinity():
    f = soil_service.ec_from_salinity
    assert f({"available": True, "ec_0_30": 2.5}) == 2.5
    assert f({"available": False, "ec_0_30": 2.5}) is None
    assert f({"available": True, "ec_0_30": None}) is None
    assert f(None) is None


@pytest.mark.parametrize("nom", [n for n, t in et.EKINLAR.items() if "ec" in t])
def test_aniq_ec0_da_mu_nol_va_rad(nom):
    t, b = et.EKINLAR[nom]["ec"]
    assert et.mu_ec(t + 100.0 / b, t, b) == 0.0
    r = _get(et.tavsiya_ber(LAYERS, ec=t + 100.0 / b), nom)
    assert r.mu_ec == 0.0 and r.k_hard == 0 and r.s_final == 0.0


def test_ec_ogohlantirishi_takrorlanmaydi():
    hi = {k: dict(LAYER, phh2o=8.6) for k in LAYERS}
    for ec, soz in ((None, "yo'q"), (-1.0, "yaroqsiz")):
        og = et.tavsiya_ber(hi, ec=ec)["profil"].ogohlantirishlar
        assert sum(("EC ma'lumoti" in o or "EC qiymati" in o) for o in og) == 1
        assert sum(soz in o for o in og) == 1


def test_lalmi_iqlim_ec_vaznlar_va_mu():
    import iqlim_model as im
    n = {"available": True, "metrics": {"frost_free_days": 200.0},
         "monthly": {"t": [22.0] * 12, "p": [60.0] * 12}}
    iq = im.profil_yasash(n, "lalmi")
    res = et.tavsiya_ber(LAYERS, iqlim=iq, ec=2.48)
    r = _get(res, "Makkajo'xori (don)")
    assert r.iqlim_ishlatildi and r.mu_ec == pytest.approx(0.9064)
    ec_bor = any(x.mu_ec is not None for x in res["natijalar"])
    assert et.ishlatilgan_vaznlar(True, ec_bor, True, True) == et.IQLIM_VAZNLAR


@pytest.mark.parametrize("bad", [-1.0, float("nan"), float("inf"), True])
def test_ec_qatlam_yaroqsiz_d1(bad):
    import shorlanish as sh
    assert sh.ec_qatlam({"ec_d1": bad, "ec_d2": 5.0}, "0-5cm") is None
    assert sh.ec_qatlam({"ec_d1": bad, "ec_d2": 5.0}, "15-30cm") is None
    assert sh.ec_qatlam({"ec_d1": 2.0, "ec_d2": bad}, "15-30cm") is None


def test_get_salinity_yaqin_katak_d1_d2(monkeypatch):
    import numpy as np
    import shorlanish as sh
    grid = np.array([[sh.NODATA, 7]], dtype=np.uint16)   # (0,0) ma'lumotsiz, (0,1) bor
    table = {7: {"ec": 3.0, "esp": 1.0, "share": 0.0, "ec_d1": 2.5, "ec_d2": 4.5,
                 "esp_d1": 1.5, "esp_d2": 2.5}}
    data = {"grid": grid, "ulx": 60.0, "uly": 41.0, "dx": 0.1, "dy": 0.1, "table": table}
    monkeypatch.setitem(sh._STATE, "loaded", True)
    monkeypatch.setitem(sh._STATE, "data", data)
    r = sh.get_salinity(41.0, 60.0)
    assert r is not None and r["smu_id"] == 7 and r["masofa_km"] > 0
    assert (r["ec_d1"], r["ec_d2"], r["esp_d1"], r["esp_d2"]) == (2.5, 4.5, 1.5, 2.5)


def test_interpret_available_false_ec_yoq():
    layers = {"0-5cm": LAYER, "5-15cm": LAYER, "15-30cm": LAYER}
    res = soil_service.interpret_soil_parameters(
        layers, salinity={"available": False, "ec_d1": 2.0})["recommendations_by_depth"]
    for d in layers:
        assert res[d]["ec"] is None and res[d]["ec_manba"] is None


def test_interpret_d1_bosh_d2_bor():
    layers = {"0-5cm": LAYER, "5-15cm": LAYER, "15-30cm": LAYER}
    sal = {"available": True, "ec_0_30": 2.0, "ec_d1": None, "ec_d2": 5.0}
    res = soil_service.interpret_soil_parameters(layers, ec=2.0, salinity=sal)["recommendations_by_depth"]
    assert res["0-5cm"]["ec"] is None and res["15-30cm"]["ec"] is None
    assert "ec" not in res["0-5cm"]["weights"]
    assert any("EC ma'lumoti yo'q" in w for w in res["0-5cm"]["warnings"])


def test_qatlam_weights_ec_bor_yoq():
    layers = {"0-5cm": LAYER, "30-60cm": LAYER}
    sal = {"available": True, "ec_0_30": 2.0, "ec_d1": 2.0, "ec_d2": 5.0}
    res = soil_service.interpret_soil_parameters(layers, ec=2.0, salinity=sal)["recommendations_by_depth"]
    assert res["0-5cm"]["weights"]["ec"] == pytest.approx(0.20)
    assert "ec" not in res["30-60cm"]["weights"]
    assert sum(res["30-60cm"]["weights"].values()) == pytest.approx(1.0, abs=1e-3)
