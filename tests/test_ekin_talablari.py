# -*- coding: utf-8 -*-
"""06/07-bosqich: pH va tekstura (O'zbekiston jadvali), mu_azot x_krit, maqola_hisob."""
import os
import sys

import pytest

import ekin_tavsiya as et

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import maqola_hisob as mh  # noqa: E402


def _profil(ph, sinf=5):
    return et.Profil(ph=ph, gumus=2.0, gil=20, qum=40, chang=40, usda="loam", milliy_sinf=sinf)


def _n(nom, ph, sinf=5):
    return et.ekinni_ball(_profil(ph, sinf), nom, et.EKINLAR[nom])


def test_ph_tortliklar_jadvaldan():
    assert et.EKINLAR["Kartoshka"]["ph"] == (5.5, 6.5)
    assert et.EKINLAR["G'o'za (paxta)"]["ph"] == (6.8, 8.0)
    assert et.EKINLAR["Kungaboqar"]["ph"] == (6.5, 8.0)
    assert et.PH_CHEKKA == 1.0


def test_goza_ph_778():
    assert _n("G'o'za (paxta)", 7.78).mu_ph == 1.0


def test_bugdoy_ph_778():
    assert _n("Kuzgi bug'doy", 7.78).mu_ph == pytest.approx(0.72)


def test_kartoshka_ph_75_rad():
    r = _n("Kartoshka", 7.5)
    assert r.mu_ph == 0.0 and r.k_hard == 0 and r.s_final == 0.0


def test_kartoshka_ph_749():
    r = _n("Kartoshka", 7.49)
    assert 0.0 < r.mu_ph == pytest.approx(0.01, abs=1e-6) and r.k_hard == 1


def test_ph_optimal_oraliq_va_pastki_chegara():
    for ph in (6.5, 7.0, 8.0):
        assert _n("Kungaboqar", ph).mu_ph == 1.0
    assert _n("Kungaboqar", 5.5).mu_ph == 0.0 and _n("Kungaboqar", 5.5).k_hard == 0


def test_tekstura_toplamlari():
    assert et.EKINLAR["G'o'za (paxta)"]["tekstura"] == {5}
    assert et.EKINLAR["Yeryong'oq"]["tekstura"] == {2, 3, 4}
    assert et.EKINLAR["Kuzgi bug'doy"]["tekstura"] == {5, 6}
    assert et.EKINLAR["Sabzi"]["tekstura"] == {3, 4}


def test_tekstura_moslik():
    assert _n("G'o'za (paxta)", 7.0, 5).mu_tekstura == 1.0
    assert _n("G'o'za (paxta)", 7.0, 6).mu_tekstura == pytest.approx(0.6)
    assert _n("Kartoshka", 7.0, 7).mu_tekstura < 1.0


def test_ph_yoq_xatti_harakat_ozgarmagan():
    # pH yo'q (None) -> to'qima qiymat yo'q: ValueError
    q = {"gumus": 1.6, "clay": 20, "sand": 40, "silt": 40}
    with pytest.raises(ValueError, match="'ph'"):
        et.tavsiya_ber({"0-5 cm": dict(q), "5-15 cm": dict(q), "15-30 cm": dict(q)})


def test_profil_qatlamdan_ph_yoq():
    with pytest.raises(ValueError, match="pH"):
        et.profil_qatlamdan({"gumus": 1.6, "clay": 20, "sand": 40, "silt": 40})


def test_mu_azot_x_krit():
    assert et.mu_azot(0.45) == 0.0
    assert et.mu_azot(0.675) == pytest.approx(0.5)
    assert et.mu_azot(0.9) == 1.0


def test_libix_sof_faqat_a_omillar():
    mu = [0.9, 0.8, 0.7, 0.1]  # oxirgisi B omili (azot)
    w = [0.3, 0.3, 0.3, 0.1]
    assert mh.baza_usullar(mu, w, 3)["libix_sof"] == pytest.approx(0.7)
    assert mh.baza_usullar(mu, w)["libix_sof"] == pytest.approx(0.1)  # a_soni berilmasa: eski xatti-harakat
    assert mh._a_soni(["ph", "gumus", "tekstura", "bdod", "azot"]) == 3


def test_maqola_ustunlar():
    assert "mu_bdod" in mh.MU_USTUNLAR and "mu_azot" in mh.MU_USTUNLAR
    for k in ("esp", "saline_share_pct", "bdod", "azot", "milliy_sinf"):
        assert k in mh.NUQTA_USTUNLAR
    rec = {"id": 1, "lat": 0, "lon": 0, "hudud": "", "yer_turi": "", "holat": "ma'lumot yo'q (x)"}
    q = mh.nuqta_qatori(rec)
    assert set(mh.NUQTA_USTUNLAR) <= set(q) and q["esp"] is None and q["milliy_sinf"] is None


def test_reyting_libix_sof_azot_past():
    q = {"phh2o": 7.0, "gumus": 1.6, "clay": 20, "sand": 40, "silt": 40, "nitrogen": 0.05}
    res = et.tavsiya_ber({"0-5 cm": dict(q), "5-15 cm": dict(q), "15-30 cm": dict(q)})
    rec = {"id": 1, "holat": "ok", "natijalar": res["natijalar"]}
    qat = mh.reyting_qatorlari(rec)
    assert qat
    for n, r in zip(res["natijalar"], qat):
        assert n.mu_azot == 0.0
        a = [n.mu_ph, n.mu_gumus, n.mu_tekstura] + ([n.mu_ec] if n.mu_ec is not None else [])
        assert r["libix_sof"] == pytest.approx(min(a))
        assert r["libix_sof"] == pytest.approx(n.libix)
        assert r["mu_azot"] == 0.0
