"""
scripts/build_climatology.py testlari. Tarmoq YO'Q: CDS soxta mijoz (tests/fake_cds.py) bilan almashtirilgan.
Hisoblash mustaqil sof-Python (skalyar) mos yozuv amalga oshirish bilan solishtiriladi.
"""

import calendar
import gzip
import json
import math
import os
import zipfile
from datetime import date, timedelta

import numpy as np
import pytest

pytest.importorskip("xarray")
pytest.importorskip("netCDF4")

import weather_service as ws  # noqa: E402
from scripts import build_climatology as bc  # noqa: E402
from tests import fake_cds as fc  # noqa: E402


# ----------------------------------------------------------------------------
# Mustaqil skalyar mos yozuv (eski sof-Python mantiq + skalyar Ra/Hargreaves)
# ----------------------------------------------------------------------------

def ref_ra_mm(lat_deg, doy):
    phi = math.radians(lat_deg)
    dr = 1 + 0.033 * math.cos(2 * math.pi / 365 * doy)
    delta = 0.409 * math.sin(2 * math.pi / 365 * doy - 1.39)
    x = max(-1.0, min(1.0, -math.tan(phi) * math.tan(delta)))
    ws_ = math.acos(x)
    ra = 24 * 60 / math.pi * 0.0820 * dr * (ws_ * math.sin(phi) * math.sin(delta) + math.cos(phi) * math.cos(delta) * math.sin(ws_))
    return 0.408 * ra


def ref_metrics(dates, tmax, tmin, tmean, lat, precip):
    """Bitta katak. NaN = None. Qaytaradi {kalit: qiymat|None}."""
    nan = lambda v: v is None or (isinstance(v, float) and math.isnan(v))  # noqa: E731
    out = {k: None for k in ["t_mean_c", "precip_mm", "et0_mm", "water_balance_mm", "gdd10",
                              "frost_free_days", "hot_days_35"]}
    T = len(dates)
    if not any(nan(v) for v in tmean):
        out["t_mean_c"] = sum(tmean) / T
    out["precip_mm"] = None if nan(precip) else precip
    if not any(nan(v) for v in tmax) and not any(nan(v) for v in tmin):
        et0 = 0.0
        gdd = 0.0
        for d, a, b in zip(dates, tmax, tmin):
            ra = ref_ra_mm(lat, d.timetuple().tm_yday)
            et0 += max(0.0, 0.0023 * ra * ((a + b) / 2 + 17.8) * math.sqrt(max(a - b, 0.0)))
            if d.month in range(4, 11):
                gdd += max(0.0, (a + b) / 2 - 10)
        out["et0_mm"] = et0
        out["gdd10"] = gdd
        out["hot_days_35"] = float(sum(1 for a in tmax if a > 35))
        spring = [d for d, b in zip(dates, tmin) if d.month <= 6 and b < 0]
        autumn = [d for d, b in zip(dates, tmin) if d.month >= 7 and b < 0]
        last_spring = max(spring) if spring else None
        first_autumn = min(autumn) if autumn else None
        start = last_spring + timedelta(days=1) if last_spring else dates[0]
        stop = first_autumn - timedelta(days=1) if first_autumn else dates[-1]
        out["frost_free_days"] = float(max(0, (stop - start).days + 1))
        out["_ongoing"] = (first_autumn is None) and dates[-1] < date(dates[-1].year, 12, 31)
        out["_last_spring"] = last_spring
        out["_first_autumn"] = first_autumn
        if out["precip_mm"] is not None:
            out["water_balance_mm"] = out["precip_mm"] - et0
    return out


def run_year(dates, tmax, tmin, tmean, lat, precip):
    """Bir katakli (T,1,1) massivlar bilan year_metrics."""
    f = lambda a: np.array(a, dtype=float).reshape(len(dates), 1, 1)  # noqa: E731
    return bc.year_metrics(dates, f(tmax), f(tmin), f(tmean), np.array([lat]),
                           None if precip is None else np.array([[precip]], dtype=float))


def const_year(year, tmax=25.0, tmin=10.0, tmean=None, lat=41.0, precip=300.0, fn=None):
    dates = bc.expected_dates(year, list(range(1, 13)))
    mx = [tmax] * len(dates)
    mn = [tmin] * len(dates)
    if fn:
        for i, d in enumerate(dates):
            r = fn(d)
            mx[i] = r.get("tmax", mx[i])
            mn[i] = r.get("tmin", mn[i])
    mean = [(a + b) / 2 for a, b in zip(mx, mn)] if tmean is None else [tmean] * len(dates)
    return dates, mx, mn, mean, lat, precip


def val(m, k):
    return float(m[k][0, 0])


# ----------------------------------------------------------------------------
# Formulalar
# ----------------------------------------------------------------------------

def test_ra_matches_fao56_example_8():
    # FAO-56 8-misol: 3-sentabr (J=246), 20 daraja janub: Ra = 32.2 MJ m-2 kun-1 -> x0.408 = 13.1 mm/kun
    ra = bc.extraterrestrial_radiation_mm(np.array([-20.0]), np.array([246.0]))
    assert float(ra[0]) == pytest.approx(32.2 * 0.408, abs=0.06)


def test_hargreaves_known_value_and_nonnegative():
    et0 = bc.hargreaves_et0(np.array([30.0]), np.array([15.0]), np.array([15.0]))
    assert float(et0[0]) == pytest.approx(0.0023 * 15 * (22.5 + 17.8) * math.sqrt(15), rel=1e-9)
    # juda sovuq (Tmean+17.8 < 0) -> manfiy bo'lmaydi
    assert float(bc.hargreaves_et0(np.array([-15.0]), np.array([-30.0]), np.array([5.0]))[0]) == 0.0
    # kichik harorat farqi: sqrt(0.25) = 0.5; Tmax == Tmin yoki Tmax < Tmin (NaN emas) -> 0
    small = bc.hargreaves_et0(np.array([20.25]), np.array([20.0]), np.array([10.0]))
    assert float(small[0]) == pytest.approx(0.0023 * 10 * (20.125 + 17.8) * 0.5)
    assert float(bc.hargreaves_et0(np.array([20.0]), np.array([20.0]), np.array([10.0]))[0]) == 0.0
    out = bc.hargreaves_et0(np.array([19.0]), np.array([20.0]), np.array([10.0]))
    assert float(out[0]) == 0.0 and not np.isnan(out[0])


# ----------------------------------------------------------------------------
# year_metrics: oddiy / chegaraviy / xato (yetishmagan qiymat)
# ----------------------------------------------------------------------------

def test_basic_means_precip_and_balance():
    m = run_year(*const_year(2025, tmax=25, tmin=10, precip=300.0))
    assert val(m, "t_mean_c") == pytest.approx(17.5)
    assert val(m, "precip_mm") == 300.0
    assert val(m, "water_balance_mm") == pytest.approx(300.0 - val(m, "et0_mm"))


def test_gdd_only_april_to_october_and_floored_at_zero():
    # aprel: (20+10)/2-10 = 5/kun x 30 = 150; may: (4+-4)/2 = 0 -> 0 ga qirqiladi; qolgan oylar sovuq
    def fn(d):
        if d.month == 4:
            return {"tmax": 20.0, "tmin": 10.0}
        return {"tmax": 4.0, "tmin": -4.0}
    m = run_year(*const_year(2025, fn=fn))
    assert val(m, "gdd10") == 150.0


def test_hot_days_strictly_above_35():
    def fn(d):
        if d.month == 7:
            return {"tmax": {1: 35.0, 2: 35.1, 3: 40.0}.get(d.day, 30.0)}
        return {"tmax": 30.0}
    m = run_year(*const_year(2025, fn=fn))
    assert val(m, "hot_days_35") == 2.0


def test_frost_free_complete_year():
    def fn(d):
        cold = d < date(2025, 3, 11) or d >= date(2025, 11, 20)
        return {"tmin": -5.0 if cold else 5.0, "tmax": 10.0 if cold else 20.0}
    dates, mx, mn, mean, lat, pr = const_year(2025, fn=fn)
    m = run_year(dates, mx, mn, mean, lat, pr)
    assert val(m, "frost_free_days") == (date(2025, 11, 19) - date(2025, 3, 11)).days + 1
    assert dates[int(m["last_spring_idx"][0, 0])] == date(2025, 3, 10)
    assert dates[int(m["first_autumn_idx"][0, 0])] == date(2025, 11, 20)
    assert bool(m["frost_free_ongoing"][0, 0]) is False


def test_frost_threshold_zero_is_not_frost_and_minus_point_one_is():
    m = run_year(*const_year(2025, tmin=0.0, tmax=10.0))
    assert val(m, "frost_free_days") == 365.0 and int(m["last_spring_idx"][0, 0]) == -1

    def fn(d):
        return {"tmin": -0.1 if d == date(2025, 4, 2) else 5.0, "tmax": 15.0}
    dates, mx, mn, mean, lat, pr = const_year(2025, fn=fn)
    m = run_year(dates, mx, mn, mean, lat, pr)
    assert dates[int(m["last_spring_idx"][0, 0])] == date(2025, 4, 2)


def test_no_frost_year_is_365_and_leap_366():
    assert val(run_year(*const_year(2025, tmin=3.0)), "frost_free_days") == 365.0
    assert val(run_year(*const_year(2024, tmin=3.0)), "frost_free_days") == 366.0


def test_partial_year_ongoing_until_last_day():
    dates = bc.expected_dates(2026, list(range(1, 10)))        # yanvar-sentabr
    def fn(d):
        return -3.0 if d <= date(2026, 3, 5) else 8.0
    mn = [fn(d) for d in dates]
    mx = [m + 10 for m in mn]
    m = run_year(dates, mx, mn, [(a + b) / 2 for a, b in zip(mx, mn)], 41.0, 200.0)
    assert bool(m["frost_free_ongoing"][0, 0]) is True
    assert val(m, "frost_free_days") == (date(2026, 9, 30) - date(2026, 3, 6)).days + 1
    assert int(m["first_autumn_idx"][0, 0]) == len(dates)      # kuzgi sovuq hali yo'q (sentinel T)


def test_missing_values_are_not_filled():
    dates, mx, mn, mean, lat, pr = const_year(2025)
    mx2 = list(mx)
    mx2[10] = float("nan")
    m = run_year(dates, mx2, mn, mean, lat, pr)
    for k in ("et0_mm", "gdd10", "hot_days_35", "frost_free_days", "water_balance_mm"):
        assert math.isnan(val(m, k)), k                         # Tmax ga bog'liq hammasi NaN
    assert val(m, "t_mean_c") == pytest.approx(17.5)            # Tmean mustaqil
    assert val(m, "precip_mm") == 300.0

    m = run_year(dates, mx, mn, mean, lat, None)                # yog'in yo'q
    assert math.isnan(val(m, "precip_mm")) and math.isnan(val(m, "water_balance_mm"))
    assert not math.isnan(val(m, "et0_mm"))


def test_period_must_start_jan_1():
    dates = [date(2025, 2, 1), date(2025, 2, 2)]
    with pytest.raises(ValueError):
        run_year(dates, [10, 10], [0, 0], [5, 5], 41.0, 1.0)


@pytest.mark.parametrize("seed", range(6))
def test_vectorized_matches_independent_reference_on_random_data(seed):
    rng = np.random.default_rng(seed)
    year = 2024 if seed % 2 == 0 else 2025
    dates = bc.expected_dates(year, list(range(1, 13)))
    T, Y, X = len(dates), 3, 2
    doy = np.array([d.timetuple().tm_yday for d in dates])[:, None, None]
    base = 12 + 17 * np.sin(2 * np.pi * (doy - 105) / 365)
    tmax = base + 7 + rng.normal(0, 3, (T, Y, X))
    tmin = tmax - rng.uniform(5, 15, (T, Y, X))
    tmean = (tmax + tmin) / 2 + rng.normal(0, 0.3, (T, Y, X))
    tmax[5, 1, 0] = np.nan                                      # bitta katakda yetishmagan kun
    tmean[7, 2, 1] = np.nan
    lat = np.array([38.0, 41.0, 44.0])
    precip = rng.uniform(100, 600, (Y, X))
    precip[0, 1] = np.nan
    m = bc.year_metrics(dates, tmax, tmin, tmean, lat, precip)
    for yi in range(Y):
        for xi in range(X):
            ref = ref_metrics(dates, tmax[:, yi, xi].tolist(), tmin[:, yi, xi].tolist(),
                              tmean[:, yi, xi].tolist(), lat[yi], precip[yi, xi])
            for k in ["t_mean_c", "precip_mm", "et0_mm", "water_balance_mm", "gdd10", "frost_free_days", "hot_days_35"]:
                got = m[k][yi, xi]
                if ref[k] is None:
                    assert math.isnan(got), (k, yi, xi)
                else:
                    assert got == pytest.approx(ref[k], rel=1e-9, abs=1e-6), (k, yi, xi)
            if ref.get("_ongoing") is not None:
                assert bool(m["frost_free_ongoing"][yi, xi]) == ref["_ongoing"]


# ----------------------------------------------------------------------------
# Me'yor (yillar bo'yicha o'rtacha) va oylik yog'in
# ----------------------------------------------------------------------------

def _fake_year(v):
    return {k: np.full((1, 1), v, dtype=float) for k in bc.NORMAL_KEYS}


def test_mean_over_years_requires_25_valid_years():
    years = [_fake_year(float(i)) for i in range(30)]
    for y in years[:5]:
        y["precip_mm"][:] = np.nan                              # 5 ta yilda yog'in yo'q -> 25 yaroqli
    means, counts = bc.mean_over_years(years)
    assert int(counts["precip_mm"][0, 0]) == 25
    assert float(means["precip_mm"][0, 0]) == pytest.approx(sum(range(5, 30)) / 25)
    years[5]["precip_mm"][:] = np.nan                           # 24 yaroqli -> NaN
    means, counts = bc.mean_over_years(years)
    assert int(counts["precip_mm"][0, 0]) == 24 and math.isnan(float(means["precip_mm"][0, 0]))
    assert float(means["t_mean_c"][0, 0]) == pytest.approx(14.5)   # boshqa kalitlarga ta'sir yo'q


def test_monthly_precip_conversion_days_leap_and_clip_and_missing():
    one = {m: np.full((1, 1), 0.001) for m in range(1, 13)}     # 1 mm/kun
    assert float(bc.monthly_precip_to_period_mm(one, 2025, range(1, 13))[0, 0]) == pytest.approx(365.0)
    assert float(bc.monthly_precip_to_period_mm(one, 2024, range(1, 13))[0, 0]) == pytest.approx(366.0)
    assert float(bc.monthly_precip_to_period_mm(one, 2024, [2])[0, 0]) == pytest.approx(29.0)
    neg = {1: np.full((1, 1), -0.0001)}
    assert float(bc.monthly_precip_to_period_mm(neg, 2025, [1])[0, 0]) == 0.0
    missing = {m: np.full((1, 1), 0.001) for m in range(1, 12)}  # dekabr yo'q
    assert math.isnan(float(bc.monthly_precip_to_period_mm(missing, 2025, range(1, 13))[0, 0]))


# ----------------------------------------------------------------------------
# Fayl o'qish tekshiruvlari (xom CDS fayllari)
# ----------------------------------------------------------------------------

def _daily_file(tmp_path, client, stat="daily_maximum", year=2020, months=(1,), area=(41.4, 69.0, 41.2, 69.1)):
    target = str(tmp_path / f"{stat}.nc")
    req = bc.daily_request({"daily_maximum": "max", "daily_minimum": "min", "daily_mean": "mean"}[stat],
                           year, list(months), list(area))
    client.retrieve(bc.DAILY_DATASET, req, target)
    return target


def test_load_daily_stat_unzips_converts_kelvin_and_sorts_latitude(tmp_path):
    client = fc.FakeCDSClient()
    p = _daily_file(tmp_path, client)
    assert zipfile.is_zipfile(p)                                # haqiqiy CDS kabi zip
    dates = bc.expected_dates(2020, [1])
    data, lat, lon = bc.load_daily_stat([p], dates)
    assert data.shape == (31, 3, 2)
    assert list(lat) == sorted(lat)                             # o'sish tartibiga keltirilgan
    assert float(data[0, 0, 0]) == pytest.approx(fc.synth_tmax(date(2020, 1, 1), float(lat[0])), abs=1e-3)


def test_load_daily_stat_celsius_units_not_shifted(tmp_path):
    client = fc.FakeCDSClient(units="degC")
    p = _daily_file(tmp_path, client)
    data, lat, lon = bc.load_daily_stat([p], bc.expected_dates(2020, [1]))
    assert float(data[0, 0, 0]) == pytest.approx(fc.synth_tmax(date(2020, 1, 1), float(lat[0])), abs=1e-3)


def test_load_daily_stat_detects_hourly_instead_of_daily(tmp_path):
    p = _daily_file(tmp_path, fc.FakeCDSClient(hourly_for_daily=True))
    with pytest.raises(ValueError, match="SOATLIK"):
        bc.load_daily_stat([p], bc.expected_dates(2020, [1]))


def test_load_daily_stat_detects_wrong_dates(tmp_path):
    p = _daily_file(tmp_path, fc.FakeCDSClient(shift_days=1))
    with pytest.raises(ValueError, match="kunlar kutilganga mos emas"):
        bc.load_daily_stat([p], bc.expected_dates(2020, [1]))


def test_request_parameters_are_cds_format():
    r = bc.daily_request("max", 2020, [1, 2], bc.AREA)
    assert r["daily_statistic"] == "daily_maximum" and r["time_zone"] == "utc+05:00"
    assert r["frequency"] == "1_hourly" and r["variable"] == ["2m_temperature"]
    assert r["month"] == ["01", "02"] and len(r["day"]) == 31 and r["area"] == bc.AREA
    assert bc.daily_request("min", 2020, [1], bc.AREA)["daily_statistic"] == "daily_minimum"
    assert bc.daily_request("mean", 2020, [1], bc.AREA)["daily_statistic"] == "daily_mean"
    m = bc.monthly_request([1991, 1992], [1, 2], bc.AREA)
    assert m["variable"] == ["total_precipitation"] and m["product_type"] == "monthly_averaged_reanalysis"
    assert m["year"] == ["1991", "1992"] and m["time"] == "00:00"


# ----------------------------------------------------------------------------
# To'liq quvur: soxta CDS -> fayl -> weather_service o'qiydi
# ----------------------------------------------------------------------------

TINY = [41.5, 69.0, 41.3, 69.2]        # 3 x 3 katak


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    root = tmp_path_factory.mktemp("clim")
    client = fc.FakeCDSClient()
    path = bc.build_normals(client, str(root / "raw"), str(root / "out"), chunk="year", workers=2, area=TINY)
    return {"root": root, "client": client, "path": path}


def _expected_normals_cell(lat):
    per_year = []
    for y in range(1991, 2021):
        dates = bc.expected_dates(y, list(range(1, 13)))
        tmax = [fc.synth_tmax(d, lat) for d in dates]
        tmin = [fc.synth_tmin(d, lat) for d in dates]
        tmean = [fc.synth_tmean(d, lat) for d in dates]
        precip = sum(fc.synth_tp_m_per_day(m) * 1000 * calendar.monthrange(y, m)[1] for m in range(1, 13))
        per_year.append(ref_metrics(dates, tmax, tmin, tmean, lat, precip))
    keys = ["t_mean_c", "precip_mm", "et0_mm", "water_balance_mm", "gdd10", "frost_free_days", "hot_days_35"]
    return {k: sum(p[k] for p in per_year) / 30 for k in keys}


def test_pipeline_normals_file_matches_independent_reference(built):
    with gzip.open(built["path"], "rt", encoding="utf-8") as f:
        data = json.load(f)
    assert data["kind"] == "normals" and data["version"] == 1
    assert data["period"] == {"start": "1991-01-01", "end": "2020-12-31"} and data["years_total"] == 30
    assert data["et0_method"] == "hargreaves_samani_1985" and data["time_zone"] == "utc+05:00"
    assert len(data["cells"]) == 9
    for lat in (41.5, 41.4, 41.3):
        exp = _expected_normals_cell(lat)
        cell = data["cells"][f"{lat:.1f},69.1"]
        for k, v in exp.items():
            assert cell["m"][k] == pytest.approx(v, abs=0.01), (lat, k)
        assert all(n == 30 for n in cell["y"].values())


def test_pipeline_elevation_and_sanity(built):
    with gzip.open(built["path"], "rt", encoding="utf-8") as f:
        data = json.load(f)
    # geopotential/9.80665: shimoliy qator i=0, g'arbiy ustun j=0 -> 400 m
    assert data["cells"]["41.5,69.0"]["elev"] == 400.0
    assert data["cells"]["41.3,69.2"]["elev"] == fc.expected_elevation(2, 2)
    assert bc.sanity_report(built["path"]) == []


def test_pipeline_cds_requests_made(built):
    calls = built["client"].calls
    daily = [c for c in calls if c["dataset"] == bc.DAILY_DATASET]
    assert len(daily) == 30 * 3                                  # har yil x (max, min, mean), chunk=year
    assert {c["request"]["time_zone"] for c in daily} == {"utc+05:00"}
    assert {c["request"]["area"][0] for c in daily} == {41.5}
    assert [c for c in calls if c["dataset"] == bc.MONTHLY_DATASET][0]["request"]["year"][0] == "1991"
    assert len([c for c in calls if c["dataset"] == bc.MONTHLY_DATASET]) == 1
    assert len([c for c in calls if c["dataset"] == bc.HOURLY_DATASET]) == 1


def test_pipeline_resume_skips_existing_raw_files(built):
    client2 = fc.FakeCDSClient()
    bc.build_normals(client2, str(built["root"] / "raw"), str(built["root"] / "out2"), chunk="year", workers=2, area=TINY)
    assert client2.calls == []                                   # hammasi diskda bor - CDS ga murojaat yo'q


def test_weather_service_reads_built_file(built, monkeypatch):
    monkeypatch.setattr(ws, "CLIMATE_DIR", str(built["root"] / "out"))
    ws.clear_weather_cache()
    sec, elev = ws.get_normals((41.4, 69.1))
    assert sec["available"] is True and sec["years_total"] == 30
    assert sec["metrics"]["precip_mm"] == pytest.approx(_expected_normals_cell(41.4)["precip_mm"], abs=0.01)
    assert elev == fc.expected_elevation(1, 1)
    # yangi ko'rsatkichlar xizmat orqali o'tadi
    assert sec["metrics"]["frost_free_days_p10"] is not None
    assert len(sec["monthly"]["e"]) == 12 and len(sec["monthly"]["h"]) == 12


def test_elevation_failure_is_not_fatal(tmp_path):
    client = fc.FakeCDSClient(fail_datasets=[bc.HOURLY_DATASET])
    path = bc.build_normals(client, str(tmp_path / "raw"), str(tmp_path / "out"), area=TINY)
    with gzip.open(path, "rt", encoding="utf-8") as f:
        data = json.load(f)
    assert "elev" not in data["cells"]["41.4,69.1"] and data["cells"]["41.4,69.1"]["m"]["precip_mm"] is not None


def test_monthly_failure_is_fatal_no_file_written(tmp_path):
    client = fc.FakeCDSClient(fail_datasets=[bc.MONTHLY_DATASET])
    with pytest.raises(RuntimeError):
        bc.build_normals(client, str(tmp_path / "raw"), str(tmp_path / "out"), area=TINY)
    assert not os.path.exists(str(tmp_path / "out" / "normals_1991_2020.json.gz"))


def test_build_recent_file_period_and_values(tmp_path, monkeypatch):
    client = fc.FakeCDSClient()
    path = bc.build_recent(client, str(tmp_path / "raw"), str(tmp_path / "out"), 2026, 9, chunk="month", area=TINY)
    assert os.path.basename(path) == "recent_2026.json.gz"
    with gzip.open(path, "rt", encoding="utf-8") as f:
        data = json.load(f)
    assert data["kind"] == "recent" and data["year"] == 2026
    assert data["period"] == {"start": "2026-01-01", "end": "2026-09-30"} and data["days"] == 273
    cell = data["cells"]["41.4,69.1"]["m"]
    exp_precip = sum(fc.synth_tp_m_per_day(m) * 1000 * calendar.monthrange(2026, m)[1] for m in range(1, 10))
    assert cell["precip_mm"] == pytest.approx(exp_precip, abs=0.1)
    assert cell["frost_free_ongoing"] is True and cell["first_autumn_frost"] is None
    assert cell["last_spring_frost"] is not None
    # chunk=month: 9 oy x 3 statistika so'rovi
    assert len([c for c in client.calls if c["dataset"] == bc.DAILY_DATASET]) == 27
    # weather_service o'qiy oladi
    monkeypatch.setattr(ws, "CLIMATE_DIR", str(tmp_path / "out"))
    ws.clear_weather_cache()
    sec, _ = ws.get_recent((41.4, 69.1), date(2026, 10, 13))
    assert sec["period"]["end"] == "2026-09-30"


def test_last_complete_month():
    assert bc.last_complete_month(date(2026, 10, 13)) == (2026, 9)
    assert bc.last_complete_month(date(2026, 1, 3)) == (2025, 12)


# ----------------------------------------------------------------------------
# Buyruq qatori (main) va smoke
# ----------------------------------------------------------------------------

def test_smoke_passes_with_valid_data(tmp_path, capsys):
    rc = bc.smoke(fc.FakeCDSClient(), str(tmp_path), bc.AREA)
    out = capsys.readouterr().out
    assert rc == 0 and "SMOKE: OK" in out and "[balandlik]" in out and "[oylik yog'in]" in out


def test_smoke_fails_loudly_on_hourly_data(tmp_path):
    with pytest.raises(ValueError, match="SOATLIK"):
        bc.smoke(fc.FakeCDSClient(hourly_for_daily=True), str(tmp_path), bc.AREA)


def test_main_recent_with_through(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(bc, "_make_client", lambda: fc.FakeCDSClient())
    monkeypatch.setattr(bc, "AREA", TINY)
    rc = bc.main(["--target", "recent", "--year", "2026", "--through", "2026-03",
                  "--workdir", str(tmp_path / "raw"), "--out", str(tmp_path / "out")])
    assert rc == 0
    with gzip.open(str(tmp_path / "out" / "recent_2026.json.gz"), "rt", encoding="utf-8") as f:
        data = json.load(f)
    assert data["period"]["end"] == "2026-03-31" and data["days"] == 90
    assert "OGOHLANTIRISH" not in capsys.readouterr().out


def test_main_requires_target_or_smoke():
    with pytest.raises(SystemExit):
        bc.main([])


def test_recent_incomplete_month_data_gives_none_not_values(tmp_path):
    """Oylik yog'in oxirgi oy uchun hali chiqmagan bo'lsa: yog'in va balans null, harorat ko'rsatkichlari saqlanadi."""
    class MissingLastMonth(fc.FakeCDSClient):
        def _monthly(self, request, target, lats, lons):
            request = dict(request, month=[m for m in request["month"] if m != "03"])
            super()._monthly(request, target, lats, lons)

    path = bc.build_recent(MissingLastMonth(), str(tmp_path / "raw"), str(tmp_path / "out"), 2026, 3, area=TINY)
    with gzip.open(path, "rt", encoding="utf-8") as f:
        cell = json.load(f)["cells"]["41.4,69.1"]["m"]
    assert cell["precip_mm"] is None and cell["water_balance_mm"] is None
    assert cell["et0_mm"] is not None and cell["t_mean_c"] is not None


def test_sanity_report_flags_out_of_range_values(tmp_path):
    path = str(tmp_path / "recent_2026.json.gz")
    bad = {"version": 1, "kind": "recent", "year": 2026, "period": {}, "days": 90,
           "cells": {"41.3,69.2": {"m": {"t_mean_c": 80.0, "precip_mm": -5.0, "et0_mm": 139.0}}}}
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump(bad, f)
    warns = bc.sanity_report(path)
    assert any("t_mean_c" in w for w in warns) and any("precip_mm" in w for w in warns)
    assert not any("et0_mm" in w for w in warns)       # qisman yil uchun 139 mm normal


# ----------------------------------------------------------------------------
# Oylik qatorlar (ekin mavsumi hisobi uchun)
# ----------------------------------------------------------------------------

def test_pipeline_normals_monthly_series_match_reference(built):
    with gzip.open(built["path"], "rt", encoding="utf-8") as f:
        data = json.load(f)
    lat = 41.4
    mon = data["cells"][f"{lat:.1f},69.1"]["mon"]
    assert len(mon["t"]) == 12 and len(mon["p"]) == 12
    for m in range(1, 13):
        t_years, p_years = [], []
        for y in range(1991, 2021):
            days = [d for d in bc.expected_dates(y, [m])]
            t_years.append(sum(fc.synth_tmean(d, lat) for d in days) / len(days))
            p_years.append(fc.synth_tp_m_per_day(m) * 1000 * calendar.monthrange(y, m)[1])
        assert mon["t"][m - 1] == pytest.approx(sum(t_years) / 30, abs=0.01), m
        assert mon["p"][m - 1] == pytest.approx(sum(p_years) / 30, abs=0.1), m
    # yillik yog'in = oylik yig'indi (ichki muvofiqlik)
    assert sum(mon["p"]) == pytest.approx(data["cells"][f"{lat:.1f},69.1"]["m"]["precip_mm"], abs=0.5)


def test_monthly_series_missing_month_is_nan_and_clipped():
    dates = bc.expected_dates(2025, [1, 2])
    tmean = np.full((len(dates), 1, 1), 5.0)
    t, p = bc.monthly_series(dates, tmean, {1: np.full((1, 1), 0.002), 2: np.full((1, 1), -0.001)}, 2025, [1, 2, 3])
    assert t.shape == (3, 1, 1) and float(t[0, 0, 0]) == 5.0 and math.isnan(float(t[2, 0, 0]))   # mart: kun yo'q
    assert float(p[0, 0, 0]) == pytest.approx(62.0)           # 0.002*1000*31
    assert float(p[1, 0, 0]) == 0.0                           # manfiy -> 0
    assert math.isnan(float(p[2, 0, 0]))                      # mart yog'ini yo'q -> NaN (to'qilmaydi)


def test_mean_over_years_array_min_years():
    arrs = [np.full((2, 1, 1), float(i)) for i in range(30)]
    assert float(bc.mean_over_years_array(arrs)[0, 0, 0]) == pytest.approx(14.5)
    for i in range(6):
        arrs[i][0] = np.nan                                   # 0-qator: 24 yaroqli yil -> NaN
    for i in range(5):
        arrs[i][1] = np.nan                                   # 1-qator: 25 yaroqli yil -> o'rtacha
    out = bc.mean_over_years_array(arrs)
    assert math.isnan(float(out[0, 0, 0]))
    assert float(out[1, 0, 0]) == pytest.approx(sum(range(5, 30)) / 25)


def test_recent_monthly_series_length_and_values(tmp_path):
    path = bc.build_recent(fc.FakeCDSClient(), str(tmp_path / "raw"), str(tmp_path / "out"), 2026, 4, area=TINY)
    with gzip.open(path, "rt", encoding="utf-8") as f:
        mon = json.load(f)["cells"]["41.4,69.1"]["mon"]
    assert len(mon["t"]) == 4 and len(mon["p"]) == 4
    assert mon["p"][2] == pytest.approx(fc.synth_tp_m_per_day(3) * 1000 * 31, abs=0.1)


# ----------------------------------------------------------------------------
# P10 sovuqsiz davr, oylik ET0 va issiq kunlar
# ----------------------------------------------------------------------------

def ref_percentile(values, pct):
    """Mustaqil chiziqli interpolyatsiyali kvantil (numpy ishlatilmaydi)."""
    v = sorted(values)
    pos = pct / 100.0 * (len(v) - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (pos - lo)


def _years_with_ffd(values):
    out = []
    for v in values:
        y = {k: np.full((1, 1), 1.0) for k in bc.NORMAL_KEYS}
        y["frost_free_days"] = np.full((1, 1), float(v))
        out.append(y)
    return out


def test_p10_hand_computed_values():
    # 1..30: pozitsiya 0.1*29 = 2.9 -> 3 + 0.9*(4-3) = 3.9
    means, counts = bc.mean_over_years(_years_with_ffd(range(1, 31)))
    assert float(means[bc.P10_KEY][0, 0]) == pytest.approx(3.9)
    assert float(means["frost_free_days"][0, 0]) == pytest.approx(15.5)   # o'rtacha o'zgarmagan
    assert int(counts[bc.P10_KEY][0, 0]) == 30
    # 5 yil NaN: qolgan 6..30 (25 ta): pozitsiya 0.1*24 = 2.4 -> 8 + 0.4*(9-8) = 8.4
    ys = _years_with_ffd(range(1, 31))
    for y in ys[:5]:
        y["frost_free_days"][:] = np.nan
    means, counts = bc.mean_over_years(ys)
    assert float(means[bc.P10_KEY][0, 0]) == pytest.approx(8.4)
    assert int(counts[bc.P10_KEY][0, 0]) == 25
    # 24 yaroqli yil -> NaN (o'rtacha kabi 25 yil talabi)
    ys[5]["frost_free_days"][:] = np.nan
    means, _ = bc.mean_over_years(ys)
    assert math.isnan(float(means[bc.P10_KEY][0, 0]))


def test_p10_is_not_above_mean_and_equals_value_for_constant_series():
    means, _ = bc.mean_over_years(_years_with_ffd([200] * 30))
    assert float(means[bc.P10_KEY][0, 0]) == pytest.approx(200.0)
    vals = [150, 160, 170, 180, 190, 200, 210, 220, 230, 240] * 3
    means, _ = bc.mean_over_years(_years_with_ffd(vals))
    assert float(means[bc.P10_KEY][0, 0]) <= float(means["frost_free_days"][0, 0])
    assert float(means[bc.P10_KEY][0, 0]) == pytest.approx(ref_percentile(vals, 10))


def test_monthly_extras_hand_computed_and_nan_handling():
    dates = bc.expected_dates(2021, [1, 2])
    f = lambda v: np.full((len(dates), 1, 1), v, dtype=float)    # noqa: E731
    tmax, tmin = f(36.0), f(20.0)
    lat = np.array([41.0])
    e, h = bc.monthly_extras(dates, tmax, tmin, lat, [1, 2, 3])
    assert e.shape == h.shape == (3, 1, 1)
    assert float(h[0, 0, 0]) == 31 and float(h[1, 0, 0]) == 28           # Tmax > 35: barcha kunlar
    jan = sum(max(0.0, 0.0023 * ref_ra_mm(41.0, d.timetuple().tm_yday) * (28 + 17.8) * math.sqrt(16.0))
              for d in dates if d.month == 1)
    assert float(e[0, 0, 0]) == pytest.approx(jan, rel=1e-9)
    assert math.isnan(float(e[2, 0, 0])) and math.isnan(float(h[2, 0, 0]))   # mart: kunlar yo'q
    # Tmax aynan 35.0 issiq kun emas
    _, h2 = bc.monthly_extras(dates, f(35.0), tmin, lat, [1])
    assert float(h2[0, 0, 0]) == 0
    # oyda bitta NaN -> shu oy NaN, boshqa oy buzilmaydi
    tm = tmax.copy()
    tm[3, 0, 0] = np.nan                                                   # 4-yanvar
    e3, h3 = bc.monthly_extras(dates, tm, tmin, lat, [1, 2])
    assert math.isnan(float(e3[0, 0, 0])) and math.isnan(float(h3[0, 0, 0]))
    assert float(h3[1, 0, 0]) == 28 and not math.isnan(float(e3[1, 0, 0]))


def test_pipeline_p10_and_monthly_extras_match_reference(built):
    with gzip.open(built["path"], "rt", encoding="utf-8") as f:
        data = json.load(f)
    lat = 41.4
    cell = data["cells"][f"{lat:.1f},69.1"]
    ffd, et0_m, hot_m = [], [[] for _ in range(12)], [[] for _ in range(12)]
    for y in range(1991, 2021):
        dates = bc.expected_dates(y, list(range(1, 13)))
        tmax = [fc.synth_tmax(d, lat) for d in dates]
        tmin = [fc.synth_tmin(d, lat) for d in dates]
        tmean = [fc.synth_tmean(d, lat) for d in dates]
        ffd.append(ref_metrics(dates, tmax, tmin, tmean, lat, 100.0)["frost_free_days"])
        for m in range(1, 13):
            idx = [i for i, d in enumerate(dates) if d.month == m]
            et0_m[m - 1].append(sum(
                max(0.0, 0.0023 * ref_ra_mm(lat, dates[i].timetuple().tm_yday)
                    * ((tmax[i] + tmin[i]) / 2 + 17.8) * math.sqrt(max(tmax[i] - tmin[i], 0.0))) for i in idx))
            hot_m[m - 1].append(float(sum(1 for i in idx if tmax[i] > 35)))
    assert cell["m"]["frost_free_days_p10"] == pytest.approx(ref_percentile(ffd, 10), abs=0.01)
    assert cell["m"]["frost_free_days_p10"] <= cell["m"]["frost_free_days"] + 1e-9
    assert cell["y"]["frost_free_days_p10"] == 30
    mon = cell["mon"]
    assert len(mon["e"]) == 12 and len(mon["h"]) == 12
    for m in range(12):
        assert mon["e"][m] == pytest.approx(sum(et0_m[m]) / 30, abs=0.1), m
        assert mon["h"][m] == pytest.approx(sum(hot_m[m]) / 30, abs=0.1), m
    # ichki muvofiqlik: oylik yig'indi = yillik ko'rsatkich
    assert sum(mon["e"]) == pytest.approx(cell["m"]["et0_mm"], abs=0.5)
    assert sum(mon["h"]) == pytest.approx(cell["m"]["hot_days_35"], abs=0.5)


def test_recent_monthly_extras_consistent_with_period_metrics(tmp_path):
    path = bc.build_recent(fc.FakeCDSClient(), str(tmp_path / "raw"), str(tmp_path / "out"), 2026, 4, area=TINY)
    with gzip.open(path, "rt", encoding="utf-8") as f:
        cell = json.load(f)["cells"]["41.4,69.1"]
    assert len(cell["mon"]["e"]) == 4 and len(cell["mon"]["h"]) == 4
    assert sum(cell["mon"]["e"]) == pytest.approx(cell["m"]["et0_mm"], abs=0.5)
    assert "frost_free_days_p10" not in cell["m"]       # P10 faqat me'yorda (bitta yilning kvantili ma'nosiz)


# ----------------------------------------------------------------------------
# recent: --chunk year, parallel statistikalar, mavsum yili (2025 + 2026) fayllari
# ----------------------------------------------------------------------------

def _read(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json.load(f)


def test_recent_year_chunk_makes_three_daily_requests_and_same_result_parallel(tmp_path):
    c1, c3 = fc.FakeCDSClient(), fc.FakeCDSClient()
    p1 = bc.build_recent(c1, str(tmp_path / "r1"), str(tmp_path / "o1"), 2026, 9, chunk="year", area=TINY, workers=1)
    p3 = bc.build_recent(c3, str(tmp_path / "r3"), str(tmp_path / "o3"), 2026, 9, chunk="year", area=TINY, workers=3)
    for c in (c1, c3):
        daily = [x for x in c.calls if x["dataset"] == bc.DAILY_DATASET]
        assert len(daily) == 3                                       # max, min, mean - yil bo'yicha bitta so'rov
        assert {tuple(x["request"]["month"]) for x in daily} == {tuple(f"{m:02d}" for m in range(1, 10))}
        assert len([x for x in c.calls if x["dataset"] == bc.MONTHLY_DATASET]) == 1
    a, b = _read(p1), _read(p3)
    for k in ("period", "days", "cells"):
        assert a[k] == b[k]                                          # parallel natijani o'zgartirmaydi
    mon = a["cells"]["41.4,69.1"]["mon"]
    assert len(mon["t"]) == len(mon["p"]) == len(mon["e"]) == len(mon["h"]) == 9


def test_main_passes_workers_and_chunk_to_recent(tmp_path, monkeypatch):
    seen = {}
    real = bc.build_recent

    def spy(client, workdir, out_dir, year, through_month, chunk="month", area=None, workers=1, from_month=1):
        seen.update(chunk=chunk, workers=workers, year=year, through=through_month)
        return real(client, workdir, out_dir, year, through_month, chunk=chunk, area=area, workers=workers,
                    from_month=from_month)

    monkeypatch.setattr(bc, "_make_client", lambda: fc.FakeCDSClient())
    monkeypatch.setattr(bc, "AREA", TINY)
    monkeypatch.setattr(bc, "build_recent", spy)
    rc = bc.main(["--target", "recent", "--year", "2026", "--through", "2026-02", "--chunk", "year", "--workers", "3",
                  "--workdir", str(tmp_path / "raw"), "--out", str(tmp_path / "out")])
    assert rc == 0 and seen == {"chunk": "year", "workers": 3, "year": 2026, "through": 2}


def test_previous_year_recent_covers_whole_year_by_default(tmp_path, monkeypatch):
    monkeypatch.setattr(bc, "_make_client", lambda: fc.FakeCDSClient())
    monkeypatch.setattr(bc, "AREA", TINY)
    rc = bc.main(["--target", "recent", "--year", "2025", "--chunk", "year",
                  "--workdir", str(tmp_path / "raw"), "--out", str(tmp_path / "out")])
    assert rc == 0
    d = _read(str(tmp_path / "out" / "recent_2025.json.gz"))
    assert d["year"] == 2025 and d["days"] == 365 and d["period"]["end"] == "2025-12-31"
    assert len(d["cells"]["41.4,69.1"]["mon"]["t"]) == 12


def test_two_built_recent_files_feed_agro_year_end_to_end(tmp_path, monkeypatch):
    out = tmp_path / "out"
    monkeypatch.setattr(bc, "_make_client", lambda: fc.FakeCDSClient())
    monkeypatch.setattr(bc, "AREA", TINY)
    assert bc.main(["--target", "recent", "--year", "2026", "--through", "2026-09", "--chunk", "year",
                    "--workdir", str(tmp_path / "raw"), "--out", str(out)]) == 0
    assert bc.main(["--target", "recent", "--year", "2025", "--chunk", "year",
                    "--workdir", str(tmp_path / "raw"), "--out", str(out)]) == 0
    monkeypatch.setattr(ws, "CLIMATE_DIR", str(out))
    ws.clear_weather_cache()
    a = ws.get_agro_year((41.4, 69.1), today=date(2026, 10, 14))
    assert a["missing_months"] == [] and a["window"] == {"start": "2025-10", "end": "2026-09"}
    lat = 41.4
    for m in (10, 11, 12, 1, 5, 9):                                  # 10-12: 2025 dan, qolgani 2026 dan
        y = 2025 if m >= 10 else 2026
        days = bc.expected_dates(y, [m])
        t_ref = sum(fc.synth_tmean(d, lat) for d in days) / len(days)
        p_ref = fc.synth_tp_m_per_day(m) * 1000 * calendar.monthrange(y, m)[1]
        assert a["monthly"]["t"][m - 1] == pytest.approx(t_ref, abs=0.01), (y, m)
        assert a["monthly"]["p"][m - 1] == pytest.approx(p_ref, abs=0.1), (y, m)
    # tavsiya shu fayllardan to'liq iqlim bilan ishlaydi
    import iqlim_model as im
    prof_ = im.profil_kuzatuv(a, "sugoriladigan")
    assert prof_.yetishmaydigan_oylar() == [] and im.iqlim_mulari(prof_, "Kuzgi bug'doy") is not None


# ----------------------------------------------------------------------------
# --from (recent uchun boshlang'ich oy)
# ----------------------------------------------------------------------------

def _months_requested(client, dataset):
    return [[int(m) for m in x["request"]["month"]] for x in client.calls if x["dataset"] == dataset]


def test_build_recent_from_month_requests_only_those_months(tmp_path):
    c = fc.FakeCDSClient()
    path = bc.build_recent(c, str(tmp_path / "raw"), str(tmp_path / "out"), 2025, 12, chunk="year", area=TINY,
                           from_month=10)
    assert _months_requested(c, bc.DAILY_DATASET) == [[10, 11, 12]] * 3
    assert _months_requested(c, bc.MONTHLY_DATASET) == [[10, 11, 12]]
    assert os.path.exists(str(tmp_path / "raw" / "monthly" / "tp_2025_10-12.nc"))
    d = _read(path)
    assert d["period"] == {"start": "2025-10-01", "end": "2025-12-31"} and d["days"] == 92
    cell = d["cells"]["41.4,69.1"]
    mon = cell["mon"]
    assert all(len(mon[k]) == 12 or len(mon[k]) == 12 for k in ("t", "p", "e", "h"))
    assert all(v is None for v in mon["t"][:9]) and all(v is not None for v in mon["t"][9:])
    assert all(v is None for v in cell["m"].values() if not isinstance(v, bool))   # yillik ko'rsatkichlar to'qilmaydi


def test_build_recent_from_month_values_match_full_build_and_feed_agro_year(tmp_path, monkeypatch):
    full = bc.build_recent(fc.FakeCDSClient(), str(tmp_path / "r1"), str(tmp_path / "o1"), 2025, 12, chunk="year", area=TINY)
    part = bc.build_recent(fc.FakeCDSClient(), str(tmp_path / "r2"), str(tmp_path / "o2"), 2025, 12, chunk="year",
                           area=TINY, from_month=10)
    a, b = _read(full)["cells"]["41.4,69.1"]["mon"], _read(part)["cells"]["41.4,69.1"]["mon"]
    for k in ("t", "p", "e", "h"):
        assert b[k][9:] == a[k][9:]
    out = tmp_path / "o3"
    bc.build_recent(fc.FakeCDSClient(), str(tmp_path / "r3"), str(out), 2026, 9, chunk="year", area=TINY)
    os.replace(part, str(out / "recent_2025.json.gz"))
    monkeypatch.setattr(ws, "CLIMATE_DIR", str(out))
    ws.clear_weather_cache()
    ag = ws.get_agro_year((41.4, 69.1), today=date(2026, 10, 14))
    assert ag["missing_months"] == []


def test_build_recent_default_from_keeps_names_and_months(tmp_path):
    c = fc.FakeCDSClient()
    bc.build_recent(c, str(tmp_path / "raw"), str(tmp_path / "out"), 2026, 3, chunk="year", area=TINY)
    assert _months_requested(c, bc.MONTHLY_DATASET) == [[1, 2, 3]]
    assert os.path.exists(str(tmp_path / "raw" / "monthly" / "tp_2026_01-03.nc"))
    assert os.path.exists(str(tmp_path / "raw" / "daily" / "t2m_max_2026_01-03.nc"))


def test_main_from_passes_from_month(tmp_path, monkeypatch):
    seen = {}
    real = bc.build_recent

    def spy(*a, **kw):
        seen.update(kw)
        return real(*a, **kw)

    monkeypatch.setattr(bc, "_make_client", lambda: fc.FakeCDSClient())
    monkeypatch.setattr(bc, "AREA", TINY)
    monkeypatch.setattr(bc, "build_recent", spy)
    rc = bc.main(["--target", "recent", "--year", "2025", "--from", "2025-10", "--through", "2025-12", "--chunk", "year",
                  "--workdir", str(tmp_path / "raw"), "--out", str(tmp_path / "out")])
    assert rc == 0 and seen["from_month"] == 10
    seen.clear()
    bc.main(["--target", "recent", "--year", "2026", "--through", "2026-02", "--chunk", "year",
             "--workdir", str(tmp_path / "raw"), "--out", str(tmp_path / "out")])
    assert seen["from_month"] == 1


@pytest.mark.parametrize("bad_from,through", [
    ("2025-13", "2025-12"), ("2025-00", "2025-12"), ("2025-11", "2025-10"),
    ("2024-10", "2025-12"), ("abc", "2025-12"),
])
def test_main_from_invalid_exits_without_cds_request(tmp_path, monkeypatch, bad_from, through):
    client = fc.FakeCDSClient()
    monkeypatch.setattr(bc, "_make_client", lambda: client)
    monkeypatch.setattr(bc, "AREA", TINY)
    with pytest.raises(SystemExit) as e:
        bc.main(["--target", "recent", "--year", "2025", "--from", bad_from, "--through", through,
                 "--workdir", str(tmp_path / "raw"), "--out", str(tmp_path / "out")])
    assert e.value.code not in (0, None)
    assert client.calls == []


def test_build_recent_from_after_through_raises(tmp_path):
    c = fc.FakeCDSClient()
    with pytest.raises(ValueError):
        bc.build_recent(c, str(tmp_path / "raw"), str(tmp_path / "out"), 2025, 9, area=TINY, from_month=10)
    assert c.calls == []


# --- T14: issiqlik stressi (h29/h36/h37/h40) ---
def test_t14_8b_monthly_hot_extra_qatiy_va_nan():
    dates = bc.expected_dates(2021, [1, 2])
    n = len(dates)
    tmax = np.full((n, 1, 1), 20.0)
    tmin = np.full((n, 1, 1), 5.0)
    jan = [i for i, d in enumerate(dates) if d.month == 1]
    for i, v in zip(jan, [36.0, 36.5, 37.0, 37.5, 38.0, 40.0, 40.1, 29.0, 29.1]):
        tmax[i, 0, 0] = v
    hx = bc.monthly_hot_extra(dates, tmax, tmin, [1, 2, 3])
    assert float(hx[37][0, 0, 0]) == 4      # 37.5, 38.0, 40.0, 40.1 (37.0 qat'iy emas)
    assert float(hx[40][0, 0, 0]) == 1      # faqat 40.1 (40.0 qat'iy emas)
    assert float(hx[36][0, 0, 0]) == 6      # 36.5, 37.0, 37.5, 38.0, 40.0, 40.1
    assert float(hx[29][0, 0, 0]) == 8      # 29.0 emas; 29.1 va 36.0 dan yuqorilari
    assert float(hx[29][1, 0, 0]) == 0      # fevral: hammasi 20
    assert math.isnan(float(hx[37][2, 0, 0]))   # mart: kunlar yo'q
    # mavjud h (>35) bilan bir xil usul: NaN qoidasi ham bir xil
    tm = tmax.copy()
    tm[3, 0, 0] = np.nan
    hx2 = bc.monthly_hot_extra(dates, tm, tmin, [1, 2])
    _, h2 = bc.monthly_extras(dates, tm, tmin, np.array([41.0]), [1, 2])
    assert math.isnan(float(hx2[37][0, 0, 0])) and math.isnan(float(h2[0, 0, 0]))
    assert float(hx2[37][1, 0, 0]) == 0
    # chegara 35 bo'lsa mavjud h bilan bir xil son (usul bir xilligi)
    hx35 = bc.monthly_hot_extra(dates, tmax, tmin, [1, 2], chegaralar=(35,))
    _, h = bc.monthly_extras(dates, tmax, tmin, np.array([41.0]), [1, 2])
    assert np.array_equal(hx35[35], h)


def test_t14_monthly_cell_yozadi():
    t = np.zeros((2, 1, 1)); p = np.zeros((2, 1, 1))
    hx = {c: np.full((2, 1, 1), float(c)) for c in bc.ISSIQ_CHEGARALAR}
    cell = bc._monthly_cell(t, p, 0, 0, None, None, hx)
    assert cell["h37"] == [37.0, 37.0] and cell["h29"] == [29.0, 29.0]
    assert "h37" not in bc._monthly_cell(t, p, 0, 0)       # eski chaqiruv: kalitlar yo'q


def test_t14_chegaralar_iqlim_model_bilan_bir_xil():
    import iqlim_model
    assert tuple(bc.ISSIQ_CHEGARALAR) == tuple(iqlim_model.ISSIQ_CHEGARALAR)
