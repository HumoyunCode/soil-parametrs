"""
SoilGrids v2.0 rasterlaridan (files.isric.org, COG) to'g'ridan-to'g'ri nuqta qiymatini o'qish.

REST API (~27 s) o'rniga: mahalliy kichik VRT (soil_data/vrt, scripts/build_soil_vrt.py quradi) ochiladi,
kerakli piksel files.isric.org dan HTTP range so'rovi bilan o'qiladi (~1.5-2.5 s, 250 m aniqlik o'sha).
Natija REST javobi shaklida qaytariladi, shuning uchun soil_service.parse_soilgrids_layers o'zgarishsiz ishlaydi.

rasterio o'rnatilmagan yoki VRT fayllari yo'q bo'lsa available() False qaytaradi va soil_service REST ga o'tadi.
"""

import os
import threading
from concurrent.futures import ThreadPoolExecutor, wait
from typing import Any, Dict, List, Tuple

# GDAL sozlamalari rasterio import qilinishidan oldin o'rnatiladi
os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
os.environ.setdefault("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", ".tif,.vrt")
os.environ.setdefault("VSI_CACHE", "TRUE")
os.environ.setdefault("GDAL_HTTP_TIMEOUT", "15")
os.environ.setdefault("GDAL_HTTP_MAX_RETRY", "2")
os.environ.setdefault("GDAL_HTTP_RETRY_DELAY", "1")

VRT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "soil_data", "vrt")
NODATA = -32768
RASTER_WORKERS = 8
RASTER_TIMEOUT = 25  # bitta nuqta uchun umumiy kutish (soniya); oshsa REST ga o'tiladi


class RasterUnavailable(Exception):
    """Raster o'qib bo'lmadi (kutubxona/fayl yo'q, tarmoq xatosi, vaqt tugadi) - REST ga o'tish kerak."""


def vrt_name(prop: str, depth: str) -> str:
    return f"{prop}_{depth}_mean.vrt"


_OPEN_LOCK = threading.Lock()
_DATASETS: Dict[Tuple[str, str], Tuple[Any, threading.Lock]] = {}
_EXECUTOR = ThreadPoolExecutor(max_workers=RASTER_WORKERS, thread_name_prefix="soil-raster")


def available(props: List[str], depths: List[str]) -> bool:
    try:
        import rasterio  # noqa: F401
    except ImportError:
        return False
    return all(os.path.isfile(os.path.join(VRT_DIR, vrt_name(p, d))) for p in props for d in depths)


def _get_datasets(props: List[str], depths: List[str]) -> Dict[Tuple[str, str], Tuple[Any, threading.Lock]]:
    """VRT larni bir marta ochadi (mahalliy fayl, tez). rasterio dataset oqimlar uchun xavfsiz emas: har biriga qulf."""
    with _OPEN_LOCK:
        missing = [(p, d) for p in props for d in depths if (p, d) not in _DATASETS]
        if missing:
            import rasterio
            for p, d in missing:
                _DATASETS[(p, d)] = (rasterio.open(os.path.join(VRT_DIR, vrt_name(p, d))), threading.Lock())
        return {(p, d): _DATASETS[(p, d)] for p in props for d in depths}


def _sample(item: Tuple[Any, threading.Lock], x: float, y: float) -> Any:
    ds, lock = item
    with lock:
        return next(ds.sample([(x, y)]))[0]


def read_point(lat: float, lon: float, props: List[str], depths: List[str]) -> Dict[str, Any]:
    """Nuqta qiymatlarini REST javobi shaklida qaytaradi (nodata -> mean=None)."""
    try:
        from rasterio.warp import transform
        dss = _get_datasets(props, depths)
        crs = next(iter(dss.values()))[0].crs
        xs, ys = transform("EPSG:4326", crs, [lon], [lat])
    except Exception as e:
        raise RasterUnavailable(f"VRT ochilmadi: {e}") from e

    futures = {key: _EXECUTOR.submit(_sample, item, xs[0], ys[0]) for key, item in dss.items()}
    done, not_done = wait(futures.values(), timeout=RASTER_TIMEOUT)
    if not_done:
        for f in not_done:
            f.cancel()
        raise RasterUnavailable(f"raster o'qish {RASTER_TIMEOUT} s dan oshdi")

    values: Dict[Tuple[str, str], Any] = {}
    for key, f in futures.items():
        try:
            v = int(f.result())
        except Exception as e:
            raise RasterUnavailable(f"{vrt_name(*key)} o'qilmadi: {e}") from e
        values[key] = None if v == NODATA else v

    return {
        "properties": {
            "layers": [
                {
                    "name": p,
                    "unit_measure": {"target_units": "mapped"},
                    "depths": [{"label": d, "values": {"mean": values[(p, d)]}} for d in depths],
                }
                for p in props
            ]
        }
    }
