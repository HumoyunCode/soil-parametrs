"""v1.3.1: issiqlik stressi omili umumiy.issiqlik_yoqilgan sozlamasi bilan o'chirilgan (standart: false)."""
import copy
import json

import pytest

import ekin_parametrlari as ep
import gibrid_model
import gibrid_tavsiya as gt
import iqlim_model as im
from tests.test_gibrid_tavsiya import LAYERS, SAL, _ekinlar


def _iqlim(issiq_kun=None):
    """issiq_kun: har oyda barcha chegaralar uchun kun soni (None -> eski fayl: qatorlar None)."""
    sk = {c: [issiq_kun] * 12 for c in im.ISSIQ_CHEGARALAR}
    return im.IqlimProfil(oy_t=[24.0] * 12, oy_p=[30.0] * 12, sovuqsiz_kun=200.0, yer_turi="sugoriladigan",
                          issiq_kunlar=sk, yil=2016)


def test_json_standart_false():
    d = ep.yukla()
    assert d["umumiy"]["issiqlik_yoqilgan"] is False and d["versiya"] == "v1.3.1"
    assert "issiqlik stressi tajriba sifatida saqlanadi" in d["izoh"]
    assert ep.issiqlik_yoqilgan() is False
    # parametrlar saqlanib qoladi
    assert d["ekinlar"]["g'o'za"]["issiqlik"]["t_krit"] == 37


def test_kalit_yoq_standart_false(monkeypatch):
    d = copy.deepcopy(ep.yukla())
    d["umumiy"].pop("issiqlik_yoqilgan")
    monkeypatch.setattr(ep, "yukla", lambda *a, **k: d)
    assert ep.issiqlik_yoqilgan() is False
    assert ep.ekin_mu("g'o'za", {"issiq_ulush": 0.5})["issiqlik"] is None


@pytest.mark.parametrize("qiym", ["ha", 1, 0, "false", [], None])  # T15 (6): null ham xato
def test_notogri_belgi(tmp_path, qiym):
    d = copy.deepcopy(ep.yukla())
    d["umumiy"]["issiqlik_yoqilgan"] = qiym
    p = tmp_path / "p.json"
    p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ValueError):
        ep.yukla(str(p))


def test_a_false_mu_none_va_S_v13_bilan_bir_xil():
    # (a) false: g'o'za uchun mu_issiqlik None, issiq_ulush qanday bo'lsa ham
    assert ep.ekin_mu("g'o'za", {"issiq_ulush": 0.5})["issiqlik"] is None
    assert ep.ekin_mu("g'o'za", {"issiq_ulush": 1.0})["issiqlik"] is None
    # portal: kuchli issiq (h = oydagi kunlar) bilan ham, issiq ma'lumotsiz (eski fayl) bilan ham S bir xil
    qaynoq = gt.gibrid_tavsiya(LAYERS, SAL, _iqlim(31.0), "sugoriladigan")
    eski = gt.gibrid_tavsiya(LAYERS, SAL, _iqlim(None), "sugoriladigan")
    for kalit, r in _ekinlar(qaynoq).items():
        assert r["mu"]["issiqlik"] is None and r["f_issiqlik"] is None
        assert r["S"] == _ekinlar(eski)[kalit]["S"]
        assert "issiqlik" not in r["yoq_omillar"] and "issiqlik" not in r["parametr_yoq"]
    # v1.3 hisobi: issiqlik omilisiz agregat (mu dagi qolgan omillar)
    r = _ekinlar(qaynoq)[("g'o'za", False)]
    prm = gt.agregatsiya_parametrlari()
    mu13 = dict(r["mu"])
    mu13.pop("issiqlik")
    bor = [k for k, v in mu13.items() if v is not None]
    S13 = gibrid_model.agregat({k: mu13[k] for k in bor}, {k: 1 / len(bor) for k in bor},
                               prm["gamma"], ep.VETO, prm["eps"])["S"]
    assert r["S"] == pytest.approx(round(S13, 1), abs=1e-9)


def test_a_false_beda_va_iqlim_yoq_ro_yxatlarda_yoq():
    for iqlim in (None, _iqlim(None), _iqlim(3.0)):
        g = gt.gibrid_tavsiya(LAYERS, SAL, iqlim, "sugoriladigan")
        for r in g["ekinlar"]:
            assert "issiqlik" not in r["yoq_omillar"] and "issiqlik" not in r["parametr_yoq"], r["ekin"]


def test_b_true_bo_lsa_ishlaydi(monkeypatch):
    # (b) true: T14 1-testi (iyul 4, avgust 2 -> f = 6/62, mu = 0.9032)
    monkeypatch.setattr(ep, "issiqlik_yoqilgan", lambda: True)
    sk = {c: [None] * 12 for c in im.ISSIQ_CHEGARALAR}
    sk[37][6], sk[37][7] = 4, 2
    pr = im.IqlimProfil(oy_t=[24.0] * 12, oy_p=[30.0] * 12, sovuqsiz_kun=200.0, yer_turi="sugoriladigan",
                        issiq_kunlar=sk, yil=2016)
    f = im.issiqlik_ulushi(pr, [7, 8], 37)
    assert f == pytest.approx(6 / 62)
    assert ep.ekin_mu("g'o'za", {"issiq_ulush": f})["issiqlik"] == pytest.approx(0.9032, abs=1e-4)
    # yoqilganda beda -> parametr_yoq, eski fayl -> yoq_omillar (T14 xatti-harakati)
    g = gt.gibrid_tavsiya(LAYERS, SAL, _iqlim(None), "sugoriladigan")
    assert "issiqlik" in _ekinlar(g)[("g'o'za", False)]["yoq_omillar"]
    assert "issiqlik" in _ekinlar(g)[("beda", False)]["parametr_yoq"]
