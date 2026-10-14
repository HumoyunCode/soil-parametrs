"""
SoilGrids v2.0 VRT fayllaridan faqat O'zbekiston ustidagi plitkalarni ajratib, kichik mahalliy VRT quradi.

ISRIC asl VRT (files.isric.org) butun dunyo uchun ~7700 plitka ro'yxatini saqlaydi (har biri ~3.5 MB);
40 tasini ochish ~1 daqiqa va ~400 MB xotira oladi. Filtrlangan VRT ~50 KB, ochish ~0.03 s.
Plitkalarning o'zi (COG) yuklab olinmaydi: SourceFilename to'liq /vsicurl/ URL ga almashtiriladi,
veb-ilova kerakli pikselni files.isric.org dan o'qiydi (250 m aniqlik saqlanadi).

Ishga tushirish (bir marta, tarmoq kerak):
    python scripts/build_soil_vrt.py
Natija: soil_data/vrt/<xossa>_<chuqurlik>_mean.vrt (40 ta)
"""

import os
import re
import sys
import time

import requests
from rasterio.crs import CRS
from rasterio.warp import transform

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import soil_raster  # noqa: E402
from soil_service import DEPTHS, PROPERTIES  # noqa: E402

BASE_URL = "https://files.isric.org/soilgrids/latest/data"
# O'zbekiston atrofidagi to'rtburchak (lon, lat) + piksel zaxirasi
BBOX = (55.9, 37.1, 73.2, 45.6)
MARGIN_PX = 10

_SOURCE_RE = re.compile(r"\s*<(ComplexSource|SimpleSource)>.*?</\1>", re.S)
_DST_RE = re.compile(r'<DstRect xOff="([\d.]+)" yOff="([\d.]+)" xSize="([\d.]+)" ySize="([\d.]+)"')


def pixel_window(vrt_text: str):
    """BBOX ni VRT piksel koordinatalariga (ustun0, ustun1, qator0, qator1) o'tkazadi."""
    srs = re.search(r"<SRS[^>]*>(.*?)</SRS>", vrt_text, re.S).group(1)
    gt = [float(v) for v in re.search(r"<GeoTransform>(.*?)</GeoTransform>", vrt_text, re.S).group(1).split(",")]
    lon0, lat0, lon1, lat1 = BBOX
    n = 20  # Homolosine egri chiziqli: chetlar bo'ylab ko'p nuqta olamiz
    pts = [(lon0 + i * (lon1 - lon0) / n, lat0 + j * (lat1 - lat0) / n) for i in range(n + 1) for j in range(n + 1)]
    xs, ys = transform("EPSG:4326", CRS.from_wkt(srs), [p[0] for p in pts], [p[1] for p in pts])
    c0 = (min(xs) - gt[0]) / gt[1] - MARGIN_PX
    c1 = (max(xs) - gt[0]) / gt[1] + MARGIN_PX
    r0 = (max(ys) - gt[3]) / gt[5] - MARGIN_PX
    r1 = (min(ys) - gt[3]) / gt[5] + MARGIN_PX
    return c0, c1, r0, r1


def filter_vrt(vrt_text: str, source_base_url: str) -> str:
    """BBOX bilan kesishmaydigan manbalarni olib tashlaydi, nisbiy yo'llarni /vsicurl/ URL ga almashtiradi."""
    c0, c1, r0, r1 = pixel_window(vrt_text)

    def keep(m):
        d = _DST_RE.search(m.group(0))
        if d is None:
            return ""
        x, y, w, h = map(float, d.groups())
        if x + w < c0 or x > c1 or y + h < r0 or y > r1:
            return ""
        return re.sub(
            r'<SourceFilename relativeToVRT="1">\./',
            f'<SourceFilename relativeToVRT="0">/vsicurl/{source_base_url}/',
            m.group(0),
        )

    out = _SOURCE_RE.sub(keep, vrt_text)
    if "<SourceFilename" not in out:
        raise RuntimeError("Filtrdan keyin birorta ham plitka qolmadi")
    return out


def main() -> int:
    os.makedirs(soil_raster.VRT_DIR, exist_ok=True)
    for prop in PROPERTIES:
        for depth in DEPTHS:
            name = soil_raster.vrt_name(prop, depth)
            dst = os.path.join(soil_raster.VRT_DIR, name)
            if os.path.exists(dst):
                print(f"bor: {name}")
                continue
            url = f"{BASE_URL}/{prop}/{name}"
            t = time.time()
            for attempt in range(3):
                try:
                    r = requests.get(url, timeout=(10, 120))
                    r.raise_for_status()
                    break
                except requests.RequestException as e:
                    if attempt == 2:
                        print(f"XATO {name}: {e}")
                        return 1
                    time.sleep(5)
            out = filter_vrt(r.text, f"{BASE_URL}/{prop}")
            with open(dst + ".tmp", "w", encoding="utf-8") as f:
                f.write(out)
            os.replace(dst + ".tmp", dst)
            print(f"{name}: {out.count('<SourceFilename')} plitka, {len(out) // 1024} KB, {time.time() - t:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
