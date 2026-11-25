# -*- coding: utf-8 -*-
"""Server matnlari (ekin tavsiyasi) uz|en: /api/recommend lang parametri. Tarmoq yo'q (fake ISRIC, tmp ob-havo fayllari)."""
import copy
import re
import string

import pytest
from fastapi.testclient import TestClient

import ekin_tavsiya as et
import i18n_server
import main
import soil_service
from i18n_server import T, norm_lang, tr
from soil_service import NoSoilDataError, SoilGridsUnavailable
from tests.test_recommend_api import (  # noqa: F401  (env - fixture)
    URL, URL_OBS, env, write_agro, write_normals,
)

client = TestClient(main.app)

UZ_BELGI = re.compile(r"[A-Za-z][’'ʻ`][A-Za-z]")
UZ_SOZ = re.compile(r"\b(ekin\w*|tuproq\w*|ob-havo\w*|gumus|tavsiya\w*|mavsum\w*|yer|qat|sho)\b", re.I)
# Tilga qarab o'zgaradigan matn maydonlari (qolgani raqam/kod: uz bilan bir xil bo'lishi shart)
MATN_KALITLAR = {"message", "detail", "izoh", "yer_turi_nomi", "manba", "milliy_nom", "ekin_nom", "warnings",
                 "ogohlantirishlar"}


def _matnlar(x, kalit=None, ichida=False):
    """Matn maydonlaridagi barcha satrlar."""
    if isinstance(x, dict):
        for k, v in x.items():
            yield from _matnlar(v, k, ichida or k in MATN_KALITLAR)
    elif isinstance(x, list):
        for v in x:
            yield from _matnlar(v, kalit, ichida)
    elif isinstance(x, str) and ichida:
        yield x


def _raqamli(x):
    """Matn maydonlari olib tashlangan nusxa (raqamlar va kodlar qoladi)."""
    if isinstance(x, dict):
        return {k: _raqamli(v) for k, v in x.items() if k not in MATN_KALITLAR}
    if isinstance(x, list):
        return [_raqamli(v) for v in x]
    return x


def _tozami(body_yoki_matn):
    matnlar = [body_yoki_matn] if isinstance(body_yoki_matn, str) else list(_matnlar(body_yoki_matn))
    for m in matnlar:
        assert not UZ_BELGI.search(m), m
        assert not UZ_SOZ.search(m), m
    return matnlar


# ---------------------------------------------------------------- lug'at
def _kalit_xato(t):
    return set(t["uz"]) ^ set(t["en"])


def test_kalitlar_tengligi():
    assert set(T["uz"]) == set(T["en"])
    assert _kalit_xato(T) == set()


def test_mutatsiya_en_kalit_olinsa_aniqlanadi():
    t = copy.deepcopy(T)
    del t["en"]["izoh_optimal"]
    assert _kalit_xato(t) == {"izoh_optimal"}


def test_joy_belgilari_mos():
    f = string.Formatter()
    for k, uz in T["uz"].items():
        a = {n for _, n, _, _ in f.parse(uz) if n}
        b = {n for _, n, _, _ in f.parse(T["en"][k]) if n}
        assert b <= a, k  # en da ortiqcha joy belgisi bo'lmasin (yo'q bo'lishi mumkin)


def test_en_lugat_ozbekcha_qoldiqsiz():
    for k, v in T["en"].items():
        assert not UZ_BELGI.search(v), (k, v)


def test_ekin_nomlari_barcha_ekinlar_uchun():
    for nom in et.EKINLAR:
        assert tr("crop_" + nom, "uz") == nom
        assert i18n_server.crop_name(nom, "en") != nom
        assert not UZ_BELGI.search(i18n_server.crop_name(nom, "en"))
    assert i18n_server.crop_name("Kuzgi bug'doy", "en") == "Winter wheat"
    assert i18n_server.crop_name("G'o'za (paxta)", "en") == "Cotton"


def test_tr_norm_lang_chegaraviy():
    assert norm_lang("uz") == "uz" and norm_lang("en") == "en"
    for x in ("xx", "", None, "EN", "ru", 5):
        assert norm_lang(x) == "uz"
    assert tr("izoh_optimal", "xx") == T["uz"]["izoh_optimal"]
    assert tr("yo'q_kalit", "en") == "yo'q_kalit"          # umuman yo'q -> kalitning o'zi
    assert tr("izoh_optimal", "en") == "All factors are at an optimal level"


def test_tr_en_yoq_kalit_ozbekchaga_tushadi(monkeypatch):
    monkeypatch.setitem(T["uz"], "faqat_uz", "faqat o'zbekcha {x}")
    assert tr("faqat_uz", "en", x=1) == "faqat o'zbekcha 1"


# ---------------------------------------------------------------- /api/recommend
def test_uz_default_va_lang_uz_bir_xil(env):
    write_normals(env)
    a = client.get(URL).json()
    b = client.get(URL + "&lang=uz").json()
    assert a == b
    assert all("ekin_nom" not in c for c in a["crop_suitability"])      # uz javob avvalgisi bilan bir xil
    assert a["iqlim"]["message"].startswith("Ekin tavsiyasi 1991-2020")
    assert a["iqlim"]["info"]["yer_turi_nomi"] == "sug'oriladigan yer"


def test_noma_lum_til_uz_bilan_bir_xil(env):
    write_normals(env)
    assert client.get(URL + "&lang=xx").json() == client.get(URL).json()
    assert client.get(URL + "&lang=").json() == client.get(URL).json()


@pytest.mark.parametrize("yer", ["sugoriladigan", "lalmi"])
def test_en_meyor_matnlar_inglizcha_raqamlar_bir_xil(env, yer):
    write_normals(env)
    uz = client.get(URL + f"&yer_turi={yer}").json()
    en = client.get(URL + f"&yer_turi={yer}&lang=en").json()
    assert en["status"] == "success" and en["iqlim"]["used"] is True
    _tozami(en)
    assert _raqamli(en) == _raqamli(uz)
    # ichki identifikator o'zgarmaydi, ko'rsatish nomi alohida maydonda
    assert [c["ekin"] for c in en["crop_suitability"]] == [c["ekin"] for c in uz["crop_suitability"]]
    nomlar = {c["ekin"]: c["ekin_nom"] for c in en["crop_suitability"]}
    assert nomlar["Kuzgi bug'doy"] == "Winter wheat" and nomlar["G'o'za (paxta)"] == "Cotton"
    assert any(c["izoh"].startswith("Limiting factor") or c["izoh"].startswith("All factors")
               for c in en["crop_suitability"])
    assert en["iqlim"]["info"]["yer_turi_nomi"] in ("irrigated land", "rainfed land")


def test_en_kuzatuv_rejimi_va_toliq_bolmagan_ob_havo(env):
    write_agro(env, prev=False)                       # okt-dek yo'q: kuzgi bug'doy faqat tuproq
    uz = client.get(URL_OBS).json()
    en = client.get(URL_OBS + "&lang=en").json()
    _tozami(en)
    assert _raqamli(en) == _raqamli(uz)
    assert any("Winter wheat" in w and "soil only" in w for w in en["warnings"])
    wheat = next(c for c in en["crop_suitability"] if c["ekin"] == "Kuzgi bug'doy")
    assert wheat["izoh"].endswith("(weather data incomplete: assessed by soil only)")
    assert "OBSERVED" in en["iqlim"]["message"] and "2025-10 - 2026-09" in en["iqlim"]["message"]


def test_en_ob_havo_yoq_xabari(env):
    uz = client.get(URL).json()                       # iqlim fayllari yo'q
    en = client.get(URL + "&lang=en").json()
    assert uz["iqlim"]["message"].startswith("Ob-havo ma'lumotlari yuklanmadi")
    assert en["iqlim"]["used"] is False
    assert en["iqlim"]["message"] == "Weather data were not loaded - the recommendation was computed from soil data only."
    _tozami(en)
    assert _raqamli(en) == _raqamli(uz)


def test_en_kutilmagan_ob_havo_xatosi_inglizcha(env, monkeypatch):
    import weather_service as ws

    def bad(lat, lon):
        raise RuntimeError("kutilmagan")
    monkeypatch.setattr(ws, "get_weather", bad)
    en = client.get(URL + "&lang=en").json()
    assert en["iqlim"]["used"] is False
    _tozami(en)


def test_en_sho_rlanish_bloki_inglizcha(env, monkeypatch):
    monkeypatch.setattr(main.soil_service, "get_cached_soil_profile", lambda lat, lon: {
        **soil_service.get_soil_profile(lat, lon), "salinity": {"available": False, "message": "Sho'rlanish ma'lumoti yo'q"}})
    uz = client.get(URL).json()
    en = client.get(URL + "&lang=en").json()
    assert uz["salinity"]["message"] == "Sho'rlanish ma'lumoti yo'q"
    assert en["salinity"]["message"] == "Salinity data not available"
    # yaqin katak izohi
    s = {"available": True, "ec_0_30": 2.0, "esp_0_30": 5.0, "masofa_km": 3.04, "manba": "HWSD v2.0 (FAO & IIASA, 2023)",
         "izoh": "eng yaqin ma'lumotli katak, 3.0 km"}
    assert main._tuzat_sho_rlanish(s, "uz") is s
    assert main._tuzat_sho_rlanish(s, "en")["izoh"] == "nearest cell with data, 3.0 km"
    assert main._tuzat_sho_rlanish(None, "en") is None


# ---------------------------------------------------------------- xatolar
def test_xato_matnlari_tilga_qarab(env, monkeypatch):
    def boom(*a, **k):
        raise SoilGridsUnavailable("timeout", "x")
    monkeypatch.setattr(soil_service, "get_cached_soil_profile", boom)
    uz, en = client.get(URL), client.get(URL + "&lang=en")
    assert uz.status_code == en.status_code == 503
    assert "kechikish" in uz.json()["detail"] and "delayed" in en.json()["detail"]
    _tozami(en.json()["detail"])

    def nodata(*a, **k):
        raise NoSoilDataError()
    monkeypatch.setattr(soil_service, "get_cached_soil_profile", nodata)
    uz, en = client.get(URL), client.get(URL + "&lang=en")
    assert uz.status_code == en.status_code == 404
    assert uz.json()["detail"].startswith("Bu nuqtada") and en.json()["detail"].startswith("No SoilGrids")
    _tozami(en.json()["detail"])

    def other(*a, **k):
        raise RuntimeError("x")
    monkeypatch.setattr(soil_service, "get_cached_soil_profile", other)
    assert client.get(URL).json()["detail"] == "Xatolik yuz berdi: x"
    assert client.get(URL + "&lang=en").json()["detail"] == "An error occurred: x"


def test_tashqarida_422_en(env):
    uz = client.get("/api/recommend?lat=38.0&lon=60.0")           # O'zbekistondan tashqari (lat/lon oralig'ida)
    en = client.get("/api/recommend?lat=38.0&lon=60.0&lang=en")
    assert uz.status_code == en.status_code == 422
    assert uz.json()["detail"] == "Koordinatalar O'zbekiston hududidan tashqarida"
    assert en.json()["detail"] == "The coordinates are outside Uzbekistan"


def test_hisoblab_bolmadi_422_en(env, monkeypatch):
    monkeypatch.setattr(soil_service, "get_cached_soil_profile", lambda lat, lon: {"layers": {}})
    uz, en = client.get(URL), client.get(URL + "&lang=en")
    assert uz.status_code == en.status_code == 422
    assert "hisoblab bo'lmadi" in uz.json()["detail"]
    assert en.json()["detail"].startswith("The recommendation could not be computed")
    _tozami(en.json()["detail"])


# ---------------------------------------------------------------- ekin_tavsiya (birlik)
def _qatlamlar(ph, gumus=1.6):
    q = {"phh2o": ph, "gumus": gumus, "clay": 20, "sand": 40, "silt": 40}
    return {"0-5 cm": q, "5-15 cm": dict(q), "15-30 cm": dict(q)}


def test_birlik_qat_iy_to_siq_va_ogohlantirish_en():
    uz = et.tavsiya_ber(_qatlamlar(8.9))
    en = et.tavsiya_ber(_qatlamlar(8.9), lang="en")
    assert [r["s_final"] for r in en["natijalar_list"]] == [r["s_final"] for r in uz["natijalar_list"]]
    assert any(r["izoh"].endswith("(critical threshold)") for r in en["natijalar_list"])
    assert any("pH=" in r["izoh"] and "qat'iy" in r["izoh"] for r in uz["natijalar_list"])
    for w in en["profil"].ogohlantirishlar:
        _tozami(w)
    assert any(w.startswith("Layers with pH > 8.2") for w in en["profil"].ogohlantirishlar)
    assert uz["profil"].ogohlantirishlar[0].startswith("pH > 8.2 qatlamlar: ")
    assert en["profil_dict"]["milliy_nom"] in ("light loam", "medium loam", "heavy loam", "sandy loam", "clay",
                                                "sand", "loamy sand")


def test_birlik_soc_va_normallashtirish_ogohlantirishi():
    q = {"phh2o": 7.0, "soc": 8.0, "clay": 21, "sand": 41, "silt": 41}      # yig'indi 103
    t = {"0-5 cm": q, "5-15 cm": dict(q), "15-30 cm": dict(q)}
    uz = et.tavsiya_ber(t)["profil"].ogohlantirishlar
    en = et.tavsiya_ber(t, lang="en")["profil"].ogohlantirishlar
    assert uz[0] == "0-5 sm: gumus yo'q, soc dan hisoblandi (soc/10*1.724)"
    assert en[0] == "0-5 cm: humus missing, calculated from SOC (soc/10*1.724)"
    assert any("normalised to 100" in w for w in en) and any("normallashtirildi" in w for w in uz)
    for w in en:
        _tozami(w)


def test_birlik_xato_kirish_ozbekcha_valueerror_saqlanadi():
    with pytest.raises(ValueError):
        et.tavsiya_ber({"0-5 cm": {"phh2o": 15, "gumus": 1, "clay": 20, "sand": 40, "silt": 40},
                        "5-15 cm": _qatlamlar(7)["5-15 cm"], "15-30 cm": _qatlamlar(7)["15-30 cm"]}, lang="en")


# ---------------------------------------------------------------- /api/soil lang (ekin kartalari nomi)
def _ekin_nomlar(assessment):
    """(qatlam, ekin, ekin_nom) - barcha qatlamlar; ekin_nom yo'q bo'lsa None."""
    out = []
    for d, blok in assessment["recommendations_by_depth"].items():
        for c in blok["crop_suitability"]:
            out.append((d, c["ekin"], c.get("ekin_nom")))
    return out


@pytest.fixture
def soil_env(monkeypatch):
    from tests.fake_isric import build_fake_isric_response
    soil_service.clear_soil_cache()
    monkeypatch.setattr(soil_service, "get_soilgrids_live", lambda lat, lon: build_fake_isric_response())
    yield
    soil_service.clear_soil_cache()


def _layers():
    from tests.fake_isric import build_fake_isric_response
    return soil_service.parse_soilgrids_layers(build_fake_isric_response())["layers"]


def test_interpret_en_har_qatlamda_ekin_nom_inglizcha():
    a = soil_service.interpret_soil_parameters(_layers(), lang="en")
    nomlar = _ekin_nomlar(a)
    assert nomlar and any(d != "0-30cm" for d, _, _ in nomlar)
    for d, ekin, nom in nomlar:
        assert nom == i18n_server.crop_name(ekin, "en") and nom != ekin
    assert {n for _, e, n in nomlar if e == "Kuzgi bug'doy"} == {"Winter wheat"}


def test_interpret_uz_default_va_nomalum_til_ozgarmagan():
    base = soil_service.interpret_soil_parameters(_layers())
    assert all(n is None for _, _, n in _ekin_nomlar(base))
    assert soil_service.interpret_soil_parameters(_layers(), lang="uz") == base
    assert soil_service.interpret_soil_parameters(_layers(), lang="xx") == base


def test_api_soil_lang_en_va_kesh_ozbekcha_qoladi(soil_env):
    q = "/api/soil?lat=41.2995&lon=69.2401"
    uz0 = client.get(q).json()["data"]["assessment"]
    assert all(n is None for _, _, n in _ekin_nomlar(uz0))
    en = client.get(q + "&lang=en").json()["data"]["assessment"]
    assert all(n == i18n_server.crop_name(e, "en") for _, e, n in _ekin_nomlar(en))
    uz1 = client.get(q).json()["data"]["assessment"]       # en dan keyin kesh o'zbekcha
    assert uz1 == uz0
    assert client.get(q + "&lang=xx").json()["data"]["assessment"] == uz0


def test_interpret_en_qatlam_izohlari_va_ogohlantirishlari_ozbekcha_emas():
    a = soil_service.interpret_soil_parameters(_layers(), lang="en")
    uz = soil_service.interpret_soil_parameters(_layers())
    bor = 0
    for d, blok in a["recommendations_by_depth"].items():
        matn = [c["izoh"] for c in blok["crop_suitability"]] + list(blok["warnings"])
        for m in matn:
            bor += 1
            assert not UZ_BELGI.search(m) and "Cheklovchi" not in m and "Barcha omillar" not in m, (d, m)
        assert [c["izoh"] for c in blok["crop_suitability"]] != \
            [c["izoh"] for c in uz["recommendations_by_depth"][d]["crop_suitability"]]
    assert bor > 0
    # uz da o'zgarmagan
    assert any("Cheklovchi omil" in c["izoh"] or "Barcha omillar" in c["izoh"]
               for b in uz["recommendations_by_depth"].values() for c in b["crop_suitability"])
