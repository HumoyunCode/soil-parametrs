"""T19 (scripts/t19_sinov.py) testlari. Tarmoq va haqiqiy Excel ishlatilmaydi."""
import json
import os

import pytest

from scripts import kalibrlash as kb
from scripts import t19_sinov as t19

TALAB = {"qiymatlar": {
    "ph": {"kartoshka": {"N|S3 past": 4.8, "S2|S1 past": 5.6, "S1|S2 yuqori": 7.0, "S3|N yuqori": 8.2}},
    "oc_karbonatli": {"sholi": {"N|S3 past": 0.7, "S2|S1 past": 1.5}},
    "ece_sys": {"beda": {"S1|S2 yuqori": 5.0, "S3|N yuqori": 12.0}},
    "ece_fao": {"beda": {"h100": 2.0, "h0": 16.0}},
    "esp": {"makkajo'xori": {"S1|S2 yuqori": 15.0, "S3|N yuqori": 25.0}},
    "tekstura": {"makkajo'xori": {"sinflar": {"S1": ["CL", "SiCL"], "S2": ["SL"], "S3": ["fS"], "N": ["Cm"]}},
                 "kuzgi bug'doy": {"sinflar": {"S1": ["CL"], "S2": [], "S3": ["SL"], "N": []}}},
}}
Q = {"ph": 7.6, "soc": 10.0, "ec": 8.5, "esp": 20.0, "usda": "clay loam"}


def test_kam_yaxshi():
    assert t19.kam_yaxshi(3, 5, 12) == 1.0
    assert t19.kam_yaxshi(12, 5, 12) == 0.0
    assert t19.kam_yaxshi(8.5, 5, 12) == pytest.approx(0.5)
    assert t19.kam_yaxshi(None, 5, 12) is None


def test_mu_yangi_ph_trapetsiya():
    # 7.6: c=7.0, d=8.2 oralig'ida: (8.2-7.6)/1.2
    assert t19.mu_yangi("ph", "kartoshka", Q, TALAB, "oc_karbonatli", "ece_sys") == pytest.approx(0.5)


def test_mu_yangi_oc_osuvchi_va_soc_birligi():
    # SOC 10 g/kg = OC 1.0 %: (1.0-0.7)/(1.5-0.7)
    assert t19.mu_yangi("gumus", "sholi", Q, TALAB, "oc_karbonatli", "ece_sys") == pytest.approx(0.375)
    assert t19.mu_yangi("gumus", "sholi", dict(Q, soc=None), TALAB, "oc_karbonatli", "ece_sys") is None


def test_mu_yangi_ece_sys_va_fao():
    assert t19.mu_yangi("ec", "beda", Q, TALAB, "oc_karbonatli", "ece_sys") == pytest.approx(0.5)
    assert t19.mu_yangi("ec", "beda", Q, TALAB, "oc_karbonatli", "ece_fao") == pytest.approx((16 - 8.5) / 14)


def test_mu_yangi_esp_yoq_ekin_none():
    assert t19.mu_yangi("esp", "makkajo'xori", Q, TALAB, "oc_karbonatli", "ece_sys") == pytest.approx(0.5)
    assert t19.mu_yangi("esp", "g'o'za", Q, TALAB, "oc_karbonatli", "ece_sys") is None    # jadvalda qator yo'q


def test_tekstura_sinf_va_noaniqlik():
    f = lambda ekin, usda: t19.mu_yangi("tekstura", ekin, dict(Q, usda=usda), TALAB, "x", "y")
    assert f("makkajo'xori", "clay loam") == 1.0
    assert f("makkajo'xori", "sandy loam") == pytest.approx(2 / 3)
    assert f("kuzgi bug'doy", "silty clay loam") is None     # bug'doy sinflarida SiCL yo'q: to'ldirilmaydi
    assert f("makkajo'xori", "clay") is None                 # 'clay' noaniq: kiritilmagan
    assert f("sholi", "clay loam") is None                   # sholida tekstura sinflari bo'sh
    assert f("makkajo'xori", "") is None


def test_sinflar_ajrat_va_son_yaxlitlash():
    assert t19.sinflar_ajrat("S1: C<60s, SiC; S2: SCL; S3: SL; N: Cm") == {
        "S1": ["C<60s", "SiC"], "S2": ["SCL"], "S3": ["SL"], "N": ["Cm"]}
    assert t19._son("8.199999999999999") == 8.2
    assert t19._son("") is None


def test_talablar_json_tuzilishi_va_manba():
    with open(t19.TALABLAR_YOL, encoding="utf-8") as f:
        d = json.load(f)["qiymatlar"]
    for guruh in ("ph", "oc_karbonatli", "oc_karbonatsiz", "ece_sys", "ece_fao"):
        assert set(d[guruh]) == set(t19.QATORLAR['ph']), guruh                    # 6 ekin
    assert "g'o'za" not in d["esp"] and "g'o'za" not in d["tekstura"]    # bo'sh qiymat to'ldirilmagan
    assert set(d["tekstura"]) == {"kuzgi bug'doy", "makkajo'xori"}
    for guruh in d.values():
        for rec in guruh.values():
            assert rec["manba"] and rec["bet"] and rec["excel_qator"]  # har qiymatda manba


def test_esp_omili_kalibrlashga_faqat_patch_bilan_kiradi():
    assert "esp" not in kb.OMILLAR                                # modul o'zgarmagan
