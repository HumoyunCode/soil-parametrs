"""gibrid_tavsiya.py va /api/recommend?model=... testlari (T08). Tarmoq yo'q: tuproq va iqlim soxta."""
import copy
import re
from datetime import date

import pytest
from fastapi.testclient import TestClient

import ekin_parametrlari as ep
import ekin_tavsiya

N_EKIN = len(ep.yukla()["ekinlar"])  # JSON dan (qattiq yozilmagan)
import gibrid_model
import gibrid_tavsiya as gt
import iqlim_model as im
import main
import soil_service
import weather_service as ws
from scripts import ommaviy_hisob as oh
from tests.fake_isric import build_fake_isric_response
from tests.test_recommend_api import write_normals

client = TestClient(main.app)

LAYER = {"phh2o": 7.8, "soc": 8.0, "clay": 25, "sand": 30, "silt": 45}
LAYERS = {"0-5 cm": LAYER, "5-15 cm": LAYER, "15-30 cm": LAYER}
SAL = {"available": True, "ec_0_30": 1.0, "esp_0_30": 3.0}
UZ_BELGI = re.compile(r"[A-Za-z][’'ʻ`][A-Za-z]")


def _iqlim(t=24.0, sovuqsiz=200.0):
    return im.IqlimProfil(oy_t=[t] * 12, oy_p=[30.0] * 12, sovuqsiz_kun=sovuqsiz, yer_turi="sugoriladigan",
                          davr="2015-10 - 2016-09", rejim="kuzatuv",
                          issiq_kunlar={c: [0.0] * 12 for c in im.ISSIQ_CHEGARALAR}, yil=2016)   # T14: issiq kun yo'q


def _layers(**o):
    return {d: dict(LAYER, **o) for d in ("0-5 cm", "5-15 cm", "15-30 cm")}


def _ekinlar(g):
    return {(r["ekin"], r["takroriy"]): r for r in g["ekinlar"]}


# ---------------------------------------------------------------- modul
def test_1_oddiy():
    g = gt.gibrid_tavsiya(LAYERS, SAL, _iqlim(), "sugoriladigan")
    assert g["mavjud"] is True
    assert len(g["ekinlar"]) == N_EKIN + 1
    e = _ekinlar(g)
    assert ("makkajo'xori", True) in e and ("makkajo'xori", False) in e
    assert e[("g'o'za", False)]["holat"] == "yaroqli"
    assert g["gamma"] == 0.5 and g["eps"] == 0.05
    assert g["holat_parametr"].startswith("vaqtinchalik")
    assert [r["orin"] for r in g["ekinlar"]] == list(range(1, N_EKIN + 2))


def test_2_mu_ommaviy_hisob_bilan_mos():
    g = gt.gibrid_tavsiya(LAYERS, SAL, _iqlim(), "sugoriladigan")
    nuqta = {"id": "A", "lat": "41", "lon": "69", "yil": 2016, "label_1": "wheat-maize"}
    out = oh.nuqta_hisobla(nuqta, lambda lat, lon: {"layers": LAYERS, "salinity": SAL, "source": "soxta"},
                           lambda lat, lon, yil: _iqlim())
    qatorlar = out["mu"]
    assert len(qatorlar) == N_EKIN + 1
    e = _ekinlar(g)
    for q in qatorlar:
        r = e[(q["ekin"], bool(q["takroriy"]))]
        for omil in ("ph", "gumus", "tekstura", "ec", "harorat", "sovuqsiz"):
            kutilgan = q["mu_" + omil]
            assert (r["mu"][omil] is None) == (kutilgan is None), (q["ekin"], omil)
            if kutilgan is not None:
                assert r["mu"][omil] == pytest.approx(kutilgan, abs=5e-4), (q["ekin"], omil)
        assert r["t_mavsum"] == pytest.approx(q["t_mavsum"], abs=5e-3)


def test_3_agregat_bilan_mos():
    g = gt.gibrid_tavsiya(LAYERS, SAL, _iqlim(), "sugoriladigan")
    p = ekin_tavsiya.profil_tayyorla(LAYERS, 0, 30)
    soc = p.gumus * 10 / 1.724
    for r in g["ekinlar"]:
        oylar = ep.harorat_oylari(r["ekin"], r["takroriy"])
        t = im.mavsum_harorati(_iqlim(), oylar)
        ioy, itk = ep.issiqlik_oylari(r["ekin"], r["takroriy"]), ep.issiqlik_t_krit(r["ekin"])
        f = im.issiqlik_ulushi(_iqlim(), ioy, itk) if ioy else None
        mu = ep.ekin_mu(r["ekin"], {"ph": p.ph, "soc_g_kg": soc, "milliy_sinf": p.milliy_sinf, "ec": 1.0,
                                    "t_mavsum": t, "sovuqsiz_kun": 200.0, "issiq_ulush": f})
        bor = [k for k, v in mu.items() if v is not None]
        w = {k: 1.0 / len(bor) for k in bor}
        S = gibrid_model.agregat(mu, w, gamma=0.5, veto=ep.VETO, eps=0.05)["S"]
        assert r["S"] == pytest.approx(round(S, 1), abs=1e-9)   # chiqish 1 xonagacha yumaloqlangan
        assert abs(r["S"] - S) <= 0.05 + 1e-9


def test_4_veto_ph():
    g = gt.gibrid_tavsiya(_layers(phh2o=9.5), SAL, _iqlim(), "sugoriladigan")
    r = _ekinlar(g)[("g'o'za", False)]
    assert r["holat"] == "yaroqsiz" and r["veto_sababi"] == "ph" and r["S"] == 0.0


def test_t12_sholi_ph_7_9_yaroqsiz_emas():
    g = gt.gibrid_tavsiya(_layers(phh2o=7.9), SAL, _iqlim(), "sugoriladigan")
    r = _ekinlar(g)[("sholi", False)]
    assert r["mu"]["ph"] == 1.0
    assert r["holat"] != "yaroqsiz" and r["veto_sababi"] is None


def test_t13_ec_jadvaldan_tashqari_ogohlantirishi():
    sal = dict(SAL, ec_0_30=20.0)
    g = gt.gibrid_tavsiya(LAYERS, sal, _iqlim(), "sugoriladigan")
    assert any("ec_jadvaldan_tashqari" in o for o in g["ogohlantirishlar"])
    g2 = gt.gibrid_tavsiya(LAYERS, SAL, _iqlim(), "sugoriladigan")
    assert not any("ec_jadvaldan_tashqari" in o for o in g2["ogohlantirishlar"])


def test_5_iqlim_yoq():
    g = gt.gibrid_tavsiya(LAYERS, SAL, None, "sugoriladigan")
    assert g["mavjud"] is True
    for r in g["ekinlar"]:
        assert "harorat" in r["yoq_omillar"]
        assert r["t_mavsum"] is None and r["mu"]["harorat"] is None
        assert r["S"] is not None and r["holat"] != "hisoblanmadi"


def test_6_ec_yoq():
    g = gt.gibrid_tavsiya(LAYERS, {"available": False}, _iqlim(), "sugoriladigan")
    for r in g["ekinlar"]:
        assert "ec" in r["yoq_omillar"] and r["mu"]["ec"] is None


def test_7_lalmi():
    g = gt.gibrid_tavsiya(LAYERS, SAL, _iqlim(), "lalmi")
    assert g["mavjud"] is False and g["sabab"].strip()
    assert "ekinlar" not in g


def test_8_json_gamma_notogri(monkeypatch):
    data = copy.deepcopy(ep.yukla())
    data["agregatsiya"]["gamma"] = 1.5
    monkeypatch.setattr(ep, "yukla", lambda *a, **k: data)
    with pytest.raises(ValueError):
        gt.gibrid_tavsiya(LAYERS, SAL, _iqlim(), "sugoriladigan")


@pytest.mark.parametrize("nom,qiymat", [("eps", 0.0), ("eps", 1.0), ("gamma", -0.1), ("vaznlar", "boshqa"),
                                        ("gamma", "0.5")])
def test_8b_json_boshqa_notogri(monkeypatch, nom, qiymat):
    data = copy.deepcopy(ep.yukla())
    data["agregatsiya"][nom] = qiymat
    monkeypatch.setattr(ep, "yukla", lambda *a, **k: data)
    with pytest.raises(ValueError):
        gt.agregatsiya_parametrlari()


def test_8c_json_blok_yoq(monkeypatch):
    data = copy.deepcopy(ep.yukla())
    del data["agregatsiya"]
    monkeypatch.setattr(ep, "yukla", lambda *a, **k: data)
    with pytest.raises(ValueError):
        gt.agregatsiya_parametrlari()


def test_json_blok_hozirgi_qiymat():
    assert gt.agregatsiya_parametrlari() == {
        "gamma": 0.5, "eps": 0.05,
        "holat": "vaqtinchalik: T06 ERA5 bilan qayta ishga tushirilgach yangilanadi"}


def test_tekstura_1_3_ogohlantirishi_va_en():
    qum = _layers(clay=5, sand=90, silt=5)
    uz = gt.gibrid_tavsiya(qum, SAL, _iqlim(), "sugoriladigan")
    assert "tekstura uchun manbada ball yo'q" in uz["ogohlantirishlar"]
    en = gt.gibrid_tavsiya(qum, SAL, _iqlim(), "sugoriladigan", lang="en")
    assert "no source score for this texture class" in en["ogohlantirishlar"]
    assert all(not UZ_BELGI.search(w) for w in en["ogohlantirishlar"])
    # kirish (sinf) bor, lekin manbada ball yo'q -> parametr_yoq, yoq_omillar emas
    assert all(r["mu"]["tekstura"] is None and "tekstura" in r["parametr_yoq"]
               and "tekstura" not in r["yoq_omillar"] for r in uz["ekinlar"])


def test_bug_doy_sovuqsiz_yoq_omil_emas():
    r = _ekinlar(gt.gibrid_tavsiya(LAYERS, SAL, _iqlim(), "sugoriladigan"))[("kuzgi bug'doy", False)]
    assert r["mu"]["sovuqsiz"] is None and "sovuqsiz" not in r["yoq_omillar"]


def test_yoq_sholi_parametr_yoq():
    """(a) sholi, iqlim bor: yo'q omil yo'q; sovuqsiz uchun ekin parametri yo'q -> parametr_yoq."""
    r = _ekinlar(gt.gibrid_tavsiya(LAYERS, SAL, _iqlim(), "sugoriladigan"))[("sholi", False)]
    assert r["yoq_omillar"] == []
    assert r["parametr_yoq"] == ["sovuqsiz"]


def test_yoq_gozo_iqlim_yoq():
    """(b) g'o'za, iqlim yo'q: harorat va sovuqsiz kirishi yo'q -> yoq_omillar; parametr_yoq bo'sh."""
    r = _ekinlar(gt.gibrid_tavsiya(LAYERS, SAL, None, "sugoriladigan"))[("g'o'za", False)]
    assert r["yoq_omillar"] == ["harorat", "sovuqsiz"]            # issiqlik standartda o'chirilgan (v1.3.1)
    assert r["parametr_yoq"] == []


def test_yoq_kuzgi_bugdoy_ikkala_royxat_bosh():
    """(c) kuzgi bug'doy: sovuqqa sezgir emas, iqlim bor -> ikkala ro'yxat bo'sh."""
    r = _ekinlar(gt.gibrid_tavsiya(LAYERS, SAL, _iqlim(), "sugoriladigan"))[("kuzgi bug'doy", False)]
    assert r["yoq_omillar"] == [] and r["parametr_yoq"] == []


def test_yoq_iqlim_bor_harorat_yoq_omil_emas():
    g = gt.gibrid_tavsiya(LAYERS, SAL, _iqlim(), "sugoriladigan")
    assert all("harorat" not in r["yoq_omillar"] and "harorat" not in r["parametr_yoq"] for r in g["ekinlar"])


def test_tartib_S_kamayishi_va_hisoblanmadi_oxirida():
    g = gt.gibrid_tavsiya(LAYERS, SAL, _iqlim(), "sugoriladigan")
    S = [r["S"] for r in g["ekinlar"]]
    assert all(a >= b - 0.5 for a, b in zip(S, S[1:]))


# ---------------------------------------------------------------- API
@pytest.fixture
def env(tmp_path, monkeypatch):
    d = tmp_path / "climate_data"
    monkeypatch.setattr(ws, "CLIMATE_DIR", str(d))
    ws.clear_weather_cache()
    soil_service.clear_soil_cache()
    monkeypatch.setattr(ws, "_tashkent_today", lambda: date(2026, 10, 14))
    monkeypatch.setattr(soil_service, "get_soilgrids_live", lambda lat, lon: build_fake_isric_response())
    write_normals(d)
    yield d
    ws.clear_weather_cache()
    soil_service.clear_soil_cache()


URL = "/api/recommend?lat=41.2995&lon=69.2401&davr=meyor"

ESKI_KALITLAR = {"status", "lat", "lon", "yer_turi", "davr", "iqlim", "profile", "salinity", "crop_suitability",
                 "warnings", "weights", "gamma"}


def test_9_api_kosinus(env):
    b = client.get(URL).json()
    assert b["model"] == "kosinus"
    assert set(b) - {"model"} == ESKI_KALITLAR
    assert client.get(URL + "&model=kosinus").json() == b
    # kosinus natijasi T08 dan oldingidek: ekin_tavsiya.tavsiya_ber bilan bir xil
    prof = soil_service.get_cached_soil_profile(lat=41.2995, lon=69.2401)
    iq = im.profil_yasash(ws.get_weather(lat=41.2995, lon=69.2401).get("normals"), "sugoriladigan", "uz")
    res = ekin_tavsiya.tavsiya_ber(prof["layers"], iqlim=iq, ec=soil_service.ec_from_salinity(prof.get("salinity")),
                                   esp=soil_service.esp_from_salinity(prof.get("salinity")))
    assert b["crop_suitability"] == res["natijalar_list"]
    assert b["profile"] == res["profil_dict"]


def test_10_api_gibrid(env):
    r = client.get(URL + "&model=gibrid")
    assert r.status_code == 200
    b = r.json()
    assert b["model"] == "gibrid" and b["status"] == "success"
    assert "crop_suitability" not in b
    assert len(b["gibrid"]["ekinlar"]) == N_EKIN + 1
    assert b["gibrid"]["gamma"] == 0.5
    assert b["iqlim"]["used"] is True
    assert b["profile"]["milliy_sinf"] is not None
    assert b["warnings"] == b["gibrid"]["ogohlantirishlar"]
    assert set(b) == {"status", "lat", "lon", "yer_turi", "davr", "model", "iqlim", "profile", "salinity",
                      "gibrid", "warnings"}
    # tuproq/iqlim qismi kosinus bilan bir xil
    k = client.get(URL).json()
    assert b["iqlim"] == k["iqlim"] and b["profile"] == k["profile"] and b["salinity"] == k["salinity"]


def test_10b_api_gibrid_iqlim_yoq(env):
    (env / ws.NORMALS_FILENAME).unlink()
    b = client.get(URL + "&model=gibrid").json()
    assert b["iqlim"]["used"] is False
    assert all("harorat" in r["yoq_omillar"] for r in b["gibrid"]["ekinlar"])


def test_10c_api_gibrid_lalmi(env):
    b = client.get(URL + "&model=gibrid&yer_turi=lalmi").json()
    assert b["gibrid"]["mavjud"] is False and b["gibrid"]["sabab"]


def test_11_api_notogri_model(env):
    assert client.get(URL + "&model=abc").status_code == 422


def test_12_api_en(env):
    b = client.get(URL + "&model=gibrid&lang=en").json()
    nomlar = [r["ekin_nom"] for r in b["gibrid"]["ekinlar"]]
    assert "Cotton" in nomlar and "Maize (second crop)" in nomlar
    assert all(not UZ_BELGI.search(n) for n in nomlar)
    assert all(not UZ_BELGI.search(w) for w in b["warnings"])
