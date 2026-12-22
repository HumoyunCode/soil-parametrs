"""T20 (scripts/t20_gaez.py) testlari. Tarmoq ishlatilmaydi."""
import numpy as np
import pandas as pd
import pytest

from scripts import t20_gaez as t20


def test_t20_url_va_kodlar():
    u = t20.url("si", "COT")
    assert u.startswith("/vsicurl/https://storage.googleapis.com/fao-gismgr-gaez-v5-data/")
    assert u.endswith("RES05-SXX30AS/GAEZ-V5.RES05-SXX30AS.HP0120.AGERA5.HIST.COT.HILM.tif")
    assert t20.url("hosil", "WPO").endswith("GAEZ-V5.RES05-YCX30AS.HP0120.AGERA5.HIST.WPO.HILM.tif")
    assert t20.KOD["sholi"] == "RCW" and t20.KOD["kuzgi bug'doy"] == "WHE"


def test_t20_gaez_df_masshtab_va_nodata():
    gaez = pd.DataFrame([
        {"slug": "s", "id": "1", "ekin": "beda", "si_x100": 7500.0, "hosil": 10000.0},
        {"slug": "s", "id": "1", "ekin": "sholi", "si_x100": np.nan, "hosil": np.nan},
    ])
    qism = pd.DataFrame({"qism": ["test"], "blok": ["b1"], "kuzatilgan": ["beda"]}, index=["1"])
    df = t20.gaez_df(gaez, {"beda": 20000.0, "sholi": 1.0}, qism, "s")
    si = df[(df["model"] == "gaez_si") & (df["ekin"] == "beda")]["S"].iloc[0]
    h = df[(df["model"] == "gaez_hosil") & (df["ekin"] == "beda")]["S"].iloc[0]
    assert si == pytest.approx(75.0) and h == pytest.approx(50.0)
    assert df[(df["ekin"] == "sholi")]["S"].isna().all()           # nodata None bo'lib qoladi, 0 emas
