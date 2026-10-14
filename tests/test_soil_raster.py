"""
Tuproq raster yo'li (soil_raster.py, soil_service.get_soil_profile, scripts/build_soil_vrt.py).
Tarmoq yo'q: REST soxta (fake_isric), raster - tmp papkadagi kichik GeoTIFF yoki soxta read_point.
"""

import os

import pytest
from fastapi.testclient import TestClient

import main
import soil_raster
import soil_service
from tests.fake_isric import build_fake_isric_response

client = TestClient(main.app)


@pytest.fixture
def rest_calls(monkeypatch):
    calls = []

    def fake_live(lat, lon):
        calls.append((lat, lon))
        return build_fake_isric_response()

    monkeypatch.setattr(soil_service, "get_soilgrids_live", fake_live)
    return calls


@pytest.fixture
def raster_on(monkeypatch):
    monkeypatch.setenv("SOIL_BACKEND", "raster")
    monkeypatch.setattr(soil_raster, "available", lambda props, depths: True)


# --- soil_service: manba tanlash ---------------------------------------------

def test_raster_oddiy_rest_chaqirilmaydi(raster_on, rest_calls, monkeypatch):
    monkeypatch.setattr(soil_raster, "read_point", lambda lat, lon, p, d: build_fake_isric_response(overrides={"phh2o": {"0-5cm": 83}}))
    prof = soil_service.get_soil_profile(41.3, 69.2)
    assert prof["source"] == "isric_raster"
    assert "files.isric.org" in prof["source_note"]
    assert prof["layers"]["0-5cm"]["phh2o"]["value"] == 8.3
    assert rest_calls == []


def test_raster_xato_rest_ga_otadi(raster_on, rest_calls, monkeypatch):
    def boom(lat, lon, p, d):
        raise soil_raster.RasterUnavailable("tarmoq yo'q")

    monkeypatch.setattr(soil_raster, "read_point", boom)
    prof = soil_service.get_soil_profile(41.3, 69.2)
    assert prof["source"] == "isric_live"
    assert len(rest_calls) == 1


def test_raster_mavjud_emas_rest(rest_calls, monkeypatch):
    monkeypatch.setenv("SOIL_BACKEND", "raster")
    monkeypatch.setattr(soil_raster, "available", lambda props, depths: False)
    monkeypatch.setattr(soil_raster, "read_point", lambda *a: pytest.fail("chaqirilmasligi kerak"))
    assert soil_service.get_soil_profile(41.3, 69.2)["source"] == "isric_live"
    assert len(rest_calls) == 1


def test_backend_rest_rasterni_chetlab_otadi(rest_calls, monkeypatch):
    monkeypatch.setenv("SOIL_BACKEND", "REST ")
    monkeypatch.setattr(soil_raster, "available", lambda props, depths: True)
    monkeypatch.setattr(soil_raster, "read_point", lambda *a: pytest.fail("chaqirilmasligi kerak"))
    assert soil_service.get_soil_profile(41.3, 69.2)["source"] == "isric_live"


def test_backend_notogri_qiymat_standart_raster(monkeypatch):
    monkeypatch.setenv("SOIL_BACKEND", "xyz")
    assert soil_service.soil_backend() == "raster"
    monkeypatch.delenv("SOIL_BACKEND")
    assert soil_service.soil_backend() == "raster"


def test_raster_hammasi_nodata_malumot_yoq(raster_on, rest_calls, monkeypatch):
    """Shahar pikseli: raster hammasi nodata -> NoSoilDataError (REST ga o'tilmaydi, u ham null beradi)."""
    nulls = {p: list(soil_service.DEPTHS) for p in soil_service.PROPERTIES}
    monkeypatch.setattr(soil_raster, "read_point", lambda lat, lon, p, d: build_fake_isric_response(null_values=nulls))
    with pytest.raises(soil_service.NoSoilDataError):
        soil_service.get_soil_profile(41.3, 69.2)
    assert rest_calls == []


def test_api_soil_raster_manbasi(raster_on, rest_calls, monkeypatch):
    monkeypatch.setattr(soil_raster, "read_point", lambda lat, lon, p, d: build_fake_isric_response())
    res = client.get("/api/soil?lat=41.2995&lon=69.2401")
    assert res.status_code == 200
    assert res.json()["data"]["source"] == "isric_raster"
    assert rest_calls == []


# --- soil_raster.read_point: haqiqiy rasterio, mahalliy GeoTIFF -----------------

def _write_tif(path, value):
    rasterio = pytest.importorskip("rasterio")
    import numpy as np
    from rasterio.transform import from_origin

    arr = np.full((10, 10), value, dtype="int16")
    with rasterio.open(path, "w", driver="GTiff", width=10, height=10, count=1, dtype="int16",
                       crs="EPSG:4326", transform=from_origin(69.0, 42.0, 0.1, 0.1), nodata=soil_raster.NODATA) as ds:
        ds.write(arr, 1)


@pytest.fixture
def local_rasters(tmp_path, monkeypatch):
    props, depths = ["phh2o", "clay"], ["0-5cm", "5-15cm"]
    for p in props:
        for d in depths:
            val = soil_raster.NODATA if (p, d) == ("clay", "5-15cm") else (75 if p == "phh2o" else 300)
            _write_tif(str(tmp_path / soil_raster.vrt_name(p, d)), val)
    monkeypatch.setattr(soil_raster, "VRT_DIR", str(tmp_path))
    monkeypatch.setattr(soil_raster, "_DATASETS", {})
    return props, depths


def test_read_point_oddiy_va_nodata(local_rasters):
    props, depths = local_rasters
    assert soil_raster.available(props, depths)
    data = soil_raster.read_point(41.5, 69.5, props, depths)
    layers = {l["name"]: {x["label"]: x["values"]["mean"] for x in l["depths"]} for l in data["properties"]["layers"]}
    assert layers == {"phh2o": {"0-5cm": 75, "5-15cm": 75}, "clay": {"0-5cm": 300, "5-15cm": None}}


def test_read_point_qamrovdan_tashqari_nodata(local_rasters):
    props, depths = local_rasters
    data = soil_raster.read_point(30.0, 60.0, props, depths)
    assert all(x["values"]["mean"] is None for l in data["properties"]["layers"] for x in l["depths"])


def test_available_fayl_yoq(local_rasters, tmp_path):
    props, depths = local_rasters
    os.remove(tmp_path / soil_raster.vrt_name("clay", "0-5cm"))
    assert not soil_raster.available(props, depths)


def test_read_point_buzuq_fayl(local_rasters, tmp_path):
    props, depths = local_rasters
    (tmp_path / soil_raster.vrt_name("clay", "0-5cm")).write_text("buzuq")
    with pytest.raises(soil_raster.RasterUnavailable):
        soil_raster.read_point(41.5, 69.5, props, depths)


def test_read_point_vaqt_tugadi(local_rasters, monkeypatch):
    import threading
    props, depths = local_rasters
    gate = threading.Event()
    monkeypatch.setattr(soil_raster, "RASTER_TIMEOUT", 0.2)
    monkeypatch.setattr(soil_raster, "_sample", lambda item, x, y: gate.wait(5))
    try:
        with pytest.raises(soil_raster.RasterUnavailable, match="oshdi"):
            soil_raster.read_point(41.5, 69.5, props, depths)
    finally:
        gate.set()


# --- scripts/build_soil_vrt.filter_vrt ------------------------------------------

_HOMOLOSINE = ('PROJCS["Interrupted_Goode_Homolosine",GEOGCS["GCS_WGS_1984 ellipse",DATUM["D_WGS_1984",'
               'SPHEROID["WGS_1984",6378137,298.257223563]],PRIMEM["Greenwich",0],UNIT["Degree",0.017453292519943295]],'
               'PROJECTION["Interrupted_Goode_Homolosine"],UNIT["Meter",1]]')


def _vrt(sources):
    body = "".join(
        f'\n    <ComplexSource>\n      <SourceFilename relativeToVRT="1">./{name}</SourceFilename>\n'
        f'      <DstRect xOff="{x}" yOff="{y}" xSize="600" ySize="600" />\n    </ComplexSource>'
        for name, x, y in sources
    )
    return (f'<VRTDataset rasterXSize="159246" rasterYSize="58034">\n  <SRS>{_HOMOLOSINE}</SRS>\n'
            f'  <GeoTransform> -1.995e+07, 250, 0, 8.361e+06, 0, -250</GeoTransform>\n'
            f'  <VRTRasterBand dataType="Int16" band="1">{body}\n  </VRTRasterBand>\n</VRTDataset>')


def test_filter_vrt_ozbekiston_plitkasi_qoladi():
    pytest.importorskip("rasterio")
    from scripts.build_soil_vrt import filter_vrt
    # 105000/15000 - O'zbekiston ichida; 48249/31441 - Amerika; 108505.5 - chegaraga tegib turadi (kasr xOff)
    out = filter_vrt(_vrt([("uz.tif", 105000, 15000), ("am.tif", 48249, 31441), ("chet.tif", 108505.5, 16900)]),
                     "https://files.isric.org/soilgrids/latest/data/phh2o")
    assert '<SourceFilename relativeToVRT="0">/vsicurl/https://files.isric.org/soilgrids/latest/data/phh2o/uz.tif' in out
    assert "chet.tif" in out
    assert "am.tif" not in out


def test_filter_vrt_hech_narsa_qolmasa_xato():
    pytest.importorskip("rasterio")
    from scripts.build_soil_vrt import filter_vrt
    with pytest.raises(RuntimeError):
        filter_vrt(_vrt([("am.tif", 48249, 31441)]), "https://x")
