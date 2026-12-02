"""
Copernicus CDS (ERA5-Land) dan O'zbekiston iqlim fayllarini QURISH skripti.

Bu skript FAQAT bir marta (va yangi oy kelganda "recent" uchun) o'zingizning kompyuteringizda ishga tushiriladi.
Veb-ilova (weather_service.py) CDS ga so'rov yubormaydi - u shu skript yaratgan kichik fayllarni o'qiydi.
Sababi: CDS so'rovlari navbat bilan ishlaydi (daqiqa-soatlar), har bir xarita bosishida kutib bo'lmaydi.

ORQA FON (CDS):
  1. https://cds.climate.copernicus.eu da ro'yxatdan o'ting, https://cds.climate.copernicus.eu/how-to-api
     sahifasidagi url + key ni ~/.cdsapirc fayliga o'zingiz yozing (parolni hech kimga bermang).
  2. ERA5-Land dataset sahifasida "Licence to use Copernicus Products" ni QO'LDA qabul qiling.
  3. pip install -r requirements-build.txt

ISHLATISH:
    python scripts/build_climatology.py --smoke            # 3 ta kichik so'rov: format va qiymatlarni tekshirish
    python scripts/build_climatology.py --target normals   # 1991-2020 me'yori (bir marta, uzoq davom etadi)
    python scripts/build_climatology.py --target recent --year 2026 --through 2026-09 --chunk year
    python scripts/build_climatology.py --target recent --year 2025 --chunk year      # kuzgi ekin (okt-dek 2025) uchun
    python scripts/build_climatology.py --target recent --year 2025 --from 2025-10 --through 2025-12   # faqat okt-dek so'raladi
    (ekin tavsiyasi standart holda MAVSUM YILI = (Y-1)-oktyabr..Y-sentyabr kuzatilgan ob-havosidan hisoblanadi;
     --chunk year: 3 ta so'rov/yil, uchalasi parallel; --target normals esa ixtiyoriy va juda uzoq)

Yuklab olingan xom fayllar --workdir da saqlanadi: to'xtab qolsa, qayta ishga tushirsangiz mavjudlari o'tkazib yuboriladi.

MA'LUMOT MANBALARI (hammasi Copernicus CDS, ERA5-Land):
  - derived-era5-land-daily-statistics : kunlik Tmax / Tmin / Tmean (2 m harorat), vaqt zonasi UTC+05:00
  - reanalysis-era5-land-monthly-means : oylik o'rtacha total_precipitation (m/kun) -> oylik mm (x oydagi kunlar)
  - reanalysis-era5-land (geopotential): balandlik (m) = geopotential / 9.80665
  - ET0 ERA5-Land da tayyor o'zgaruvchi EMAS. Shu sababli Hargreaves-Samani (1985, FAO-56 tenglama 52) bilan
    Tmax/Tmin dan hisoblanadi (faqat harorat kerak). Penman-Monteith aniqroq, lekin soatlik radiatsiya/shamol/
    shudring nuqtasi (~100 GB) kerak. Natijada "et0_method" faylga yoziladi.

Hech narsa to'qilmaydi: kunlik/oylik qiymat yetishmasa, unga bog'liq ko'rsatkich null bo'ladi.
"""

import argparse
import calendar
import gzip
import json
import logging
import math
import os
import sys
import warnings
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

logger = logging.getLogger("build_climatology")

# --- Sozlamalar -------------------------------------------------------------
AREA = [45.7, 55.9, 37.1, 73.2]          # [shimol, g'arb, janub, sharq] - O'zbekiston + 0.1 daraja chegara
TIME_ZONE = "utc+05:00"                  # O'zbekistonning barcha hududlari UTC+5
DAILY_DATASET = "derived-era5-land-daily-statistics"
MONTHLY_DATASET = "reanalysis-era5-land-monthly-means"
HOURLY_DATASET = "reanalysis-era5-land"

NORMALS_START_YEAR = 1991
NORMALS_END_YEAR = 2020
MIN_NORMALS_YEARS = 25                   # me'yor uchun kamida shuncha to'liq yil

GDD_BASE_C = 10.0
GDD_MONTHS = (4, 5, 6, 7, 8, 9, 10)      # aprel - oktabr
FROST_C = 0.0
HOT_DAY_C = 35.0
ISSIQ_CHEGARALAR = (29, 36, 37, 40)   # T14: oylik h29/h36/h37/h40 (Tmax > chegara, qat'iy) qatorlari

ET0_METHOD = "hargreaves_samani_1985"
FORMAT_VERSION = 1

# Yillik / davr ko'rsatkichlari (har bir yil uchun hisoblanadi)
PERIOD_KEYS = ["t_mean_c", "precip_mm", "et0_mm", "water_balance_mm", "gdd10", "frost_free_days", "hot_days_35"]
# Me'yor fayliga yoziladigan (yillar bo'yicha o'rtacha) ko'rsatkichlar
# Sovuqsiz davr ishonchliligi: yillarning 10-foizli kvantili (P10) - "10 yilning 9 tasida kamida shuncha kun"
P10_KEY = "frost_free_days_p10"
FROST_RELIABILITY_PCT = 10
NORMAL_KEYS = list(PERIOD_KEYS) + [P10_KEY]

STATS = {"max": "daily_maximum", "min": "daily_minimum", "mean": "daily_mean"}


# ---------------------------------------------------------------------------
# 1. Hisoblash (sof numpy; tarmoqsiz sinash mumkin)
# ---------------------------------------------------------------------------

def extraterrestrial_radiation_mm(lat_deg: np.ndarray, doy: np.ndarray) -> np.ndarray:
    """Atmosfera tashqarisidagi radiatsiya Ra (mm/kun ekvivalenti), FAO-56 tenglama 21 (x0.408)."""
    gsc = 0.0820  # MJ m-2 min-1
    phi = np.deg2rad(lat_deg)
    dr = 1.0 + 0.033 * np.cos(2.0 * np.pi / 365.0 * doy)
    delta = 0.409 * np.sin(2.0 * np.pi / 365.0 * doy - 1.39)
    ws = np.arccos(np.clip(-np.tan(phi) * np.tan(delta), -1.0, 1.0))
    ra = (24.0 * 60.0 / np.pi) * gsc * dr * (
        ws * np.sin(phi) * np.sin(delta) + np.cos(phi) * np.cos(delta) * np.sin(ws)
    )
    return 0.408 * ra


def hargreaves_et0(tmax: np.ndarray, tmin: np.ndarray, ra_mm: np.ndarray) -> np.ndarray:
    """ET0 (mm/kun) = 0.0023 * Ra * (Tmean + 17.8) * sqrt(Tmax - Tmin), Tmean = (Tmax+Tmin)/2; manfiy bo'lmaydi."""
    tmean = (tmax + tmin) / 2.0
    et0 = 0.0023 * ra_mm * (tmean + 17.8) * np.sqrt(np.maximum(tmax - tmin, 0.0))
    return np.maximum(et0, 0.0)


def days_in_year(year: int) -> int:
    return 366 if calendar.isleap(year) else 365


def year_metrics(
    dates: Sequence[date],
    tmax: np.ndarray,
    tmin: np.ndarray,
    tmean: np.ndarray,
    lat: np.ndarray,
    precip_mm: Optional[np.ndarray],
) -> Dict[str, np.ndarray]:
    """
    Bitta davr (yil yoki yilning boshidan oxirgi to'liq oygacha) uchun ko'rsatkichlar, har katak uchun.

    dates   : ketma-ket kunlar, 1-yanvardan boshlanadi
    tmax/tmin/tmean : (T, Y, X) degC; NaN = ma'lumot yo'q
    lat     : (Y,) kenglik gradusda
    precip_mm : (Y, X) davr bo'yicha jami yog'in mm yoki None/NaN (agar oylar to'liq bo'lmasa)

    Qaytaradi: PERIOD_KEYS massivlari (Y, X) + 'frost_free_ongoing' (bool),
    'last_spring_idx' (-1 = yo'q), 'first_autumn_idx' (T = yo'q) - kun indekslari.
    Biror kun NaN bo'lsa, unga bog'liq ko'rsatkich NaN (interpolyatsiya/to'ldirish yo'q).
    """
    T = len(dates)
    if T == 0:
        raise ValueError("kunlar ro'yxati bo'sh")
    if dates[0] != date(dates[0].year, 1, 1):
        raise ValueError("davr 1-yanvardan boshlanishi kerak")
    shape = tmax.shape[1:]
    nan = np.full(shape, np.nan, dtype=np.float64)

    month = np.array([d.month for d in dates])
    doy = np.array([d.timetuple().tm_yday for d in dates], dtype=np.float64)

    tmax = tmax.astype(np.float64)
    tmin = tmin.astype(np.float64)
    tmean = tmean.astype(np.float64)

    ok_t = ~(np.isnan(tmax) | np.isnan(tmin)).any(axis=0)     # Tmax va Tmin to'liq
    ok_mean = ~np.isnan(tmean).any(axis=0)

    out: Dict[str, np.ndarray] = {}
    out["t_mean_c"] = np.where(ok_mean, tmean.mean(axis=0), nan)

    ra = extraterrestrial_radiation_mm(lat[None, :, None], doy[:, None, None])  # (T, Y, 1)
    et0_daily = hargreaves_et0(tmax, tmin, ra)
    out["et0_mm"] = np.where(ok_t, et0_daily.sum(axis=0), nan)

    if precip_mm is None:
        precip = nan.copy()
    else:
        precip = np.asarray(precip_mm, dtype=np.float64)
    out["precip_mm"] = precip
    out["water_balance_mm"] = precip - out["et0_mm"]          # NaN tarqaladi

    gdd_daily = np.maximum(0.0, (tmax + tmin) / 2.0 - GDD_BASE_C)
    gdd_mask = np.isin(month, GDD_MONTHS)[:, None, None]
    out["gdd10"] = np.where(ok_t, np.where(gdd_mask, gdd_daily, 0.0).sum(axis=0), nan)
    out["hot_days_35"] = np.where(ok_t, (tmax > HOT_DAY_C).sum(axis=0).astype(np.float64), nan)

    frost = tmin < FROST_C                                    # NaN < 0 -> False (ok_t bilan niqoblanadi)
    idx = np.arange(T)[:, None, None]
    spring = frost & (month <= 6)[:, None, None]
    autumn = frost & (month >= 7)[:, None, None]
    last_spring = np.where(spring, idx, -1).max(axis=0)
    first_autumn = np.where(autumn, idx, T).min(axis=0)
    has_autumn = first_autumn < T
    start = last_spring + 1
    stop = np.where(has_autumn, first_autumn - 1, T - 1)
    ffd = np.maximum(0, stop - start + 1).astype(np.float64)
    out["frost_free_days"] = np.where(ok_t, ffd, nan)
    out["frost_free_ongoing"] = (~has_autumn) & (T < days_in_year(dates[0].year))
    out["last_spring_idx"] = last_spring
    out["first_autumn_idx"] = first_autumn
    out["_ok_t"] = ok_t
    return out


def mean_over_years(per_year: List[Dict[str, np.ndarray]], min_years: int = MIN_NORMALS_YEARS) -> Tuple[Dict[str, np.ndarray], Dict[str, np.ndarray]]:
    """Yillar bo'yicha o'rtacha. Yaroqli yillar soni min_years dan kam bo'lsa katak NaN. (o'rtacha, yillar soni)."""
    means: Dict[str, np.ndarray] = {}
    counts: Dict[str, np.ndarray] = {}
    for key in NORMAL_KEYS:
        # P10 sovuqsiz davr: yillik sovuqsiz kunlar qatorining 10-foizli kvantili (chiziqli interpolyatsiya)
        stack = np.stack([p["frost_free_days" if key == P10_KEY else key] for p in per_year], axis=0)
        valid = ~np.isnan(stack)
        n = valid.sum(axis=0)
        with np.errstate(invalid="ignore", divide="ignore"), warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            if key == P10_KEY:
                m = np.nanpercentile(stack, FROST_RELIABILITY_PCT, axis=0)
            else:
                m = np.where(n > 0, np.where(valid, stack, 0.0).sum(axis=0) / np.maximum(n, 1), np.nan)
        means[key] = np.where(n >= min_years, m, np.nan)
        counts[key] = n
    return means, counts


def monthly_series(dates: Sequence[date], tmean: np.ndarray, monthly_tp: Dict[int, np.ndarray],
                   year: int, months: Sequence[int]) -> Tuple[np.ndarray, np.ndarray]:
    """
    Oylik qatorlar (ekin mavsumi hisobi uchun): (t_oylik[M,Y,X] degC, p_oylik[M,Y,X] mm).
    t_oylik - oy ichidagi kunlik o'rtachalarning o'rtachasi (oyda NaN bo'lsa NaN).
    p_oylik - oylik m/kun x 1000 x oydagi kunlar (oy yetishmasa NaN; manfiy shovqin 0 ga qirqiladi).
    """
    month_arr = np.array([d.month for d in dates])
    shape = tmean.shape[1:]
    t_out, p_out = [], []
    for m in months:
        sel = month_arr == m
        t_out.append(tmean[sel].astype(np.float64).mean(axis=0) if sel.any() else np.full(shape, np.nan))
        tp = monthly_tp.get(m)
        if tp is None:
            p_out.append(np.full(shape, np.nan))
        else:
            p_out.append(np.maximum(tp.astype(np.float64), 0.0) * 1000.0 * calendar.monthrange(year, m)[1])
    return np.stack(t_out, axis=0), np.stack(p_out, axis=0)


def monthly_extras(dates: Sequence[date], tmax: np.ndarray, tmin: np.ndarray, lat: np.ndarray,
                   months: Sequence[int]) -> Tuple[np.ndarray, np.ndarray]:
    """
    Oylik qo'shimcha qatorlar: (et0_oylik[M,Y,X] mm, issiq_kunlar[M,Y,X] kun).
    et0_oylik - oydagi kunlik Hargreaves-Samani ET0 yig'indisi; issiq_kunlar - Tmax > HOT_DAY_C bo'lgan kunlar soni.
    Oyda biror kunning Tmax/Tmin qiymati NaN bo'lsa (yoki oy kunlarda yo'q bo'lsa) ikkalasi ham NaN (to'ldirilmaydi).
    """
    month_arr = np.array([d.month for d in dates])
    doy = np.array([d.timetuple().tm_yday for d in dates], dtype=np.float64)
    shape = tmax.shape[1:]
    tmax = tmax.astype(np.float64)
    tmin = tmin.astype(np.float64)
    ra = extraterrestrial_radiation_mm(lat[None, :, None], doy[:, None, None])
    with np.errstate(invalid="ignore"):
        et0_daily = hargreaves_et0(tmax, tmin, ra)
        hot_daily = (tmax > HOT_DAY_C).astype(np.float64)
    e_out, h_out = [], []
    for m in months:
        sel = month_arr == m
        if not sel.any():
            e_out.append(np.full(shape, np.nan))
            h_out.append(np.full(shape, np.nan))
            continue
        ok = ~(np.isnan(tmax[sel]) | np.isnan(tmin[sel])).any(axis=0)
        e_out.append(np.where(ok, et0_daily[sel].sum(axis=0), np.nan))
        h_out.append(np.where(ok, hot_daily[sel].sum(axis=0), np.nan))
    return np.stack(e_out, axis=0), np.stack(h_out, axis=0)


def monthly_hot_extra(dates: Sequence[date], tmax: np.ndarray, tmin: np.ndarray, months: Sequence[int],
                      chegaralar: Sequence[int] = ISSIQ_CHEGARALAR) -> Dict[int, np.ndarray]:
    """
    T14: {chegara: issiq_kunlar[M,Y,X]} - oyda Tmax > chegara (qat'iy) bo'lgan kunlar soni.
    Hisob monthly_extras dagi "h" bilan bir xil usulda: oyda biror kunning Tmax/Tmin qiymati NaN bo'lsa
    (yoki oy kunlarda yo'q bo'lsa) NaN (to'ldirilmaydi).
    """
    month_arr = np.array([d.month for d in dates])
    shape = tmax.shape[1:]
    tmax = tmax.astype(np.float64)
    tmin = tmin.astype(np.float64)
    out: Dict[int, List[np.ndarray]] = {c: [] for c in chegaralar}
    for m in months:
        sel = month_arr == m
        if not sel.any():
            for c in chegaralar:
                out[c].append(np.full(shape, np.nan))
            continue
        ok = ~(np.isnan(tmax[sel]) | np.isnan(tmin[sel])).any(axis=0)
        for c in chegaralar:
            with np.errstate(invalid="ignore"):
                kunlar = (tmax[sel] > c).sum(axis=0).astype(np.float64)
            out[c].append(np.where(ok, kunlar, np.nan))
    return {c: np.stack(v, axis=0) for c, v in out.items()}


def mean_over_years_array(per_year: List[np.ndarray], min_years: int = MIN_NORMALS_YEARS) -> np.ndarray:
    """(M,Y,X) massivlarning yillar bo'yicha o'rtachasi; yaroqli yil < min_years bo'lsa NaN."""
    stack = np.stack(per_year, axis=0)
    valid = ~np.isnan(stack)
    n = valid.sum(axis=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        m = np.where(n > 0, np.where(valid, stack, 0.0).sum(axis=0) / np.maximum(n, 1), np.nan)
    return np.where(n >= min_years, m, np.nan)


def monthly_precip_to_period_mm(monthly_m_per_day: Dict[int, np.ndarray], year: int, months: Sequence[int]) -> np.ndarray:
    """
    Oylik o'rtacha 'total_precipitation' (m/kun, ERA5-Land monthly means) -> davr bo'yicha jami mm.
    Har oy: qiymat * 1000 * oydagi kunlar. Biror oy yetishmasa butun yog'in NaN (to'qilmaydi).
    Manfiy (modeldagi mayda shovqin) 0 ga qirqiladi.
    """
    total = None
    for m in months:
        arr = monthly_m_per_day.get(m)
        if arr is None:
            first = next(iter(monthly_m_per_day.values()), None)
            shape = first.shape if first is not None else (1, 1)
            return np.full(shape, np.nan)
        mm = np.maximum(arr.astype(np.float64), 0.0) * 1000.0 * calendar.monthrange(year, m)[1]
        total = mm if total is None else total + mm
    return total


# ---------------------------------------------------------------------------
# 2. NetCDF o'qish (xom CDS fayllari)
# ---------------------------------------------------------------------------

def _maybe_unzip(path: str) -> str:
    """CDS ba'zan zip qaytaradi (har o'zgaruvchi uchun bitta .nc). Zip bo'lsa .nc ni ochib yo'lini qaytaradi."""
    with open(path, "rb") as f:
        magic = f.read(4)
    if magic[:2] != b"PK":
        return path
    out_dir = path + "_unzipped"
    os.makedirs(out_dir, exist_ok=True)
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if n.lower().endswith(".nc")]
        if len(names) != 1:
            raise ValueError(f"{path}: zip ichida bitta .nc kutilgan edi, topildi: {z.namelist()}")
        z.extract(names[0], out_dir)
        return os.path.join(out_dir, names[0])


def _pick(ds, candidates: Sequence[str], what: str) -> str:
    for c in candidates:
        if c in ds.dims or c in ds.coords or c in ds.variables:
            return c
    raise ValueError(f"NetCDF faylda {what} o'lchami topilmadi (izlangan: {candidates}; bor: {list(ds.dims)})")


def read_cube(path: str) -> Tuple[np.ndarray, np.ndarray, np.ndarray, Optional[np.ndarray], str]:
    """
    Bitta o'zgaruvchili NetCDF -> (data[T,Y,X] float32, lat[Y] o'sish tartibida, lon[X] o'sish tartibida,
    times[T] yoki None, birlik matni). Birliklar o'zgartirilmaydi (chaqiruvchi hal qiladi).
    Vaqt o'lchami bo'lmasa (statik maydon) times=None, data (1,Y,X).
    """
    import xarray as xr

    real = _maybe_unzip(path)
    ds = xr.open_dataset(real)
    try:
        names = [v for v in ds.data_vars if ds[v].ndim >= 2]
        if len(names) != 1:
            raise ValueError(f"{real}: bitta o'zgaruvchi kutilgan edi, topildi: {names}")
        da = ds[names[0]]
        lat_name = _pick(ds, ["latitude", "lat"], "kenglik")
        lon_name = _pick(ds, ["longitude", "lon"], "uzunlik")
        time_name = next((c for c in ("valid_time", "time", "date") if c in da.dims), None)
        for extra in [d for d in da.dims if d not in (lat_name, lon_name, time_name)]:
            if da.sizes[extra] != 1:
                raise ValueError(f"{real}: kutilmagan o'lcham '{extra}' (o'lchami {da.sizes[extra]})")
            da = da.isel({extra: 0}, drop=True)
        da = da.sortby(lat_name).sortby(lon_name)
        if time_name:
            da = da.sortby(time_name).transpose(time_name, lat_name, lon_name)
            times = np.asarray(da[time_name].values)
            data = np.asarray(da.values, dtype=np.float32)
        else:
            da = da.transpose(lat_name, lon_name)
            times = None
            data = np.asarray(da.values, dtype=np.float32)[None, ...]
        units = str(da.attrs.get("units", ""))
        lat = np.asarray(da[lat_name].values, dtype=np.float64)
        lon = np.asarray(da[lon_name].values, dtype=np.float64)
        data = data.copy()
    finally:
        ds.close()
    return data, lat, lon, times, units


def to_celsius(data: np.ndarray, units: str) -> np.ndarray:
    """Kelvin -> degC. Birlik atributi bo'lmasa qiymatlar kattaligiga qaraladi (O'zbekistonda K > 200)."""
    u = units.strip().lower()
    if u in ("k", "kelvin"):
        return data - 273.15
    if u in ("c", "degc", "degree_celsius", "celsius", "°c"):
        return data
    finite = data[np.isfinite(data)]
    if finite.size and float(np.nanmean(finite)) > 150.0:
        return data - 273.15
    return data


def _dates_of(times: np.ndarray) -> List[date]:
    return [t.astype("datetime64[D]").astype(object) for t in times]


def expected_dates(year: int, months: Sequence[int]) -> List[date]:
    out: List[date] = []
    for m in months:
        for d in range(1, calendar.monthrange(year, m)[1] + 1):
            out.append(date(year, m, d))
    return out


def load_daily_stat(paths: Sequence[str], exp_dates: List[date]) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Kunlik statistika fayl(lar)i -> (degC[T,Y,X], lat, lon). Kunlar soni va sanalari kutilganga to'liq mos bo'lishi shart:
    CDS ba'zan kunlik o'rniga soatlik qiymat qaytargan holatlar bo'lgan (ECMWF forum), shuni ushlaymiz.
    """
    cubes, times_all = [], []
    lat = lon = None
    for p in paths:
        data, la, lo, times, units = read_cube(p)
        if times is None:
            raise ValueError(f"{p}: vaqt o'lchami yo'q")
        cubes.append(to_celsius(data, units))
        times_all.append(times)
        if lat is None:
            lat, lon = la, lo
        elif not (np.allclose(lat, la) and np.allclose(lon, lo)):
            raise ValueError(f"{p}: panjara boshqa fayllardan farq qiladi")
    data = np.concatenate(cubes, axis=0)
    times = np.concatenate(times_all, axis=0)
    got = _dates_of(times)
    if len(got) == len(exp_dates) * 24:
        raise ValueError("CDS kunlik o'rniga SOATLIK qiymat qaytardi - so'rovni qayta yuboring (xom faylni o'chiring)")
    if got != exp_dates:
        raise ValueError(
            f"kunlar kutilganga mos emas: kutilgan {len(exp_dates)} kun ({exp_dates[0]}..{exp_dates[-1]}), "
            f"olingan {len(got)} kun ({got[0] if got else None}..{got[-1] if got else None})"
        )
    return data, lat, lon


def load_monthly_tp(path: str, year: int) -> Tuple[Dict[int, np.ndarray], np.ndarray, np.ndarray]:
    """Oylik o'rtacha total_precipitation (m/kun) -> {oy: (Y,X)} berilgan yil uchun."""
    data, lat, lon, times, _ = read_cube(path)
    if times is None:
        raise ValueError(f"{path}: vaqt o'lchami yo'q")
    out: Dict[int, np.ndarray] = {}
    for i, d in enumerate(_dates_of(times)):
        if d.year == year:
            out[d.month] = data[i]
    return out, lat, lon


def load_monthly_tp_years(path: str) -> Tuple[Dict[Tuple[int, int], np.ndarray], np.ndarray, np.ndarray]:
    data, lat, lon, times, _ = read_cube(path)
    if times is None:
        raise ValueError(f"{path}: vaqt o'lchami yo'q")
    out = {}
    for i, d in enumerate(_dates_of(times)):
        out[(d.year, d.month)] = data[i]
    return out, lat, lon


def load_elevation(path: str) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """geopotential (m2/s2) -> balandlik (m)."""
    data, lat, lon, _, _ = read_cube(path)
    return data[0].astype(np.float64) / 9.80665, lat, lon


# ---------------------------------------------------------------------------
# 3. CDS yuklab olish
# ---------------------------------------------------------------------------

def _days_all() -> List[str]:
    return [f"{d:02d}" for d in range(1, 32)]


def daily_request(stat: str, year: int, months: Sequence[int], area: List[float]) -> Dict[str, Any]:
    return {
        "variable": ["2m_temperature"],
        "year": str(year),
        "month": [f"{m:02d}" for m in months],
        "day": _days_all(),
        "daily_statistic": STATS[stat],
        "time_zone": TIME_ZONE,
        "frequency": "1_hourly",
        "area": list(area),
    }


def monthly_request(years: Sequence[int], months: Sequence[int], area: List[float]) -> Dict[str, Any]:
    return {
        "variable": ["total_precipitation"],
        "product_type": "monthly_averaged_reanalysis",
        "year": [str(y) for y in years],
        "month": [f"{m:02d}" for m in months],
        "time": "00:00",
        "data_format": "netcdf",
        "download_format": "unarchived",
        "area": list(area),
    }


def elevation_request(area: List[float]) -> Dict[str, Any]:
    return {
        "variable": ["geopotential"],
        "year": "2020", "month": "01", "day": "01", "time": "00:00",
        "data_format": "netcdf",
        "download_format": "unarchived",
        "area": list(area),
    }


def retrieve(client, dataset: str, request: Dict[str, Any], target: str) -> str:
    """Fayl allaqachon bor bo'lsa o'tkazib yuboradi (to'xtab qolgan yuklashni davom ettirish)."""
    if os.path.exists(target) and os.path.getsize(target) > 0:
        logger.info("mavjud, o'tkazildi: %s", os.path.basename(target))
        return target
    os.makedirs(os.path.dirname(target), exist_ok=True)
    tmp = target + ".part"
    logger.info("CDS so'rovi: %s -> %s", dataset, os.path.basename(target))
    client.retrieve(dataset, request, tmp)
    os.replace(tmp, target)
    return target


def daily_targets(workdir: str, year: int, months: Sequence[int], chunk: str) -> List[Tuple[str, Sequence[int]]]:
    """[(fayl nomi qismi, oylar)] - chunk='year' bo'lsa bitta so'rov, 'month' bo'lsa har oy alohida."""
    if chunk == "month":
        return [(f"{year}_{m:02d}", [m]) for m in months]
    return [(f"{year}_{months[0]:02d}-{months[-1]:02d}", list(months))]


def download_year(client, workdir: str, year: int, months: Sequence[int], chunk: str, area: List[float],
                  workers: int = 1) -> Dict[str, List[str]]:
    """
    Bir yil uchun Tmax/Tmin/Tmean fayllarini yuklaydi. {'max': [yo'llar], ...}
    workers > 1 bo'lsa uchala statistika parallel so'raladi (CDS navbatida kutish vaqti qo'shilmaydi).
    """
    def fetch_stat(stat: str) -> List[str]:
        out: List[str] = []
        for tag, ms in daily_targets(workdir, year, months, chunk):
            target = os.path.join(workdir, "daily", f"t2m_{stat}_{tag}.nc")
            retrieve(client, DAILY_DATASET, daily_request(stat, year, ms, area), target)
            out.append(target)
        return out

    stats = ["max", "min", "mean"]
    if workers and workers > 1:
        with ThreadPoolExecutor(max_workers=min(workers, len(stats))) as pool:
            futs = {stat: pool.submit(fetch_stat, stat) for stat in stats}
            return {stat: futs[stat].result() for stat in stats}
    return {stat: fetch_stat(stat) for stat in stats}


# ---------------------------------------------------------------------------
# 4. Natijani serializatsiya
# ---------------------------------------------------------------------------

def _num(v: float, nd: int) -> Optional[float]:
    if v is None or not np.isfinite(v):
        return None
    return round(float(v), nd)


def _int(v: float) -> Optional[int]:
    if v is None or not np.isfinite(v):
        return None
    return int(round(float(v)))


def cell_key(lat: float, lon: float) -> str:
    return f"{round(float(lat), 1):.1f},{round(float(lon), 1):.1f}"


def _write_gz_json(path: str, payload: Dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)


def _base_meta(kind: str) -> Dict[str, Any]:
    return {
        "version": FORMAT_VERSION,
        "kind": kind,
        "source": "ERA5-Land reanalysis (Copernicus Climate Change Service, Climate Data Store)",
        "datasets": [DAILY_DATASET, MONTHLY_DATASET, HOURLY_DATASET],
        "time_zone": TIME_ZONE,
        "et0_method": ET0_METHOD,
        "grid_step_deg": 0.1,
        "built_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def _monthly_cell(mon_t: Optional[np.ndarray], mon_p: Optional[np.ndarray], yi: int, xi: int,
                  mon_e: Optional[np.ndarray] = None, mon_h: Optional[np.ndarray] = None,
                  mon_hx: Optional[Dict[int, np.ndarray]] = None) -> Optional[Dict[str, Any]]:
    """
    Katakning oylik qatorlari {"t": harorat, "p": yog'in, "e": ET0 mm, "h": issiq kunlar} yoki hammasi bo'sh bo'lsa None.
    "e" va "h" faqat berilgan bo'lsa yoziladi (eski fayllarda yo'q).
    """
    if mon_t is None or mon_p is None:
        return None
    t = [_num(v, 2) for v in mon_t[:, yi, xi]]
    p = [_num(v, 1) for v in mon_p[:, yi, xi]]
    if all(v is None for v in t) and all(v is None for v in p):
        return None
    out: Dict[str, Any] = {"t": t, "p": p}
    if mon_e is not None:
        out["e"] = [_num(v, 1) for v in mon_e[:, yi, xi]]
    if mon_h is not None:
        out["h"] = [_num(v, 1) for v in mon_h[:, yi, xi]]
    for c, arr in (mon_hx or {}).items():
        out[f"h{c}"] = [_num(v, 1) for v in arr[:, yi, xi]]
    return out


def write_normals(path: str, means: Dict[str, np.ndarray], counts: Dict[str, np.ndarray],
                  lat: np.ndarray, lon: np.ndarray, elevation: Optional[np.ndarray],
                  start_year: int, end_year: int,
                  mon_t: Optional[np.ndarray] = None, mon_p: Optional[np.ndarray] = None,
                  mon_e: Optional[np.ndarray] = None, mon_h: Optional[np.ndarray] = None,
                  mon_hx: Optional[Dict[int, np.ndarray]] = None) -> int:
    cells: Dict[str, Any] = {}
    for yi, la in enumerate(lat):
        for xi, lo in enumerate(lon):
            m = {}
            for k in NORMAL_KEYS:
                v = means[k][yi, xi]
                m[k] = _num(v, 2)
            if all(v is None for v in m.values()):
                continue
            cell: Dict[str, Any] = {
                "m": m,
                "y": {k: int(counts[k][yi, xi]) for k in NORMAL_KEYS},
            }
            if elevation is not None and np.isfinite(elevation[yi, xi]):
                cell["elev"] = round(float(elevation[yi, xi]), 0)
            mon = _monthly_cell(mon_t, mon_p, yi, xi, mon_e, mon_h, mon_hx)
            if mon:
                cell["mon"] = mon
            cells[cell_key(la, lo)] = cell
    payload = _base_meta("normals")
    payload.update({
        "period": {"start": f"{start_year}-01-01", "end": f"{end_year}-12-31"},
        "years_total": end_year - start_year + 1,
        "min_years": MIN_NORMALS_YEARS,
        "cells": cells,
    })
    _write_gz_json(path, payload)
    return len(cells)


def write_recent(path: str, metrics: Dict[str, np.ndarray], dates: Sequence[date],
                 lat: np.ndarray, lon: np.ndarray,
                 mon_t: Optional[np.ndarray] = None, mon_p: Optional[np.ndarray] = None,
                 mon_e: Optional[np.ndarray] = None, mon_h: Optional[np.ndarray] = None,
                 mon_hx: Optional[Dict[int, np.ndarray]] = None) -> int:
    T = len(dates)
    cells: Dict[str, Any] = {}
    for yi, la in enumerate(lat):
        for xi, lo in enumerate(lon):
            m = {
                "t_mean_c": _num(metrics["t_mean_c"][yi, xi], 2),
                "precip_mm": _num(metrics["precip_mm"][yi, xi], 1),
                "et0_mm": _num(metrics["et0_mm"][yi, xi], 1),
                "water_balance_mm": _num(metrics["water_balance_mm"][yi, xi], 1),
                "gdd10": _num(metrics["gdd10"][yi, xi], 1),
                "frost_free_days": _int(metrics["frost_free_days"][yi, xi]),
                "hot_days_35": _int(metrics["hot_days_35"][yi, xi]),
                "frost_free_ongoing": None, "last_spring_frost": None, "first_autumn_frost": None,
            }
            if bool(metrics["_ok_t"][yi, xi]):
                ls = int(metrics["last_spring_idx"][yi, xi])
                fa = int(metrics["first_autumn_idx"][yi, xi])
                m["frost_free_ongoing"] = bool(metrics["frost_free_ongoing"][yi, xi])
                m["last_spring_frost"] = dates[ls].isoformat() if ls >= 0 else None
                m["first_autumn_frost"] = dates[fa].isoformat() if fa < T else None
            mon = _monthly_cell(mon_t, mon_p, yi, xi, mon_e, mon_h, mon_hx)
            if all(v is None for k, v in m.items() if k in PERIOD_KEYS) and not mon:
                continue
            cell = {"m": m}
            if mon:
                cell["mon"] = mon
            cells[cell_key(la, lo)] = cell
    payload = _base_meta("recent")
    payload.update({
        "year": dates[0].year,
        "period": {"start": dates[0].isoformat(), "end": dates[-1].isoformat()},
        "days": T,
        "cells": cells,
    })
    _write_gz_json(path, payload)
    return len(cells)


# ---------------------------------------------------------------------------
# 5. Buyruqlar
# ---------------------------------------------------------------------------

def _make_client():
    try:
        import cdsapi
    except ImportError:
        sys.exit("cdsapi o'rnatilmagan: pip install -r requirements-build.txt")
    return cdsapi.Client()


def build_normals(client, workdir: str, out_dir: str, chunk: str = "year", workers: int = 3,
                  years: Optional[Sequence[int]] = None, area: Optional[List[float]] = None,
                  with_elevation: bool = True) -> str:
    years = list(years or range(NORMALS_START_YEAR, NORMALS_END_YEAR + 1))
    area = area or AREA
    months = list(range(1, 13))
    start_year, end_year = years[0], years[-1]

    # --- yuklash (parallel) ---
    tp_path = os.path.join(workdir, "monthly", f"tp_{start_year}-{end_year}.nc")
    retrieve(client, MONTHLY_DATASET, monthly_request(years, months, area), tp_path)
    elev = None
    if with_elevation:
        try:
            elev_path = os.path.join(workdir, "static", "geopotential.nc")
            retrieve(client, HOURLY_DATASET, elevation_request(area), elev_path)
            elev, elat, elon = load_elevation(elev_path)
        except Exception as e:  # noqa: BLE001
            logger.warning("Balandlik yuklanmadi (muhim emas, None bo'ladi): %s", e)
            elev = None

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futs = {y: pool.submit(download_year, client, workdir, y, months, chunk, area) for y in years}
        year_paths = {y: f.result() for y, f in futs.items()}

    # --- hisoblash (yil-yilma-yil, xotirani tejash) ---
    tp_all, tlat, tlon = load_monthly_tp_years(tp_path)
    per_year: List[Dict[str, np.ndarray]] = []
    mon_t_years: List[np.ndarray] = []
    mon_p_years: List[np.ndarray] = []
    mon_e_years: List[np.ndarray] = []
    mon_h_years: List[np.ndarray] = []
    mon_hx_years: List[Dict[int, np.ndarray]] = []
    lat = lon = None
    for y in years:
        dates = expected_dates(y, months)
        tmax, la, lo = load_daily_stat(year_paths[y]["max"], dates)
        tmin, _, _ = load_daily_stat(year_paths[y]["min"], dates)
        tmean, _, _ = load_daily_stat(year_paths[y]["mean"], dates)
        if lat is None:
            lat, lon = la, lo
            if not (np.allclose(lat, tlat) and np.allclose(lon, tlon)):
                raise ValueError("oylik yog'in panjarasi kunlik harorat panjarasidan farq qiladi")
            if elev is not None and elev.shape != (len(lat), len(lon)):
                logger.warning("Balandlik panjarasi mos emas - e'tiborga olinmaydi")
                elev = None
        precip = monthly_precip_to_period_mm({m: tp_all[(y, m)] for m in months if (y, m) in tp_all}, y, months)
        per_year.append(year_metrics(dates, tmax, tmin, tmean, lat, precip))
        mt, mp = monthly_series(dates, tmean, {m: tp_all[(y, m)] for m in months if (y, m) in tp_all}, y, months)
        me, mh = monthly_extras(dates, tmax, tmin, lat, months)
        mon_t_years.append(mt)
        mon_p_years.append(mp)
        mon_e_years.append(me)
        mon_h_years.append(mh)
        mon_hx_years.append(monthly_hot_extra(dates, tmax, tmin, months))
        logger.info("%d-yil hisoblandi", y)

    means, counts = mean_over_years(per_year)
    mon_t = mean_over_years_array(mon_t_years)
    mon_p = mean_over_years_array(mon_p_years)
    mon_e = mean_over_years_array(mon_e_years)
    mon_h = mean_over_years_array(mon_h_years)
    mon_hx = {c: mean_over_years_array([d[c] for d in mon_hx_years]) for c in ISSIQ_CHEGARALAR}
    path = os.path.join(out_dir, "normals_1991_2020.json.gz")
    n = write_normals(path, means, counts, lat, lon, elev, start_year, end_year, mon_t, mon_p, mon_e, mon_h, mon_hx)
    logger.info("Me'yor fayli yozildi: %s (%d katak)", path, n)
    return path


def last_complete_month(today: date) -> Tuple[int, int]:
    first = today.replace(day=1)
    prev = first - timedelta(days=1)
    return prev.year, prev.month


def build_recent(client, workdir: str, out_dir: str, year: int, through_month: int, chunk: str = "month",
                 area: Optional[List[float]] = None, workers: int = 1, from_month: int = 1) -> str:
    """
    year-from_month (standart: yanvar) dan through_month oxirigacha (to'liq oylar). Yog'in oylik bo'lgani uchun davr oy oxirigacha.
    from_month > 1 bo'lsa faqat shu oylar CDS dan so'raladi; oylik qatorlar baribir kalendar oyi bo'yicha
    (through_month uzunlikda, so'ralmagan oylar None), davr bo'yicha yillik ko'rsatkichlar esa hisoblanmaydi (None).
    """
    area = area or AREA
    if not (1 <= from_month <= through_month <= 12):
        raise ValueError(f"oylar oralig'i noto'g'ri: from={from_month}, through={through_month}")
    months = list(range(from_month, through_month + 1))
    paths = download_year(client, workdir, year, months, chunk, area, workers=workers)
    tp_path = os.path.join(workdir, "monthly", f"tp_{year}_{from_month:02d}-{through_month:02d}.nc")
    retrieve(client, MONTHLY_DATASET, monthly_request([year], months, area), tp_path)

    dates = expected_dates(year, months)
    tmax, lat, lon = load_daily_stat(paths["max"], dates)
    tmin, _, _ = load_daily_stat(paths["min"], dates)
    tmean, _, _ = load_daily_stat(paths["mean"], dates)
    tp, tlat, tlon = load_monthly_tp(tp_path, year)
    if not (np.allclose(lat, tlat) and np.allclose(lon, tlon)):
        raise ValueError("oylik yog'in panjarasi kunlik harorat panjarasidan farq qiladi")
    all_months = list(range(1, through_month + 1))   # oylik qatorlar kalendar oyi bo'yicha; so'ralmagan oy -> NaN
    if from_month == 1:
        precip = monthly_precip_to_period_mm(tp, year, months)
        metrics = year_metrics(dates, tmax, tmin, tmean, lat, precip)
    else:
        # yillik ko'rsatkichlar 1-yanvardan boshlanmaydigan davr uchun ma'noga ega emas: to'qilmaydi
        nan = np.full(tmax.shape[1:], np.nan)
        metrics = {k: nan.copy() for k in PERIOD_KEYS}
        metrics["_ok_t"] = np.zeros(nan.shape, dtype=bool)
    mon_t, mon_p = monthly_series(dates, tmean, tp, year, all_months)
    mon_e, mon_h = monthly_extras(dates, tmax, tmin, lat, all_months)
    mon_hx = monthly_hot_extra(dates, tmax, tmin, all_months)
    path = os.path.join(out_dir, f"recent_{year}.json.gz")
    n = write_recent(path, metrics, dates, lat, lon, mon_t, mon_p, mon_e, mon_h, mon_hx)
    logger.info("Joriy yil fayli yozildi: %s (%d katak, %s..%s)", path, n, dates[0], dates[-1])
    return path


def sanity_report(path: str) -> List[str]:
    """Yozilgan fayldagi qiymatlar fizik jihatdan mantiqiymi - ogohlantirishlar ro'yxati (bo'sh = muammo yo'q)."""
    with gzip.open(path, "rt", encoding="utf-8") as f:
        data = json.load(f)
    limits = {
        "t_mean_c": (-15, 35), "precip_mm": (0, 3000), "et0_mm": (300, 3000), "gdd10": (0, 6000),
        "frost_free_days": (0, 366), "hot_days_35": (0, 366), P10_KEY: (0, 366),
    }
    if data.get("kind") == "recent":
        # qisman yil (masalan yanvar-mart): yig'indilarning pastki chegarasi yillikdan kichik bo'ladi, harorat oralig'i kengroq
        limits = {k: ((-30, 40) if k == "t_mean_c" else (0, hi)) for k, (lo, hi) in limits.items()}
    warns: List[str] = []
    for key, cell in data["cells"].items():
        for k, (lo, hi) in limits.items():
            v = cell["m"].get(k)
            if v is not None and not (lo <= v <= hi):
                warns.append(f"{key}: {k}={v} oraliqdan tashqarida [{lo}, {hi}]")
    return warns[:50]


def smoke(client, workdir: str, area: List[float]) -> int:
    """3 ta kichik so'rov (Toshkent atrofi): format, birlik va kunlar soni to'g'riligini tekshirish."""
    small = [41.6, 69.0, 41.0, 69.6]
    ok = True
    # 1) kunlik harorat (2020 yanvar)
    dates = expected_dates(2020, [1])
    got = {}
    for stat in STATS:
        target = os.path.join(workdir, "smoke", f"t2m_{stat}_2020_01.nc")
        retrieve(client, DAILY_DATASET, daily_request(stat, 2020, [1], small), target)
        data, lat, lon = load_daily_stat([target], dates)
        got[stat] = data
        print(f"[kunlik {stat}] shakl={data.shape} min={np.nanmin(data):.1f} max={np.nanmax(data):.1f} degC")
    if not (np.nanmean(got["min"]) <= np.nanmean(got["mean"]) <= np.nanmean(got["max"])):
        print("XATO: Tmin <= Tmean <= Tmax shart buzildi (CDS xatosi bo'lishi mumkin)")
        ok = False
    # 2) oylik yog'in
    target = os.path.join(workdir, "smoke", "tp_2020_01-12.nc")
    retrieve(client, MONTHLY_DATASET, monthly_request([2020], list(range(1, 13)), small), target)
    tp, _, _ = load_monthly_tp(target, 2020)
    mm = monthly_precip_to_period_mm(tp, 2020, list(range(1, 13)))
    print(f"[oylik yog'in] 2020 yillik yog'in: min={np.nanmin(mm):.0f} max={np.nanmax(mm):.0f} mm "
          f"(Toshkent atrofi uchun ~300-600 mm kutiladi)")
    # 3) balandlik
    target = os.path.join(workdir, "smoke", "geopotential.nc")
    retrieve(client, HOURLY_DATASET, elevation_request(small), target)
    elev, _, _ = load_elevation(target)
    print(f"[balandlik] min={np.nanmin(elev):.0f} max={np.nanmax(elev):.0f} m (Toshkent ~ 430-480 m, tog' oldi baland)")
    print("SMOKE: OK" if ok else "SMOKE: MUAMMO BOR")
    return 0 if ok else 1


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="ERA5-Land (Copernicus CDS) dan iqlim fayllarini qurish")
    ap.add_argument("--target", choices=["normals", "recent"], help="nimani qurish")
    ap.add_argument("--smoke", action="store_true", help="kichik tekshiruv so'rovlari")
    ap.add_argument("--year", type=int, help="recent uchun yil (standart: joriy yil)")
    ap.add_argument("--through", help="recent uchun oxirgi to'liq oy, YYYY-MM (standart: o'tgan oy)")
    ap.add_argument("--from", dest="from_", help="recent uchun birinchi oy, YYYY-MM (standart: yanvar)")
    ap.add_argument("--workdir", default="climate_raw", help="xom CDS fayllari papkasi")
    ap.add_argument("--out", default="climate_data", help="tayyor fayllar papkasi")
    ap.add_argument("--chunk", choices=["year", "month"], default=None,
                    help="so'rov o'lchami (standart: normals=year, recent=month). year xato bersa month ni sinang")
    ap.add_argument("--workers", type=int, default=3, help="parallel CDS so'rovlari")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    if not args.smoke and not args.target:
        ap.error("--target yoki --smoke kerak")
    client = _make_client()
    if args.smoke:
        return smoke(client, args.workdir, AREA)
    if args.target == "normals":
        path = build_normals(client, args.workdir, args.out, chunk=args.chunk or "year", workers=args.workers)
    else:
        today = datetime.now(timezone(timedelta(hours=5))).date()
        if args.through:
            ty, tm = (int(x) for x in args.through.split("-"))
        else:
            ty, tm = last_complete_month(today)
        year = args.year or ty
        if not args.through and year != ty:
            tm = 12                       # o'tgan yil: butun yil
        if year > ty or (year == ty and tm < 1):
            sys.exit("bu yil uchun to'liq oy hali yo'q")
        fm = 1
        if args.from_:
            try:
                fy, fm = (int(x) for x in args.from_.split("-"))
            except ValueError:
                sys.exit(f"--from formati YYYY-MM bo'lishi kerak: {args.from_}")
            if not 1 <= fm <= 12:
                sys.exit(f"--from oyi 1..12 bo'lishi kerak: {args.from_}")
            if fy != year:
                sys.exit(f"--from yili ({fy}) --year ({year}) bilan bir xil bo'lishi kerak")
            if fm > tm:
                sys.exit(f"--from ({args.from_}) oxirgi oydan ({year}-{tm:02d}) keyin bo'lishi mumkin emas")
        path = build_recent(client, args.workdir, args.out, year, tm, chunk=args.chunk or "month",
                            workers=args.workers, from_month=fm)
    for w in sanity_report(path):
        print("OGOHLANTIRISH:", w)
    return 0


if __name__ == "__main__":
    sys.exit(main())
