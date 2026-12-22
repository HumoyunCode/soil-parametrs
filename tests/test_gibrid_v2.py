"""T26: gibrid model v2 (docs/MODEL.md v2.1): parametrlar, mu, ball, tavsiya qatlami va API."""
import json
import math
import re
from pathlib import Path

import pytest

import ekin_parametrlari as ep
import gibrid_model
import gibrid_v2 as g2
import gibrid_v2_tavsiya as gt2
from scripts import t26_v2_parametrlar as t26
from tests.test_gibrid_tavsiya import SAL, URL, UZ_BELGI, _iqlim, _layers, client, env  # noqa: F401

E = g2.yukla()["ekinlar"]
MODEL_MD = (Path(__file__).resolve().parent.parent / "docs" / "MODEL.md").read_text(encoding="utf-8")


def _sal(ec=1.0, esp=3.0):
    return {"available": True, "ec_0_30": ec, "esp_0_30": esp}


def _tavsiya(ec=1.0, esp=3.0, iqlim="bor", lang="uz", **qatlam):
    return gt2.gibrid_v2_tavsiya(_layers(**qatlam), _sal(ec, esp), _iqlim() if iqlim == "bor" else iqlim, "sugoriladigan", lang)


def _bitta(g, ekin, takroriy=False):
    r, = [x for x in g["ekinlar"] if x["ekin"] == ekin and x["takroriy"] is takroriy]
    return r


# ---------------------------------------------------------------- parametrlar
def test_json_manbadan_qayta_qurilganda_bir_xil():
    assert t26.qur() == json.loads(t26.CHIQISH.read_text(encoding="utf-8"))


def test_14_ekin_va_har_qiymatda_manba():
    assert len(E) == 14
    for ekin, e in E.items():
        for k in ("ph", "ec", "harorat"):
            assert e[k]["manba"], (ekin, k)
        for k in ("oc", "esp", "tekstura"):
            assert e[k] is None or e[k]["manba"], (ekin, k)
        assert (e["harorat"]["oylar"] is None) == (e["harorat"]["oylar_manba"] is None), ekin
        assert e["ph"]["nuqtalar"] == sorted(e["ph"]["nuqtalar"]), ekin
    assert [k for k, e in E.items() if e["harorat"]["oylar"] is None] == ["kungaboqar", "oq jo'xori"]
    assert E["arpa"]["harorat"]["oylar_holati"] == "ekspert"


def test_model_md_jadvali_json_bilan_mos():
    jadval = MODEL_MD.split("## 5.")[1].split("**Manbalar.**")[0]
    son = lambda s: [float(x) for x in re.findall(r"\d+(?:\.\d+)?", s)]  # noqa: E731
    korildi = 0
    for qator in jadval.splitlines():
        c = [x.strip() for x in qator.strip("|").split("|")]
        ekin = c[0].replace(" (kuzgi)", "")
        if len(c) != 7 or ekin not in E:
            continue
        korildi += 1
        e = E[ekin]
        assert son(c[1].replace("AX18", ""))[-len(e["ph"]["nuqtalar"]):] == e["ph"]["nuqtalar"], ekin
        assert son(c[2]) == ([e["oc"]["b90"], e["oc"]["b70"]] if e["oc"] else []), ekin
        assert son(c[3]) == [e["ec"]["t"], e["ec"]["b"]], ekin
        assert son(c[4]) == ([e["esp"][k] for k in ("b90", "b70", "b50")] if e["esp"] else []), ekin
        assert son(c[5]) == [e["harorat"][k] for k in "abcd"], ekin
        oylar = []
        for bolak in c[6].split(";")[0].replace("bahorgi", "").split("(")[0].split(","):
            m = re.findall(r"\d+", bolak)
            oylar += list(range(int(m[0]), int(m[-1]) + 1)) if m else []
        assert oylar == (e["harorat"]["oylar"] or []), ekin
    assert korildi == 14


def test_mavsum_oylari_qoidasi():
    assert t26.mavsum_oylari({"ekish": [2, 3], "yigim": [9, 10]}, None) == list(range(3, 11))
    assert t26.mavsum_oylari({"ekish": [4, 5], "yigim": None}, {"dan": 80, "gacha": 170}) == [5, 6, 7, 8, 9]
    assert t26.mavsum_oylari({"ekish": [10], "yigim": [6]}, None) == [10, 11, 12, 1, 2, 3, 4, 5, 6]
    assert t26.mavsum_oylari({"ekish": [4], "yigim": None}, None) is None


# ---------------------------------------------------------------- mu
@pytest.mark.parametrize("ekin", [k for k, e in E.items() if e["ph"]["tur"] == "sys"])
def test_ph_ball_nuqtalari(ekin):
    b = E[ekin]["ph"]
    for x, y in zip(b["nuqtalar"], (0.5, 0.7, 0.9, 0.9, 0.7, 0.5)):
        assert g2.mu_ph(x, b) == pytest.approx(y), (ekin, x)
    assert g2.mu_ph(3.0, b) == g2.mu_ph(11.0, b) == 0.1            # veto emas
    xs = [3 + i * 0.01 for i in range(801)]
    m = [g2.mu_ph(x, b) for x in xs]
    tepa = max(m)
    assert tepa == pytest.approx(1.0) and all(0.1 <= v <= 1.0 for v in m)
    oy = m.index(tepa)
    assert all(p <= q + 1e-12 for p, q in zip(m[:oy], m[1:oy + 1]))  # tepagacha kamaymaydi
    oxir = len(m) - 1 - m[::-1].index(tepa)
    assert all(p >= q - 1e-12 for p, q in zip(m[oxir:], m[oxir + 1:]))


def test_ph_kartoshka_ozbek_tuprogida_rad_etilmaydi():
    assert g2.mu_ph(7.78, E["kartoshka"]["ph"]) == pytest.approx(0.744)   # JAMRIS 4-e'tirozi


def test_esp_va_none():
    b = E["makkajo'xori"]["esp"]
    assert [g2.mu_esp(x, b) for x in (0, 7.5, 15, 20, 25, 100, 120)] == pytest.approx([1, 1, .9, .7, .5, .1, .1])
    assert g2.mu_esp(None, b) is None and g2.mu_esp(5, None) is None and g2.mu_ph(None, E["sholi"]["ph"]) is None


def test_duxovniy_v1_bilan_bir_xil_va_jadvaldan_tashqari_none():
    v1 = ep.yukla()["ekinlar"]["g'o'za"]["ec"]
    for ec in (1, 2, 2.5, 3, 5, 6, 9, 12, 15):
        assert g2.ec_duxovniy(ec, E["g'o'za"]["ec"]) == pytest.approx(ep._mu_ec(ec, v1, "duxovniy"))
    assert g2.ec_duxovniy(12, E["g'o'za"]["ec"]) == pytest.approx(0.45)
    assert g2.ec_duxovniy(16.1, E["g'o'za"]["ec"]) is None
    assert g2.ec_duxovniy(5, E["arpa"]["ec"]) is None


# ---------------------------------------------------------------- ball
Q = {"ph": 7.55, "ec": 4.95, "esp": 13.5, "t_mavsum": None, "sovuqsiz_kun": None}


def test_ball_eng_cheklovchi_omil():
    mu = {"ph": 0.8, "ec": 0.6, "esp": 0.9, "harorat": 1.0, "sovuqsiz": None}
    a = g2.ball(mu)
    assert a["S"] == pytest.approx(60) and a["min_omil"] == "ec"
    t = g2.taqqoslash(mu)
    pr = 0.8 * 0.6 * 0.9
    assert t["gamma_0"] == pytest.approx(100 * pr ** 0.25)
    assert t["gamma_05"] == pytest.approx(100 * math.sqrt(0.6 * pr ** 0.25))
    assert t["storie"] == pytest.approx(100 * pr)
    assert t["khiddir"] == pytest.approx(60 * math.sqrt(0.8 * 0.9))


def test_veto_faqat_ec_va_harorat():
    asos = {"ph": 1.0, "ec": 1.0, "esp": 1.0, "harorat": 1.0, "sovuqsiz": None}
    for k in ("ec", "harorat"):
        a = g2.ball(dict(asos, **{k: 0.0}))
        assert (a["S"], a["K"], a["veto_sababi"]) == (0.0, 0, k)
        assert set(g2.taqqoslash(dict(asos, **{k: 0.0})).values()) == {0.0}
    assert g2.ball(dict(asos, ph=0.0))["S"] == pytest.approx(5)      # eps, veto emas


def test_shorlanish_ballni_oshirmaydi_va_sezadi():
    for ekin in E:
        s = [g2.ball(g2.ekin_mu(ekin, dict(Q, ec=ec)))["S"] for ec in range(0, 25)]
        assert all(a >= b for a, b in zip(s, s[1:])), ekin
        assert s[24] < 50, ekin
    s12 = {e: g2.ball(g2.ekin_mu(e, dict(Q, ec=12)))["S"] for e in E}
    assert sorted(s12, key=s12.get)[-2:] == ["g'o'za", "arpa"]


def test_malumot_yoq_none():
    mu = g2.ekin_mu("arpa", dict.fromkeys(Q))
    assert set(mu.values()) == {None}
    assert g2.ball(mu)["S"] is None and set(g2.taqqoslash(mu).values()) == {None}
    with pytest.raises(KeyError):
        g2.ekin_mu("olma", Q)


@pytest.mark.parametrize("s,k", [(None, None), (100, "S1"), (90, "S1"), (89.9, "S2"), (70, "S2"), (69.9, "S3"), (50, "S3"), (49.9, "N"), (0, "N")])
def test_sinf(s, k):
    assert g2.sinf(s) == k


# ---------------------------------------------------------------- tavsiya qatlami
def test_tavsiya_royxati_va_belgilar():
    g = _tavsiya()
    assert g["mavjud"] and g["gamma"] == 1.0 and g["versiya"] == "2.1"
    assert len(g["ekinlar"]) == 16                                   # 14 + takroriy makkajo'xori va kartoshka
    assert {r["ekin"] for r in g["ekinlar"] if r["toliq_emas"]} == {"kungaboqar", "oq jo'xori"}
    for r in g["ekinlar"]:
        assert r["S"] == pytest.approx(100 * min(v for v in r["mu"].values() if v is not None), abs=0.06)
        assert "gumus" not in r["mu"] and "tekstura" not in r["mu"]
    assert "harorat" in _bitta(g, "kungaboqar")["parametr_yoq"]
    assert "esp" in _bitta(g, "g'o'za")["parametr_yoq"]
    assert _bitta(g, "arpa")["oylar_holati"] == "ekspert"


def test_oc_ballga_tasir_qilmaydi_faqat_tavsiya():
    kam, kop = _tavsiya(soc=4.0), _tavsiya(soc=30.0)
    assert {(r["ekin"], r["takroriy"]): r["S"] for r in kam["ekinlar"]} == {(r["ekin"], r["takroriy"]): r["S"] for r in kop["ekinlar"]}
    assert _bitta(kam, "beda")["yaxshilash"] and "0.40 %" in _bitta(kam, "beda")["yaxshilash"][0]
    assert not _bitta(kop, "beda")["yaxshilash"]
    assert not _bitta(kam, "mosh")["yaxshilash"]                     # chegarasi yo'q: belgi ham yo'q


def test_tekstura_va_suv_ogohlantirishi():
    ogir, yengil = _tavsiya(clay=50, sand=20, silt=30), _tavsiya(clay=5, sand=88, silt=7)
    matn = "tuproq og'ir"
    assert {r["ekin"] for r in ogir["ekinlar"] if any(matn in x for x in r["ogoh"])} == {"kartoshka", "sabzi", "piyoz", "pomidor"}
    assert not any(matn in x for r in yengil["ekinlar"] for x in r["ogoh"])
    assert len(_bitta(ogir, "sholi")["ogoh"]) == 1 and len(_bitta(yengil, "sholi")["ogoh"]) == 2


def test_shor_yuvish_va_duxovniy():
    kuchli, kam = _tavsiya(ec=12.0), _tavsiya(ec=1.0)
    assert any("sho'r yuvish" in x for x in kuchli["ogohlantirishlar"])
    assert not any("sho'r yuvish" in x for x in _tavsiya(ec=8.0)["ogohlantirishlar"])
    r = _bitta(kuchli, "g'o'za")
    assert r["ec_duxovniy"] == 0.45 and r["mu"]["ec"] == pytest.approx(0.776, abs=1e-3)
    assert _bitta(kuchli, "arpa")["ec_duxovniy"] is None
    assert all(x["ec_duxovniy"] is None for x in kam["ekinlar"])
    assert _bitta(kuchli, "sholi")["holat"] == "yaroqsiz" and _bitta(kuchli, "sholi")["veto_sababi"] == "ec"


def test_iqlim_va_ec_yoq():
    g = _tavsiya(iqlim=None)
    assert all(r["toliq_emas"] for r in g["ekinlar"])
    assert "harorat" in _bitta(g, "g'o'za")["yoq_omillar"] and "harorat" in _bitta(g, "kungaboqar")["parametr_yoq"]
    h = gt2.gibrid_v2_tavsiya(_layers(), None, _iqlim(), "sugoriladigan")
    assert all(r["mu"]["ec"] is None and r["mu"]["esp"] is None and r["toliq_emas"] for r in h["ekinlar"])
    assert "esp" in _bitta(h, "beda")["yoq_omillar"] and "esp" in _bitta(h, "mosh")["parametr_yoq"]


def test_tartib_va_teng_ball_wgm():
    g = _tavsiya(ec=5.0)
    r = g["ekinlar"]
    assert [x["orin"] for x in r] == list(range(1, 17))
    for a, b in zip(r, r[1:]):
        assert a["S"] >= b["S"] - 0.6
        if a["S"] == b["S"] and a["wgm"] is not None and b["wgm"] is not None:
            assert a["wgm"] >= b["wgm"]
    teng = gibrid_model.tartiblash([{"n": 1, "S": 80.2, "D": -0.8}, {"n": 2, "S": 80.0, "D": -0.9}])
    assert [x["n"] for x in teng] == [2, 1]


# ---------------------------------------------------------------- API
def test_api_v2(env):  # noqa: F811
    b = client.get(URL + "&model=gibrid_v2").json()
    assert b["status"] == "success" and b["model"] == "gibrid_v2"
    assert len(b["gibrid"]["ekinlar"]) == 16 and b["warnings"] == b["gibrid"]["ogohlantirishlar"]
    k = client.get(URL).json()
    assert b["iqlim"] == k["iqlim"] and b["profile"] == k["profile"]
    lalmi = client.get(URL + "&model=gibrid_v2&yer_turi=lalmi").json()
    assert lalmi["gibrid"]["mavjud"] is False and lalmi["gibrid"]["sabab"]


def test_api_v2_en(env):  # noqa: F811
    g = client.get(URL + "&model=gibrid_v2&lang=en").json()["gibrid"]
    matn = [r["ekin_nom"] for r in g["ekinlar"]] + [x for r in g["ekinlar"] for x in r["ogoh"] + r["yaxshilash"]] + g["ogohlantirishlar"]
    assert "Winter barley" in matn and "Sorghum" in matn
    assert not [x for x in matn if UZ_BELGI.search(x) or x.startswith("gib")]
