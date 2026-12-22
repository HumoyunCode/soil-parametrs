"""T31: ma'lumot fayli to'liqligi va hisoblash funksiyalari (tarmoqsiz)."""
import json

import numpy as np
import pytest

import gibrid_v2
from scripts import t31_tajribalar as t31

D = json.loads(t31.FAYL.read_text(encoding="utf-8"))
T = {t["id"]: t for t in D["tajribalar"]}


def test_har_tajribada_manba_bet_va_kamida_ikki_ec():
    for t in T.values():
        assert t["havola"].startswith("http") and t["bet"] and t["ec_usul"] and t["guruh"] in ("asosiy", "shartli")
        assert t["ekin"] in gibrid_v2.yukla()["ekinlar"]
        assert len({x[0] for x in t31.qatorlar(t)}) >= 2
    assert all(x["manba"] and x["sabab"] for x in D["chiqarilgan"] + D["matni_olinmagan"])


@pytest.mark.parametrize("kod,daraja,kutilgan,r2", [("P1", 2, [-0.0076, 0.036, 0.7428], 0.1865), ("P2", 1, [-0.102, 1.221], 0.683)])
def test_rasmdan_olingan_nuqtalar_manba_tenglamasini_beradi(kod, daraja, kutilgan, r2):
    x, y = np.array([q[:2] for q in t31.qatorlar(T[kod])]).T
    k = np.polyfit(x, y, daraja)
    assert k == pytest.approx(kutilgan, abs=0.01)
    assert 1 - ((y - np.polyval(k, x)) ** 2).sum() / ((y - y.mean()) ** 2).sum() == pytest.approx(r2, abs=0.005)


def test_ec_qiymat():
    assert t31.ec_qiymat({"ec_bosh": 2.0, "ec_oxir": 4.0}, 3.5) == pytest.approx(10.5)
    assert t31.ec_qiymat({"ec_bosh": None, "ec_oxir": 4.0}, 1.0) == 4.0
    assert t31.ec_qiymat({"ec_bosh": None, "ec_oxir": None}, 1.0) is None


def test_juft_moslik_teng_ball_blok_va_teskari():
    q = [(2.0, 5.0, None, True), (9.0, 3.0, None, True)]
    assert t31.juft_moslik(q, [100, 90]) == (1.0, 1, 0.0)
    assert t31.juft_moslik(q, [90, 100]) == (0.0, 1, 0.0)
    assert t31.juft_moslik(q, [100, 100]) == (0.5, 1, 1.0)
    assert t31.juft_moslik([(2.0, 5.0, "a", True), (9.0, 3.0, "b", True)], [100, 90]) == (None, 0, None)


def test_ball_faqat_ec_dan():
    assert t31.ball_ec("g'o'za", 7.7) == pytest.approx(100)
    assert t31.ball_ec("g'o'za", 12.7) == pytest.approx(74)
    assert t31.ball_ec("oq jo'xori", 20) == 0


def test_nisbiy_blok_ichida():
    assert t31.nisbiy([(1, 4.0, "a", True), (2, 2.0, "a", True), (1, 10.0, "b", True)]) == [1.0, 0.5, 1.0]


def test_xulosa_tajriba_soni_kam_bolsa():
    assert t31.xulosa([1.0] * 7) == "dalil yetarli emas"
    assert t31.xulosa([1.0] * 8) == "o'tdi"
    assert t31.xulosa([0.5] * 8) == "o'tmadi"


def test_sinf_boyicha_alohida_va_ec_siz():
    s = D["sinf_boyicha"]["qatorlar"]
    assert s and all(x["manba"] and x["ekin"] in gibrid_v2.yukla()["ekinlar"] and "ec_bosh" not in x for x in s)
    kuz, fao, dux = t31.sinf_nisbati({"ekin": "g'o'za", "hosil": {"kuchsiz": 40.0, "ortacha": 30.0}})
    assert (kuz, fao) == (0.75, 1.0) and dux == pytest.approx(0.72 / 0.96)
    assert t31.sinf_nisbati({"ekin": "oq jo'xori", "hosil": {"kuchsiz": 2.0, "ortacha": 1.0}})[2] is None


def test_bg1_shartli_guruhda():
    assert T["BG1"]["guruh"] == "shartli" and len(t31.qatorlar(T["BG1"])) == 12
