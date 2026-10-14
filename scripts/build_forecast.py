"""
Copernicus C3S mavsumiy prognozidan (ECMWF SEAS5) O'zbekiston uchun 6 oylik prognoz faylini QURISH skripti.

Veb-ilova CDS ga so'rov yubormaydi: bu skript climate_data/forecast_<yil>_<oy>.json.gz yozadi,
weather_service.get_forecast() shuni o'qiydi. C3S prognozlari har oyning 13-sanasida (12 UTC) chiqadi;
yangi oy prognozi chiqqach skriptni qayta ishga tushiring.

ORQA FON: CDS dagi "seasonal-monthly-single-levels" dataset sahifasida litsenziyani QO'LDA qabul qiling
(https://cds.climate.copernicus.eu/datasets/seasonal-monthly-single-levels?tab=download#manage-licences).

ISHLATISH:
    python scripts/build_forecast.py                 # eng so'nggi chiqqan prognoz (13-sanadan keyin joriy oy)
    python scripts/build_forecast.py --init 2026-10  # aniq boshlanish oyi

MA'LUMOT: seasonal-monthly-single-levels, originating_centre=ecmwf, system=51, product_type=monthly_mean
(51 ansambl a'zosi; shu yerda o'rtachasi olinadi), leadtime_month 1..6 (1 = boshlanish oyining o'zi), 1 daraja panjara.
  - 2m_temperature                              -> oylik o'rtacha harorat (degC)
  - maximum/minimum_2m_temperature_in_the_last_24_hours -> oylik o'rtacha Tmax/Tmin (ET0 uchun)
  - total_precipitation (tprate, m/s o'rtacha)  -> oylik yog'in mm (x oydagi soniyalar x 1000)
  - ET0: Hargreaves-Samani, oylik o'rtacha Tmax/Tmin va oy o'rtasidagi Ra bilan (x oydagi kunlar).
Bias tuzatish qilinmaydi (xom model qiymati) - faylda va javobda shunday yoziladi. Qiymat yo'q bo'lsa null.
"""

import argparse
import calendar
import logging
import os
import sys
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_climatology import (  # noqa: E402
    _make_client, _maybe_unzip, _num, _pick, _write_gz_json, extraterrestrial_radiation_mm, hargreaves_et0,
    retrieve, to_celsius,
)

logger = logging.getLogger("build_forecast")

DATASET = "seasonal-monthly-single-levels"
CENTRE = "ecmwf"
SYSTEM = "51"
AREA = [46, 55, 37, 74]          # [shimol, g'arb, janub, sharq], 1 daraja panjara
LEADS = [1, 2, 3, 4, 5, 6]
PUBLISH_DAY = 13                 # C3S prognozlari har oyning 13-sanasida chiqadi
FORMAT_VERSION = 1
VARIABLES = {
    "t": "2m_temperature",
    "tx": "maximum_2m_temperature_in_the_last_24_hours",
    "tn": "minimum_2m_temperature_in_the_last_24_hours",
    "p": "total_precipitation",
}


def latest_init(today: date) -> Tuple[int, int]:
    """13-sanadan keyin joriy oy, oldin - o'tgan oy."""
    if today.day >= PUBLISH_DAY:
        return today.year, today.month
    prev = today.replace(day=1) - timedelta(days=1)
    return prev.year, prev.month


def forecast_months(year: int, month: int, leads: Sequence[int] = LEADS) -> List[Tuple[int, int]]:
    out = []
    for lead in leads:
        idx = year * 12 + month - 1 + lead - 1
        out.append((idx // 12, idx % 12 + 1))
    return out


def request(var: str, year: int, month: int) -> Dict[str, Any]:
    return {
        "originating_centre": CENTRE, "system": SYSTEM, "variable": [var],
        "product_type": ["monthly_mean"], "year": [str(year)], "month": [f"{month:02d}"],
        "leadtime_month": [str(x) for x in LEADS], "data_format": "netcdf", "area": AREA,
    }


def read_forecast_cube(path: str, n_leads: int) -> Tuple[np.ndarray, np.ndarray, np.ndarray, str, int]:
    """
    Bitta o'zgaruvchili mavsumiy prognoz NetCDF -> (data[L,Y,X] ansambl o'rtachasi, lat o'suvchi, lon o'suvchi,
    birlik, a'zolar soni). Ansambl o'lchami (number) o'rtachalanadi; forecast_reference_time 1 ta bo'lishi kerak.
    """
    import xarray as xr

    real = _maybe_unzip(path)
    ds = xr.open_dataset(real)
    try:
        names = [v for v in ds.data_vars if ds[v].ndim >= 3]
        if len(names) != 1:
            raise ValueError(f"{real}: bitta o'zgaruvchi kutilgan edi, topildi: {names}")
        da = ds[names[0]]
        lat_name = _pick(ds, ["latitude", "lat"], "kenglik")
        lon_name = _pick(ds, ["longitude", "lon"], "uzunlik")
        members = 1
        member_name = next((d for d in ("number", "realization", "member") if d in da.dims), None)
        if member_name:
            members = int(da.sizes[member_name])
            da = da.mean(member_name, skipna=False)
        lead_name = next((d for d in ("forecastMonth", "leadtime_month", "forecast_month", "step", "time", "valid_time")
                          if d in da.dims), None)
        if lead_name is None:
            raise ValueError(f"{real}: prognoz oyi o'lchami topilmadi (bor: {list(da.dims)})")
        for extra in [d for d in da.dims if d not in (lat_name, lon_name, lead_name)]:
            if da.sizes[extra] != 1:
                raise ValueError(f"{real}: kutilmagan o'lcham '{extra}' (o'lchami {da.sizes[extra]})")
            da = da.isel({extra: 0}, drop=True)
        da = da.sortby(lat_name).sortby(lon_name).sortby(lead_name).transpose(lead_name, lat_name, lon_name)
        if da.sizes[lead_name] != n_leads:
            raise ValueError(f"{real}: {n_leads} ta prognoz oyi kutilgan edi, bor: {da.sizes[lead_name]}")
        data = np.asarray(da.values, dtype=np.float64).copy()
        units = str(ds[names[0]].attrs.get("units", ""))
        lat = np.asarray(da[lat_name].values, dtype=np.float64)
        lon = np.asarray(da[lon_name].values, dtype=np.float64)
    finally:
        ds.close()
    return data, lat, lon, units, members


def precip_rate_to_mm(rate: np.ndarray, units: str, months: Sequence[Tuple[int, int]]) -> np.ndarray:
    """O'rtacha yog'in tezligi (m/s) -> oylik mm. Boshqa birlik - xato (taxmin qilinmaydi)."""
    u = units.replace(" ", "").lower()
    if u not in ("ms**-1", "ms-1", "m/s"):
        raise ValueError(f"yog'in birligi kutilmagan: {units!r} (m s**-1 kutilgan)")
    secs = np.array([calendar.monthrange(y, m)[1] * 86400.0 for y, m in months])
    return np.maximum(rate, 0.0) * secs[:, None, None] * 1000.0


def monthly_et0_mm(tx: np.ndarray, tn: np.ndarray, lat: np.ndarray, months: Sequence[Tuple[int, int]]) -> np.ndarray:
    """Oylik ET0 (mm): oylik o'rtacha Tmax/Tmin, oy o'rtasidagi kun Ra bilan Hargreaves-Samani x oydagi kunlar."""
    out = []
    for i, (y, m) in enumerate(months):
        ndays = calendar.monthrange(y, m)[1]
        doy = date(y, m, (ndays + 1) // 2).timetuple().tm_yday
        ra = extraterrestrial_radiation_mm(lat[:, None], np.full((1, 1), float(doy)))
        with np.errstate(invalid="ignore"):
            out.append(hargreaves_et0(tx[i], tn[i], ra) * ndays)
    return np.stack(out, axis=0)


def build_payload(cubes: Dict[str, Tuple[np.ndarray, np.ndarray, np.ndarray, str, int]], year: int, month: int) -> Dict[str, Any]:
    months = forecast_months(year, month)
    lat, lon = cubes["t"][1], cubes["t"][2]
    for k, c in cubes.items():
        if not (np.allclose(c[1], lat) and np.allclose(c[2], lon)):
            raise ValueError(f"{k}: panjara harorat panjarasiga mos emas")
    t = to_celsius(cubes["t"][0], cubes["t"][3])
    tx = to_celsius(cubes["tx"][0], cubes["tx"][3])
    tn = to_celsius(cubes["tn"][0], cubes["tn"][3])
    p = precip_rate_to_mm(cubes["p"][0], cubes["p"][3], months)
    e = monthly_et0_mm(tx, tn, lat, months)

    cells: Dict[str, Any] = {}
    for yi, la in enumerate(lat):
        for xi, lo in enumerate(lon):
            entry = {
                "t": [_num(v, 2) for v in t[:, yi, xi]],
                "p": [_num(v, 1) for v in p[:, yi, xi]],
                "e": [_num(v, 1) for v in e[:, yi, xi]],
            }
            if all(v is None for v in entry["t"]) and all(v is None for v in entry["p"]):
                continue
            cells[f"{round(float(la), 1):.1f},{round(float(lo), 1):.1f}"] = entry
    labels = [f"{y}-{m:02d}" for y, m in months]
    return {
        "version": FORMAT_VERSION,
        "kind": "forecast",
        "source": "C3S seasonal forecast, ECMWF SEAS5 (Copernicus Climate Change Service, Climate Data Store)",
        "dataset": DATASET,
        "originating_centre": CENTRE,
        "system": SYSTEM,
        "product": "monthly_mean, ansambl o'rtachasi",
        "members": min(c[4] for c in cubes.values()),
        "bias_correction": None,
        "et0_method": "Hargreaves-Samani (FAO-56 tenglama 52), oylik o'rtacha Tmax/Tmin, oy o'rtasidagi Ra",
        "grid_step_deg": 1.0,
        # CDS 1 daraja panjarasi markazlari x.5 da bo'ladi (41.5, 69.5): o'quvchi eng yaqin katakni shu siljish bilan topadi
        "grid_offset_deg": [round(float(lat[0]) % 1.0, 3), round(float(lon[0]) % 1.0, 3)],
        "init": f"{year}-{month:02d}",
        "months": labels,
        "period": {"start": labels[0], "end": labels[-1]},
        "built_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "cells": cells,
    }


def build(client, workdir: str, out_dir: str, year: int, month: int) -> str:
    raw_dir = os.path.join(workdir, "seasonal")
    cubes = {}
    for key, var in VARIABLES.items():
        target = os.path.join(raw_dir, f"{key}_{year}_{month:02d}.nc")
        retrieve(client, DATASET, request(var, year, month), target)   # ketma-ket: CDS navbat limiti
        cubes[key] = read_forecast_cube(target, len(LEADS))
    payload = build_payload(cubes, year, month)
    path = os.path.join(out_dir, f"forecast_{year}_{month:02d}.json.gz")
    _write_gz_json(path, payload)
    return path


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="C3S mavsumiy prognozi (ECMWF SEAS5) faylini qurish")
    ap.add_argument("--init", help="prognoz boshlanish oyi YYYY-MM (standart: eng so'nggi chiqqani)")
    ap.add_argument("--workdir", default="climate_raw", help="xom CDS fayllari papkasi")
    ap.add_argument("--out", default="climate_data", help="tayyor fayllar papkasi")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    if args.init:
        y, m = (int(x) for x in args.init.split("-"))
    else:
        y, m = latest_init(datetime.now(timezone(timedelta(hours=5))).date())
    path = build(_make_client(), args.workdir, args.out, y, m)
    logger.info("tayyor: %s", path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
