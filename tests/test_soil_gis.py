"""
Pytest Test Suite: Tuproq Parametrlari GIS Veb-Ilovasi
Barcha 12 band bo'yicha oddiy, chegaraviy va xato holatlari testlari

Eslatma: app.js ga oid band 6, 7, 10 va 12-UI testlari manba matnini qidirar edi (grep).
Ular tests/js/run_app_tests.js dagi xulq testlariga almashtirildi (tests/test_frontend_node.py ishga tushiradi).
"""

import asyncio
import csv
import inspect
import io
import time
import pytest
from fastapi.testclient import TestClient

import main
import soil_service
import ekin_tavsiya


from tests.fake_isric import build_fake_isric_response

@pytest.fixture(autouse=True)
def setup_teardown(monkeypatch):
    soil_service.clear_soil_cache()
    monkeypatch.setattr(soil_service, "get_soilgrids_live", lambda lat, lon: build_fake_isric_response())
    yield
    soil_service.clear_soil_cache()


client = TestClient(main.app)

# =============================================================================
# Band 1: CSV source ustuni
# =============================================================================

def test_band1_csv_source_column_oddiy():
    """Oddiy: CSV eksportida 'source' ustuni mavjud va qiymati 'isric_live'."""
    res = client.get("/api/export/csv?lat=41.2995&lon=69.2401")
    assert res.status_code == 200
    reader = csv.reader(io.StringIO(res.text))
    rows = list(reader)
    header = rows[0]
    assert "source" in header
    source_idx = header.index("source")
    for row in rows[1:]:
        assert row[source_idx] == "isric_live"


# =============================================================================
# Band 2: main.py: get_soil_data va export_csv "def" bo'lishi (bloklovchi sync)
# =============================================================================

def test_band2_sync_def_oddiy():
    """Oddiy: get_soil_data va export_csv async emas, oddiy def sifatida e'lon qilingan."""
    assert not inspect.iscoroutinefunction(main.get_soil_data)
    assert not inspect.iscoroutinefunction(main.export_csv)


def test_band2_callable_sync_chegaraviy():
    """Chegaraviy: get_soil_data to'g'ridan-to'g'ri sinxron chaqirilganda korutina qaytarmaydi."""
    result = main.get_soil_data(lat=41.2995, lon=69.2401)
    assert isinstance(result, dict)
    assert not inspect.isawaitable(result)
    assert result["status"] == "success"


def test_band2_asyncio_iscoroutinefunction_xato():
    """Xato tekshiruvi: async def emasligi tasdiqlanadi."""
    assert inspect.isfunction(main.get_soil_data)
    assert inspect.isfunction(main.export_csv)
    assert not asyncio.iscoroutinefunction(main.get_soil_data)
    assert not asyncio.iscoroutinefunction(main.export_csv)


# =============================================================================
# Band 3: main.py: lat/lon Query(ge=37, le=46) / Query(ge=55, le=74), ray-casting
# =============================================================================

def test_band3_polygon_inside_oddiy():
    """Oddiy: O'zbekiston ichidagi koordinata 200 muvaffaqiyatli qaytaradi."""
    res = client.get("/api/soil?lat=41.2995&lon=69.2401")
    assert res.status_code == 200
    assert res.json()["status"] == "success"


def test_band3_bbox_ichida_lekin_poligondan_tashqarida_chegaraviy():
    """Chegaraviy: BBox ichida, lekin O'zbekiston GeoJSON chegarasidan tashqarida bo'lsa 422."""
    # lat=38.0, lon=60.0 (Turkmaniston cho'li - 37<=lat<=46 va 55<=lon<=74 ichida)
    res = client.get("/api/soil?lat=38.0&lon=60.0")
    assert res.status_code == 422
    assert "tashqarida" in res.json()["detail"].lower()


def test_band3_bbox_tashqarisida_xato():
    """Xato: Query ge/le cheklovidan tashqaridagi koordinatalar 422 qaytaradi."""
    res_lat_low = client.get("/api/soil?lat=30.0&lon=69.0")
    assert res_lat_low.status_code == 422

    res_lat_high = client.get("/api/soil?lat=50.0&lon=69.0")
    assert res_lat_high.status_code == 422

    res_lon_low = client.get("/api/soil?lat=41.0&lon=50.0")
    assert res_lon_low.status_code == 422

    res_lon_high = client.get("/api/soil?lat=41.0&lon=80.0")
    assert res_lon_high.status_code == 422


# =============================================================================
# Band 4: soil_service.classify_texture va ekin_tavsiya.usda_sinf bir xil natija
# =============================================================================

def test_band4_classify_texture_oddiy():
    """Oddiy: classify_texture ekin_tavsiya.usda_sinf bilan bir xil USDA sinf qaytaradi."""
    res = soil_service.classify_texture(clay=20.0, sand=40.0, silt=40.0)
    expected_usda = ekin_tavsiya.usda_sinf(qum=40.0, chang=40.0, gil=20.0)
    assert res["usda"].lower() == expected_usda.lower()
    assert res["uz"] == "O'rta qumoq"
    assert "category" in res


def test_band4_butun_usda_sinflari_chegaraviy():
    """Chegaraviy: Har xil tekstura sinflari bo'yicha ikkala funksiya 100% mos keladi."""
    sinov_nuqtalar = [
        (60.0, 20.0, 20.0),  # clay
        (5.0, 90.0, 5.0),    # sand
        (10.0, 10.0, 80.0),  # silt
        (15.0, 20.0, 65.0),  # silt loam
        (30.0, 50.0, 20.0),  # sandy clay loam
        (35.0, 35.0, 30.0),  # clay loam
        (10.0, 65.0, 25.0),  # sandy loam
    ]
    for c, s, si in sinov_nuqtalar:
        service_res = soil_service.classify_texture(clay=c, sand=s, silt=si)
        expected = ekin_tavsiya.usda_sinf(qum=s, chang=si, gil=c)
        assert service_res["usda"].lower() == expected.lower()


def test_band4_nol_yigindi_xato():
    """Xato/G'ayritabiiy: 0, 0, 0 qiymatlar berilganda xatosiz fallback beradi."""
    res = soil_service.classify_texture(clay=0.0, sand=0.0, silt=0.0)
    assert "usda" in res
    assert "uz" in res




# =============================================================================
# Band 8: ekin_tavsiya.profil_qatlamdan: jim to'ldirmaslik, ValueError berish
# =============================================================================

def test_band8_profil_qatlamdan_togri_malumot_oddiy():
    """Oddiy: To'liq qatlam ma'lumoti bilan profil yaratiladi."""
    qatlam = {"phh2o": 7.5, "gumus": 1.2, "clay": 20.0, "sand": 40.0, "silt": 40.0}
    prof = ekin_tavsiya.profil_qatlamdan(qatlam, "0-5cm")
    assert prof.ph == 7.5
    assert prof.gumus == 1.2
    assert prof.usda == "loam"


def test_band8_profil_qatlamdan_soc_dan_hisoblash_chegaraviy():
    """Chegaraviy: gumus yo'q, lekin soc bor bo'lsa hisoblaydi va ogohlantirishga yozadi."""
    qatlam = {"phh2o": 7.5, "soc": 10.0, "clay": 20.0, "sand": 40.0, "silt": 40.0}
    prof = ekin_tavsiya.profil_qatlamdan(qatlam, "0-5cm")
    assert prof.gumus == pytest.approx(1.724, 0.01)
    assert any("soc dan hisoblandi" in o for o in prof.ogohlantirishlar)


def test_band8_profil_qatlamdan_yetishmovchilik_xato():
    """Xato: pH yoki loy/qum/chang yoki gumus/soc bo'lmasa ValueError beradi."""
    # pH yo'q
    with pytest.raises(ValueError, match="pH qiymati yetishmaydi"):
        ekin_tavsiya.profil_qatlamdan({"gumus": 1.0, "clay": 20, "sand": 40, "silt": 40})

    # gumus ham, soc ham yo'q
    with pytest.raises(ValueError, match="gumus ham, soc ham yetishmaydi"):
        ekin_tavsiya.profil_qatlamdan({"phh2o": 7.5, "clay": 20, "sand": 40, "silt": 40})

    # loy yo'q
    with pytest.raises(ValueError, match="clay"):
        ekin_tavsiya.profil_qatlamdan({"phh2o": 7.5, "gumus": 1.0, "sand": 40, "silt": 40})


# =============================================================================
# Band 9: ekin_tavsiya.profil_tayyorla: ph_q faqat filtrlangan qatlamlardan
# =============================================================================

def test_band9_profil_tayyorla_filtr_oddiy():
    """Oddiy: 0-30 sm uchun ph_qatlamlar faqat 0-30 sm oraliqdagi qatlamlarni o'z ichiga oladi."""
    demo = {
        "0-5 cm": {"phh2o": 7.0, "gumus": 1.0, "clay": 20, "sand": 40, "silt": 40},
        "5-15 cm": {"phh2o": 7.2, "gumus": 1.0, "clay": 20, "sand": 40, "silt": 40},
        "15-30 cm": {"phh2o": 7.4, "gumus": 1.0, "clay": 20, "sand": 40, "silt": 40},
        "30-60 cm": {"phh2o": 8.8, "gumus": 0.5, "clay": 20, "sand": 40, "silt": 40},
        "60-100 cm": {"phh2o": 9.0, "gumus": 0.3, "clay": 20, "sand": 40, "silt": 40},
    }
    prof = ekin_tavsiya.profil_tayyorla(demo, dan=0, gacha=30)
    assert set(prof.ph_qatlamlar.keys()) == {"0-5", "5-15", "15-30"}
    assert "30-60" not in prof.ph_qatlamlar
    assert "60-100" not in prof.ph_qatlamlar


def test_band9_chuqur_qatlam_shorlanish_ogohlantirish_bermasligi_chegaraviy():
    """Chegaraviy: 30-60 sm da pH>8.2 bo'lsa ham, 0-30 sm profilida ogohlantirish chiqmaydi."""
    demo = {
        "0-5 cm": {"phh2o": 7.0, "gumus": 1.0, "clay": 20, "sand": 40, "silt": 40},
        "5-15 cm": {"phh2o": 7.2, "gumus": 1.0, "clay": 20, "sand": 40, "silt": 40},
        "15-30 cm": {"phh2o": 7.4, "gumus": 1.0, "clay": 20, "sand": 40, "silt": 40},
        "30-60 cm": {"phh2o": 9.0, "gumus": 0.5, "clay": 20, "sand": 40, "silt": 40},
    }
    prof = ekin_tavsiya.profil_tayyorla(demo, dan=0, gacha=30)
    assert not any("pH > 8.2" in o for o in prof.ogohlantirishlar)


def test_band9_uzluksiz_emaslik_xato():
    """Xato: Qatlamlar orasida bo'shliq bo'lsa ValueError beradi."""
    demo_uzoq = {
        "0-5 cm": {"phh2o": 7.0, "gumus": 1.0, "clay": 20, "sand": 40, "silt": 40},
        "15-30 cm": {"phh2o": 7.4, "gumus": 1.0, "clay": 20, "sand": 40, "silt": 40},
    }
    with pytest.raises(ValueError, match="bo'shliq/ustma-ust"):
        ekin_tavsiya.profil_tayyorla(demo_uzoq, dan=0, gacha=30)


# =============================================================================
# Band 11: TTL kesh, bir xil keshdan foydalanish, export_csv try/except
# =============================================================================

def test_band11_soil_va_csv_bir_xil_kesh_oddiy():
    """Oddiy: /api/soil va /api/export/csv ayni bir kesh obyektidan foydalanadi."""
    soil_service.clear_soil_cache()
    # 1. /api/soil chaqiramiz
    res1 = client.get("/api/soil?lat=41.2995&lon=69.2401")
    assert res1.status_code == 200
    cache_key = (41.2995, 69.2401)
    assert cache_key in soil_service._SOIL_PROFILE_CACHE

    cached_time, cached_profile = soil_service._SOIL_PROFILE_CACHE[cache_key]

    # 2. /api/export/csv chaqiramiz
    res2 = client.get("/api/export/csv?lat=41.2995&lon=69.2401")
    assert res2.status_code == 200

    # Kesh o'zgarmasdan o'sha timestamp bilan qolgan bo'lishi kerak
    cached_time2, cached_profile2 = soil_service._SOIL_PROFILE_CACHE[cache_key]
    assert cached_time == cached_time2
    assert cached_profile is cached_profile2


def test_band11_ttl_yaxlitlash_chegaraviy():
    """Chegaraviy: 4 xonagacha yaxlitlangan koordinatalar bir xil keshga tushadi."""
    p1 = soil_service.get_cached_soil_profile(lat=41.29951, lon=69.24012)
    p2 = soil_service.get_cached_soil_profile(lat=41.29954, lon=69.24009)
    assert p1["layers"] is p2["layers"]
    assert p1["coordinates"]["lat"] == 41.29951
    assert p2["coordinates"]["lat"] == 41.29954


def test_band11_export_csv_try_except_xato(monkeypatch):
    """Xato: get_cached_soil_profile da kutilmagan xato bo'lsa export_csv 500 qaytaradi."""
    def mock_fail(*args, **kwargs):
        raise RuntimeError("Simulyatsiya qilingan kesh xatosi")
    monkeypatch.setattr(soil_service, "get_cached_soil_profile", mock_fail)

    res = client.get("/api/export/csv?lat=41.2995&lon=69.2401")
    assert res.status_code == 500
    assert "Simulyatsiya qilingan kesh xatosi" in res.json()["detail"]


# =============================================================================
# Band 12: CORS sozlamasi va dinamik vaznlar
# =============================================================================

def test_band12_api_weights_oddiy():
    """Oddiy: /api/weights ekin_tavsiya.VAZNLAR ni muvaffaqiyatli qaytaradi."""
    res = client.get("/api/weights")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    assert data["weights"] == ekin_tavsiya.VAZNLAR


def test_band12_cors_credentials_false_chegaraviy():
    """Chegaraviy: allow_origins=['*'] bo'lganda allow_credentials=False bo'lishi."""
    cors_mw = None
    for mw in main.app.user_middleware:
        if "CORSMiddleware" in str(mw.cls):
            cors_mw = mw
            break
    assert cors_mw is not None
    # allow_credentials False bo'lishi kerak
    assert cors_mw.kwargs.get("allow_credentials") is False
    assert cors_mw.kwargs.get("allow_origins") == ["*"]
