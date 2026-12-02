import copy
import json

import pytest

import ekin_parametrlari as ep
import gibrid_model


def _yoz(tmp_path, data):
    p = tmp_path / "p.json"
    p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return str(p)


def _haqiqiy():
    return copy.deepcopy(ep.yukla())


def test_1_yuklash():
    d = ep.yukla()
    assert len(d["ekinlar"]) == 6


def test_2_buzilgan_tartib(tmp_path):
    d = _haqiqiy()
    d["ekinlar"]["g'o'za"]["ph"]["c"] = 5.5  # c < b
    with pytest.raises(ValueError, match="g'o'za"):
        ep.yukla(_yoz(tmp_path, d))


def test_3_manba_yoq(tmp_path):
    d = _haqiqiy()
    d["ekinlar"]["g'o'za"]["ph"]["manba"] = ""
    with pytest.raises(ValueError, match="g'o'za"):
        ep.yukla(_yoz(tmp_path, d))


def test_oy_oraligi_va_kalit(tmp_path):
    d = _haqiqiy()
    d["ekinlar"]["sholi"]["harorat"]["oylar"] = [5, 13]
    with pytest.raises(ValueError, match="sholi"):
        ep.yukla(_yoz(tmp_path, d))
    d = _haqiqiy()
    del d["ekinlar"]["beda"]["gmin"]
    with pytest.raises(ValueError, match="beda"):
        ep.yukla(_yoz(tmp_path, d))


def test_kesh():
    assert ep.yukla() is ep.yukla()


def test_4_gumus_otkazish():
    assert ep.gumus_foiz(5.8) == pytest.approx(1.0, abs=0.001)
    assert ep.gumus_foiz(None) is None


@pytest.mark.parametrize("x,kutilgan", [
    (0.3, 0.4), (0.31, 0.5), (0.7, 0.6), (1.0, 0.8), (1.05, 0.9), (1.3, 0.9), (1.31, 1.0),
])
def test_5_mu_gumus(x, kutilgan):
    assert ep.mu_gumus(x) == kutilgan


def test_6_mu_gumus_none():
    assert ep.mu_gumus(None) is None


def test_7_mu_tekstura():
    assert ep.mu_tekstura(2) is None
    assert ep.mu_tekstura(4) == 0.8
    assert ep.mu_tekstura(5) == 1.0
    assert ep.mu_tekstura(7) == 0.7
    assert ep.mu_tekstura(None) is None
    with pytest.raises(ValueError):
        ep.mu_tekstura(9)


def test_8_ph_gozo():
    assert ep.ekin_mu("g'o'za", {"ph": 8.2})["ph"] == pytest.approx(0.8667, abs=1e-4)


def test_9_ph_sholi():
    # v1.2: sholida pH faqat veto (v1.1 da 0.75 edi)
    assert ep.ekin_mu("sholi", {"ph": 7.8})["ph"] == 1.0


# --- T12: sholida pH faqat veto ---
def test_t12_1_sholi_ishqoriy():
    assert ep.ekin_mu("sholi", {"ph": 7.9})["ph"] == 1.0


def test_t12_2_sholi_yuqori_chegara():
    assert ep.ekin_mu("sholi", {"ph": 9.0})["ph"] == 0.0
    q = dict.fromkeys(["ph", "soc_g_kg", "milliy_sinf", "ec", "t_mavsum", "sovuqsiz_kun"])
    q["ph"] = 9.0
    mu = ep.ekin_mu("sholi", q)
    w = {"ph": 0.25, "gumus": 0.2, "tekstura": 0.2, "ec": 0.15, "harorat": 0.2}
    mu["gumus"], mu["tekstura"], mu["ec"], mu["harorat"] = 1.0, 1.0, 1.0, 1.0
    natija = gibrid_model.agregat(mu, w, 0.5, ep.VETO)
    assert natija["K"] == 0 and natija["veto_sababi"] == "ph"


def test_t12_3_sholi_quyi_chegara():
    assert ep.ekin_mu("sholi", {"ph": 4.5})["ph"] == 0.0


def test_t12_4_boshqa_ekin_eskicha():
    d = ep.yukla()["ekinlar"]["g'o'za"]["ph"]
    kutilgan = gibrid_model.trapetsiya(7.9, d["a"], d["b"], d["c"], d["d"])
    assert "faqat_veto" not in d
    assert ep.ekin_mu("g'o'za", {"ph": 7.9})["ph"] == kutilgan


def test_t12_5_belgi_yoq_eski_trapetsiya(tmp_path):
    d = _haqiqiy()
    d["ekinlar"]["sholi"]["ph"].pop("faqat_veto")
    ep.yukla(_yoz(tmp_path, d))  # xatosiz yuklanadi
    ph = d["ekinlar"]["sholi"]["ph"]
    assert ep._mu_ph(7.8, ph) == pytest.approx(0.75)


def test_t12_6_notogri_belgi(tmp_path):
    d = _haqiqiy()
    d["ekinlar"]["sholi"]["ph"]["faqat_veto"] = "ha"
    with pytest.raises(ValueError):
        ep.yukla(_yoz(tmp_path, d))


def test_10_olma_yoq():
    ekinlar = ep.yukla()["ekinlar"]
    assert len(ekinlar) == 6 and "olma" not in ekinlar


def test_11_takroriy_oylar():
    assert ep.harorat_oylari("makkajo'xori", takroriy=True) == [7, 8, 9, 10]


def test_12_takroriy_bolmagan_ekin():
    assert ep.harorat_oylari("g'o'za", takroriy=True) == [4, 5, 6, 7, 8, 9]
    assert ep.harorat_oylari("g'o'za") == [4, 5, 6, 7, 8, 9]


def test_13_sovuqsiz():
    assert ep.ekin_mu("kartoshka", {"sovuqsiz_kun": 45})["sovuqsiz"] == 0.0


def test_14_sovuq_sezgir_none():
    assert ep.ekin_mu("sholi", {"sovuqsiz_kun": 100})["sovuqsiz"] is None


def test_noma_lum_ekin():
    with pytest.raises(KeyError):
        ep.ekin_mu("banan", {})
    with pytest.raises(KeyError):
        ep.harorat_oylari("banan")


def test_hammasi_none():
    q = dict.fromkeys(["ph", "soc_g_kg", "milliy_sinf", "ec", "t_mavsum", "sovuqsiz_kun"])
    assert ep.ekin_mu("g'o'za", q) == dict.fromkeys(
        ["ph", "gumus", "tekstura", "ec", "harorat", "sovuqsiz"])


def test_15_integratsiya():
    q = {"ph": 7.8, "soc_g_kg": 8.0, "milliy_sinf": 5, "ec": 1.0,
         "t_mavsum": 24, "sovuqsiz_kun": None}
    mu = ep.ekin_mu("g'o'za", q)
    for k in ("ph", "gumus", "tekstura", "ec", "harorat"):
        assert mu[k] == 1.0, k
    assert mu["sovuqsiz"] is None
    # vaznlar faqat test uchun (mu = 1 bo'lgani uchun S = 100 vaznga bog'liq emas)
    w = {"ph": 0.25, "gumus": 0.2, "tekstura": 0.2, "ec": 0.15, "harorat": 0.2}
    r = gibrid_model.agregat(mu, w, gamma=0.3, veto=ep.VETO)
    assert r["S"] == pytest.approx(100)
    assert r["yoq_omillar"] == ["sovuqsiz"]
