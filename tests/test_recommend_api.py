"""
/api/recommend testlari: tuproq (mock ISRIC) + iqlim (tmp papkadagi fayllar). Tarmoq yo'q.
"""

import gzip
import json
import os
from datetime import date

import pytest
from fastapi.testclient import TestClient

import main
import soil_service
import weather_service as ws
from soil_service import SoilGridsUnavailable
from tests.fake_isric import build_fake_isric_response

client = TestClient(main.app)

# Toshkentga o'xshash sintetik me'yor (faqat test uchun, haqiqiy ma'lumot emas)
T = [-1.0, 2.0, 8.0, 15.0, 21.0, 26.0, 28.0, 26.0, 20.0, 13.0, 6.0, 1.0]
P = [50.0, 55.0, 75.0, 70.0, 45.0, 15.0, 5.0, 3.0, 5.0, 35.0, 50.0, 50.0]
NORMAL_M = {"t_mean_c": 13.4, "precip_mm": 458.0, "et0_mm": 1250.0, "water_balance_mm": -792.0,
            "gdd10": 3100.0, "frost_free_days": 215.0, "hot_days_35": 18.0}


def write_normals(d, mon=True, **over):
    entry = {"m": dict(NORMAL_M), "y": {}, "elev": 480.0}
    if mon:
        entry["mon"] = {"t": T, "p": P}
    payload = {"version": 1, "kind": "normals", "period": {"start": "1991-01-01", "end": "2020-12-31"},
               "years_total": 30, "cells": {"41.3,69.2": entry}}
    payload.update(over)
    os.makedirs(d, exist_ok=True)
    with gzip.open(os.path.join(d, ws.NORMALS_FILENAME), "wt", encoding="utf-8") as f:
        json.dump(payload, f)


@pytest.fixture
def env(tmp_path, monkeypatch):
    d = tmp_path / "climate_data"
    monkeypatch.setattr(ws, "CLIMATE_DIR", str(d))
    ws.clear_weather_cache()
    soil_service.clear_soil_cache()
    monkeypatch.setattr(ws, "_tashkent_today", lambda: date(2026, 10, 14))
    monkeypatch.setattr(soil_service, "get_soilgrids_live", lambda lat, lon: build_fake_isric_response())
    yield d
    ws.clear_weather_cache()
    soil_service.clear_soil_cache()


URL = "/api/recommend?lat=41.2995&lon=69.2401&davr=meyor"     # ko'p yillik me'yor rejimi
URL_OBS = "/api/recommend?lat=41.2995&lon=69.2401"            # standart: kuzatilgan mavsum yili


def crops(body):
    return {c["ekin"]: c for c in body["crop_suitability"]}


def test_irrigated_uses_climate_and_discloses_annual_normals(env):
    write_normals(env)
    r = client.get(URL)
    assert r.status_code == 200
    b = r.json()
    assert b["yer_turi"] == "sugoriladigan"                       # standart
    assert b["iqlim"]["used"] is True and "YILLIK" in b["iqlim"]["message"] and "1991-2020" in b["iqlim"]["message"]
    assert b["iqlim"]["info"]["yer_turi"] == "sugoriladigan" and b["iqlim"]["info"]["davr"] == "1991-2020"
    assert b["weights"]["harorat"] == 0.18
    cot = crops(b)["G'o'za (paxta)"]
    assert cot["iqlim_ishlatildi"] is True and cot["mu_suv"] == 1.0
    assert cot["t_mavsum"] == pytest.approx(sum(T[3:9]) / 6, abs=0.1)
    assert len(b["crop_suitability"]) == 10


def test_rainfed_changes_water_term_and_lowers_dry_land_scores(env):
    write_normals(env)
    irr = client.get(URL + "&yer_turi=sugoriladigan").json()
    rain = client.get(URL + "&yer_turi=lalmi").json()
    assert rain["yer_turi"] == "lalmi" and rain["iqlim"]["info"]["yer_turi_nomi"] == "lalmi yer"
    assert crops(rain)["G'o'za (paxta)"]["mu_suv"] == 0.0         # apr-sen yog'in 143 mm < RMIN 450
    assert crops(rain)["G'o'za (paxta)"]["s_final"] == 0.0
    assert crops(irr)["G'o'za (paxta)"]["s_final"] > 0.5
    # quruq tekislikda lalmi: faqat kuzgi bug'doy (oktabr-iyun 445 mm) qoladi
    alive = [k for k, v in crops(rain).items() if v["s_final"] > 0]
    assert alive == ["Kuzgi bug'doy"]


def test_weather_failure_falls_back_to_soil_only_with_message(env):
    r = client.get(URL)                                           # iqlim fayllari yo'q
    assert r.status_code == 200
    b = r.json()
    assert b["iqlim"]["used"] is False and b["iqlim"]["info"] is None
    assert b["iqlim"]["message"].startswith("Ob-havo ma'lumotlari yuklanmadi")
    assert "faqat tuproq" in b["iqlim"]["message"]
    assert b["weights"] == {"ph": 0.27, "gumus": 0.225, "tekstura": 0.225, "ec": 0.18, "bdod": 0.05, "azot": 0.05}
    assert all(c["iqlim_ishlatildi"] is False and c["mu_harorat"] is None for c in b["crop_suitability"])
    assert b["iqlim"]["detail"]                                   # sababi (texnik) ko'rsatiladi


def test_missing_monthly_series_falls_back_not_invented(env):
    write_normals(env, mon=False)                                 # eski format: oylik qator yo'q
    b = client.get(URL).json()
    assert b["iqlim"]["used"] is False and "oylik" in b["iqlim"]["detail"]


def test_soil_only_scores_equal_between_fallback_and_plain_model(env):
    import ekin_tavsiya
    b = client.get(URL).json()
    layers = soil_service.get_cached_soil_profile(41.2995, 69.2401)["layers"]
    prof_ = soil_service.get_cached_soil_profile(41.2995, 69.2401)
    plain = ekin_tavsiya.tavsiya_ber(layers, ec=soil_service.ec_from_salinity(prof_.get("salinity")))["natijalar_list"]
    assert [c["s_final"] for c in b["crop_suitability"]] == [c["s_final"] for c in plain]


def test_validation_errors(env):
    assert client.get("/api/recommend?lat=41.2995&lon=69.2401&yer_turi=boshqa").status_code == 422
    assert client.get("/api/recommend?lat=38.0&lon=60.0").status_code == 422        # O'zbekistondan tashqari
    assert client.get("/api/recommend?lat=30.0&lon=69.0").status_code == 422        # chegaradan tashqari
    assert client.get("/api/recommend?lat=41.0").status_code == 422


def test_isric_errors_map_like_soil_endpoint(env, monkeypatch):
    def boom(*a, **k):
        raise SoilGridsUnavailable("timeout", "x")
    monkeypatch.setattr(soil_service, "get_cached_soil_profile", boom)
    r = client.get(URL)
    assert r.status_code == 503 and "kechikish" in r.json()["detail"]


def test_soil_layers_incomplete_is_422(env, monkeypatch):
    monkeypatch.setattr(soil_service, "get_cached_soil_profile", lambda lat, lon: {"layers": {}})
    r = client.get(URL)
    assert r.status_code == 422 and "hisoblab bo'lmadi" in r.json()["detail"]


def test_unexpected_weather_exception_does_not_break_soil_result(env, monkeypatch):
    def bad(lat, lon):
        raise RuntimeError("kutilmagan")
    monkeypatch.setattr(ws, "get_weather", bad)
    r = client.get(URL)
    assert r.status_code == 200 and r.json()["iqlim"]["used"] is False


def test_frost_free_p10_from_file_is_used_and_disclosed(env):
    # paxta GMIN=150: P10=112.5 -> mu_sovuqsiz 0.5; o'rtacha 215 bo'lganda 1.0 bo'lardi
    entry_over = dict(NORMAL_M, frost_free_days_p10=112.5)
    d = env
    write_normals(d)
    path = os.path.join(d, ws.NORMALS_FILENAME)
    with gzip.open(path, "rt", encoding="utf-8") as f:
        data = json.load(f)
    data["cells"]["41.3,69.2"]["m"] = entry_over
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump(data, f)
    ws.clear_weather_cache()
    b = client.get(URL).json()
    assert b["iqlim"]["info"]["sovuqsiz_manba"] == "p10" and b["iqlim"]["info"]["sovuqsiz_kun"] == 112.5
    assert b["iqlim"]["info"]["sovuqsiz_ortacha_kun"] == 215.0
    assert crops(b)["G'o'za (paxta)"]["mu_sovuqsiz"] == pytest.approx(0.5)
    assert not any("P10" in w for w in b["warnings"])


def test_missing_p10_warns_and_uses_mean(env):
    write_normals(env)                       # eski format: P10 yo'q
    b = client.get(URL).json()
    assert b["iqlim"]["used"] is True and b["iqlim"]["info"]["sovuqsiz_manba"] == "ortacha"
    assert any("P10" in w for w in b["warnings"])
    assert crops(b)["G'o'za (paxta)"]["mu_sovuqsiz"] == 1.0


# ----------------------------------------------------------------------------
# Standart rejim: KUZATILGAN mavsum yili (2025-oktyabr .. 2026-sentyabr)
# ----------------------------------------------------------------------------

def write_year(d, year, t, p, ffd=215, ongoing=True):
    m = {"t_mean_c": 14.0, "precip_mm": 300.0, "et0_mm": 1200.0, "water_balance_mm": -900.0, "gdd10": 3000.0,
         "frost_free_days": ffd, "hot_days_35": 10, "frost_free_ongoing": ongoing,
         "last_spring_frost": "2026-03-05", "first_autumn_frost": None}
    payload = {"version": 1, "kind": "recent", "year": year,
               "period": {"start": f"{year}-01-01", "end": f"{year}-{len(t):02d}-28"}, "days": 270,
               "cells": {"41.3,69.2": {"m": m, "mon": {"t": list(t), "p": list(p)}}}}
    os.makedirs(d, exist_ok=True)
    with gzip.open(os.path.join(d, ws.RECENT_FILENAME_FMT.format(year=year)), "wt", encoding="utf-8") as f:
        json.dump(payload, f)
    ws.clear_weather_cache()


def write_agro(d, prev=True):
    write_year(d, 2026, T[:9], P[:9])                    # yanvar-sentyabr 2026
    if prev:
        write_year(d, 2025, T, P)                        # 2025: butun yil (10-12 oylar ishlatiladi)


def test_default_is_observed_agro_year_and_discloses_it(env):
    write_agro(env)
    r = client.get(URL_OBS)
    assert r.status_code == 200
    b = r.json()
    assert b["davr"] == "kuzatuv" and b["iqlim"]["used"] is True
    msg = b["iqlim"]["message"]
    assert "KUZATILGAN" in msg and "2025-10 - 2026-09" in msg and "prognozi ham ishlatilmadi" in msg
    info = b["iqlim"]["info"]
    assert info["rejim"] == "kuzatuv" and info["oylar_toliq"] is True and info["sovuqsiz_manba"] == "kuzatuv_davom"
    assert b["warnings"] == [] or not any("yetishmaydigan" in w for w in b["warnings"])


def test_observed_equals_normals_when_same_monthly_values(env):
    # kuzatilgan qatorlar va me'yor qatorlari bir xil bo'lsa natija bir xil (omillar bir xil formuladan o'tadi)
    write_agro(env)
    write_normals(env)
    for yt in ("sugoriladigan", "lalmi"):
        obs = client.get(URL_OBS + f"&yer_turi={yt}").json()
        mey = client.get(URL + f"&yer_turi={yt}").json()
        assert [(c["ekin"], c["s_final"]) for c in obs["crop_suitability"]] == \
               [(c["ekin"], c["s_final"]) for c in mey["crop_suitability"]]


def test_missing_previous_year_only_wheat_falls_back_to_soil(env):
    write_agro(env, prev=False)                          # 2025 fayli yo'q: oktyabr-dekabr yo'q
    b = client.get(URL_OBS).json()
    assert b["iqlim"]["used"] is True and b["iqlim"]["info"]["oylar_toliq"] is False
    assert b["iqlim"]["info"]["yetishmaydigan_oylar"] == [10, 11, 12]
    c = crops(b)
    assert c["Kuzgi bug'doy"]["iqlim_ishlatildi"] is False and c["Kuzgi bug'doy"]["mu_harorat"] is None
    assert "to'liq emas" in c["Kuzgi bug'doy"]["izoh"] or c["Kuzgi bug'doy"]["status"] != "rejected"
    assert c["G'o'za (paxta)"]["iqlim_ishlatildi"] is True
    assert sum(1 for x in c.values() if not x["iqlim_ishlatildi"]) == 1
    assert any("2025-10" in w for w in b["warnings"])
    assert any("Kuzgi bug'doy" in w and "solishtirilmaydi" in w for w in b["warnings"])


def test_irrigated_wheat_needs_only_temperature_but_rainfed_needs_rain(env):
    write_year(env, 2026, T[:9], P[:9])
    write_year(env, 2025, T, [None, None, None, None, None, None, None, None, None, None, None, None])
    irr = crops(client.get(URL_OBS + "&yer_turi=sugoriladigan").json())
    assert irr["Kuzgi bug'doy"]["iqlim_ishlatildi"] is True and irr["Kuzgi bug'doy"]["p_mavsum"] is None
    rain = crops(client.get(URL_OBS + "&yer_turi=lalmi").json())
    assert rain["Kuzgi bug'doy"]["iqlim_ishlatildi"] is False                # yog'in yo'q: to'qilmaydi


def test_no_recent_file_observed_mode_falls_back_to_soil_only(env):
    b = client.get(URL_OBS).json()
    assert b["iqlim"]["used"] is False and b["iqlim"]["message"].startswith("Ob-havo ma'lumotlari yuklanmadi")
    assert b["iqlim"]["detail"] and b["weights"] == {"ph": 0.27, "gumus": 0.225, "tekstura": 0.225, "ec": 0.18, "bdod": 0.05, "azot": 0.05}


def test_old_format_recent_without_monthly_series_falls_back(env):
    # 'mon' yo'q (eski format) - tavsiya tuproq bo'yicha, sababi aytiladi
    write_year(env, 2026, T[:9], P[:9])
    path = os.path.join(env, ws.RECENT_FILENAME_FMT.format(year=2026))
    with gzip.open(path, "rt", encoding="utf-8") as f:
        data = json.load(f)
    del data["cells"]["41.3,69.2"]["mon"]
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump(data, f)
    ws.clear_weather_cache()
    b = client.get(URL_OBS).json()
    assert b["iqlim"]["used"] is False and "qayta quring" in b["iqlim"]["detail"]


def test_invalid_davr_is_422(env):
    assert client.get(URL_OBS + "&davr=xyz").status_code == 422


def test_unexpected_agro_exception_does_not_break_soil_result(env, monkeypatch):
    def bad(cell, today=None):
        raise RuntimeError("kutilmagan")
    monkeypatch.setattr(ws, "get_agro_year", bad)
    r = client.get(URL_OBS)
    assert r.status_code == 200 and r.json()["iqlim"]["used"] is False


def test_weights_bdod_azot_bor_va_yigindi_1(env):
    write_normals(env)
    w = client.get(URL).json()["weights"]
    assert "bdod" in w and "azot" in w
    assert sum(w.values()) == pytest.approx(1.0, abs=0.01)
