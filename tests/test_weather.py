"""
weather_service (Copernicus fayllarini o'quvchi) va /api/weather testlari.
Hech qanday tarmoq yo'q: iqlim fayllari tmp papkaga yoziladi (build_climatology.py formati).
"""

import gzip
import json
import os
import threading
from datetime import date

import pytest
from fastapi.testclient import TestClient

import main
import soil_service
import weather_service as ws

client = TestClient(main.app)
TODAY = date(2026, 10, 13)

NORMAL_M = {"t_mean_c": 14.2, "precip_mm": 320.5, "et0_mm": 1250.0, "water_balance_mm": -929.5,
            "gdd10": 3100.0, "frost_free_days": 200.0, "hot_days_35": 18.0}
RECENT_M = {"t_mean_c": 17.0, "precip_mm": 210.0, "et0_mm": 1100.0, "water_balance_mm": -890.0,
            "gdd10": 3300.0, "frost_free_days": 215, "hot_days_35": 25,
            "frost_free_ongoing": True, "last_spring_frost": "2026-03-05", "first_autumn_frost": None}


def write_gz(path, payload):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump(payload, f)


def normals_payload(cells=None, **over):
    p = {"version": 1, "kind": "normals", "period": {"start": "1991-01-01", "end": "2020-12-31"},
         "years_total": 30, "cells": cells if cells is not None else
         {"41.3,69.2": {"m": dict(NORMAL_M), "y": {k: 30 for k in NORMAL_M}, "elev": 480.0}}}
    p.update(over)
    return p


def recent_payload(cells=None, year=2026, **over):
    p = {"version": 1, "kind": "recent", "year": year,
         "period": {"start": f"{year}-01-01", "end": f"{year}-09-30"}, "days": 273,
         "cells": cells if cells is not None else {"41.3,69.2": {"m": dict(RECENT_M)}}}
    p.update(over)
    return p


@pytest.fixture
def cdir(tmp_path, monkeypatch):
    d = tmp_path / "climate_data"
    d.mkdir()
    monkeypatch.setattr(ws, "CLIMATE_DIR", str(d))
    ws.clear_weather_cache()
    yield d
    ws.clear_weather_cache()


def put_normals(cdir, **kw):
    write_gz(str(cdir / ws.NORMALS_FILENAME), normals_payload(**kw))


def put_recent(cdir, year=2026, **kw):
    write_gz(str(cdir / ws.RECENT_FILENAME_FMT.format(year=year)), recent_payload(year=year, **kw))


UNAVAILABLE = "Ob-havo ma'lumotlari yuklanmadi"


# ----------------------------------------------------------------------------
# Muvaffaqiyat: tuzilma, manba oshkoraligi
# ----------------------------------------------------------------------------

def test_success_structure_and_source_disclosure(cdir):
    put_normals(cdir)
    put_recent(cdir)
    w = ws.get_weather(41.2995, 69.2401, today=TODAY)
    assert w["available"] is True and w["message"] is None
    assert w["normals"]["period"] == {"start": "1991-01-01", "end": "2020-12-31"}
    assert w["normals"]["years_total"] == 30 and w["normals"]["years_used"]["precip_mm"] == 30
    assert w["normals"]["metrics"]["precip_mm"] == 320.5
    assert w["recent"]["period"] == {"start": "2026-01-01", "end": "2026-09-30"} and w["recent"]["days"] == 273
    assert w["recent"]["metrics"]["frost_free_ongoing"] is True
    assert w["location"] == {"requested_lat": 41.2995, "requested_lon": 69.2401,
                             "cell_lat": 41.3, "cell_lon": 69.2, "elevation_m": 480.0}
    src = w["source"]
    assert "Copernicus" in src["name"] and "stansiya o'lchovi emas" in src["type"]
    assert "Open-Meteo" not in json.dumps(src)
    assert len(src["citations"]) == 2 and "Hargreaves" in src["et0_method"]
    assert src["attribution"] == "Generated using Copernicus Climate Change Service information"


def test_nearby_points_use_same_cell(cdir):
    put_normals(cdir)
    put_recent(cdir)
    a = ws.get_weather(41.28, 69.24, today=TODAY)
    b = ws.get_weather(41.32, 69.16, today=TODAY)
    assert a["normals"] == b["normals"] and a["recent"] == b["recent"] and a["available"] and b["available"]
    far = ws.get_weather(41.5, 69.2, today=TODAY)                # boshqa katak - faylda yo'q
    assert far["available"] is False and far["normals"]["reason"] == "no_data"


def test_null_metrics_stay_none_not_zero(cdir):
    m = dict(NORMAL_M, precip_mm=None, water_balance_mm=None)
    put_normals(cdir, cells={"41.3,69.2": {"m": m, "y": {k: 30 for k in m}}})
    put_recent(cdir)
    w = ws.get_weather(41.3, 69.2, today=TODAY)
    assert w["normals"]["metrics"]["precip_mm"] is None and w["normals"]["metrics"]["water_balance_mm"] is None
    assert w["normals"]["metrics"]["et0_mm"] == 1250.0
    assert w["location"]["elevation_m"] is None                   # faylda balandlik yo'q -> to'qilmaydi


def test_all_null_normals_cell_is_unavailable(cdir):
    put_normals(cdir, cells={"41.3,69.2": {"m": {k: None for k in NORMAL_M}, "y": {}}})
    put_recent(cdir)
    w = ws.get_weather(41.3, 69.2, today=TODAY)
    assert w["normals"]["available"] is False and w["normals"]["reason"] == "no_data"
    # asosiy bo'lim - joriy yil: me'yor yo'q bo'lsa ham ob-havo mavjud (me'yor ixtiyoriy)
    assert w["recent"]["available"] is True and w["available"] is True and w["message"] is None


# ----------------------------------------------------------------------------
# Xatolar: "Ob-havo ma'lumotlari yuklanmadi", to'qima qiymat yo'q, bo'limlar mustaqil
# ----------------------------------------------------------------------------

def test_no_files_both_sections_unavailable(cdir):
    w = ws.get_weather(41.3, 69.2, today=TODAY)
    assert w["available"] is False and w["message"] == UNAVAILABLE
    for sec in ("recent", "normals"):
        assert w[sec]["available"] is False and w[sec]["reason"] == "no_data"
        assert w[sec]["message"] == UNAVAILABLE
        assert not any(k in w[sec] for k in ("metrics", "period"))
    assert "build_climatology.py" in w["normals"]["detail"]


def test_missing_recent_file_normals_still_returned(cdir):
    put_normals(cdir)
    w = ws.get_weather(41.3, 69.2, today=TODAY)
    assert w["available"] is False and w["message"] == UNAVAILABLE
    assert w["normals"]["available"] is True and w["normals"]["metrics"]["t_mean_c"] == 14.2
    assert w["recent"]["available"] is False


def test_missing_normals_file_recent_still_returned(cdir):
    put_recent(cdir)
    w = ws.get_weather(41.3, 69.2, today=TODAY)
    assert w["available"] is True and w["message"] is None            # me'yor ixtiyoriy
    assert w["recent"]["available"] is True and w["normals"]["available"] is False
    assert w["location"]["elevation_m"] is None


def test_stale_recent_file_is_not_shown_as_current_year(cdir):
    # joriy yil 2026, lekin recent_2026.json.gz ichida 2025 yil yozilgan (noto'g'ri nomlangan/eski fayl)
    write_gz(str(cdir / "recent_2026.json.gz"), recent_payload(year=2025))
    put_normals(cdir)
    w = ws.get_weather(41.3, 69.2, today=TODAY)
    assert w["recent"]["available"] is False and w["recent"]["reason"] == "no_data"


def test_new_year_without_new_file_is_unavailable_not_last_year(cdir):
    put_normals(cdir)
    put_recent(cdir, year=2026)
    w = ws.get_weather(41.3, 69.2, today=date(2027, 1, 10))        # recent_2027 fayli yo'q
    assert w["recent"]["available"] is False and w["normals"]["available"] is True


@pytest.mark.parametrize("payload,reason", [
    ({"version": 2, "kind": "normals", "period": {}, "cells": {}}, "bad_response"),      # versiya
    ({"version": 1, "kind": "recent", "period": {}, "cells": {}}, "bad_response"),       # kind mos emas
    ({"version": 1, "kind": "normals", "period": {}}, "bad_response"),                   # cells yo'q
    (["list"], "bad_response"),
])
def test_wrong_format_is_bad_response(cdir, payload, reason):
    write_gz(str(cdir / ws.NORMALS_FILENAME), payload)
    w = ws.get_weather(41.3, 69.2, today=TODAY)
    assert w["normals"]["available"] is False and w["normals"]["reason"] == reason


def test_corrupt_gzip_is_bad_response(cdir):
    with open(cdir / ws.NORMALS_FILENAME, "wb") as f:
        f.write(b"bu gzip emas")
    w = ws.get_weather(41.3, 69.2, today=TODAY)
    assert w["normals"]["available"] is False and w["normals"]["reason"] == "bad_response"
    assert w["message"] == UNAVAILABLE


def test_corrupt_json_inside_gzip_is_bad_response(cdir):
    with gzip.open(cdir / ws.NORMALS_FILENAME, "wt") as f:
        f.write("{buzilgan json")
    w = ws.get_weather(41.3, 69.2, today=TODAY)
    assert w["normals"]["reason"] == "bad_response"


# ----------------------------------------------------------------------------
# Kesh: fayl o'zgarsa qayta o'qiladi (recent har oy yangilanadi, server qayta ishga tushmaydi)
# ----------------------------------------------------------------------------

def test_file_change_is_picked_up_without_restart(cdir):
    put_normals(cdir)
    put_recent(cdir)
    assert ws.get_weather(41.3, 69.2, today=TODAY)["recent"]["period"]["end"] == "2026-09-30"
    new = recent_payload()
    new["period"]["end"] = "2026-10-31"
    new["days"] = 304
    path = str(cdir / ws.RECENT_FILENAME_FMT.format(year=2026))
    write_gz(path, new)
    os.utime(path, (os.stat(path).st_atime, os.stat(path).st_mtime + 5))
    w = ws.get_weather(41.3, 69.2, today=TODAY)
    assert w["recent"]["period"]["end"] == "2026-10-31" and w["recent"]["days"] == 304


def test_file_read_once_while_unchanged(cdir, monkeypatch):
    put_normals(cdir)
    put_recent(cdir)
    opened = []
    real_open = gzip.open

    def counting(path, *a, **k):
        opened.append(os.path.basename(str(path)))
        return real_open(path, *a, **k)

    monkeypatch.setattr(ws.gzip, "open", counting)
    for _ in range(3):
        ws.get_weather(41.3, 69.2, today=TODAY)
    assert sorted(opened) == ["normals_1991_2020.json.gz", "recent_2026.json.gz"]


def test_concurrent_requests_consistent(cdir):
    put_normals(cdir)
    put_recent(cdir)
    results = []
    ts = [threading.Thread(target=lambda: results.append(ws.get_weather(41.3, 69.2, today=TODAY))) for _ in range(8)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert len(results) == 8 and all(r["available"] for r in results)


def test_no_network_or_open_meteo_in_service():
    # Faqat Copernicus fayllari: weather_service tarmoqqa chiqmaydi va Open-Meteo ishlatmaydi
    src = open(os.path.join(os.path.dirname(ws.__file__), "weather_service.py"), encoding="utf-8").read().lower()
    for banned in ("import requests", "open-meteo", "archive-api", "urllib"):
        assert banned not in src, banned


# ----------------------------------------------------------------------------
# /api/weather
# ----------------------------------------------------------------------------

def test_endpoint_success(cdir):
    put_normals(cdir)
    put_recent(cdir)
    r = client.get("/api/weather?lat=41.2995&lon=69.2401")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "success" and body["weather"]["normals"]["metrics"]["gdd10"] == 3100.0


def test_endpoint_outside_uzbekistan_422_and_bounds_422(cdir):
    assert client.get("/api/weather?lat=38.0&lon=60.0").status_code == 422
    assert client.get("/api/weather?lat=30.0&lon=69.0").status_code == 422
    assert client.get("/api/weather?lat=41.0").status_code == 422


def test_endpoint_failure_is_200_with_message_and_soil_unaffected(cdir, monkeypatch):
    # fayllar umuman yo'q
    r = client.get("/api/weather?lat=41.2995&lon=69.2401")
    assert r.status_code == 200
    w = r.json()["weather"]
    assert w["available"] is False and w["message"] == UNAVAILABLE

    from tests.fake_isric import build_fake_isric_response
    soil_service.clear_soil_cache()
    monkeypatch.setattr(soil_service, "get_soilgrids_live", lambda lat, lon: build_fake_isric_response())
    assert client.get("/api/soil?lat=41.2995&lon=69.2401").status_code == 200
    soil_service.clear_soil_cache()


def test_endpoint_unexpected_error_is_500(monkeypatch):
    def bad(lat, lon):
        raise RuntimeError("kutilmagan")
    monkeypatch.setattr(ws, "get_weather", bad)
    assert client.get("/api/weather?lat=41.2995&lon=69.2401").status_code == 500


def test_monthly_series_passed_through_and_none_when_absent(cdir):
    mon = {"t": [float(i) for i in range(12)], "p": [10.0] * 12}
    put_normals(cdir, cells={"41.3,69.2": {"m": dict(NORMAL_M), "y": {}, "mon": mon}})
    put_recent(cdir)                                              # recent katagida "mon" yo'q
    w = ws.get_weather(41.3, 69.2, today=TODAY)
    assert w["normals"]["monthly"] == mon
    assert w["recent"]["monthly"] is None


# ----------------------------------------------------------------------------
# Mavsum yili (kuzatilgan): (Y-1)-oktyabr .. Y-sentyabr
# ----------------------------------------------------------------------------

def mon_cell(base_t, base_p, n):
    """n oylik qator: oy m uchun t = base_t + m, p = base_p + m (tekshirish oson bo'lishi uchun)."""
    return {"m": dict(RECENT_M),
            "mon": {"t": [base_t + m for m in range(1, n + 1)], "p": [base_p + m for m in range(1, n + 1)],
                    "e": [100.0 + m for m in range(1, n + 1)], "h": [float(m) for m in range(1, n + 1)]}}


def put_year(cdir, year, base_t, base_p, n):
    write_gz(str(cdir / f"recent_{year}.json.gz"),
             recent_payload(cells={"41.3,69.2": mon_cell(base_t, base_p, n)}, year=year))


def test_agro_year_combines_previous_autumn_and_current_year(cdir):
    put_year(cdir, 2026, 0.0, 1000.0, 9)       # 2026: yanvar-sentyabr
    put_year(cdir, 2025, 100.0, 2000.0, 12)    # 2025: butun yil
    a = ws.get_agro_year((41.3, 69.2), today=TODAY)
    assert a["available"] is True and a["window"] == {"start": "2025-10", "end": "2026-09"}
    assert a["missing_months"] == [] and a["previous_year_note"] is None
    # 1-9 oylar 2026 dan, 10-12 oylar 2025 dan
    assert a["monthly"]["t"][:9] == [float(m) for m in range(1, 10)]
    assert a["monthly"]["t"][9:] == [110.0, 111.0, 112.0]
    assert a["monthly"]["p"][:9] == [1000.0 + m for m in range(1, 10)]
    assert a["monthly"]["p"][9:] == [2010.0, 2011.0, 2012.0]
    assert a["monthly"]["e"][9] == 110.0 and a["monthly"]["h"][11] == 12.0
    assert a["frost_free_days"] == 215 and a["frost_free_ongoing"] is True


def test_agro_year_without_previous_file_leaves_autumn_months_none(cdir):
    put_year(cdir, 2026, 0.0, 1000.0, 9)
    a = ws.get_agro_year((41.3, 69.2), today=TODAY)
    assert a["monthly"]["t"][9:] == [None, None, None] and a["monthly"]["p"][9:] == [None, None, None]
    assert a["missing_months"] == ["2025-10", "2025-11", "2025-12"]
    assert a["previous_year_note"]                  # sababi aytiladi
    assert a["monthly"]["t"][:9] == [float(m) for m in range(1, 10)]


def test_agro_year_current_months_not_yet_built_are_none_not_filled(cdir):
    put_year(cdir, 2026, 0.0, 1000.0, 6)            # yanvar-iyun
    put_year(cdir, 2025, 100.0, 2000.0, 12)
    a = ws.get_agro_year((41.3, 69.2), today=TODAY)
    assert a["monthly"]["t"][6:9] == [None, None, None]
    assert a["missing_months"] == ["2026-07", "2026-08", "2026-09"]


def test_agro_year_previous_year_with_null_month_is_missing(cdir):
    put_year(cdir, 2026, 0.0, 1000.0, 9)
    c = mon_cell(100.0, 2000.0, 12)
    c["mon"]["t"][10] = None                        # 2025-noyabr harorati yo'q
    write_gz(str(cdir / "recent_2025.json.gz"), recent_payload(cells={"41.3,69.2": c}, year=2025))
    a = ws.get_agro_year((41.3, 69.2), today=TODAY)
    assert a["missing_months"] == ["2025-11"] and a["monthly"]["t"][10] is None
    assert a["monthly"]["p"][10] == 2011.0          # yog'in bor, haroratsiz oy baribir "yetishmaydi" hisoblanadi


def test_agro_year_requires_current_year_file_and_monthly_series(cdir):
    with pytest.raises(ws.WeatherUnavailable) as e:
        ws.get_agro_year((41.3, 69.2), today=TODAY)
    assert e.value.kind == "no_data"
    write_gz(str(cdir / "recent_2026.json.gz"), recent_payload())          # 'mon' yo'q (eski format)
    ws.clear_weather_cache()
    with pytest.raises(ws.WeatherUnavailable) as e:
        ws.get_agro_year((41.3, 69.2), today=TODAY)
    assert e.value.kind == "bad_response" and "qayta quring" in e.value.message


def test_agro_year_wrong_year_in_file_is_rejected(cdir):
    write_gz(str(cdir / "recent_2026.json.gz"),
             recent_payload(cells={"41.3,69.2": mon_cell(0.0, 1000.0, 9)}, year=2025))
    with pytest.raises(ws.WeatherUnavailable) as e:
        ws.get_agro_year((41.3, 69.2), today=TODAY)
    assert e.value.kind == "no_data"


def test_agro_year_previous_wrong_year_file_is_ignored_with_note(cdir):
    put_year(cdir, 2026, 0.0, 1000.0, 9)
    write_gz(str(cdir / "recent_2025.json.gz"),
             recent_payload(cells={"41.3,69.2": mon_cell(100.0, 2000.0, 12)}, year=2024))
    a = ws.get_agro_year((41.3, 69.2), today=TODAY)
    assert a["monthly"]["t"][9:] == [None, None, None] and a["previous_year_note"]
