"""scripts/maqola_hisob.py testlari. Tarmoq va haqiqiy fayllar YO'Q: tuproq/iqlim/EC soxta funksiyalar (sintetik qiymatlar)."""
import csv
import json

import pytest

import ekin_tavsiya as et
import iqlim_model as im
import soil_service
import weather_service
from scripts import maqola_hisob as mh

LAYER = {"phh2o": 7.0, "gumus": 1.5, "clay": 20, "sand": 40, "silt": 40}
LAYERS = {"0-5 cm": LAYER, "5-15 cm": LAYER, "15-30 cm": LAYER}


def _tuproq(lat, lon):
    return {"layers": LAYERS, "salinity": {"available": True, "ec_0_30": 2.0}}


def _ec(profile):
    return soil_service.ec_from_salinity(profile.get("salinity"))


def _iqlim(lat, lon, yer_turi, mavsum):
    agro = {"available": True, "window": {"start": f"{mavsum - 1}-10", "end": f"{mavsum}-09"},
            "monthly": {"t": [5.0, 8.0, 12.0, 17.0, 22.0, 26.0, 28.0, 27.0, 22.0, 16.0, 9.0, 4.0],
                        "p": [30.0] * 12, "e": [None] * 12, "h": [None] * 12},
            "missing_months": [], "frost_free_days": 200.0, "frost_free_ongoing": False}
    return im.profil_kuzatuv(agro, yer_turi), agro


def _iqlim_yoq(lat, lon, yer_turi, mavsum):
    raise weather_service.WeatherUnavailable("no_data", "fayl yo'q")


def _nuqtalar(n=3):
    return [{"id": str(i + 1), "lat": "40.3", "lon": "71.2", "hudud": "H", "yer_turi": "sug'oriladigan", "izoh": ""}
            for i in range(n)]


FN = dict(tuproq_olish=_tuproq, ec_olish=_ec, iqlim_olish=_iqlim)


# --- oddiy ---
def test_s_final_va_tartib_tavsiya_ber_bilan_bir_xil():
    rec = mh.nuqta_hisobla(_nuqtalar(1)[0], 2026, **FN)
    iq, _ = _iqlim(0, 0, "sugoriladigan", 2026)
    ref = et.tavsiya_ber(LAYERS, iqlim=iq, ec=2.0)
    assert rec["holat"] == "ok" and rec["iqlim_davr"] == "2025-10 - 2026-09"
    assert [n.ekin for n in rec["natijalar"]] == [n.ekin for n in ref["natijalar"]]
    assert [n.s_final for n in rec["natijalar"]] == [n.s_final for n in ref["natijalar"]]


def test_mu_vaznlar_sim_bilan_mos_iqlimli_va_iqlimsiz():
    for fn in (FN, dict(FN, iqlim_olish=_iqlim_yoq)):
        rec = mh.nuqta_hisobla(_nuqtalar(1)[0], 2026, **fn)
        for n in rec["natijalar"]:
            _, mu, w = mh.mu_va_vaznlar(n)
            assert abs(sum(w) - 1) < 1e-12
            assert et.vaznli_kosinus(mu, w) == pytest.approx(n.sim)
            assert min(mu) == pytest.approx(n.libix)


# --- baza usullar ---
def test_baza_hammasi_bir():
    b = mh.baza_usullar([1.0, 1.0, 1.0, 1.0], [0.4, 0.3, 0.2, 0.1])
    assert b["kos_oddiy"] == pytest.approx(1.0) and b["vazn_yigindi"] == pytest.approx(1.0) and b["libix_sof"] == 1.0


def test_oddiy_kosinus_nol_xato_bermaydi():
    b = mh.baza_usullar([0.0, 0.0, 0.0], [0.5, 0.3, 0.2])
    assert b["kos_oddiy"] == 0.0 and b["libix_sof"] == 0.0 and b["vazn_yigindi"] == 0.0


# --- Spirmen ---
def test_spirmen_bir_xil_va_teskari():
    assert mh.spirmen([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1.0)
    assert mh.spirmen([1, 2, 3, 4], [4, 3, 2, 1]) == pytest.approx(-1.0)


def test_spirmen_teng_qiymatlar_bosh():
    assert mh.spirmen([0.5, 0.5, 0.5], [1, 2, 3]) is None
    assert mh.spirmen([1, 2, 3], [7, 7, 7]) is None
    assert mh.spirmen([1.0], [1.0]) is None


def test_spirmen_ortacha_rank_teng_uchun():
    # [1,1,2] rank -> [1.5,1.5,3]; [1,2,3] -> pirson
    r = mh.spirmen([1, 1, 2], [1, 2, 3])
    assert r == pytest.approx(0.8660254, abs=1e-6)


# --- sezgirlik ---
def test_vazn_context_tiklaydi_istisnoda_ham():
    v0, i0 = dict(et.VAZNLAR), dict(et.IQLIM_VAZNLAR)
    with mh.vazn_ozgartir("ph", 1.2):
        assert et.VAZNLAR["ph"] == pytest.approx(v0["ph"] * 1.2)
        assert et.IQLIM_VAZNLAR["ph"] == pytest.approx(i0["ph"] * 1.2)
    assert et.VAZNLAR == v0 and et.IQLIM_VAZNLAR == i0
    with pytest.raises(RuntimeError):
        with mh.vazn_ozgartir("harorat", 0.8):
            assert et.IQLIM_VAZNLAR["harorat"] == pytest.approx(i0["harorat"] * 0.8)
            raise RuntimeError("sinov")
    assert et.VAZNLAR == v0 and et.IQLIM_VAZNLAR == i0


def test_sezgirlik_qatorlari_va_gamma_asos():
    rec = mh.nuqta_hisobla(_nuqtalar(1)[0], 2026, **FN)
    q = mh.sezgirlik_hisobla(rec)
    assert len(q) == 4 + 3 + 14
    asos_gamma = [x for x in q if x["ssenariy"] == "gamma" and x["qiymat"] == et.GAMMA]
    if asos_gamma:
        assert asos_gamma[0]["top1_ozgardi"] == "yo'q"
        assert asos_gamma[0]["spirmen_rho"] == pytest.approx(1.0)
    assert {x["parametr"] for x in q if x["ssenariy"] == "vazn"} == set(mh.VAZN_KALITLAR)


def test_gamma_03_asosga_teng():
    assert et.GAMMA == 0.3  # GAMMA o'zgarsa, test shunga moslab o'zgartiriladi
    rec = mh.nuqta_hisobla(_nuqtalar(1)[0], 2026, **FN)
    x = [r for r in mh.sezgirlik_hisobla(rec) if r["ssenariy"] == "gamma" and r["qiymat"] == 0.3][0]
    assert x["spirmen_rho"] == pytest.approx(1.0) and x["top1_ozgardi"] == "yo'q"


def test_sezgirlik_vazn_keyin_vaznlar_asl():
    v0, i0 = dict(et.VAZNLAR), dict(et.IQLIM_VAZNLAR)
    mh.sezgirlik_hisobla(mh.nuqta_hisobla(_nuqtalar(1)[0], 2026, **FN))
    assert et.VAZNLAR == v0 and et.IQLIM_VAZNLAR == i0


# --- xato holatlari ---
def test_nosoildata_bitta_nuqta_qolganlar_hisoblanadi():
    def tuproq(lat, lon):
        if lat == 41.0:
            raise soil_service.NoSoilDataError()
        return _tuproq(lat, lon)
    nq = _nuqtalar(3)
    nq[1]["lat"] = "41.0"
    recs = mh.hammasini_hisobla(nq, 2026, tuproq_olish=tuproq, ec_olish=_ec, iqlim_olish=_iqlim)
    assert [r["holat"] == "ok" for r in recs] == [True, False, True]
    assert recs[1]["holat"].startswith("ma'lumot yo'q (")
    row = mh.nuqta_qatori(recs[1])
    assert row["top1_ekin"] is None and row["nuqta_holati"].startswith("ma'lumot yo'q")
    assert mh.reyting_qatorlari(recs[1]) == [] and mh.sezgirlik_hisobla(recs[1]) == []


def test_soilgrids_unavailable_ham_malumot_yoq():
    def tuproq(lat, lon):
        raise soil_service.SoilGridsUnavailable("timeout", "vaqt tugadi")
    rec = mh.nuqta_hisobla(_nuqtalar(1)[0], 2026, tuproq_olish=tuproq, ec_olish=_ec, iqlim_olish=_iqlim)
    assert rec["holat"] == "ma'lumot yo'q (vaqt tugadi)"


def test_ob_havo_yoq_faqat_tuproq():
    rec = mh.nuqta_hisobla(_nuqtalar(1)[0], 2026, tuproq_olish=_tuproq, ec_olish=_ec, iqlim_olish=_iqlim_yoq)
    assert rec["holat"] == "ok" and rec["iqlim_davr"] is None and rec["iqlim_sabab"] == "fayl yo'q"
    ref = et.tavsiya_ber(LAYERS, iqlim=None, ec=2.0)
    assert [n.s_final for n in rec["natijalar"]] == [n.s_final for n in ref["natijalar"]]
    assert not any(n.iqlim_ishlatildi for n in rec["natijalar"])
    assert mh.nuqta_qatori(rec)["iqlim_davri"] == "ob-havo ma'lumotlari yuklanmadi"


def test_iqlim_yetarli_emas_faqat_tuproq():
    def iq(lat, lon, yer_turi, mavsum):
        raise im.IqlimYetarliEmas("bo'sh")
    rec = mh.nuqta_hisobla(_nuqtalar(1)[0], 2026, tuproq_olish=_tuproq, ec_olish=_ec, iqlim_olish=iq)
    assert rec["iqlim_davr"] is None and rec["iqlim_sabab"] == "bo'sh"


def test_yer_turi_apostrof():
    assert mh.yer_turini_tozala("sug'oriladigan") == "sugoriladigan"
    assert mh.yer_turini_tozala("lalmi") == "lalmi"


# --- chiqish fayllari ---
def test_chiqish_fayllari(tmp_path):
    nq = _nuqtalar(2)
    nq.append(dict(nq[0], id="3", lat="41.0"))

    def tuproq(lat, lon):
        if lat == 41.0:
            raise soil_service.NoSoilDataError()
        return _tuproq(lat, lon)
    recs = mh.hammasini_hisobla(nq, 2026, tuproq_olish=tuproq, ec_olish=_ec, iqlim_olish=_iqlim)
    meta = mh.natijalarni_yoz(recs, 2026, str(tmp_path), rasm=False)
    for f in ("jadval_reyting.csv", "jadval_nuqtalar.csv", "jadval_sezgirlik.csv", "meta.json"):
        assert (tmp_path / f).exists()
    assert (tmp_path / "xom" / "1.json").exists() and (tmp_path / "xom" / "3.json").exists()
    xom = json.loads((tmp_path / "xom" / "1.json").read_text(encoding="utf-8"))
    assert xom["iqlim_davri"] == "2025-10 - 2026-09" and len(xom["natijalar_list"]) == len(et.EKINLAR)
    rey = list(csv.DictReader(open(tmp_path / "jadval_reyting.csv", encoding="utf-8-sig")))
    assert len(rey) == 2 * len(et.EKINLAR) and rey[0]["orin"] == "1"
    assert list(rey[0].keys()) == mh.REYTING_USTUNLAR
    nuq = list(csv.DictReader(open(tmp_path / "jadval_nuqtalar.csv", encoding="utf-8-sig")))
    assert len(nuq) == 3 and nuq[2]["nuqta_holati"].startswith("ma'lumot yo'q")
    assert nuq[0]["top1_ekin"] and int(nuq[0]["teng_soni"]) >= 1
    m = json.loads((tmp_path / "meta.json").read_text(encoding="utf-8"))
    assert m["nuqtalar_soni"] == 3 and m["malumot_yoq_nuqtalar"][0]["id"] == "3"
    assert m["GAMMA"] == et.GAMMA and "git_commit" in m and meta["mavsum"] == 2026


def test_rasmlar(tmp_path):
    pytest.importorskip("matplotlib")
    recs = mh.hammasini_hisobla(_nuqtalar(2), 2026, **FN)
    yol = mh.rasmlar_chiz(recs, str(tmp_path / "rasm"))
    assert len(yol) == 3 and all(p.endswith(".png") for p in yol)
    assert all((tmp_path / "rasm" / n).stat().st_size > 0
               for n in ("nuqtalar_xaritasi.png", "heatmap_s_final.png", "radar_top1.png"))


# --- tekshiruvchi tuzatishlari ---
def test_hudud_tashqarisi_malumot_yoq():
    nq = _nuqtalar(2)
    nq[1]["lat"], nq[1]["lon"] = "0.0", "0.0"
    recs = mh.hammasini_hisobla(nq, 2026, **FN)
    assert recs[0]["holat"] == "ok"
    assert recs[1]["holat"] == "ma'lumot yo'q (O'zbekiston hududidan tashqarida)"


def test_ec_olish_xato_ec_none():
    def ec(profile):
        raise RuntimeError("ec xato")
    rec = mh.nuqta_hisobla(_nuqtalar(1)[0], 2026, tuproq_olish=_tuproq, ec_olish=ec, iqlim_olish=_iqlim)
    assert rec["holat"] == "ok" and rec["ec"] is None
    assert all(n.mu_ec is None for n in rec["natijalar"])


def test_iqlim_bor_lekin_ekin_qamralmagan_qayta_hisob():
    def iq(lat, lon, yer_turi, mavsum):
        t = [None] * 9 + [16.0, 9.0, 4.0]
        agro = {"available": True, "window": {"start": "2025-10", "end": "2026-09"},
                "monthly": {"t": t, "p": list(t), "e": [None] * 12, "h": [None] * 12},
                "missing_months": [], "frost_free_days": None, "frost_free_ongoing": False}
        return im.profil_kuzatuv(agro, yer_turi), agro
    rec = mh.nuqta_hisobla(_nuqtalar(1)[0], 2026, tuproq_olish=_tuproq, ec_olish=_ec, iqlim_olish=iq)
    assert rec["holat"] == "ok" and rec["iqlim_davr"] is None and rec["iqlim_sabab"]
    assert not any(n.iqlim_ishlatildi for n in rec["natijalar"])
    assert rec["_iqlim"] is None


def test_sezgirlik_ec_yoq_nuqtada_ec4():
    def tuproq(lat, lon):
        return {"layers": LAYERS, "salinity": None}
    rec = mh.nuqta_hisobla(_nuqtalar(1)[0], 2026, tuproq_olish=tuproq, ec_olish=_ec, iqlim_olish=_iqlim)
    assert rec["ec"] is None and all(n.mu_ec is None for n in rec["natijalar"])
    r4 = et.tavsiya_ber(rec["_layers"], iqlim=rec["_iqlim"], ec=4.0)["natijalar"]
    for n in r4:
        assert n.mu_ec is not None   # jumladan Mosh va Kungaboqar
    q = [x for x in mh.sezgirlik_hisobla(rec) if x["ssenariy"] == "EC" and x["qiymat"] == 4.0][0]
    assert q["spirmen_rho"] is not None and q["yangi_top1"] == r4[0].ekin


def test_baza_usullar_teng_vazn_kosinus():
    b = mh.baza_usullar([1.0, 0.5], [0.8, 0.2])
    assert b["kos_oddiy"] == pytest.approx(et.vaznli_kosinus([1.0, 0.5], [1.0, 1.0]))
    assert b["kos_oddiy"] != pytest.approx(et.vaznli_kosinus([1.0, 0.5], [0.8, 0.2]))
    assert b["vazn_yigindi"] == pytest.approx(0.9) and b["libix_sof"] == 0.5


# --- meta: tuproq manbasi va umumiy ko'rsatkichlar ---
def _tuproq_manba(manba):
    def f(lat, lon):
        p = dict(_tuproq(lat, lon))
        if manba is not None:
            p["source"] = manba
        return p
    return f


def test_meta_tuproq_manbasi_va_umumiy_oddiy():
    recs = mh.hammasini_hisobla(_nuqtalar(2), 2026, tuproq_olish=_tuproq_manba("isric_raster"),
                                ec_olish=_ec, iqlim_olish=_iqlim)
    sez = [q for r in recs for q in mh.sezgirlik_hisobla(r)]
    meta = mh.meta_yasash(recs, 2026, sez)
    assert meta["tuproq_manbalari"] == {"isric_raster": 2}
    assert meta["taqiqlangan_manba_nuqtalar"] == []
    um = meta["umumiy"]
    assert um["nuqtalar"] == 2
    q = [mh.nuqta_qatori(r) for r in recs]
    for u in mh.BAZA_USULLAR:
        assert um[f"rho_{u}_ortacha"] == round(sum(x["rho_" + u] for x in q) / 2, 4)
        assert um[f"top1_mos_{u}_soni"] == sum(1 for x in q if x["top1_mos_" + u] == "ha")
    assert um["teng_top1_nuqtalar"] == sum(1 for x in q if x["teng_soni"] > 1)
    assert set(um["sezgirlik"]) == {"EC", "gamma", "vazn"}
    assert um["sezgirlik"]["gamma"]["qatorlar"] == sum(1 for s in sez if s["ssenariy"] == "gamma")


def test_meta_umumiy_ok_emas_va_rho_none(monkeypatch):
    recs = mh.hammasini_hisobla(_nuqtalar(2), 2026, tuproq_olish=_tuproq_manba("isric_live"),
                                ec_olish=_ec, iqlim_olish=_iqlim)
    recs.append({"id": "9", "holat": "ma'lumot yo'q (x)", "iqlim_davr": None, "iqlim_sabab": None,
                 "tuproq_manba": "regional_calibrated"})
    asl = mh.nuqta_qatori

    def soxta(rec):
        q = asl(rec)
        if rec["id"] == "1":
            q["rho_kos_oddiy"] = None
        return q
    monkeypatch.setattr(mh, "nuqta_qatori", soxta)
    meta = mh.meta_yasash(recs, 2026)
    assert meta["umumiy"]["nuqtalar"] == 2
    assert meta["tuproq_manbalari"] == {"isric_live": 2}
    assert meta["taqiqlangan_manba_nuqtalar"] == []
    assert "sezgirlik" not in meta["umumiy"]
    assert meta["umumiy"]["rho_kos_oddiy_ortacha"] == round(asl(recs[1])["rho_kos_oddiy"], 4)


def test_meta_rho_hammasi_none(monkeypatch):
    recs = mh.hammasini_hisobla(_nuqtalar(1), 2026, tuproq_olish=_tuproq_manba("isric_raster"),
                                ec_olish=_ec, iqlim_olish=_iqlim)
    asl = mh.nuqta_qatori
    monkeypatch.setattr(mh, "nuqta_qatori", lambda r: {**asl(r), "rho_kos_oddiy": None})
    um = mh.meta_yasash(recs, 2026)["umumiy"]
    assert um["rho_kos_oddiy_ortacha"] is None and um["rho_kos_oddiy_min"] is None


def test_meta_taqiqlangan_va_nomalum_manba():
    r1 = mh.nuqta_hisobla(_nuqtalar(1)[0], 2026, tuproq_olish=_tuproq_manba("regional_calibrated"),
                          ec_olish=_ec, iqlim_olish=_iqlim, ichida_tekshir=lambda lon, lat: True)
    r2 = mh.nuqta_hisobla({**_nuqtalar(1)[0], "id": "2"}, 2026, tuproq_olish=_tuproq_manba(None),
                          ec_olish=_ec, iqlim_olish=_iqlim, ichida_tekshir=lambda lon, lat: True)
    assert r1["tuproq_manba"] == "regional_calibrated" and r2["tuproq_manba"] is None
    meta = mh.meta_yasash([r1, r2], 2026)
    assert meta["tuproq_manbalari"] == {"regional_calibrated": 1, "noma'lum": 1}
    assert meta["taqiqlangan_manba_nuqtalar"] == ["1", "2"]
