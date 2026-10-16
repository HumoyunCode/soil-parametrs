"""Sho'rlanish (HWSD) moduli va API integratsiyasi. Tarmoq yo'q (soxta ISRIC)."""
import pytest
from fastapi.testclient import TestClient

import main
import shorlanish
import soil_service
from tests.fake_isric import build_fake_isric_response


@pytest.fixture(autouse=True)
def _fresh():
    shorlanish._reset()
    yield
    shorlanish._reset()


def test_own_cell_smu_27906():
    r = shorlanish.get_salinity(40.41103, 71.54507)
    assert r["smu_id"] == 27906
    assert r["ec_0_30"] == pytest.approx(2.48, abs=0.05)
    assert r["esp_0_30"] == pytest.approx(6.1, abs=0.05)
    assert r["saline_share_pct"] == pytest.approx(10, abs=0.05)
    assert r["masofa_km"] == 0.0 and r["izoh"] == ""
    assert "HWSD" in r["manba"]


def test_own_cell_smu_27907():
    r = shorlanish.get_salinity(40.34091, 71.24877)
    assert r["smu_id"] == 27907
    assert r["ec_0_30"] == pytest.approx(1.0, abs=0.05)
    assert r["esp_0_30"] == pytest.approx(2.2, abs=0.05)


def test_tashkent_nearest_valid_cell():
    r = shorlanish.get_salinity(41.2995, 69.2401)
    assert r["smu_id"] == 27890
    assert 0 < r["masofa_km"] <= 1
    assert r["ec_0_30"] == pytest.approx(1.0, abs=0.05)
    assert "km" in r["izoh"]


def test_outside_area_is_none():
    assert shorlanish.get_salinity(47.0, 60.0) is None


def test_missing_files_none_and_no_repeat(monkeypatch, tmp_path):
    monkeypatch.setattr(shorlanish, "DATA_DIR", str(tmp_path / "yo'q"))
    assert shorlanish.get_salinity(40.41103, 71.54507) is None
    calls = []
    monkeypatch.setattr(shorlanish, "_load", lambda: calls.append(1))
    assert shorlanish.get_salinity(40.41103, 71.54507) is None
    assert shorlanish.get_salinity(40.41103, 71.54507) is None
    assert len(calls) == 0  # allaqachon urinilgan, qayta yuklanmaydi


def test_corrupt_csv_none(monkeypatch, tmp_path):
    import shutil, os
    for f in (shorlanish.RASTER_FILE, shorlanish.META_FILE):
        shutil.copy(os.path.join(shorlanish.DATA_DIR, f), tmp_path / f)
    (tmp_path / shorlanish.TABLE_FILE).write_text("smu_id,ec_0_30\nabc,x\n", encoding="utf-8")
    monkeypatch.setattr(shorlanish, "DATA_DIR", str(tmp_path))
    assert shorlanish.get_salinity(40.41103, 71.54507) is None


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(soil_service, "get_soilgrids_live", lambda lat, lon: build_fake_isric_response())
    return TestClient(main.app)


def test_api_soil_has_salinity(client):
    d = client.get("/api/soil", params={"lat": 40.41103, "lon": 71.54507}).json()["data"]
    assert d["salinity"]["available"] is True
    assert d["salinity"]["smu_id"] == 27906
    # kesh orqali ikkinchi so'rov ham to'g'ri
    d2 = client.get("/api/soil", params={"lat": 40.41103, "lon": 71.54507}).json()["data"]
    assert d2["salinity"]["ec_0_30"] == d["salinity"]["ec_0_30"]


def test_api_salinity_unavailable(client, monkeypatch):
    monkeypatch.setattr(shorlanish, "get_salinity", lambda lat, lon: None)
    d = client.get("/api/soil", params={"lat": 40.41103, "lon": 71.54507}).json()["data"]
    assert d["salinity"] == {"available": False, "message": "Sho'rlanish ma'lumoti yo'q"}


def test_api_recommend_has_salinity(client):
    j = client.get("/api/recommend", params={"lat": 40.41103, "lon": 71.54507}).json()
    assert j["salinity"]["available"] is True


def test_csv_export_columns(client, monkeypatch):
    t = client.get("/api/export/csv", params={"lat": 40.41103, "lon": 71.54507}).content.decode("utf-8-sig")
    lines = t.strip().splitlines()
    assert lines[0].endswith("ec_0_30_dS_m,esp_0_30_pct")
    assert lines[1].split(",")[-2:] == ["2.481", "6.148"]
    soil_service.clear_soil_cache()
    monkeypatch.setattr(shorlanish, "get_salinity", lambda lat, lon: None)
    t = client.get("/api/export/csv", params={"lat": 40.41103, "lon": 71.54507}).content.decode("utf-8-sig")
    assert t.strip().splitlines()[1].split(",")[-2:] == ["", ""]


def _sintetik(grid, table):
    import numpy as np
    shorlanish._STATE["data"] = {"uly": 41.0, "ulx": 69.0, "dy": 0.01, "dx": 0.01,
                                 "grid": np.array(grid, dtype="uint16"), "table": table}
    shorlanish._STATE["loaded"] = True


def test_radiusda_hammasi_nodata_none():
    import numpy as np
    _sintetik(np.full((40, 40), 65535), {})
    assert shorlanish.get_salinity(40.8, 69.2) is None


def test_radiusda_ec_bosh_none():
    import numpy as np
    _sintetik(np.full((40, 40), 7), {7: {"ec": None, "esp": 1.0, "share": 0.0}})
    assert shorlanish.get_salinity(40.8, 69.2) is None


@pytest.mark.parametrize("lat,lon", [(float("nan"), float("nan")), (float("inf"), 69.2), (40.8, float("-inf"))])
def test_nan_inf_none(lat, lon):
    import numpy as np
    _sintetik(np.full((40, 40), 7), {7: {"ec": 2.0, "esp": 1.0, "share": 0.0}})
    assert shorlanish.get_salinity(lat, lon) is None
