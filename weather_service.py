"""
Ob-havo / iqlim xizmati (FAQAT Copernicus: ERA5-Land, Climate Data Store)

Veb-ilova CDS ga so'rov yubormaydi. CDS so'rovlari navbat bilan ishlaydi, shuning uchun iqlim ko'rsatkichlari
oldindan `scripts/build_climatology.py` bilan hisoblanib, kichik fayllarga yoziladi va shu yerda o'qiladi:

  climate_data/normals_1991_2020.json.gz  - 1991-2020 ko'p yillik o'rtacha (iqlim me'yori)
  climate_data/recent_<yil>.json.gz       - joriy yil 1-yanvardan oxirgi to'liq oygacha
  climate_data/forecast_<yil>_<oy>.json.gz - C3S mavsumiy prognozi (ECMWF SEAS5), boshlanish oyidan 6 oy
                                             (scripts/build_forecast.py quradi)

Nima beradi:
  - normals: ekin tavsiyasi uchun YILLIK iqlim me'yori (foydalanuvchiga shu ishlatilgani aytilishi kerak)
  - recent : joriy yil (masalan 2026) ko'rsatkichlari - issiqlik tendensiyasini ko'rish uchun

MUHIM: bu stansiya o'lchovi emas, ERA5-Land reanalizi (model bahosi, panjara ~11 km).
Hech qanday yetishmagan qiymat to'qilmaydi: ma'lumot yo'q bo'lsa ko'rsatkich None bo'ladi,
fayl yo'q/buzuq bo'lsa bo'lim {"available": False, ...} qaytaradi va xabar "Ob-havo ma'lumotlari yuklanmadi".
"""

import gzip
import json
import logging
import math
import os
import threading
from datetime import date, datetime, timedelta, timezone
import re
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("weather")

CLIMATE_DIR = os.environ.get(
    "CLIMATE_DATA_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "climate_data")
)
NORMALS_FILENAME = "normals_1991_2020.json.gz"
RECENT_FILENAME_FMT = "recent_{year}.json.gz"
FORECAST_FILENAME_FMT = "forecast_{year}_{month:02d}.json.gz"
_FORECAST_RE = re.compile(r"^forecast_(\d{4})_(\d{2})\.json\.gz$")
SUPPORTED_VERSION = 1

PERIOD_KEYS = ["t_mean_c", "precip_mm", "et0_mm", "water_balance_mm", "gdd10", "frost_free_days", "hot_days_35"]
# frost_free_days_p10: sovuqsiz davrning 10-foizli kvantili (10 yilning 9 tasida kamida shuncha kun); faqat me'yorda
NORMAL_KEYS = PERIOD_KEYS + ["frost_free_days_p10"]
RECENT_KEYS = PERIOD_KEYS + ["frost_free_ongoing", "last_spring_frost", "first_autumn_frost"]

UNAVAILABLE_MESSAGE = "Ob-havo ma'lumotlari yuklanmadi"

SOURCE_INFO = {
    "name": "ERA5-Land reanalizi (Copernicus Climate Change Service, Climate Data Store)",
    "type": "model asosidagi reanaliz (stansiya o'lchovi emas)",
    "resolution": "~11 km (0.1 daraja)",
    "datasets": [
        "derived-era5-land-daily-statistics (kunlik Tmax/Tmin/Tmean, UTC+05:00)",
        "reanalysis-era5-land-monthly-means (oylik yog'in)",
    ],
    "et0_method": "Hargreaves-Samani (FAO-56, tenglama 52), Tmax/Tmin dan hisoblangan; ERA5-Land da tayyor ET0 yo'q",
    "citations": [
        "Muñoz Sabater, J. (2019). ERA5-Land hourly data from 1950 to present. Copernicus Climate Change Service (C3S) "
        "Climate Data Store (CDS). doi:10.24381/cds.e2161bac",
        "Muñoz Sabater, J. (2019). ERA5-Land monthly averaged data from 1950 to present. Copernicus Climate Change "
        "Service (C3S) Climate Data Store (CDS). doi:10.24381/cds.68d2bb30",
    ],
    "attribution": "Generated using Copernicus Climate Change Service information",
}


FORECAST_SOURCE_INFO = {
    "name": "C3S mavsumiy prognozi: ECMWF SEAS5 (Copernicus Climate Change Service, Climate Data Store)",
    "type": "dinamik model prognozi, ansambl o'rtachasi (kuzatuv emas; noaniqligi katta)",
    "resolution": "~100 km (1 daraja)",
    "datasets": ["seasonal-monthly-single-levels (oylik o'rtacha: 2 m harorat, Tmax/Tmin, yog'in)"],
    "et0_method": "Hargreaves-Samani, oylik Tmax/Tmin o'rtachasidan",
    "bias_correction": "yo'q (xom model qiymati)",
    "citations": [
        "Copernicus Climate Change Service, Climate Data Store (2018). Seasonal forecast monthly statistics on "
        "single levels. Copernicus Climate Change Service (C3S) Climate Data Store (CDS). doi:10.24381/cds.68dd14c3",
    ],
    "attribution": "Generated using Copernicus Climate Change Service information",
}


class WeatherUnavailable(Exception):
    """Ob-havo ma'lumotini olib bo'lmaganda. kind: no_data | bad_response"""

    def __init__(self, kind: str, message: str):
        super().__init__(message)
        self.kind = kind
        self.message = message


# ---------------------------------------------------------------------------
# Fayllarni o'qish (o'zgarsa qayta yuklanadi: recent fayl har oy yangilanadi, server qayta ishga tushmaydi)
# ---------------------------------------------------------------------------

_LOCK = threading.Lock()
_FILE_CACHE: Dict[str, Tuple[Tuple[float, int], Dict[str, Any]]] = {}


def clear_weather_cache() -> None:
    """Xotiradagi fayl keshini tozalash (testlar uchun)."""
    with _LOCK:
        _FILE_CACHE.clear()


def _load_file(path: str, kind: str) -> Dict[str, Any]:
    try:
        st = os.stat(path)
    except FileNotFoundError:
        raise WeatherUnavailable("no_data", f"iqlim fayli topilmadi: {os.path.basename(path)} (scripts/build_climatology.py ni ishga tushiring)")
    except OSError as e:
        raise WeatherUnavailable("bad_response", f"iqlim fayli o'qilmadi: {e}")

    sig = (st.st_mtime, st.st_size)
    with _LOCK:
        hit = _FILE_CACHE.get(path)
        if hit and hit[0] == sig:
            return hit[1]
    try:
        with gzip.open(path, "rt", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:  # noqa: BLE001
        logger.warning("Iqlim fayli buzuq (%s): %s", path, e)
        raise WeatherUnavailable("bad_response", f"iqlim fayli buzuq: {os.path.basename(path)}")
    if (
        not isinstance(data, dict)
        or data.get("version") != SUPPORTED_VERSION
        or data.get("kind") != kind
        or not isinstance(data.get("cells"), dict)
        or not isinstance(data.get("period"), dict)
    ):
        raise WeatherUnavailable("bad_response", f"iqlim fayli formati kutilganga mos emas: {os.path.basename(path)}")
    with _LOCK:
        _FILE_CACHE[path] = (sig, data)
    return data


def _cell(lat: float, lon: float) -> Tuple[float, float]:
    """ERA5-Land panjara katagi markazi (0.1 daraja)."""
    return (round(lat, 1), round(lon, 1))


def _key(cell: Tuple[float, float]) -> str:
    return f"{cell[0]:.1f},{cell[1]:.1f}"


def _unavailable(e: WeatherUnavailable) -> Dict[str, Any]:
    return {"available": False, "reason": e.kind, "detail": e.message, "message": UNAVAILABLE_MESSAGE}


# ---------------------------------------------------------------------------
# Bo'limlar
# ---------------------------------------------------------------------------

def get_normals(cell: Tuple[float, float]) -> Tuple[Dict[str, Any], Optional[float]]:
    """1991-2020 me'yor bo'limi. Katak fayilda bo'lmasa (masalan suv/ERA5-Land maskasi) - no_data."""
    data = _load_file(os.path.join(CLIMATE_DIR, NORMALS_FILENAME), "normals")
    entry = data["cells"].get(_key(cell))
    if not entry or not isinstance(entry.get("m"), dict):
        raise WeatherUnavailable("no_data", f"bu nuqta uchun ERA5-Land katagi ({_key(cell)}) me'yor faylida yo'q")
    metrics = {k: entry["m"].get(k) for k in NORMAL_KEYS}
    if all(v is None for v in metrics.values()):
        raise WeatherUnavailable("no_data", "1991-2020 me'yorini hisoblash uchun ma'lumot yetarli emas")
    section = {
        "available": True,
        "period": data["period"],
        "years_total": data.get("years_total"),
        "years_used": {k: (entry.get("y") or {}).get(k) for k in NORMAL_KEYS},
        "metrics": metrics,
        "monthly": entry.get("mon"),      # {"t": [12 oy degC], "p": [12 oy mm], "e": [12 oy ET0 mm], "h": [12 oy issiq kun]} yoki None
    }
    return section, entry.get("elev")


def get_year(cell: Tuple[float, float], year: int) -> Tuple[Dict[str, Any], Optional[float]]:
    """
    Berilgan yil bo'limi (recent_<yil>.json.gz). Fayl boshqa yilga tegishli bo'lsa (eskirgan/noto'g'ri) - no_data:
    boshqa yilni so'ralgan yil deb ko'rsatmaymiz.
    """
    path = os.path.join(CLIMATE_DIR, RECENT_FILENAME_FMT.format(year=year))
    data = _load_file(path, "recent")
    if data.get("year") != year:
        raise WeatherUnavailable("no_data", f"{year}-yil uchun fayl yangilanmagan (faylda {data.get('year')}-yil)")
    entry = data["cells"].get(_key(cell))
    if not entry or not isinstance(entry.get("m"), dict):
        raise WeatherUnavailable("no_data", f"bu nuqta uchun ERA5-Land katagi ({_key(cell)}) {year}-yil faylida yo'q")
    metrics = {k: entry["m"].get(k) for k in RECENT_KEYS}
    section = {
        "available": True,
        "period": data["period"],
        "days": data.get("days"),
        "metrics": metrics,
        "monthly": entry.get("mon"),      # yanvardan oxirgi to'liq oygacha
    }
    return section, entry.get("elev")


def get_recent(cell: Tuple[float, float], today: date) -> Tuple[Dict[str, Any], Optional[float]]:
    """Joriy yil bo'limi (recent_<joriy yil>.json.gz)."""
    return get_year(cell, today.year)


# Mavsum yili: (Y-1)-oktyabr ... Y-sentyabr. Kuzgi ekin (bug'doy) oktyabrda ekiladi, yozgi ekinlar aprel-sentyabr.
# Har bir kalendar oyi (1..12) mavsum yilida aynan bitta oyga to'g'ri keladi: 10-12 oylar (Y-1) dan, 1-9 oylar Y dan.
AGRO_START_MONTH = 10
# oylik qatorlar: t, p, e, h va issiqlik stressi uchun h29/h36/h37/h40 (T14; eski fayllarda yo'q -> None)
_AGRO_KALITLAR = ("t", "p", "e", "h", "h29", "h36", "h37", "h40")


def _agro_pick(series: Optional[list], idx: int) -> Optional[float]:
    if not isinstance(series, list) or idx >= len(series):
        return None
    v = series[idx]
    return None if v is None else float(v)


def get_agro_year(cell: Tuple[float, float], today: Optional[date] = None) -> Dict[str, Any]:
    """
    Mavsum yili ob-havosi (KUZATILGAN, ERA5-Land): (Y-1)-oktyabr .. Y-sentyabr, Y = joriy yil.
    Oylik qatorlar 12 ta (kalendar oyi tartibida: yanvar..dekabr), yetishmagan oy None (to'qilmaydi).
    Y fayli yo'q bo'lsa - WeatherUnavailable. (Y-1) fayli yo'q bo'lsa, oktyabr-dekabr None bo'ladi
    (kuzgi ekin uchun ob-havo to'liq emas - bu model tomonidan ogohlantiriladi).
    """
    today = today or _tashkent_today()
    year = today.year
    cur, _ = get_year(cell, year)
    cur_mon = cur.get("monthly") if isinstance(cur.get("monthly"), dict) else None
    if cur_mon is None:
        raise WeatherUnavailable("bad_response", f"{year}-yil faylida oylik qatorlar yo'q (iqlim fayllarini qayta quring)")
    prev_mon = None
    prev_note = None
    try:
        prev, _ = get_year(cell, year - 1)
        prev_mon = prev.get("monthly") if isinstance(prev.get("monthly"), dict) else None
        if prev_mon is None:
            prev_note = f"{year - 1}-yil faylida oylik qatorlar yo'q"
    except WeatherUnavailable as e:
        prev_note = e.message

    monthly: Dict[str, list] = {k: [] for k in _AGRO_KALITLAR}
    missing = []
    for m in range(1, 13):
        src = prev_mon if m >= AGRO_START_MONTH else cur_mon
        y = year - 1 if m >= AGRO_START_MONTH else year
        vals = {k: _agro_pick(src.get(k) if src else None, m - 1) for k in _AGRO_KALITLAR}
        if vals["t"] is None or vals["p"] is None:
            missing.append(f"{y}-{m:02d}")
        for k in monthly:
            monthly[k].append(vals[k])

    cm = cur.get("metrics") or {}
    return {
        "available": True,
        "window": {"start": f"{year - 1}-{AGRO_START_MONTH:02d}", "end": f"{year}-{AGRO_START_MONTH - 1:02d}"},
        "year": year,
        "monthly": monthly,
        "missing_months": missing,
        "previous_year_note": prev_note,
        "frost_free_days": cm.get("frost_free_days"),
        "frost_free_ongoing": cm.get("frost_free_ongoing"),
        "period": cur.get("period"),
    }


# ---------------------------------------------------------------------------
# Mavsumiy prognoz (C3S, ECMWF SEAS5): 1 daraja panjara, boshlanish oyidan 6 oy
# ---------------------------------------------------------------------------

def _month_index(ym: str) -> int:
    y, m = str(ym).split("-")
    return int(y) * 12 + int(m) - 1


def _latest_forecast_path(today: date) -> str:
    """Boshlanish oyi bugungi oydan keyin bo'lmagan eng so'nggi prognoz fayli."""
    try:
        names = os.listdir(CLIMATE_DIR)
    except OSError:
        names = []
    cur = today.year * 12 + today.month - 1
    best = None
    for n in names:
        m = _FORECAST_RE.match(n)
        if not m:
            continue
        idx = int(m.group(1)) * 12 + int(m.group(2)) - 1
        if idx <= cur and (best is None or idx > best[0]):
            best = (idx, n)
    if best is None:
        raise WeatherUnavailable("no_data", "prognoz fayli topilmadi (scripts/build_forecast.py ni ishga tushiring)")
    return os.path.join(CLIMATE_DIR, best[1])


def get_forecast(lat: float, lon: float, today: Optional[date] = None) -> Dict[str, Any]:
    """
    Nuqta uchun mavsumiy prognoz: {"months": ["2026-10", ...], "monthly": {"t","p","e"}, ...}.
    Fayl eskirgan bo'lsa (oxirgi prognoz oyi bugungidan oldin) - no_data. Qiymat yo'q oy None (to'ldirilmaydi).
    """
    today = today or _tashkent_today()
    path = _latest_forecast_path(today)
    data = _load_file(path, "forecast")
    months = data.get("months")
    try:
        last_idx = _month_index(months[-1])
    except (TypeError, ValueError, IndexError, KeyError):
        raise WeatherUnavailable("bad_response", f"prognoz faylida oylar ro'yxati noto'g'ri: {os.path.basename(path)}")
    if last_idx < today.year * 12 + today.month - 1:
        raise WeatherUnavailable("no_data", f"prognoz eskirgan ({data.get('init')} boshlangan, {months[-1]} gacha)")
    step = float(data.get("grid_step_deg") or 1.0)
    off = data.get("grid_offset_deg") or [0.0, 0.0]      # CDS panjarasi markazlari x.5 da bo'lishi mumkin
    try:
        off_lat, off_lon = float(off[0]), float(off[1])
    except (TypeError, ValueError, IndexError):
        raise WeatherUnavailable("bad_response", f"prognoz faylida grid_offset_deg noto'g'ri: {os.path.basename(path)}")
    # floor(x + 0.5): chegaradagi nuqta doim bir xil (yuqori) katakka tushadi (round() juftga yaxlitlaydi)
    fcell = (round(math.floor((lat - off_lat) / step + 0.5) * step + off_lat, 1),
             round(math.floor((lon - off_lon) / step + 0.5) * step + off_lon, 1))
    entry = data["cells"].get(_key(fcell))
    if not isinstance(entry, dict):
        raise WeatherUnavailable("no_data", f"bu nuqta uchun prognoz katagi ({_key(fcell)}) faylda yo'q")
    n = len(months)
    monthly: Dict[str, list] = {}
    for k in ("t", "p", "e"):
        series = entry.get(k) if isinstance(entry.get(k), list) else []
        vals = [None if v is None else float(v) for v in series[:n]]
        monthly[k] = vals + [None] * (n - len(vals))
    return {
        "available": True,
        "init": data.get("init"),
        "months": list(months),
        "monthly": monthly,
        "members": data.get("members"),
        "cell_lat": fcell[0],
        "cell_lon": fcell[1],
        "source": FORECAST_SOURCE_INFO,
    }


def get_agro_year_forecast(lat: float, lon: float, today: Optional[date] = None) -> Dict[str, Any]:
    """
    Joriy mavsum yili (oktyabrdan boshlab yangi mavsum): har bir oy uchun avval KUZATILGAN (ERA5-Land recent),
    bo'lmasa PROGNOZ (C3S), ikkalasi ham bo'lmasa None (shu oy mavsumidagi ekinlar faqat tuproq bo'yicha).
    Natija get_agro_year() bilan bir xil tuzilmada + "rejim": "prognoz", "forecast_months", "observed_months".
    """
    today = today or _tashkent_today()
    season = today.year + 1 if today.month >= AGRO_START_MONTH else today.year
    cell = _cell(lat, lon)

    fc: Optional[Dict[str, Any]] = None
    fc_note = None
    try:
        fc = get_forecast(lat, lon, today)
    except WeatherUnavailable as e:
        fc_note = e.message
    fc_idx = {m: i for i, m in enumerate(fc["months"])} if fc else {}

    observed_mon: Dict[int, Optional[dict]] = {}
    for y in (season - 1, season):
        try:
            sec, _ = get_year(cell, y)
            observed_mon[y] = sec.get("monthly") if isinstance(sec.get("monthly"), dict) else None
        except WeatherUnavailable:
            observed_mon[y] = None

    monthly: Dict[str, list] = {k: [] for k in _AGRO_KALITLAR}
    missing: List[str] = []
    observed: List[str] = []
    forecast: List[str] = []
    for m in range(1, 13):
        y = season - 1 if m >= AGRO_START_MONTH else season
        ym = f"{y}-{m:02d}"
        src = observed_mon.get(y)
        vals = {k: _agro_pick(src.get(k) if src else None, m - 1) for k in _AGRO_KALITLAR}
        i = fc_idx.get(ym)
        if vals["t"] is not None and vals["p"] is not None:
            observed.append(ym)
        elif i is not None and fc["monthly"]["t"][i] is not None and fc["monthly"]["p"][i] is not None:
            vals = {k: None for k in _AGRO_KALITLAR}
            vals.update(t=fc["monthly"]["t"][i], p=fc["monthly"]["p"][i], e=fc["monthly"]["e"][i])
            forecast.append(ym)
        else:
            vals = {k: None for k in _AGRO_KALITLAR}
            missing.append(ym)
        for k in monthly:
            monthly[k].append(vals[k])

    for lst in (missing, observed, forecast):
        lst.sort(key=_month_index)                      # mavsum tartibida (oktyabr -> sentyabr)
    if not observed and not forecast:
        raise WeatherUnavailable("no_data", "joriy mavsum uchun na kuzatilgan ob-havo, na prognoz bor"
                                 + (f" ({fc_note})" if fc_note else ""))
    return {
        "available": True,
        "rejim": "prognoz",
        "window": {"start": f"{season - 1}-{AGRO_START_MONTH:02d}", "end": f"{season}-{AGRO_START_MONTH - 1:02d}"},
        "year": season,
        "monthly": monthly,
        "missing_months": missing,
        "observed_months": observed,
        "forecast_months": forecast,
        "forecast_init": fc.get("init") if fc else None,
        "forecast_note": fc_note,
        # Oylik prognozdan sovuqsiz davrni aniqlab bo'lmaydi: to'qilmaydi
        "frost_free_days": None,
        "frost_free_ongoing": None,
    }


def _tashkent_today() -> date:
    return datetime.now(timezone(timedelta(hours=5))).date()


def get_weather(lat: float, lon: float, today: Optional[date] = None) -> Dict[str, Any]:
    """
    Tanlangan nuqta uchun ob-havo: recent (joriy yil), normals (1991-2020) va forecast (C3S mavsumiy prognozi).
    Bo'limlar bir-biridan mustaqil: biri yuklanmasa ikkinchisi baribir qaytariladi.
    Hech qachon taxminiy/zaxira qiymat qo'shilmaydi.
    """
    today = today or _tashkent_today()
    cell = _cell(lat, lon)

    def run(fn, *args):
        try:
            return fn(*args), None
        except WeatherUnavailable as e:
            return None, e

    recent_res, recent_err = run(get_recent, cell, today)
    norm_res, norm_err = run(get_normals, cell)
    fc_res, fc_err = run(get_forecast, lat, lon, today)
    forecast = fc_res if fc_err is None else _unavailable(fc_err)

    elevation = None
    if norm_err is None:
        normals, elev = norm_res
        elevation = elev
    else:
        normals = _unavailable(norm_err)
    if recent_err is None:
        recent, elev = recent_res
        if elevation is None:
            elevation = elev
    else:
        recent = _unavailable(recent_err)

    # Asosiy bo'lim - joriy yil (kuzatilgan); ko'p yillik me'yor ixtiyoriy (bo'lmasa ham ob-havo mavjud hisoblanadi)
    available = bool(recent.get("available"))
    return {
        "available": available,
        "message": None if available else UNAVAILABLE_MESSAGE,
        "location": {
            "requested_lat": lat, "requested_lon": lon,
            "cell_lat": cell[0], "cell_lon": cell[1],
            "elevation_m": elevation,
        },
        "source": SOURCE_INFO,
        "recent": recent,
        "normals": normals,
        "forecast": forecast,
    }
