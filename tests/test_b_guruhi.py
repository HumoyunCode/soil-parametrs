# -*- coding: utf-8 -*-
"""B guruhi omillari (zichlik bdod, azot): faqat Sim_w ga kiradi, Libix va K_hard ga kirmaydi."""
import math

import pytest

import ekin_tavsiya as et

BAZA = {"phh2o": 7.0, "gumus": 1.6, "clay": 20, "sand": 40, "silt": 40}


def _qatlamlar(**qosh):
    q = dict(BAZA, **qosh)
    return {"0-5 cm": q, "5-15 cm": dict(q), "15-30 cm": dict(q)}


def _cos(mu, w):
    num = sum(a * b for a, b in zip(w, mu))
    den = math.sqrt(sum(a * b * b for a, b in zip(w, mu))) * math.sqrt(sum(w))
    return min(1.0, num / den)


# --- mu_bdod ---
def test_mu_bdod_gilli():
    assert et.mu_bdod(1.47, 7) == 0.0
    assert et.mu_bdod(1.10, 7) == 1.0
    assert et.mu_bdod(1.285, 7) == pytest.approx(0.5)


def test_mu_bdod_orta_va_qumli():
    assert et.mu_bdod(1.47, 5) == pytest.approx((1.65 - 1.47) / 0.25)
    assert et.mu_bdod(1.5, 2) == 1.0
    assert et.mu_bdod(1.80, 3) == 0.0 and et.mu_bdod(2.0, 1) == 0.0
    assert et.mu_bdod(1.40, 4) == 1.0 and et.mu_bdod(1.65, 6) == 0.0


def test_mu_bdod_xato_sinf():
    with pytest.raises(ValueError):
        et.mu_bdod(1.3, 9)


# --- mu_azot ---
def test_mu_azot():
    assert et.mu_azot(0) == 0.0
    assert et.mu_azot(0.45) == 0.0  # x_krit = 0.5 * AZOT_OPT
    assert et.mu_azot(0.675) == pytest.approx(0.5)
    assert et.mu_azot(0.9) == 1.0 and et.mu_azot(2.0) == 1.0


def test_azot_opt_soil_service_bilan_bitta():
    import soil_service
    assert et.AZOT_OPT == 0.9
    for n, st in ((0.9, "normal"), (0.89, "low")):
        q = dict(BAZA, nitrogen=n)
        r = soil_service.interpret_soil_parameters({"0-5cm": q, "5-15cm": dict(q), "15-30cm": dict(q)})
        assert r["nitrogen"]["status"] == st and r["nitrogen"]["value"] == n


# --- vaznlar ---
def test_vaznlar_yigindisi_va_b_vazni():
    assert sum(et.VAZNLAR.values()) == pytest.approx(1.0)
    assert sum(et.IQLIM_VAZNLAR.values()) == pytest.approx(1.0)
    for d in (et.VAZNLAR, et.IQLIM_VAZNLAR):
        assert d["bdod"] == 0.05 and d["azot"] == 0.05


def test_ishlatilgan_vaznlar_b():
    v = et.ishlatilgan_vaznlar(False, True, True, True)
    assert v == et.VAZNLAR
    v2 = et.ishlatilgan_vaznlar(False, True, False, False)
    assert "bdod" not in v2 and "azot" not in v2 and sum(v2.values()) == pytest.approx(1.0, abs=1e-3)
    v3 = et.ishlatilgan_vaznlar(True, False, True, False)
    assert "azot" not in v3
    assert "bdod" in v3 and "ec" not in v3 and sum(v3.values()) == pytest.approx(1.0, abs=1e-3)


# --- profil ---
def test_profil_bdod_azot_vaznli_ortacha():
    t = {"0-5 cm": dict(BAZA, bdod=1.2, nitrogen=1.0),
         "5-15 cm": dict(BAZA, bdod=1.4, nitrogen=0.8),
         "15-30 cm": dict(BAZA, bdod=1.5, nitrogen=0.6)}
    p = et.profil_tayyorla(t)
    assert p.bdod == pytest.approx((5 * 1.2 + 10 * 1.4 + 15 * 1.5) / 30)
    assert p.azot == pytest.approx((5 * 1.0 + 10 * 0.8 + 15 * 0.6) / 30)
    d = p.to_dict()
    assert d["bdod"] == round(p.bdod, 3) and d["azot"] == round(p.azot, 3)


@pytest.mark.parametrize("yoq", [None, float("nan")])
def test_profil_bdod_azot_yoq_nan(yoq):
    p = et.profil_tayyorla(_qatlamlar(bdod=yoq, nitrogen=yoq))
    assert p.bdod is None and p.azot is None
    assert p.to_dict()["bdod"] is None and p.to_dict()["azot"] is None
    p2 = et.profil_tayyorla(_qatlamlar())  # kalit umuman yo'q (raster)
    assert p2.bdod is None and p2.azot is None


def test_profil_bir_qatlamda_yoq_bolsa_none():
    t = _qatlamlar(bdod=1.3)
    t["15-30 cm"] = dict(BAZA)
    assert et.profil_tayyorla(t).bdod is None


# --- ekinni_ball ---
def _ekin(res, nom="G'o'za (paxta)"):
    return next(r for r in res["natijalar"] if r.ekin == nom)


def test_bdod_nol_libix_va_s_final():
    # loam (sinf 5): bdod 1.70 >= 1.65 -> mu_bdod = 0
    res = et.tavsiya_ber(_qatlamlar(bdod=1.70, nitrogen=1.0))
    r = _ekin(res)
    assert r.mu_bdod == 0.0 and r.mu_azot == 1.0
    assert r.k_hard == 1 and r.s_final > 0
    assert r.libix == min(r.mu_ph, r.mu_gumus, r.mu_tekstura) > 0
    assert "zichlik" not in r.izoh
    mu = [r.mu_ph, r.mu_gumus, r.mu_tekstura, 0.0, 1.0]
    w = [0.27, 0.225, 0.225, 0.05, 0.05]
    assert r.sim == pytest.approx(_cos(mu, w), abs=1e-12)
    assert r.to_dict()["mu_bdod"] == 0.0


def test_b_yoq_qayta_normallanadi():
    base = et.tavsiya_ber(_qatlamlar())  # bdod/azot yo'q
    r = _ekin(base)
    assert r.mu_bdod is None and r.mu_azot is None
    mu = [r.mu_ph, r.mu_gumus, r.mu_tekstura]
    assert r.sim == pytest.approx(_cos(mu, [0.27, 0.225, 0.225]), abs=1e-12)
    nan = et.tavsiya_ber(_qatlamlar(bdod=float("nan"), nitrogen=float("nan")))
    assert _ekin(nan).s_final == pytest.approx(r.s_final)
    assert _ekin(nan).to_dict()["mu_azot"] is None


def test_faqat_azot_bor():
    r = _ekin(et.tavsiya_ber(_qatlamlar(nitrogen=0.675)))
    assert r.mu_bdod is None and r.mu_azot == pytest.approx(0.5)
    mu = [r.mu_ph, r.mu_gumus, r.mu_tekstura, 0.5]
    assert r.sim == pytest.approx(_cos(mu, [0.27, 0.225, 0.225, 0.05]), abs=1e-12)


def test_azot_nol_cheklovchi_omil_emas():
    r = _ekin(et.tavsiya_ber(_qatlamlar(bdod=1.2, nitrogen=0.0)))
    assert r.mu_azot == 0.0 and r.s_final > 0 and r.libix > 0
    assert "azot" not in r.izoh


# --- yaroqsiz B qiymatlari: omil tushiriladi ---
@pytest.mark.parametrize("kalit,qiymat", [("bdod", 5.0), ("nitrogen", -0.5)])
def test_yaroqsiz_b_qiymat_omil_tushiriladi(kalit, qiymat):
    res = et.tavsiya_ber(_qatlamlar(**{kalit: qiymat}))
    for r in res["natijalar"]:
        assert (r.mu_bdod if kalit == "bdod" else r.mu_azot) is None


def test_ekrandagi_azot_profil_azotidan_va_yoq():
    import soil_service
    q = {"0-5cm": dict(BAZA, nitrogen=0.1), "5-15cm": dict(BAZA, nitrogen=1.0), "15-30cm": dict(BAZA, nitrogen=1.0)}
    r = soil_service.interpret_soil_parameters(q)
    assert r["nitrogen"]["value"] == pytest.approx((5 * 0.1 + 10 * 1.0 + 15 * 1.0) / 30, abs=0.01)
    r2 = soil_service.interpret_soil_parameters({"0-5cm": dict(BAZA), "5-15cm": dict(BAZA), "15-30cm": dict(BAZA)})
    assert r2["nitrogen"]["value"] is None and r2["nitrogen"]["status"] == "unknown"
