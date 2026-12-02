"""T16: validatsiya/tanlash.py (hudud, yil, prefiks, kenglik) va hudud_solishtirish.py testlari."""
import csv
import os
import statistics
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "validatsiya"))
shapefile = pytest.importorskip("shapefile")
pytest.importorskip("shapely")
import tanlash  # noqa: E402

ASL_SHP = r"D:\PhD-ishi\tuproq-namunalari\figshare\CAWa_CropType_samples.shp"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _shp(yol, yozuvlar):
    """yozuvlar: [(region, label_1, year, lon, lat)] -> kichik kvadrat poligonlar."""
    w = shapefile.Writer(str(yol), shapeType=shapefile.POLYGON)
    for f in ("region", "label_1", "label_2", "year", "date"):
        w.field(f, "C", size=20)
    w.field("area", "N", decimal=2, size=18)
    for region, label, year, lon, lat in yozuvlar:
        d = 0.001
        w.poly([[[lon, lat], [lon, lat + d], [lon + d, lat + d], [lon + d, lat], [lon, lat]]])
        w.record(region, label, "", str(year), "2015-06-01", 10000.0)
    w.close()
    return str(yol) + ".shp"


def _oqi(yol):
    with open(yol, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _ish(shp, out, *arg):
    log = []
    tanlash.main([shp, str(out), *arg], log=log.append)
    return log, _oqi(out)


@pytest.mark.skipif(not os.path.exists(ASL_SHP), reason="Remelgado shp fayli yo'q")
def test_1_regressiya_fargona_bayt_bir_xil(tmp_path):
    out = tmp_path / "f.csv"
    tanlash.main([ASL_SHP, str(out), "--hudud", "Fergana", "--prefiks", "F", "--kenglik", "40.7"], log=lambda *_: None)
    with open(os.path.join(ROOT, "validatsiya", "nuqtalar_fargona.csv"), "rb") as f:
        assert out.read_bytes() == f.read()


def test_2_yil_filtri(tmp_path):
    shp = _shp(tmp_path / "s", [("Khorezm", "cotton", 2008, 60.0, 41.0), ("Khorezm", "cotton", 2015, 60.1, 41.0),
                                ("Khorezm", "cotton", 2015, 60.2, 41.0), ("Fergana", "cotton", 2015, 71.0, 40.5)])
    _, q = _ish(shp, tmp_path / "o.csv", "--hudud", "Khorezm", "--yil", "2015", "--prefiks", "X")
    assert len(q) == 2 and {r["yil"] for r in q} == {"2015"}
    _, q2 = _ish(shp, tmp_path / "o2.csv", "--hudud", "Khorezm", "--yil", "2008", "2015", "--prefiks", "X")
    assert len(q2) == 3                                     # yilsiz: hudud bo'yicha hammasi (2 yil berilgan)
    _, q3 = _ish(shp, tmp_path / "o3.csv", "--hudud", "Khorezm", "--prefiks", "X")
    assert len(q3) == 3


def test_3_kvotadan_kam(tmp_path):
    shp = _shp(tmp_path / "s", [("Khorezm", "cotton", 2015, 60.0, 41.0)])
    log, q = _ish(shp, tmp_path / "o.csv", "--hudud", "Khorezm", "--prefiks", "X")
    assert len(q) == 1 and any("g'o'za mavjud 1 olindi 1" in str(x) for x in log)


def test_4_kenglik_ortacha(tmp_path):
    shp = _shp(tmp_path / "s", [("Khorezm", "cotton", 2015, 60.0, 40.84), ("Khorezm", "cotton", 2015, 60.1, 41.0)])
    log, _ = _ish(shp, tmp_path / "o.csv", "--hudud", "Khorezm", "--prefiks", "X")
    assert log[0].startswith("kenglik 40.9")               # (40.84 + 41.0)/2 = 40.92 -> 0.1° gacha
    assert tanlash.ortacha_kenglik({"g'o'za": [{"lat": 41.04}, {"lat": 41.0}]}) == 41.0
    log2, _ = _ish(shp, tmp_path / "o2.csv", "--hudud", "Khorezm", "--prefiks", "X", "--kenglik", "41.5")
    assert log2[0].startswith("kenglik 41.5")


def test_5_prefiks(tmp_path):
    shp = _shp(tmp_path / "s", [("Khorezm", "cotton", 2015, 60.0 + i / 100, 41.0) for i in range(3)])
    _, q = _ish(shp, tmp_path / "o.csv", "--hudud", "Khorezm", "--prefiks", "X")
    assert [r["id"] for r in q] == ["X001", "X002", "X003"]


def test_6_yoq_ekin_kalibrlash_xatosiz(tmp_path):
    """kalib/testda sholi 0 ta: kalibrlash xatosiz, sholi metrikada bo'sh (n=0), ball esa hisoblanadi."""
    from scripts import kalibrlash as kb
    from tests.test_kalibrlash import _sintetik, _yoz
    _sintetik(tmp_path)
    ust = ["id", "lat", "lon", "yil", "label_1", "qism", "blok", "holat", "ph", "iqlim_holat"]
    kirish = _oqi(tmp_path / "kirish.csv")
    for q in kirish:
        if q["label_1"] == "rice":
            q["label_1"] = "cotton"
    _yoz(tmp_path / "kirish.csv", ust, kirish)
    kb.ishga_tushir(str(tmp_path), str(tmp_path / "c"), bootstrap=5)
    auc = [q for q in _oqi(tmp_path / "c" / "auc_ekinlar.csv") if q["ekin"] == "sholi"]
    assert auc and all(q["n_ijobiy"] == "0" and q["auc"] == "" for q in auc)
    ichi = [q for q in _oqi(tmp_path / "c" / "nuqta_ichi_ekinlar.csv") if q["ekin"] == "sholi"]
    assert ichi and all(q["n"] == "0" and q["nuqta_ichi"] == "" for q in ichi)
    ballar = [q for q in _oqi(tmp_path / "c" / "ballar.csv") if q["ekin"] == "sholi" and q["model"] == "gibrid"]
    assert ballar and all(q["S"] != "" for q in ballar)    # ball hisoblanadi
    assert all(q["auc_makro"] not in ("", "nan") for q in _oqi(tmp_path / "c" / "modellar_test.csv")
               if q["model"] == "gibrid")


def test_7_solishtirish_S_median(tmp_path):
    from scripts import hudud_solishtirish as hs
    from scripts import kalibrlash as kb
    from tests.test_kalibrlash import _sintetik
    # (a) qo'lda: S = [10, 60, 80] -> median 60, S<50 ulushi 1/3
    nuq = [{"id": f"A{i}", "mu": {e: {"ph": 1.0} for e in kb.EKINLAR}} for i in range(3)]
    qator = [{"id": f"A{i}", "model": "gibrid", "ekin": "g'o'za", "S": s} for i, s in enumerate([10, 60, 80])]
    r = {q["ekin"]: q for q in hs.s_taqsimot("T", qator, nuq)}["g'o'za"]
    assert r["median"] == 60 and r["ulush_S_lt_50"] == pytest.approx(1 / 3) and r["n"] == 3
    # (b) 2 ta sintetik natija papkasi: to'liq oqim
    guruhlar = []
    for nom, seed in (("A", 1), ("B", 2)):
        p = tmp_path / nom
        p.mkdir()
        _sintetik(p, seed=seed)
        kb.ishga_tushir(str(p), str(p / "c"), bootstrap=5, tenglar=(0.5, 2.0))
        guruhlar.append((nom, str(p), "", str(p / "c")))
    chiq = tmp_path / "chiq"
    hs.yig(guruhlar, str(chiq))
    assert {f for f in os.listdir(chiq)} == {"kirish_taqsimot.csv", "mu_taqsimot.csv", "S_taqsimot.csv",
                                             "cheklovchi.csv", "metrikalar.csv"}
    for nom, _, _, kalib in guruhlar:
        ballar = _oqi(os.path.join(kalib, "ballar.csv"))
        for ekin in kb.EKINLAR:
            qol = statistics.median(float(q["S"]) for q in ballar if q["model"] == "gibrid" and q["ekin"] == ekin
                                    and q["S"] != "")
            fayl = [q for q in _oqi(chiq / "S_taqsimot.csv") if q["hudud"] == nom and q["ekin"] == ekin][0]
            assert float(fayl["median"]) == pytest.approx(qol, abs=1e-3)   # csv 4 xonaga yaxlitlaydi
    met = _oqi(chiq / "metrikalar.csv")
    assert {q["teng"] for q in met} == {"0.5", "2.0"} and any(q["model"] == "gibrid-chastota" for q in met)
