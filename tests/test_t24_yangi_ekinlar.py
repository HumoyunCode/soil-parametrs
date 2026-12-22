"""T24: data/yangi_ekinlar_t24.json tekshiruvi (tarmoqsiz)."""
import json

import pytest

import ekin_parametrlari
from scripts import t24_yangi_ekinlar as t24

with open(t24.CHIQISH, encoding="utf-8") as f:
    D = json.load(f)
E = D["ekinlar"]
# FAO 29, 4-jadval, "0% hosil" ECe ustuni: FAO 61 dagi (t, b) bilan mustaqil tekshiruv (mosh va kungaboqar jadvalda yo'q)
F29_NOL = {"arpa": 28, "oq jo'xori": 13, "soya": 10, "pomidor": 13, "piyoz": 7.4, "sabzi": 8.1}


def test_ekinlar_va_model_ozgarmagan():
    assert set(E) == set(t24.EKINLAR) and len(E) == 8
    assert not set(E) & set(ekin_parametrlari.yukla()["ekinlar"])


def test_har_qiymatda_manba():
    for ekin, r in E.items():
        for k, v in r.items():
            if isinstance(v, dict) and k != "oylar":
                assert v["manba"].split(":")[0] in D["manbalar"], (ekin, k)
        assert (r["oylar"]["qiymat"] is None) == (r["oylar"]["manba"] is None), ekin
        assert (r["oylar"]["qiymat"] is not None) == (ekin != "kungaboqar"), ekin   # kungaboqar ekish muddati kitobda yo'q


@pytest.mark.parametrize("ekin", sorted(F29_NOL))
def test_ece_fao61_fao29_mos(ekin):
    e = E[ekin]["ece_fao"]
    assert e["t"] + 100 / e["b"] == pytest.approx(F29_NOL[ekin], abs=0.5)


def test_chegaralar_tartibi():
    for ekin, r in E.items():
        for k in ("ph_sys", "harorat_sys_mavsum"):
            if r[k]:
                v = [r[k][x] for x in ("n_s3", "s3_s2", "s2_s1", "s1_s2", "s2_s3", "s3_n")]
                assert v == sorted(v), (ekin, k)
        for k in ("ece_sys", "esp_sys"):
            if r[k]:
                assert r[k]["s1_s2"] <= r[k]["s2_s3"] <= r[k]["s3_n"], (ekin, k)
        for k in ("ph_ecocrop", "harorat_ecocrop"):
            v = [r[k][x] for x in "abcd"]
            assert v == sorted(v), (ekin, k)


def test_manbada_yoq_qiymat_none():
    assert E["soya"]["ph_sys"] is None                              # ALUES SOYASoil da pH qatori yo'q
    for k in ("ph_sys", "oc_foiz", "ece_sys", "esp_sys", "harorat_sys_mavsum"):
        assert E["mosh"][k] is None                                 # ALUES da mosh yo'q
    assert E["arpa"]["harorat_sys_mavsum"] is None


with open(t24.MAHALLIY, encoding="utf-8") as f:
    M = json.load(f)
BET = {"OS10": 444, "OS16": 220, "AX18": 408}


def _manba_tekshir(m):
    for q in m.split("; "):
        kod, betlar = q.split(": ")
        assert all(1 <= int(b) <= BET[kod] for b in betlar.split(", ")), m


def test_mahalliy_manba_va_oylar():
    assert set(M["manbalar"]) == set(BET)
    for g in ("chidamsiz", "o'rtacha", "chidamli"):
        a, b = M["sho'r_guruhlari"][g]["tuz_foiz"]
        assert 0 < a < b <= 1
    for ekin, r in M["ekinlar"].items():
        for d in r["muddatlar"]:
            _manba_tekshir(d["manba"])
            assert d["ekish"] and all(1 <= o <= 12 for o in d["ekish"] + (d["yigim"] or [])), (ekin, d)
        for k in ("harorat_qulay", "ph", "osuv_davri_kun"):
            if r.get(k):
                _manba_tekshir(r[k]["manba"])
                assert r[k]["dan"] <= r[k]["gacha"], (ekin, k)


def test_ph_jadvali_ekinlar_bilan_mos():
    j = M["ph_jadvali"]
    _manba_tekshir(j["manba"])
    for ekin in ("arpa", "kungaboqar", "soya", "kartoshka"):
        assert [M["ekinlar"][ekin]["ph"]["dan"], M["ekinlar"][ekin]["ph"]["gacha"]] == j[ekin], ekin


def test_t24_oylar_mahalliy_fayl_bilan_bir_xil():
    for ekin in E:
        assert E[ekin]["oylar"] == t24.oylar(ekin), ekin
