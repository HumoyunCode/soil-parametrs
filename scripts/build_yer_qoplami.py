"""Suv va tik yonbag'ir qatlami: data/yer_qoplami.npz (T33).

Manbalar (ochiq, kalitsiz):
  - suv: ESA WorldCover 2021 v200, 10 m, sinf 80 "Permanent water bodies" (yilning 9 oyidan ko'p suv), CC BY 4.0;
  - qiyalik: Copernicus DEM GLO-90. Chegara 20 %: FAO Soils Bulletin 55 (1985), C.22, yomg'irlatib sug'oriladigan
    ekinlar uchun eng katta qiyalik (www.fao.org/4/x5648e/x5648e0g.htm).
Katak 3 yoy soniya (~90 m). Suv: katakning kamida yarmi suv. DEM kataklari yarim katakka (~45 m) siljigan, tuzatilmagan.

Ishga tushirish: python -m scripts.build_yer_qoplami --kesh <vaqtinchalik papka>   (tugagan bo'laklar qayta yuklanmaydi)
"""
from __future__ import annotations

import argparse
import math
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
os.environ.setdefault("GDAL_HTTP_TIMEOUT", "60")
os.environ.setdefault("GDAL_HTTP_MAX_RETRY", "4")
os.environ.setdefault("GDAL_HTTP_RETRY_DELAY", "2")

import numpy as np

from yer_qoplami import N, QIYALIK_CHEGARA, YOL

WC = "/vsicurl/https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N{:02d}E{:03d}_Map.tif"
DEM = "/vsicurl/https://copernicus-dem-90m.s3.eu-central-1.amazonaws.com/{0}/{0}.tif"
SUV_SINFI = 80


def kataklar() -> list:
    """O'zbekistonga (3 km chegara bilan) tegishli 1 gradusli bo'laklar: (kenglik, uzunlik) pastki chap burchak."""
    from main import UZBEKISTAN_COORDINATES, UZBEKISTAN_GEOM_TYPE, is_inside_uzbekistan
    polis = UZBEKISTAN_COORDINATES if UZBEKISTAN_GEOM_TYPE == "MultiPolygon" else [UZBEKISTAN_COORDINATES]
    k = {(math.floor(y + dy), math.floor(x + dx)) for p in polis for x, y in p[0] for dy in (-.04, .04) for dx in (-.05, .05)}
    for lat in range(37, 46):
        for lon in range(55, 74):
            if (lat, lon) not in k and is_inside_uzbekistan(lon + .5, lat + .5):
                k.add((lat, lon))
    return sorted(k)


def qiyalik(z: np.ndarray, lat: int) -> np.ndarray:
    """Qiyalik, %: markaziy farq, uzunlik bo'yicha katak kengligi kenglikka qarab kichrayadi."""
    dy = 111_320.0 / N
    dx = dy * np.cos(np.radians(lat + 1 - (np.arange(N) + .5) / N))[:, None]
    gy, gx = np.gradient(z.astype("float64"))
    return np.hypot(gy / dy, gx / dx) * 100


def bolak(lat: int, lon: int, kesh: Path) -> Path:
    import rasterio
    from rasterio.windows import Window
    f = kesh / f"{lat}_{lon}.npz"
    if f.exists():
        return f
    a, o = lat // 3 * 3, lon // 3 * 3
    with rasterio.open(WC.format(a, o)) as d:
        n = 12_000                      # 1 gradusda 10 m kataklar; 2 baravar kichraytirilgan qatlamdan o'qiladi
        w = d.read(1, window=Window((lon - o) * n, (a + 3 - lat - 1) * n, n, n), out_shape=(5 * N, 5 * N))
    if (w == 0).all():
        raise RuntimeError(f"{lat},{lon}: WorldCover bo'sh")
    suv = (w == SUV_SINFI).reshape(N, 5, N, 5).mean(axis=(1, 3)) >= .5
    with rasterio.open(DEM.format(f"Copernicus_DSM_COG_30_N{lat:02d}_00_E{lon:03d}_00_DEM")) as d:
        z = d.read(1)
    if z.shape != (N, N):
        raise RuntimeError(f"{lat},{lon}: DEM o'lchami {z.shape}")
    vaqt = f.with_suffix(".tmp.npz")
    np.savez(vaqt, b=np.stack([np.packbits(suv), np.packbits(qiyalik(z, lat) > QIYALIK_CHEGARA)]))
    vaqt.replace(f)
    return f


def main_() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--kesh", required=True, type=Path)
    p.add_argument("--oqim", type=int, default=6)
    a = p.parse_args()
    a.kesh.mkdir(parents=True, exist_ok=True)
    k, xato = kataklar(), []
    print(f"{len(k)} bo'lak", flush=True)
    with ThreadPoolExecutor(a.oqim) as ex:
        ish = {ex.submit(bolak, *x, a.kesh): x for x in k}
        for i, f in enumerate(as_completed(ish), 1):
            try:
                f.result()
            except Exception as e:  # noqa: BLE001
                xato.append((ish[f], str(e)[:200]))
            if i % 10 == 0:
                print(f"{i}/{len(k)}", flush=True)
    if xato:
        raise SystemExit(f"Tugamadi, fayl yozilmadi: {xato}")
    np.savez_compressed(YOL, **{f"{y}_{x}": np.load(a.kesh / f"{y}_{x}.npz")["b"] for y, x in k})
    print(f"{YOL}: {YOL.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main_()
