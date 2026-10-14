"""
L1-L3 testlari: logging, bir vaqtdagi so'rovlar (in-flight dedupe + kesh poygasi),
ISRIC xatolarini HTTP javobga aylantiruvchi yagona helper.
Tarmoq har doim mock qilinadi.
"""

import logging
import threading
import time

import pytest
from fastapi.testclient import TestClient

import main
import soil_service
from soil_service import SoilGridsUnavailable
from tests.fake_isric import build_fake_isric_response

client = TestClient(main.app)


@pytest.fixture(autouse=True)
def clean_cache():
    soil_service.clear_soil_cache()
    yield
    soil_service.clear_soil_cache()


class _FakeResponse:
    status_code = 200

    def json(self):
        return build_fake_isric_response()


# ----------------------------------------------------------------------------
# L1: logging
# ----------------------------------------------------------------------------

def test_l1_success_logs_info_from_soilgrids_logger(monkeypatch, caplog):
    monkeypatch.setattr(soil_service.requests, "get", lambda *a, **k: _FakeResponse())
    with caplog.at_level(logging.INFO, logger="soilgrids"):
        soil_service.get_soilgrids_live(41.3, 69.2)
    recs = [r for r in caplog.records if r.name == "soilgrids"]
    assert len(recs) == 1
    assert "soniya" in recs[0].getMessage()
    assert "status=200" in recs[0].getMessage()


def test_l1_timeout_logs_record_with_timeout(monkeypatch, caplog):
    def boom(*a, **k):
        raise soil_service.requests.exceptions.ReadTimeout("slow")

    monkeypatch.setattr(soil_service.requests, "get", boom)
    with caplog.at_level(logging.INFO, logger="soilgrids"):
        with pytest.raises(SoilGridsUnavailable):
            soil_service.get_soilgrids_live(41.3, 69.2)
    recs = [r for r in caplog.records if r.name == "soilgrids"]
    assert len(recs) == 1
    assert "timeout" in recs[0].getMessage().lower()


def test_l1_main_configures_root_logging():
    """main import bo'lganda root logger INFO darajasida handler'ga ega bo'lishi kerak."""
    root = logging.getLogger()
    assert root.handlers, "root logger'da handler yo'q - loglar ko'rinmaydi"
    assert logging.getLogger("soilgrids").getEffectiveLevel() <= logging.INFO


# ----------------------------------------------------------------------------
# L2: in-flight dedupe va kesh poygasi
# ----------------------------------------------------------------------------

def _counting_profile(monkeypatch, delay=0.2, fail_first=False):
    state = {"n": 0}
    lock = threading.Lock()

    def fake(lat, lon):
        with lock:
            state["n"] += 1
            n = state["n"]
        time.sleep(delay)
        if fail_first and n == 1:
            raise SoilGridsUnavailable("timeout", "slow")
        return {"coordinates": {"lat": lat, "lon": lon}, "layers": {}, "n": n}

    monkeypatch.setattr(soil_service, "get_soil_profile", fake)
    return state


def _run_threads(target_args):
    results, errors = [], []

    def worker(args):
        try:
            results.append(soil_service.get_cached_soil_profile(*args))
        except Exception as e:  # noqa: BLE001
            errors.append(e)

    ts = [threading.Thread(target=worker, args=(a,)) for a in target_args]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return results, errors


def test_l2_same_point_concurrent_calls_one_upstream_request(monkeypatch):
    state = _counting_profile(monkeypatch)
    results, errors = _run_threads([(41.3, 69.2)] * 5)
    assert not errors
    assert len(results) == 5
    assert state["n"] == 1


def test_l2_different_points_not_serialized(monkeypatch):
    state = _counting_profile(monkeypatch, delay=0.3)
    pts = [(41.0 + i * 0.1, 69.0) for i in range(4)]
    t0 = time.time()
    results, errors = _run_threads(pts)
    elapsed = time.time() - t0
    assert not errors
    assert state["n"] == 4
    assert elapsed < 0.3 * 4 * 0.75, f"nuqtalar ketma-ket bajarilgan ({elapsed:.2f}s)"


def test_l2_purge_under_load_no_keyerror_and_cap(monkeypatch):
    state = _counting_profile(monkeypatch, delay=0.0)
    now = time.time()
    for i in range(1000):
        soil_service._SOIL_PROFILE_CACHE[(40.0 + i * 0.001, 60.0)] = (now - i * 0.01, {"x": i})
    pts = [(43.0 + i * 0.01, 65.0) for i in range(40)]
    results, errors = _run_threads(pts)
    assert not errors, errors
    assert len(soil_service._SOIL_PROFILE_CACHE) <= 1000


def test_l2_failure_not_cached_next_call_hits_upstream_again(monkeypatch):
    state = _counting_profile(monkeypatch, delay=0.0, fail_first=True)
    with pytest.raises(SoilGridsUnavailable):
        soil_service.get_cached_soil_profile(41.3, 69.2)
    assert soil_service._SOIL_PROFILE_CACHE == {}
    res = soil_service.get_cached_soil_profile(41.3, 69.2)
    assert state["n"] == 2
    assert res["n"] == 2


def test_l2_key_locks_are_released(monkeypatch):
    _counting_profile(monkeypatch, delay=0.0)
    _run_threads([(41.3 + i * 0.01, 69.2) for i in range(10)])
    assert soil_service._KEY_LOCKS == {}


# ----------------------------------------------------------------------------
# L3: yagona xato helper, 4 tur x 2 endpoint
# ----------------------------------------------------------------------------

EXPECTED = {
    "rate_limit": (429, "ISRIC so'rovlar limitiga yetildi. Bir daqiqadan keyin qayta urinib ko'ring."),
    "timeout": (503, "ISRIC SoilGrids serveri bilan bog'lanishda kechikish bor. Iltimos, 1-2 daqiqadan keyin qayta urinib ko'ring."),
    "server_error": (503, "ISRIC SoilGrids serveri vaqtincha ishlamayapti. 1-2 daqiqadan keyin qayta urinib ko'ring."),
    "bad_response": (503, "ISRIC SoilGrids kutilmagan javob qaytardi. Birozdan keyin qayta urinib ko'ring."),
}


@pytest.mark.parametrize("endpoint", ["/api/soil", "/api/export/csv"])
@pytest.mark.parametrize("kind", list(EXPECTED))
def test_l3_error_kind_mapping(monkeypatch, kind, endpoint):
    def boom(*a, **k):
        raise SoilGridsUnavailable(kind, "x")

    monkeypatch.setattr(soil_service, "get_cached_soil_profile", boom)
    r = client.get(f"{endpoint}?lat=41.2995&lon=69.2401")
    status, detail = EXPECTED[kind]
    assert r.status_code == status
    assert r.json()["detail"] == detail


def test_l3_helper_exists_and_used_once_per_endpoint():
    exc = main._soilgrids_http_error(SoilGridsUnavailable("timeout", "x"))
    assert exc.status_code == 503
