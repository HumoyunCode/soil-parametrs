# -*- coding: utf-8 -*-
"""ESP (FAO 29, 15-jadval): faqat qat'iy to'siq; Sim, Libix va vaznlarga kirmaydi."""
import pytest

import ekin_tavsiya as et
import shorlanish as sh

LAYER = {"phh2o": 7.0, "gumus": 1.6, "clay": 20, "sand": 40, "silt": 40}
LAYERS = {"0-5 cm": LAYER, "5-15 cm": LAYER, "15-30 cm": LAYER}
BUGDOY, MAKKA, GOZA = "Kuzgi bug'doy", "Makkajo'xori (don)", "G'o'za (paxta)"


def _get(esp, nom, **kw):
    res = et.tavsiya_ber(LAYERS, esp=esp, **kw)
    return next(r for r in res["natijalar"] if r.ekin == nom)


def test_bugdoy_esp10_rad_emas():
    r = _get(10.0, BUGDOY)
    assert r.k_hard == 1 and r.status != "rejected" and r.esp_chegara == 40


def test_makka_chegarada_va_oshganda():
    assert _get(15.0, MAKKA).k_hard == 1
    r = _get(15.1, MAKKA)
    assert r.k_hard == 0 and r.status == "rejected" and r.s_final == 0.0 and "ESP" in r.izoh


def test_goza_esp60_rad_emas():
    r = _get(60.0, GOZA)
    assert r.k_hard == 1 and r.esp_chegara is None
    assert r.to_dict()["esp_chegara"] is None


@pytest.mark.parametrize("bad", [None, float("nan")])
def test_esp_none_nan_berilmagan_bilan_teng(bad):
    for nom in (BUGDOY, MAKKA, GOZA):
        a, b = _get(bad, nom), _get(None, nom)
        assert (a.k_hard, a.sim, a.libix, a.s_final, a.izoh, a.status) == (b.k_hard, b.sim, b.libix, b.s_final, b.izoh, b.status)


def test_esp_sim_libix_ozgartirmaydi():
    a, b = _get(10.0, MAKKA), _get(None, MAKKA)
    assert a.sim == b.sim and a.libix == b.libix and a.s_final == b.s_final


def test_esp_qatlam():
    sal = {"esp_d1": 3.0, "esp_d2": 9.0, "esp_0_30": 5.0}
    assert sh.esp_qatlam(sal, "0-5cm") == 3.0 and sh.esp_qatlam(sal, "5-15 cm") == 3.0
    assert sh.esp_qatlam(sal, "15-30cm") == pytest.approx((5 * 3.0 + 10 * 9.0) / 15)
    assert sh.esp_qatlam(sal, "0-30cm") == 5.0
    assert sh.esp_qatlam({"esp_d1": None, "esp_d2": 9.0}, "15-30cm") is None
    assert sh.esp_qatlam({"esp_d1": None, "esp_d2": 9.0}, "0-5cm") is None
    assert sh.esp_qatlam(None, "0-5cm") is None and sh.esp_qatlam(sal, "30-60cm") is None


SABZI = "Sabzi"


def test_esp_40_1_sabzi_va_bugdoy_rad():
    for nom in (SABZI, BUGDOY):
        r = _get(40.1, nom)
        assert r.k_hard == 0 and r.s_final == 0.0 and "ESP=40.1% > 40%" in r.izoh


def test_tavsiya_qatlam_15_30_makka_rad():
    sal = {"esp_d1": 3.0, "esp_d2": 40.0}
    esp = sh.esp_qatlam(sal, "15-30cm")
    assert esp > 15
    res = et.tavsiya_qatlam(LAYER, "15-30cm", esp=esp)
    r = next(x for x in res["natijalar"] if x.ekin == MAKKA)
    assert r.k_hard == 0 and "ESP" in r.izoh


def test_esp_tosigi_iqlim_bilan_ham():
    import iqlim_model as im
    prof = im.IqlimProfil(oy_t=[10.0] * 12, oy_p=[30.0] * 12, sovuqsiz_kun=200.0, yer_turi="sugoriladigan")
    res = et.tavsiya_ber(LAYERS, iqlim=prof, esp=15.1)
    r = next(x for x in res["natijalar"] if x.ekin == MAKKA)
    assert r.k_hard == 0 and r.s_final == 0.0 and "ESP" in r.izoh
