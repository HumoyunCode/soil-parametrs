"""
Mavsumiy prognoz (C3S ECMWF SEAS5): scripts/build_forecast.py, weather_service.get_forecast /
get_agro_year_forecast, /api/weather "forecast" bo'limi va /api/recommend?davr=prognoz. Tarmoq yo'q.
"""

import calendar
import gzip
import json
import os
from datetime import date

import numpy as np
import pytest
from fastapi.testclient import TestClient

import ekin_tavsiya
import main
import soil_service
import weather_service as ws
from tests.fake_isric import build_fake_isric_response

client = TestClient(main.app)

# Sintetik oylik qatorlar (faqat test uchun, haqiqiy ma'lumot emas)
T12 = [-1.0, 2.0, 8.0, 15.0, 21.0, 26.0, 28.0, 26.0, 20.0, 13.0, 6.0, 1.0]
P12 = [50.0, 55.0, 75.0, 70.0, 45.0, 15.0, 5.0, 3.0, 5.0, 35.0, 50.0, 50.0]


def write_gz(path, payload):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump(payload, f)


def months_from(init, n=6):
    y, m = map(int, init.split("-"))
    out = []
    for i in range(n):
        idx = y * 12 + m - 1 + i
        out.append(f"{idx // 12}-{idx % 12 + 1:02d}")
    return out


def forecast_payload(init, cells=None, **over):
    months = months_from(init)
    if cells is None:
        cal = [int(x.split("-")[1]) for x in months]
        cells = {"41.0,69.0": {"t": [T12[m - 1] + 0.5 for m in cal], "p": [P12[m - 1] for m in cal],
                               "e": [100.0] * 6}}
    p = {"version": 1, "kind": "forecast", "init": init, "months": months, "grid_step_deg": 1.0, "members": 51,
         "period": {"start": months[0], "end": months[-1]}, "cells": cells}
    p.update(over)
    return p


def put_forecast(d, init, **kw):
    y, m = map(int, init.split("-"))
    write_gz(str(d / ws.FORECAST_FILENAME_FMT.format(year=y, month=m)), forecast_payload(init, **kw))


def put_recent(d, year, n_months, cell="41.3,69.2"):
    mon = {"t": T12[:n_months], "p": P12[:n_months], "e": [90.0] * n_months, "h": [0.0] * n_months}
    write_gz(str(d / ws.RECENT_FILENAME_FMT.format(year=year)),
             {"version": 1, "kind": "recent", "year": year,
              "period": {"start": f"{year}-01-01", "end": f"{year}-{n_months:02d}-28"}, "days": 30 * n_months,
              "cells": {cell: {"m": {"frost_free_days": 200}, "mon": mon}}})


@pytest.fixture
def cdir(tmp_path, monkeypatch):
    d = tmp_path / "climate_data"
    d.mkdir()
    monkeypatch.setattr(ws, "CLIMATE_DIR", str(d))
    ws.clear_weather_cache()
    yield d
    ws.clear_weather_cache()


# --- weather_service.get_forecast -----------------------------------------------

def test_get_forecast_oddiy_eng_yaqin_1_daraja_katak(cdir):
    put_forecast(cdir, "2026-10")
    f = ws.get_forecast(41.2995, 69.2401, today=date(2026, 10, 14))
    assert f["available"] and f["init"] == "2026-10" and (f["cell_lat"], f["cell_lon"]) == (41.0, 69.0)
    assert f["months"] == ["2026-10", "2026-11", "2026-12", "2027-01", "2027-02", "2027-03"]
    assert f["monthly"]["t"][0] == T12[9] + 0.5 and f["monthly"]["p"][3] == P12[0]
    assert "68dd14c3" in f["source"]["citations"][0]


def test_get_forecast_katak_chegarasi(cdir):
    put_forecast(cdir, "2026-10")
    assert ws.get_forecast(41.49, 68.51, today=date(2026, 10, 14))["cell_lat"] == 41.0
    with pytest.raises(ws.WeatherUnavailable, match="42.0,69.0"):
        ws.get_forecast(41.51, 69.0, today=date(2026, 10, 14))


def test_get_forecast_x5_panjara_siljishi(cdir):
    cells = {"41.5,69.5": {"t": [10.0] * 6, "p": [1.0] * 6}, "40.5,69.5": {"t": [20.0] * 6, "p": [2.0] * 6}}
    put_forecast(cdir, "2026-10", cells=cells, grid_offset_deg=[0.5, 0.5])
    t = date(2026, 10, 14)
    assert ws.get_forecast(41.2995, 69.2401, today=t)["cell_lat"] == 41.5
    assert ws.get_forecast(41.01, 69.0, today=t)["monthly"]["t"][0] == 10.0
    assert ws.get_forecast(40.99, 69.99, today=t)["monthly"]["t"][0] == 20.0      # 41.0 chegarasidan pastda
    put_forecast(cdir, "2026-10", cells=cells, grid_offset_deg="buzuq")
    ws.clear_weather_cache()
    with pytest.raises(ws.WeatherUnavailable) as e:
        ws.get_forecast(41.3, 69.2, today=t)
    assert e.value.kind == "bad_response"


def test_get_forecast_eng_songgi_lekin_kelajakdagisi_emas(cdir):
    put_forecast(cdir, "2026-09")
    put_forecast(cdir, "2026-10")
    put_forecast(cdir, "2026-11")
    assert ws.get_forecast(41.0, 69.0, today=date(2026, 10, 14))["init"] == "2026-10"


def test_get_forecast_eskirgan(cdir):
    put_forecast(cdir, "2026-03")                         # 2026-08 gacha
    with pytest.raises(ws.WeatherUnavailable, match="eskirgan"):
        ws.get_forecast(41.0, 69.0, today=date(2026, 9, 1))


def test_get_forecast_fayl_yoq_yoki_buzuq(cdir):
    with pytest.raises(ws.WeatherUnavailable) as e:
        ws.get_forecast(41.0, 69.0, today=date(2026, 10, 14))
    assert e.value.kind == "no_data"
    (cdir / "forecast_2026_10.json.gz").write_bytes(b"buzuq")
    with pytest.raises(ws.WeatherUnavailable) as e:
        ws.get_forecast(41.0, 69.0, today=date(2026, 10, 14))
    assert e.value.kind == "bad_response"


def test_get_forecast_null_qiymat_toqilmaydi(cdir):
    put_forecast(cdir, "2026-10", cells={"41.0,69.0": {"t": [5.0, None], "p": [10.0]}})
    f = ws.get_forecast(41.0, 69.0, today=date(2026, 10, 14))
    assert f["monthly"]["t"] == [5.0, None, None, None, None, None]
    assert f["monthly"]["e"] == [None] * 6


def test_get_weather_forecast_bolimi_mustaqil(cdir):
    put_forecast(cdir, "2026-10")
    w = ws.get_weather(41.3, 69.2, today=date(2026, 10, 14))
    assert w["forecast"]["available"] is True
    assert w["available"] is False                        # recent yo'q: asosiy bo'lim baribir yo'q
    os.remove(cdir / "forecast_2026_10.json.gz")
    ws.clear_weather_cache()
    w = ws.get_weather(41.3, 69.2, today=date(2026, 10, 14))
    assert w["forecast"]["available"] is False and w["forecast"]["message"] == ws.UNAVAILABLE_MESSAGE


# --- get_agro_year_forecast -------------------------------------------------------

def test_agro_oktyabr_yangi_mavsum_prognoz_okt_mar(cdir):
    put_forecast(cdir, "2026-10")
    put_recent(cdir, 2026, 9)                             # yanvar-sentyabr 2026 (o'tgan mavsum, ishlatilmaydi)
    a = ws.get_agro_year_forecast(41.3, 69.2, today=date(2026, 10, 14))
    assert a["window"] == {"start": "2026-10", "end": "2027-09"} and a["rejim"] == "prognoz"
    assert a["forecast_months"] == ["2026-10", "2026-11", "2026-12", "2027-01", "2027-02", "2027-03"]
    assert a["observed_months"] == []
    assert a["missing_months"] == [f"2027-{m:02d}" for m in range(4, 10)]
    assert a["monthly"]["t"][9] == T12[9] + 0.5 and a["monthly"]["t"][4] is None
    assert a["frost_free_days"] is None


def test_agro_aprel_kuzatuv_ustun_prognoz_toldiradi(cdir):
    put_recent(cdir, 2026, 12)                            # okt-dek 2026 kuzatilgan
    put_recent(cdir, 2027, 3)                             # yanvar-mart 2027 kuzatilgan
    put_forecast(cdir, "2027-03")                         # mart-avgust: mart kuzatuvdan olinadi
    a = ws.get_agro_year_forecast(41.3, 69.2, today=date(2027, 4, 14))
    assert a["observed_months"] == ["2026-10", "2026-11", "2026-12", "2027-01", "2027-02", "2027-03"]
    assert a["forecast_months"] == [f"2027-{m:02d}" for m in range(4, 9)]
    assert a["missing_months"] == ["2027-09"]
    assert a["monthly"]["t"][2] == T12[2]                 # mart: kuzatuv (prognoz +0.5 emas)
    assert a["monthly"]["h"][4] is None                   # prognozda issiq kunlar yo'q


def test_agro_hech_narsa_yoq(cdir):
    with pytest.raises(ws.WeatherUnavailable, match="prognoz"):
        ws.get_agro_year_forecast(41.3, 69.2, today=date(2026, 10, 14))


# --- /api/recommend?davr=prognoz ----------------------------------------------------

@pytest.fixture
def api_env(cdir, monkeypatch):
    soil_service.clear_soil_cache()
    monkeypatch.setattr(soil_service, "get_soilgrids_live", lambda lat, lon: build_fake_isric_response())
    yield cdir
    soil_service.clear_soil_cache()


def crops(body):
    return {c["ekin"]: c for c in body["crop_suitability"]}


def test_api_prognoz_aprel_yozgi_ekinlar_iqlim_bilan(api_env, monkeypatch):
    monkeypatch.setattr(ws, "_tashkent_today", lambda: date(2027, 4, 14))
    put_recent(api_env, 2026, 12)
    put_recent(api_env, 2027, 3)
    put_forecast(api_env, "2027-04")                      # aprel-sentyabr
    b = client.get("/api/recommend?lat=41.2995&lon=69.2401&davr=prognoz").json()
    assert b["davr"] == "prognoz" and b["iqlim"]["used"] is True
    assert b["iqlim"]["info"]["rejim"] == "prognoz" and b["iqlim"]["info"]["davr"] == "2026-10 - 2027-09"
    assert "kuzatilgan ob-havo 2026-10 - 2027-03" in b["iqlim"]["message"]
    assert "C3S mavsumiy prognozi 2027-04 - 2027-09" in b["iqlim"]["message"]
    c = crops(b)
    assert c["G'o'za (paxta)"]["iqlim_ishlatildi"] is True
    assert c["G'o'za (paxta)"]["t_mavsum"] == pytest.approx(sum(T12[3:9]) / 6 + 0.5, abs=0.06)   # t_mavsum 1 xonagacha yaxlitlanadi
    assert c["Kuzgi bug'doy"]["iqlim_ishlatildi"] is True
    assert any("Prognoz oylari" in w for w in b["warnings"])


def test_api_prognoz_oktyabr_hech_bir_ekin_toliq_emas(api_env, monkeypatch):
    """Oktyabr prognozi okt-mar: barcha ekin mavsumida apr-sen oylari bor -> hammasi faqat tuproq bo'yicha."""
    monkeypatch.setattr(ws, "_tashkent_today", lambda: date(2026, 10, 14))
    put_forecast(api_env, "2026-10")
    b = client.get("/api/recommend?lat=41.2995&lon=69.2401&davr=prognoz").json()
    # Birorta ekin iqlim bilan baholanmadi -> javob to'liq "faqat tuproq": belgi, vaznlar va xabar shunga mos
    assert b["iqlim"]["used"] is False and b["iqlim"]["info"] is None
    assert "2026-10 - 2027-03" in b["iqlim"]["message"] and "birorta ham ekin" in b["iqlim"]["message"]
    assert b["weights"] == ekin_tavsiya.VAZNLAR
    assert all(not c["iqlim_ishlatildi"] for c in b["crop_suitability"])
    assert not any("Prognoz oylari" in w or "sovuqsiz" in w for w in b["warnings"])   # takroriy iqlim ogohlantirishlari yo'q
    soil = client.get("/api/recommend?lat=41.2995&lon=69.2401&davr=meyor").json()   # me'yor fayli yo'q: faqat tuproq
    assert [c["s_final"] for c in b["crop_suitability"]] == [c["s_final"] for c in soil["crop_suitability"]]


def test_api_prognoz_fayl_yoq_faqat_tuproq(api_env, monkeypatch):
    monkeypatch.setattr(ws, "_tashkent_today", lambda: date(2026, 10, 14))
    b = client.get("/api/recommend?lat=41.2995&lon=69.2401&davr=prognoz").json()
    assert b["iqlim"]["used"] is False and "prognoz" in b["iqlim"]["detail"]
    assert len(b["crop_suitability"]) == 10


# --- scripts/build_forecast.py (sintetik NetCDF, soxta CDS mijozi) -----------------

xr = pytest.importorskip("xarray")
pytest.importorskip("netCDF4")
from scripts import build_forecast as bf  # noqa: E402

LATS = np.arange(45.5, 37.0, -1.0)     # haqiqiy CDS javobi kabi: markazlar x.5 da, kamayuvchi (45.5 .. 37.5)
LONS = np.arange(55.5, 74.0, 1.0)      # 55.5 .. 73.5


class FakeSeasonalClient:
    """So'ralgan o'zgaruvchi uchun (number=3, forecast_reference_time=1, forecastMonth=6, lat, lon) NetCDF yozadi."""

    def __init__(self, precip_units="m s**-1", n_leads=6):
        self.calls = []
        self.precip_units = precip_units
        self.n_leads = n_leads

    def retrieve(self, dataset, req, target):
        self.calls.append((dataset, req))
        var = req["variable"][0]
        shape = (3, 1, self.n_leads, len(LATS), len(LONS))
        member = np.arange(3).reshape(3, 1, 1, 1, 1).astype(float)      # a'zolar: o'rtacha +1
        lead = np.arange(self.n_leads).reshape(1, 1, -1, 1, 1).astype(float)
        if var == "total_precipitation":
            vals = np.full(shape, 1e-8) * (member + 1)                  # o'rtacha 2e-8 m/s
            name, units = "tprate", self.precip_units
        else:
            base = {"2m_temperature": 285.0, "maximum_2m_temperature_in_the_last_24_hours": 291.0,
                    "minimum_2m_temperature_in_the_last_24_hours": 279.0}[var]
            vals = np.zeros(shape) + base + member - lead               # o'rtacha base+1-lead
            name, units = {"2m_temperature": "t2m"}.get(var, "mx2t24" if "maximum" in var else "mn2t24"), "K"
        da = xr.DataArray(vals, dims=("number", "forecast_reference_time", "forecastMonth", "latitude", "longitude"),
                          coords={"number": [0, 1, 2], "forecast_reference_time": [np.datetime64("2026-10-01")],
                                  "forecastMonth": np.arange(1, self.n_leads + 1), "latitude": LATS, "longitude": LONS},
                          name=name, attrs={"units": units})
        da.to_dataset().to_netcdf(target)


def test_build_forecast_oddiy(tmp_path):
    fake = FakeSeasonalClient()
    path = bf.build(fake, str(tmp_path / "raw"), str(tmp_path / "out"), 2026, 10)
    assert os.path.basename(path) == "forecast_2026_10.json.gz"
    assert len(fake.calls) == 4 and all(c[0] == "seasonal-monthly-single-levels" for c in fake.calls)
    assert fake.calls[0][1]["leadtime_month"] == ["1", "2", "3", "4", "5", "6"]
    with gzip.open(path, "rt", encoding="utf-8") as f:
        d = json.load(f)
    assert d["kind"] == "forecast" and d["init"] == "2026-10" and d["members"] == 3
    assert d["months"] == ["2026-10", "2026-11", "2026-12", "2027-01", "2027-02", "2027-03"]
    assert d["grid_offset_deg"] == [0.5, 0.5]
    c = d["cells"]["41.5,69.5"]
    assert c["t"][0] == pytest.approx(285.0 + 1 - 273.15, abs=0.01) and c["t"][5] == pytest.approx(285 - 4 - 273.15, abs=0.01)
    assert c["p"][0] == pytest.approx(2e-8 * 31 * 86400 * 1000, abs=0.1)        # oktyabr 31 kun
    assert c["p"][1] == pytest.approx(2e-8 * 30 * 86400 * 1000, abs=0.1)        # noyabr 30 kun
    assert all(e > 0 for e in c["e"]) and c["e"][0] > c["e"][2]                 # okt > dek (Ra kamayadi)
    # Qayta ishga tushirish: xom fayllar keshdan, CDS ga yangi so'rov yo'q
    fake2 = FakeSeasonalClient()
    bf.build(fake2, str(tmp_path / "raw"), str(tmp_path / "out"), 2026, 10)
    assert fake2.calls == []


def test_build_forecast_weather_service_oqiydi(tmp_path, monkeypatch):
    bf.build(FakeSeasonalClient(), str(tmp_path / "raw"), str(tmp_path / "out"), 2026, 10)
    monkeypatch.setattr(ws, "CLIMATE_DIR", str(tmp_path / "out"))
    ws.clear_weather_cache()
    f = ws.get_forecast(41.3, 69.2, today=date(2026, 10, 14))
    assert (f["cell_lat"], f["cell_lon"]) == (41.5, 69.5)
    assert f["monthly"]["t"][0] == pytest.approx(12.85, abs=0.01)
    ws.clear_weather_cache()


def test_build_forecast_notogri_birlik_xato(tmp_path):
    with pytest.raises(ValueError, match="birligi"):
        bf.build(FakeSeasonalClient(precip_units="mm"), str(tmp_path / "raw"), str(tmp_path / "out"), 2026, 10)


def test_build_forecast_oy_soni_mos_emas_xato(tmp_path):
    with pytest.raises(ValueError, match="prognoz oyi"):
        bf.build(FakeSeasonalClient(n_leads=5), str(tmp_path / "raw"), str(tmp_path / "out"), 2026, 10)


@pytest.mark.parametrize("today,expected", [
    (date(2026, 10, 12), (2026, 9)), (date(2026, 10, 13), (2026, 10)), (date(2027, 1, 5), (2026, 12)),
])
def test_latest_init(today, expected):
    assert bf.latest_init(today) == expected


def test_forecast_months_yil_otishi():
    assert bf.forecast_months(2026, 10)[-1] == (2027, 3)
    assert calendar.monthrange(*bf.forecast_months(2027, 2)[0])[1] == 28
