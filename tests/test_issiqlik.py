"""T14: issiqlik stressi omili (muhim davrda Tmax > T_krit bo'lgan kunlar ulushi)."""
import copy
import csv
import json

import pytest

import ekin_parametrlari as ep
import gibrid_model
import gibrid_tavsiya as gt
import iqlim_model as im
from tests.test_gibrid_tavsiya import LAYERS, SAL, _ekinlar


@pytest.fixture(autouse=True)
def _yoqilgan(monkeypatch):
    """Bu faylda omil yoqilgan deb olinadi (standart: JSON da false, qarang test_issiqlik_sozlama.py)."""
    monkeypatch.setattr(ep, "issiqlik_yoqilgan", lambda: True)


def _profil(h=None, yil=2016, **o):
    """h = {t_krit: {oy: kun}}; ko'rsatilmagan oylar None."""
    sk = {c: [None] * 12 for c in im.ISSIQ_CHEGARALAR}
    for c, oylar in (h or {}).items():
        for oy, v in oylar.items():
            sk[c][oy - 1] = v
    return im.IqlimProfil(oy_t=[24.0] * 12, oy_p=[30.0] * 12, sovuqsiz_kun=200.0, yer_turi="sugoriladigan",
                          issiq_kunlar=sk, yil=yil, **o)


def _yoz(tmp_path, d):
    p = tmp_path / "p.json"
    p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    return str(p)


def _haqiqiy():
    return copy.deepcopy(ep.yukla())


def test_1_ulush():
    pr = _profil({37: {7: 4, 8: 2}})
    f = im.issiqlik_ulushi(pr, [7, 8], 37)
    assert f == pytest.approx(6 / 62)
    assert ep.ekin_mu("g'o'za", {"issiq_ulush": f})["issiqlik"] == pytest.approx(0.9032, abs=1e-4)


def test_2_stress_yoq():
    pr = _profil({37: {7: 0, 8: 0}})
    assert ep.ekin_mu("g'o'za", {"issiq_ulush": im.issiqlik_ulushi(pr, [7, 8], 37)})["issiqlik"] == 1.0


def test_3_toliq_stress_veto_emas():
    pr = _profil({37: {7: 31, 8: 31}})
    f = im.issiqlik_ulushi(pr, [7, 8], 37)
    assert f == 1.0
    mu_i = ep.ekin_mu("g'o'za", {"issiq_ulush": f})["issiqlik"]
    assert mu_i == 0.0
    assert "issiqlik" not in ep.VETO and "issiqlik" in ep.OMILLAR
    mu = {"ph": 1.0, "gumus": 1.0, "issiqlik": mu_i}
    r = gibrid_model.agregat(mu, {k: 1 / 3 for k in mu}, 0.5, ep.VETO, 0.05)
    assert r["K"] == 1 and r["veto_sababi"] is None and r["S"] > 0
    assert r["min_omil"] == "issiqlik"


def test_4_eski_fayl():
    pr = _profil()                                   # h37 qatori yo'q (hammasi None)
    assert im.issiqlik_ulushi(pr, [7, 8], 37) is None
    assert im.issiqlik_ulushi(_profil({37: {7: 1}}), [7, 8], 37) is None    # bitta oy yo'q
    pr2 = im.IqlimProfil(oy_t=[24.0] * 12, oy_p=[30.0] * 12, sovuqsiz_kun=200.0, yer_turi="sugoriladigan")
    assert im.issiqlik_ulushi(pr2, [7, 8], 37) is None                      # issiq_kunlar umuman yo'q
    g = gt.gibrid_tavsiya(LAYERS, SAL, pr, "sugoriladigan")
    r = _ekinlar(g)[("g'o'za", False)]
    assert "issiqlik" in r["yoq_omillar"] and "issiqlik" not in r["parametr_yoq"]
    assert r["mu"]["issiqlik"] is None


def test_5_beda_parametr_yoq():
    pr = _profil({c: {m: 1 for m in range(1, 13)} for c in im.ISSIQ_CHEGARALAR})
    g = gt.gibrid_tavsiya(LAYERS, SAL, pr, "sugoriladigan")
    r = _ekinlar(g)[("beda", False)]
    assert r["mu"]["issiqlik"] is None and "issiqlik" in r["parametr_yoq"] and "issiqlik" not in r["yoq_omillar"]
    gozo = _ekinlar(g)[("g'o'za", False)]
    assert gozo["mu"]["issiqlik"] is not None and gozo["f_issiqlik"] is not None


def test_6_takroriy():
    pr = _profil({36: {6: 0, 7: 0, 8: 31}})
    assert ep.issiqlik_oylari("makkajo'xori") == [6, 7]
    assert ep.issiqlik_oylari("makkajo'xori", takroriy=True) == [8]
    assert im.issiqlik_ulushi(pr, ep.issiqlik_oylari("makkajo'xori", True), 36) == 1.0
    assert im.issiqlik_ulushi(pr, ep.issiqlik_oylari("makkajo'xori"), 36) == 0.0
    assert im.issiqlik_ulushi(_profil({36: {6: 3, 7: 3}}), ep.issiqlik_oylari("makkajo'xori"), 36) == pytest.approx(6 / 61)
    g = gt.gibrid_tavsiya(LAYERS, SAL, pr, "sugoriladigan")
    e = _ekinlar(g)
    assert e[("makkajo'xori", True)]["f_issiqlik"] == 1.0 and e[("makkajo'xori", False)]["f_issiqlik"] == 0.0


def test_7_kabisa():
    pr = _profil({37: {2: 3}}, yil=2016)
    assert im.issiqlik_ulushi(pr, [2], 37) == pytest.approx(3 / 29)
    assert im.issiqlik_ulushi(_profil({37: {2: 3}}, yil=2017), [2], 37) == pytest.approx(3 / 28)
    # mavsum yili 2017: fevral 2017 (oddiy), dekabr 2016 ga tegishli
    assert im._oy_kunlari(_profil(yil=2017), 12) == 31
    assert im._oy_kunlari(_profil(yil=None), 2) == 28


@pytest.mark.parametrize("tk", [38, 0, "37", True, None])
def test_9_notogri_t_krit(tmp_path, tk):
    d = _haqiqiy()
    d["ekinlar"]["g'o'za"]["issiqlik"]["t_krit"] = tk
    with pytest.raises(ValueError):
        ep.yukla(_yoz(tmp_path, d))


@pytest.mark.parametrize("oylar", [[0], [13], ["7"], [], [7.5]])
def test_9b_notogri_oylar(tmp_path, oylar):
    d = _haqiqiy()
    d["ekinlar"]["g'o'za"]["issiqlik"]["oylar"] = oylar
    with pytest.raises(ValueError):
        ep.yukla(_yoz(tmp_path, d))


def test_json_parametrlari():
    e = ep.yukla()["ekinlar"]
    kut = {"g'o'za": (37, [7, 8], "AB15", "MA23"), "kuzgi bug'doy": (40, [5], "IS18", "XA26"),
           "makkajo'xori": (36, [6, 7], "AX20", "SA23, AL23"), "sholi": (40, [8], "AX20", "TU21"),
           "kartoshka": (29, [5], "OS10", "AB23, YU22")}
    for ekin, (tk, oylar, m_t, m_o) in kut.items():
        b = e[ekin]["issiqlik"]
        assert (b["t_krit"], b["oylar"], b["oylar_holati"]) == (tk, oylar, "manba")
        assert m_t in b["manba"] and m_o in b["manba"]
    assert e["makkajo'xori"]["issiqlik"]["takroriy_oylar"] == [8] and "OX26" in e["makkajo'xori"]["issiqlik"]["manba"]
    assert e["beda"]["issiqlik"] is None
    d = ep.yukla()
    assert d["versiya"] == "v1.3.1"
    assert {"AB15", "AX20", "OS10", "IS18", "MA23", "XA26", "SA23", "AL23", "OX26", "TU21", "AB23", "YU22"} <= set(d["manbalar"])
    assert not any(b and b["oylar_holati"] == "farazi" for b in (x["issiqlik"] for x in e.values()))


def test_mu_issiqlik_kirish_yoq_va_blok_yoq():
    assert ep.ekin_mu("g'o'za", {})["issiqlik"] is None                  # kirish yo'q
    assert ep.ekin_mu("beda", {"issiq_ulush": 0.2})["issiqlik"] is None  # parametr yo'q


def test_profil_kuzatuv_va_yasash_h_qatorlari():
    mon = {"t": [10.0] * 12, "p": [5.0] * 12, "h37": [0, 0, 0, 0, 0, 1, 4, 2, 0, 0, 0, 0]}
    agro = {"available": True, "monthly": mon, "year": 2016, "window": {}}
    pr = im.profil_kuzatuv(agro, "sugoriladigan")
    assert pr.yil == 2016 and pr.issiq_kunlar[37][6] == 4 and pr.issiq_kunlar[40] == [None] * 12
    assert im.issiqlik_ulushi(pr, [7, 8], 37) == pytest.approx(6 / 62)
    pn = im.profil_yasash({"available": True, "monthly": mon, "metrics": {}}, "sugoriladigan")
    assert pn.yil is None and pn.issiq_kunlar[37][7] == 2
