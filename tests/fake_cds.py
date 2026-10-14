"""
Soxta CDS mijozi (cdsapi.Client o'rniga) - tarmoqsiz sinash uchun.
So'rovga qarab sintetik, lekin fizik jihatdan mantiqiy ERA5-Land NetCDF fayllarini yozadi:
  - kunlik statistika: zip ichida bitta .nc (haqiqiy CDS kabi), o'zgaruvchi t2m (K), vaqt o'lchami valid_time
  - oylik o'rtacha yog'in: tp (m/kun)
  - geopotential: z (m2/s2)
Formulalar (aniq bilinadi, shuning uchun testda kutilgan qiymat mustaqil hisoblanadi):
  tmax = 22 + 14*sin(2pi*(doy-105)/365) + 0.01*(yil-2000) - 0.8*(lat-41)   [degC]
  tmin = tmax - 11 ;  tmean = (tmax+tmin)/2
  tp   = (1.0 + 0.5*cos(2pi*(oy-3)/12)) / 1000   [m/kun]
"""

import calendar
import math
import os
import threading
import zipfile
from datetime import date
from typing import Any, Dict, List, Optional

import numpy as np
import xarray as xr

STEP = 0.1
_NC_LOCK = threading.Lock()   # netCDF-C ko'p oqimli yozishga chidamsiz (haqiqiy cdsapi netCDF yozmaydi)


def synth_tmax(d: date, lat: float) -> float:
    doy = d.timetuple().tm_yday
    return 22 + 14 * math.sin(2 * math.pi * (doy - 105) / 365) + 0.01 * (d.year - 2000) - 0.8 * (lat - 41)


def synth_tmin(d: date, lat: float) -> float:
    return synth_tmax(d, lat) - 11


def synth_tmean(d: date, lat: float) -> float:
    return (synth_tmax(d, lat) + synth_tmin(d, lat)) / 2


def synth_tp_m_per_day(month: int) -> float:
    return (1.0 + 0.5 * math.cos(2 * math.pi * (month - 3) / 12)) / 1000.0


def grid(area: List[float]):
    n, w, s, e = area
    lats = np.round(np.arange(n, s - STEP / 2, -STEP), 1)      # shimoldan janubga (haqiqiy ERA5 kabi kamayuvchi)
    lons = np.round(np.arange(w, e + STEP / 2, STEP), 1)
    return lats, lons


class FakeCDSClient:
    def __init__(self, fail_datasets: Optional[List[str]] = None, hourly_for_daily: bool = False,
                 shift_days: int = 0, units: str = "K"):
        self.calls: List[Dict[str, Any]] = []
        self.fail_datasets = fail_datasets or []
        self.hourly_for_daily = hourly_for_daily
        self.shift_days = shift_days
        self.units = units

    def retrieve(self, dataset: str, request: Dict[str, Any], target: str):
        with _NC_LOCK:
            self.calls.append({"dataset": dataset, "request": request, "target": target})
        if dataset in self.fail_datasets:
            raise RuntimeError(f"soxta CDS xatosi: {dataset}")
        lats, lons = grid(request["area"])
        with _NC_LOCK:
            self._write(dataset, request, target, lats, lons)

    def _write(self, dataset, request, target, lats, lons):
        if dataset == "derived-era5-land-daily-statistics":
            self._daily(request, target, lats, lons)
        elif dataset == "reanalysis-era5-land-monthly-means":
            self._monthly(request, target, lats, lons)
        elif dataset == "reanalysis-era5-land":
            self._static(request, target, lats, lons)
        else:
            raise ValueError(dataset)

    # -- kunlik ------------------------------------------------------------
    def _daily(self, request, target, lats, lons):
        year = int(request["year"])
        stat = request["daily_statistic"]
        fn = {"daily_maximum": synth_tmax, "daily_minimum": synth_tmin, "daily_mean": synth_tmean}[stat]
        days = []
        for m in sorted(int(x) for x in request["month"]):
            for d in range(1, calendar.monthrange(year, m)[1] + 1):
                if f"{d:02d}" in request["day"]:
                    days.append(date(year, m, d))
        if self.shift_days:
            days = [date.fromordinal(d.toordinal() + self.shift_days) for d in days]
        if self.hourly_for_daily:
            times = np.array([np.datetime64(d) + np.timedelta64(h, "h") for d in days for h in range(24)])
            vals = np.array([[[fn(date.fromisoformat(str(t)[:10]), la) for lo in lons] for la in lats] for t in times])
        else:
            times = np.array([np.datetime64(d) for d in days])
            vals = np.array([[[fn(d, la) for lo in lons] for la in lats] for d in days])
        vals = (vals + 273.15) if self.units == "K" else vals
        ds = xr.Dataset(
            {"t2m": (("valid_time", "latitude", "longitude"), vals.astype("float32"), {"units": self.units})},
            coords={"valid_time": times, "latitude": lats, "longitude": lons},
        )
        nc = target + ".src.nc"
        ds.to_netcdf(nc)
        with zipfile.ZipFile(target, "w") as z:                      # haqiqiy CDS kabi: zip ichida bitta .nc
            z.write(nc, arcname="data_stream-oper_stepType-instant.nc")
        os.remove(nc)

    # -- oylik yog'in -------------------------------------------------------
    def _monthly(self, request, target, lats, lons):
        years = sorted(int(y) for y in request["year"])
        months = sorted(int(m) for m in request["month"])
        times, vals = [], []
        for y in years:
            for m in months:
                times.append(np.datetime64(date(y, m, 1)))
                vals.append(np.full((len(lats), len(lons)), synth_tp_m_per_day(m), dtype="float32"))
        ds = xr.Dataset(
            {"tp": (("valid_time", "latitude", "longitude"), np.array(vals), {"units": "m"})},
            coords={"valid_time": np.array(times), "latitude": lats, "longitude": lons},
        )
        ds.to_netcdf(target)

    # -- statik (balandlik) --------------------------------------------------
    def _static(self, request, target, lats, lons):
        z = np.array([[[(400.0 + 100.0 * i + 10.0 * j) * 9.80665 for j in range(len(lons))]
                       for i in range(len(lats))]], dtype="float32")
        ds = xr.Dataset(
            {"z": (("valid_time", "latitude", "longitude"), z, {"units": "m**2 s**-2"})},
            coords={"valid_time": np.array([np.datetime64("2020-01-01")]), "latitude": lats, "longitude": lons},
        )
        ds.to_netcdf(target)


def expected_elevation(i: int, j: int) -> float:
    return 400.0 + 100.0 * i + 10.0 * j
