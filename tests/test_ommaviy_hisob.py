"""scripts/ommaviy_hisob.py testlari. Tarmoq va haqiqiy iqlim fayllari YO'Q: tuproq va iqlim soxta funksiyalar."""
import csv
import json

import pytest

import ekin_parametrlari as ep
import iqlim_model as im
import soil_service
import weather_service
from scripts import ommaviy_hisob as oh

N_EKIN = len(ep.yukla()["ekinlar"])  # JSON dan (qattiq yozilmagan)

LAYER = {"phh2o": 7.8, "soc": 8.0, "clay": 25, "sand": 30, "silt": 45}
LAYERS = {"0-5 cm": LAYER, "5-15 cm": LAYER, "15-30 cm": LAYER}
USTUNLAR = ["id", "lon", "lat", "ekin", "ekinlar", "label_1", "label_2", "yil", "sana", "maydon_ga", "blok", "qism",
            "fid"]


class Sanagich:
    def __init__(self, fn):
        self.fn, self.chaqiruvlar = fn, []

    def __call__(self, *a):
        self.chaqiruvlar.append(a)
        return self.fn(*a)


def _tuproq(lat, lon):
    return {"layers": LAYERS, "salinity": {"available": True, "ec_0_30": 1.0, "esp_0_30": 3.0}, "source": "soxta"}


def _iqlim_24(lat, lon, yil):
    return im.IqlimProfil(oy_t=[24.0] * 12, oy_p=[30.0] * 12, sovuqsiz_kun=200.0, yer_turi="sugoriladigan",
                          davr=f"{yil - 1}-10 - {yil}-09", rejim="kuzatuv")


def _iqlim_yoq(lat, lon, yil):
    raise weather_service.WeatherUnavailable("no_data", "fayl yo'q")


def _tuproq_yoq(lat, lon):
    raise soil_service.NoSoilDataError()


def _nuqta(id_="F1", label="cotton", yil="2016"):
    return {"id": id_, "lon": "71.2", "lat": "40.3", "ekin": "g'o'za", "ekinlar": "g'o'za", "label_1": label,
            "label_2": "summer", "yil": yil, "sana": "", "maydon_ga": "5", "blok": "1_1", "qism": "kalib", "fid": "1"}


def _kirish_csv(tmp_path, nuqtalar):
    yol = tmp_path / "kirish_nuqtalar.csv"
    with open(yol, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=USTUNLAR)
        w.writeheader()
        w.writerows(nuqtalar)
    return str(yol)


def _oqi(papka, nom):
    with open(papka / nom, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _ishla(tmp_path, nuqtalar, tuproq=_tuproq, iqlim=_iqlim_24, **kw):
    kirish = _kirish_csv(tmp_path, nuqtalar)
    chiqish = tmp_path / "natija"
    meta = oh.ishga_tushir(kirish, str(chiqish), tuproq_olish=tuproq, iqlim_olish=iqlim, **kw)
    return chiqish, meta


def test_1_oddiy_nuqta(tmp_path):
    chiqish, _ = _ishla(tmp_path, [_nuqta()])
    mu = _oqi(chiqish, "mu.csv")
    assert len(mu) == N_EKIN
    g = next(q for q in mu if q["ekin"] == "g'o'za")
    assert float(g["mu_ph"]) == 1.0
    assert float(g["mu_gumus"]) == 1.0
    sinf = int(_oqi(chiqish, "kirish.csv")[0]["milliy_sinf"])
    assert float(g["mu_tekstura"]) == ep.mu_tekstura(sinf)


def test_2_harorat_24(tmp_path):
    chiqish, _ = _ishla(tmp_path, [_nuqta()])
    mu = {q["ekin"]: q for q in _oqi(chiqish, "mu.csv")}
    assert float(mu["g'o'za"]["t_mavsum"]) == 24.0
    assert float(mu["g'o'za"]["mu_harorat"]) == 1.0
    assert float(mu["kuzgi bug'doy"]["t_mavsum"]) == 24.0
    assert float(mu["kuzgi bug'doy"]["mu_harorat"]) == pytest.approx(0.75)


def test_3_takroriy(tmp_path):
    chiqish, _ = _ishla(tmp_path, [_nuqta(label="wheat-maize")])
    mk = [q for q in _oqi(chiqish, "mu.csv") if q["ekin"] == "makkajo'xori"]
    assert sorted(q["takroriy"] for q in mk) == ["0", "1"]
    assert len(_oqi(chiqish, "mu.csv")) == N_EKIN + 1


def test_4_tuproq_xatosi(tmp_path):
    def tuproq(lat, lon):
        if lat == 40.3 and lon == 71.2:
            raise soil_service.NoSoilDataError()
        return _tuproq(lat, lon)

    n2 = dict(_nuqta("F2"), lat="40.5")
    chiqish, meta = _ishla(tmp_path, [_nuqta("F1"), n2], tuproq=tuproq)
    kirish = _oqi(chiqish, "kirish.csv")
    assert kirish[0]["holat"].startswith("ma'lumot yo'q")
    assert kirish[1]["holat"] == "ok"
    mu = _oqi(chiqish, "mu.csv")
    assert all(q["id"] == "F2" for q in mu) and len(mu) == N_EKIN
    assert meta["ok_soni"] == 1 and meta["nuqtalar_soni"] == 2


def test_5_iqlim_xatosi(tmp_path):
    chiqish, _ = _ishla(tmp_path, [_nuqta()], iqlim=_iqlim_yoq)
    k = _oqi(chiqish, "kirish.csv")[0]
    assert k["holat"] == "ok"
    assert k["iqlim_holat"] == "fayl yo'q"
    g = next(q for q in _oqi(chiqish, "mu.csv") if q["ekin"] == "g'o'za")
    assert g["mu_harorat"] == ""
    assert float(g["mu_ph"]) == 1.0


def test_6_yil_uzatiladi(tmp_path):
    iq = Sanagich(_iqlim_24)
    _ishla(tmp_path, [_nuqta(yil="2016")], iqlim=iq)
    assert iq.chaqiruvlar and iq.chaqiruvlar[0][2] == 2016


def test_7_kesh(tmp_path):
    t1 = Sanagich(_tuproq)
    _ishla(tmp_path, [_nuqta()], tuproq=t1)
    assert len(t1.chaqiruvlar) == 1
    t2 = Sanagich(_tuproq)
    chiqish, _ = _ishla(tmp_path, [_nuqta()], tuproq=t2)
    assert t2.chaqiruvlar == []
    assert len(_oqi(chiqish, "mu.csv")) == N_EKIN  # keshdan ham to'liq natija
    t3 = Sanagich(_tuproq)
    _ishla(tmp_path, [_nuqta()], tuproq=t3, qayta=True)
    assert len(t3.chaqiruvlar) == 1


def test_7b_malumot_yoq_keshlanmaydi(tmp_path):
    _ishla(tmp_path, [_nuqta()], tuproq=_tuproq_yoq)
    t = Sanagich(_tuproq)
    chiqish, _ = _ishla(tmp_path, [_nuqta()], tuproq=t)
    assert len(t.chaqiruvlar) == 1
    assert _oqi(chiqish, "kirish.csv")[0]["holat"] == "ok"


def test_8_none_formati(tmp_path):
    chiqish, _ = _ishla(tmp_path, [_nuqta(), _nuqta("F2")], iqlim=_iqlim_yoq)
    for nom in ("kirish.csv", "mu.csv", "portal.csv"):
        matn = (chiqish / nom).read_text(encoding="utf-8")
        assert "None" not in matn, nom


def test_9_meta(tmp_path):
    chiqish, meta = _ishla(tmp_path, [_nuqta("F1"), _nuqta("F2")], iqlim=_iqlim_yoq)
    m = json.loads((chiqish / "meta.json").read_text(encoding="utf-8"))
    assert m["nuqtalar_soni"] == 2 and m["ok_soni"] == 2
    assert m["iqlim_bor_soni"] == 0
    assert m["parametrlar_versiya"] == ep.yukla()["versiya"]
    assert m == meta


def test_10_portal(tmp_path):
    chiqish, _ = _ishla(tmp_path, [_nuqta()])
    portal = _oqi(chiqish, "portal.csv")
    g = [q for q in portal if q["ekin"] == "G'o'za (paxta)" or "o'za" in q["ekin"]]
    assert g, [q["ekin"] for q in portal]
    assert isinstance(float(g[0]["S_final"]), float)
    assert [int(q["orin"]) for q in portal] == list(range(1, len(portal) + 1))


def test_limit(tmp_path):
    chiqish, meta = _ishla(tmp_path, [_nuqta("F1"), _nuqta("F2"), _nuqta("F3")], limit=2)
    assert meta["nuqtalar_soni"] == 2
    assert len(_oqi(chiqish, "kirish.csv")) == 2


def test_11_kesh_faqat_tuproq_iqlim_qayta_hisoblanadi(tmp_path):
    chiqish, _ = _ishla(tmp_path, [_nuqta()], iqlim=_iqlim_yoq)
    g = next(q for q in _oqi(chiqish, "mu.csv") if q["ekin"] == "g'o'za")
    assert g["mu_harorat"] == ""
    # keshda faqat tuproq: iqlim/mu/portal yo'q
    kesh = json.loads((chiqish / "kesh" / "F1.json").read_text(encoding="utf-8"))
    assert set(kesh) == {"versiya", "layers", "salinity", "source"}

    t = Sanagich(_tuproq)
    chiqish, _ = _ishla(tmp_path, [_nuqta()], tuproq=t, iqlim=_iqlim_24)  # --qayta siz
    assert t.chaqiruvlar == []
    g = next(q for q in _oqi(chiqish, "mu.csv") if q["ekin"] == "g'o'za")
    assert float(g["mu_harorat"]) == 1.0
    assert _oqi(chiqish, "kirish.csv")[0]["iqlim_holat"] == ""


def test_12_eski_kesh_formati_ochiriladi(tmp_path):
    kesh_papka = tmp_path / "natija" / "kesh"
    kesh_papka.mkdir(parents=True)
    (kesh_papka / "F1.json").write_text(json.dumps({"kirish": {"id": "F1", "holat": "ok"}, "mu": [], "portal": []}),
                                        encoding="utf-8")
    t = Sanagich(_tuproq)
    chiqish, _ = _ishla(tmp_path, [_nuqta()], tuproq=t)
    assert len(t.chaqiruvlar) == 1  # eski kesh e'tiborga olinmadi
    yangi = json.loads((chiqish / "kesh" / "F1.json").read_text(encoding="utf-8"))
    assert yangi["versiya"] == oh.KESH_VERSIYA and "layers" in yangi
    assert len(_oqi(chiqish, "mu.csv")) == N_EKIN


def test_t14_issiqlik_ustunlari(tmp_path, monkeypatch):
    monkeypatch.setattr(ep, "issiqlik_yoqilgan", lambda: True)
    def iqlim(lat, lon, yil):
        p = _iqlim_24(lat, lon, yil)
        p.yil = yil
        p.issiq_kunlar = {c: [None] * 12 for c in im.ISSIQ_CHEGARALAR}
        p.issiq_kunlar[37][6], p.issiq_kunlar[37][7] = 4.0, 2.0       # iyul 4, avgust 2
        return p
    chiqish, _ = _ishla(tmp_path, [_nuqta()], iqlim=iqlim)
    mu = {q["ekin"]: q for q in _oqi(chiqish, "mu.csv")}
    g = mu["g'o'za"]
    assert float(g["f_issiqlik"]) == pytest.approx(6 / 62, abs=1e-3) and float(g["mu_issiqlik"]) == pytest.approx(1 - 6 / 62, abs=1e-3)
    assert mu["beda"]["mu_issiqlik"] == "" and mu["beda"]["f_issiqlik"] == ""         # parametr yo'q
    assert mu["sholi"]["mu_issiqlik"] == ""                                            # h40 qatori yo'q -> kirish yo'q


def test_t14_issiqlik_iqlim_yoq(tmp_path):
    chiqish, _ = _ishla(tmp_path, [_nuqta()], iqlim=_iqlim_yoq)
    assert all(q["mu_issiqlik"] == "" for q in _oqi(chiqish, "mu.csv"))


def test_t15_7_issiqlik_o_chiq_ustunlar_bosh(tmp_path):
    """T15 (7): sozlama false (standart), iqlim va issiq kunlar bor -> mu_issiqlik, f_issiqlik bo'sh."""
    assert ep.issiqlik_yoqilgan() is False
    def iqlim(lat, lon, yil):
        p = _iqlim_24(lat, lon, yil)
        p.yil = yil
        p.issiq_kunlar = {c: [30.0] * 12 for c in im.ISSIQ_CHEGARALAR}
        return p
    chiqish, _ = _ishla(tmp_path, [_nuqta()], iqlim=iqlim)
    qatorlar = _oqi(chiqish, "mu.csv")
    assert qatorlar and all(q["mu_issiqlik"] == "" and q["f_issiqlik"] == "" for q in qatorlar)
