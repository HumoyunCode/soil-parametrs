"""
Regression tests for backend tasks R1 - R7, A2, A3, A5.
Written FIRST to prove failure on current code and verify fixes.
Network is mocked via requests.get monkeypatch; real ISRIC API is never called.
"""

import time
import pytest
import requests
from fastapi.testclient import TestClient

import main
import soil_service
import ekin_tavsiya
from tests.fake_isric import build_fake_isric_response, DEFAULT_MEANS, DEPTHS


client = TestClient(main.app)


@pytest.fixture(autouse=True)
def clean_cache():
    soil_service.clear_soil_cache()
    yield
    soil_service.clear_soil_cache()


# -----------------------------------------------------------------------------
# R2 & R3: Timeout -> 503, called once, not cached
# -----------------------------------------------------------------------------

def test_r2_r3_timeout_503_not_cached_called_once(monkeypatch):
    """
    R2/R3/R7:
    requests.get ReadTimeout -> 503 with Uzbek detail,
    called ONCE (no retry on read timeout),
    result is NOT cached.
    """
    calls = 0

    def mock_get(url, *args, **kwargs):
        nonlocal calls
        calls += 1
        raise requests.exceptions.ReadTimeout("Read timed out")

    monkeypatch.setattr(requests, "get", mock_get)

    res1 = client.get("/api/soil?lat=41.2995&lon=69.2401")
    assert res1.status_code == 503
    assert res1.json()["detail"] == "ISRIC SoilGrids serveri bilan bog'lanishda kechikish bor. Iltimos, 1-2 daqiqadan keyin qayta urinib ko'ring."
    assert calls == 1

    # Call again: must NOT be cached, so requests.get called again
    res2 = client.get("/api/soil?lat=41.2995&lon=69.2401")
    assert res2.status_code == 503
    assert calls == 2


# -----------------------------------------------------------------------------
# R2 & R3: Rate Limit -> 429, called once
# -----------------------------------------------------------------------------

def test_r2_r3_rate_limit_429_called_once(monkeypatch):
    """
    R2/R3/R7:
    HTTP 429 -> 429 with Uzbek detail, called ONCE (no retry on 429).
    """
    calls = 0

    class Mock429Response:
        status_code = 429
        text = "Too Many Requests"
        def json(self):
            return {"error": "Rate limit exceeded"}

    def mock_get(url, *args, **kwargs):
        nonlocal calls
        calls += 1
        return Mock429Response()

    monkeypatch.setattr(requests, "get", mock_get)

    res = client.get("/api/soil?lat=41.2995&lon=69.2401")
    assert res.status_code == 429
    assert res.json()["detail"] == "ISRIC so'rovlar limitiga yetildi. Bir daqiqadan keyin qayta urinib ko'ring."
    assert calls == 1


# -----------------------------------------------------------------------------
# R2 & R3: HTTP 503 / 5xx -> retried once, then 503
# -----------------------------------------------------------------------------

def test_r2_r3_server_error_503_retried_twice_then_503(monkeypatch):
    """
    R2/R3/R7:
    HTTP 503 twice -> 503 returned, requests.get called TWICE (1 retry on 5xx).
    """
    calls = 0

    class Mock503Response:
        status_code = 503
        text = "Service Unavailable"
        def json(self):
            return {"error": "Service Unavailable"}

    def mock_get(url, *args, **kwargs):
        nonlocal calls
        calls += 1
        return Mock503Response()

    monkeypatch.setattr(requests, "get", mock_get)
    monkeypatch.setattr(time, "sleep", lambda s: None)

    res = client.get("/api/soil?lat=41.2995&lon=69.2401")
    assert res.status_code == 503
    assert res.json()["detail"] == "ISRIC SoilGrids serveri vaqtincha ishlamayapti. 1-2 daqiqadan keyin qayta urinib ko'ring."
    assert calls == 2


# -----------------------------------------------------------------------------
# R2: Connection error -> retried, second attempt succeeds
# -----------------------------------------------------------------------------

def test_r2_connection_error_retried_then_success(monkeypatch):
    """
    R2/R7:
    Connection error on call 1, success on call 2 -> 200 returned, calls == 2.
    """
    calls = 0

    class MockSuccessResponse:
        status_code = 200
        def json(self):
            return build_fake_isric_response()

    def mock_get(url, *args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 1:
            raise requests.exceptions.ConnectionError("Connection refused")
        return MockSuccessResponse()

    monkeypatch.setattr(requests, "get", mock_get)
    monkeypatch.setattr(time, "sleep", lambda s: None)

    res = client.get("/api/soil?lat=41.2995&lon=69.2401")
    assert res.status_code == 200
    assert calls == 2
    assert res.json()["data"]["source"] == "isric_live"


# -----------------------------------------------------------------------------
# R4: All mean null -> 404
# -----------------------------------------------------------------------------

def test_r4_all_mean_null_returns_404(monkeypatch):
    """
    R4/R7:
    Response where every mean is null (water, urban, rock) -> 404 with Uzbek detail.
    """
    all_nulls = {prop: DEPTHS for prop in DEFAULT_MEANS}
    fake_empty = build_fake_isric_response(null_values=all_nulls)

    class MockResponse:
        status_code = 200
        def json(self):
            return fake_empty

    monkeypatch.setattr(requests, "get", lambda *a, **kw: MockResponse())

    res = client.get("/api/soil?lat=41.2995&lon=69.2401")
    assert res.status_code == 404
    assert res.json()["detail"] == "Bu nuqtada SoilGrids tuproq ma'lumoti yo'q (suv, shahar yoki toshloq yer bo'lishi mumkin). Boshqa nuqta tanlang."


# -----------------------------------------------------------------------------
# R4 & A3: Partially null response -> 200 with None for missing values
# -----------------------------------------------------------------------------

def test_r4_a3_partially_null_response_returns_200_with_nones(monkeypatch):
    """
    R4/A3/R7:
    ISRIC soc null at 0-5cm:
    - returns 200
    - humus is None, grade="Ma'lumot yo'q", status="unknown", advice=""
    - weighted_profile is {} (since 0-30cm calculation failed)
    - recommendation_errors has "0-30cm"
    - recommended_crops contains "Hisoblanmadi:"
    """
    fake_partial = build_fake_isric_response(null_values={"soc": ["0-5cm"]})

    class MockResponse:
        status_code = 200
        def json(self):
            return fake_partial

    monkeypatch.setattr(requests, "get", lambda *a, **kw: MockResponse())

    res = client.get("/api/soil?lat=41.2995&lon=69.2401")
    assert res.status_code == 200
    data = res.json()["data"]
    assessment = data["assessment"]

    assert assessment["humus"]["value"] is None
    assert assessment["humus"]["grade"] == "Ma'lumot yo'q"
    assert assessment["humus"]["status"] == "unknown"
    assert assessment["humus"]["advice"] == ""

    assert assessment["weighted_profile"] == {}
    assert "0-30cm" in assessment["recommendation_errors"]
    assert "Hisoblanmadi:" in assessment["recommended_crops"]


# -----------------------------------------------------------------------------
# A2: Error isolation: ISRIC phh2o null at 60-100cm
# -----------------------------------------------------------------------------

def test_a2_phh2o_null_at_60_100cm_error_isolation(monkeypatch):
    """
    A2/R7:
    ISRIC phh2o null at 60-100cm ->
    - 0-30cm and other depths still computed
    - recommendation_errors has only "60-100cm"
    - crop_warnings retains real salinity warning (from 0-5cm pH 8.3)
    - no hardcoded crop texts
    """
    fake_data = build_fake_isric_response(
        null_values={"phh2o": ["60-100cm"]},
        overrides={"phh2o": {"0-5cm": 83}}  # 8.3 pH
    )

    class MockResponse:
        status_code = 200
        def json(self):
            return fake_data

    monkeypatch.setattr(requests, "get", lambda *a, **kw: MockResponse())

    res = client.get("/api/soil?lat=41.2995&lon=69.2401")
    assert res.status_code == 200
    assessment = res.json()["data"]["assessment"]

    recs = assessment["recommendations_by_depth"]
    assert "0-30cm" in recs
    assert "0-5cm" in recs
    assert "5-15cm" in recs
    assert "15-30cm" in recs
    assert "30-60cm" in recs
    assert "60-100cm" not in recs

    assert set(assessment["recommendation_errors"].keys()) == {"60-100cm"}
    assert len(assessment["crop_warnings"]) > 0
    assert any("pH > 8.2" in w or "Sho'rlanish" in w for w in assessment["crop_warnings"])
    assert not any("Hisoblashda xatolik" in w for w in assessment["crop_warnings"])

    # No hard-coded fallback text
    assert "Meva-sabzavot, poliz ekinlari" not in assessment["recommended_crops"]
    assert "G'alla (bug'doy, arpa)" not in assessment["recommended_crops"]


# -----------------------------------------------------------------------------
# A3: Empty layers produces None and unknown status
# -----------------------------------------------------------------------------

def test_a3_all_missing_values_none_and_no_defaults():
    """
    A3: Empty parsed_layers produces None for ph, humus, nitrogen, texture.
    """
    assessment = soil_service.interpret_soil_parameters({})
    assert assessment["ph"]["value"] is None
    assert assessment["ph"]["grade"] == "Ma'lumot yo'q"
    assert assessment["ph"]["status"] == "unknown"
    assert assessment["ph"]["advice"] == ""

    assert assessment["humus"]["value"] is None
    assert assessment["humus"]["grade"] == "Ma'lumot yo'q"
    assert assessment["humus"]["status"] == "unknown"
    assert assessment["humus"]["advice"] == ""

    assert assessment["nitrogen"]["value"] is None
    assert assessment["nitrogen"]["status"] == "unknown"

    assert assessment["texture"] is None
    assert assessment["weighted_profile"] == {}


# -----------------------------------------------------------------------------
# R5: Cache TTL 3600, shallow copy with caller coordinates
# -----------------------------------------------------------------------------

def test_r5_cache_success_ttl_3600_and_shallow_copy(monkeypatch):
    """
    R5/R7:
    - Successful requests cached for CACHE_TTL_SECONDS = 3600.
    - Within TTL, requests.get is NOT called.
    - After TTL, requests.get IS called.
    - Shallow copy has caller's own coordinates.
    """
    calls = 0

    class MockResponse:
        status_code = 200
        def json(self):
            return build_fake_isric_response()

    def mock_get(url, *args, **kwargs):
        nonlocal calls
        calls += 1
        return MockResponse()

    monkeypatch.setattr(requests, "get", mock_get)

    current_time = 1000.0
    monkeypatch.setattr(time, "time", lambda: current_time)

    # Call 1
    p1 = soil_service.get_cached_soil_profile(41.29951, 69.24011)
    assert calls == 1
    assert p1["coordinates"]["lat"] == 41.29951
    assert p1["coordinates"]["lon"] == 69.24011

    # Call 2 within TTL (3600s), slightly different unrounded coords (same 4 decimal places)
    current_time = 2000.0
    p2 = soil_service.get_cached_soil_profile(41.29954, 69.24014)
    assert calls == 1  # CACHED!
    assert p2["coordinates"]["lat"] == 41.29954
    assert p2["coordinates"]["lon"] == 69.24014
    # Modifying p2 coordinates must not mutate p1
    assert p1["coordinates"]["lat"] == 41.29951

    # Call 3 after TTL (3600s + 1s)
    current_time = 4601.0
    p3 = soil_service.get_cached_soil_profile(41.2995, 69.2401)
    assert calls == 2  # RE-FETCHED!


def test_r5_cache_capacity_cap_at_1000(monkeypatch):
    """
    R5: Cache cap at 1000 entries.
    """
    class MockResponse:
        status_code = 200
        def json(self):
            return build_fake_isric_response()

    monkeypatch.setattr(requests, "get", lambda *a, **kw: MockResponse())

    for i in range(1005):
        lat = 39.0 + (i // 100) * 0.1
        lon = 64.0 + (i % 100) * 0.05
        soil_service.get_cached_soil_profile(lat, lon)

    assert len(soil_service._SOIL_PROFILE_CACHE) <= 1000


# -----------------------------------------------------------------------------
# R7: CSV export source column equals "isric_live"
# -----------------------------------------------------------------------------

def test_r7_csv_source_isric_live(monkeypatch):
    """
    R6/R7: CSV export contains "source" column with value "isric_live".
    """
    class MockResponse:
        status_code = 200
        def json(self):
            return build_fake_isric_response()

    monkeypatch.setattr(requests, "get", lambda *a, **kw: MockResponse())

    res = client.get("/api/export/csv?lat=41.2995&lon=69.2401")
    assert res.status_code == 200
    csv_text = res.text
    import csv
    import io
    reader = csv.reader(io.StringIO(csv_text))
    rows = list(reader)
    header = rows[0]
    assert "source" in header
    source_idx = header.index("source")
    for row in rows[1:]:
        assert row[source_idx] == "isric_live"


# -----------------------------------------------------------------------------
# A5: GeoJSON polygon boundaries and 14 regions
# -----------------------------------------------------------------------------

def test_a5_polygon_boundaries_and_14_regions():
    """
    A5:
    14 region centers inside the polygon.
    Termiz inside.
    (43, 68) and (38, 60) outside.
    """
    for reg in soil_service.UZBEKISTAN_REGIONS:
        assert main.is_inside_uzbekistan(reg["lon"], reg["lat"]), f"{reg['name']} ichida bo'lishi shart"

    # Termiz
    assert main.is_inside_uzbekistan(67.2970, 37.2700), "Termiz O'zbekiston ichida bo'lishi shart"

    # Outside points
    assert not main.is_inside_uzbekistan(68.0, 43.0), "(43, 68) tashqarida bo'lishi shart"
    assert not main.is_inside_uzbekistan(60.0, 38.0), "(38, 60) tashqarida bo'lishi shart"


def test_a5_geojson_load_failure_raises_runtime_error(monkeypatch):
    """
    A5: If geojson cannot be loaded, raise RuntimeError with clear message (no fail-open return True).
    """
    monkeypatch.setattr(main, "STATIC_DIR", "/non_existent_path_xyz")
    with pytest.raises(RuntimeError):
        main._load_uzbekistan_polygon()


# ---- UZBEKISTAN_REGIONS: nuqtalar dalaga ko'chirilgan (SoilGrids shaharda ma'lumot bermaydi)
_YANGI_NUQTALAR = {
    "Toshkent shahri": (41.2485, 69.1723),
    "Toshkent viloyati (Chirchiq)": (41.5410, 69.5822),
    "Samarqand viloyati": (39.7263, 66.9597),
    "Andijon viloyati": (40.8331, 72.4115),
    "Farg'ona viloyati": (40.4563, 71.7843),
    "Namangan viloyati": (41.0703, 71.6725),
    "Jizzax viloyati (Mirzacho'l)": (40.1879, 67.8422),
    "Sirdaryo viloyati (Guliston)": (40.5618, 68.7842),
}
_DALA_NUQTALARI = {
    "Buxoro viloyati": (39.7702, 64.4665),
    "Qashqadaryo viloyati (Qarshi)": (38.8409, 65.7211),
    "Surxondaryo viloyati (Termiz)": (37.2700, 67.2970),
    "Navoiy viloyati": (40.0993, 65.4117),
    "Xorazm viloyati (Urganch)": (41.5638, 60.6724),
    "Qoraqalpog'iston (Nukus)": (42.4137, 59.5428),
}


def test_regions_hammasi_yangi_koordinatada():
    regs = {r["name"]: (r["lat"], r["lon"]) for r in soil_service.UZBEKISTAN_REGIONS}
    assert len(soil_service.UZBEKISTAN_REGIONS) == 14
    assert len(regs) == 14
    for name, ll in {**_YANGI_NUQTALAR, **_DALA_NUQTALARI}.items():
        assert regs[name] == ll, name


def test_regions_hammasi_o_zbekiston_ichida():
    for r in soil_service.UZBEKISTAN_REGIONS:
        assert main.is_inside_uzbekistan(r["lon"], r["lat"]), r["name"]
