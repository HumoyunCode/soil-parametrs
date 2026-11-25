import random

import pytest

from gibrid_model import (
    agregat,
    maas_hoffman,
    osuvchi,
    teng_ball_kaliti,
    tartiblash,
    trapetsiya,
)

W = {"pH": 0.4, "gumus": 0.3, "tekstura": 0.3}
VETO = {"pH"}


def test_1_trapetsiya_oddiy():
    assert trapetsiya(7.8, 4.5, 5.5, 7.0, 8.5) == pytest.approx(0.4667, abs=1e-4)


def test_2_trapetsiya_chegara():
    p = (4.5, 5.5, 7.0, 8.5)
    assert trapetsiya(p[0], *p) == 0
    assert trapetsiya(p[1], *p) == 1
    assert trapetsiya(p[2], *p) == 1
    assert trapetsiya(p[3], *p) == 0


def test_3_trapetsiya_b_teng_a():
    assert trapetsiya(5, 5, 5, 7, 8) == 1


def test_trapetsiya_none_va_osuvchi():
    assert trapetsiya(None, 1, 2, 3, 4) is None
    assert osuvchi(None, 1, 2) is None
    assert osuvchi(0, 1, 2) == 0
    assert osuvchi(3, 1, 2) == 1
    assert osuvchi(1.5, 1, 2) == pytest.approx(0.5)


def test_4_maas_hoffman():
    assert maas_hoffman(10, 7.7, 5.2) == pytest.approx(0.8804, abs=1e-4)


def test_5_maas_hoffman_nol():
    assert maas_hoffman(20, 1.7, 12) == 0.0


def test_6_maas_hoffman_none():
    assert maas_hoffman(10, None, 5.2) is None
    assert maas_hoffman(10, 7.7, None) is None
    assert maas_hoffman(None, 7.7, 5.2) is None


@pytest.mark.parametrize("gamma,kutilgan", [(0, 70.12), (0.3, 66.92), (0.5, 64.86), (1, 60.00)])
def test_7_makkajoxori(gamma, kutilgan):
    mu = {"pH": 0.667, "gumus": 0.876, "tekstura": 0.6}
    r = agregat(mu, W, gamma, VETO)
    assert r["S"] == pytest.approx(kutilgan, abs=0.01)
    assert r["K"] == 1


@pytest.mark.parametrize("gamma,kutilgan", [(0, 85.79), (0.3, 77.065), (0.5, 71.75), (1, 60.00)])
def test_8_gozo(gamma, kutilgan):
    mu = {"pH": 1, "gumus": 1, "tekstura": 0.6}
    r = agregat(mu, W, gamma, VETO)
    assert r["S"] == pytest.approx(kutilgan, abs=0.01)
    assert r["min_omil"] == "tekstura"


def test_9_veto():
    r = agregat({"pH": 0, "gumus": 1, "tekstura": 1}, W, 0.3, VETO)
    assert r["S"] == 0
    assert r["K"] == 0
    assert r["veto_sababi"] == "pH"


def test_10_veto_bolmagan_nol():
    r = agregat({"pH": 1, "gumus": 0, "tekstura": 1}, W, 0, VETO)
    assert r["S"] == pytest.approx(100 * 0.05 ** 0.3, abs=0.01)
    assert r["S"] == pytest.approx(40.71, abs=0.01)
    assert r["K"] == 1
    assert r["veto_sababi"] is None


def test_11_omil_yoq():
    w = {"pH": 0.3, "gumus": 0.25, "tekstura": 0.25, "EC": 0.2}
    mu = {"pH": 0.9, "gumus": 0.8, "tekstura": 0.7, "EC": None}
    r = agregat(mu, w, 0.3, VETO)
    assert r["vaznlar"]["pH"] == pytest.approx(0.375)
    assert r["vaznlar"]["gumus"] == pytest.approx(0.3125)
    assert r["vaznlar"]["tekstura"] == pytest.approx(0.3125)
    assert "EC" not in r["vaznlar"]
    assert r["yoq_omillar"] == ["EC"]
    assert sum(r["vaznlar"].values()) == pytest.approx(1.0)


def test_12_hammasi_none():
    r = agregat({"pH": None, "gumus": None, "tekstura": None}, W, 0.3, VETO)
    assert r["S"] is None
    assert r["K"] is None
    assert r["yoq_omillar"] == ["pH", "gumus", "tekstura"]


@pytest.mark.parametrize("gamma", [0, 0.3, 0.5, 1])
def test_13_ideal_yer(gamma):
    r = agregat({"pH": 1, "gumus": 1, "tekstura": 1}, W, gamma, VETO)
    assert r["S"] == pytest.approx(100)


def test_14_monotonlik():
    rng = random.Random(1)
    nomlar = list(W)
    for _ in range(200):
        mu = {k: rng.random() for k in nomlar}
        gamma = rng.random()
        s0 = agregat(mu, W, gamma, VETO)["S"]
        k = rng.choice(nomlar)
        mu2 = dict(mu)
        mu2[k] = min(1.0, mu[k] + rng.random() * (1 - mu[k]))
        s1 = agregat(mu2, W, gamma, VETO)["S"]
        assert s1 >= s0 - 1e-9


def test_15_xato_kirish():
    mu = {"pH": 1, "gumus": 1, "tekstura": 1}
    with pytest.raises(ValueError):
        agregat(mu, W, 1.2, VETO)
    with pytest.raises(ValueError):
        agregat(mu, W, -0.1, VETO)
    with pytest.raises(ValueError):
        agregat(mu, {"pH": 0.5, "gumus": -0.1, "tekstura": 0.6}, 0.3, VETO)
    with pytest.raises(ValueError):
        agregat({"pH": 1, "boshqa": 1}, W, 0.3, VETO)  # vazni yo'q omil


def test_16_teng_ballar():
    r = tartiblash([
        {"ekin": "A", "S": 100.0, "D": 0.4},
        {"ekin": "B", "S": 99.8, "D": 0.1},
    ])
    assert [x["ekin"] for x in r] == ["B", "A"]


def test_tartiblash_farq_katta_va_none():
    r = tartiblash([
        {"ekin": "A", "S": 50.0, "D": 0.1},
        {"ekin": "N", "S": None, "D": None},
        {"ekin": "B", "S": 60.0, "D": 0.9},
    ])
    assert [x["ekin"] for x in r] == ["B", "A", "N"]


def test_teng_ball_kaliti():
    chegara = {"pH": (4.5, 5.5, 7.5, 8.5), "gumus": (0, 2, 2, 3)}
    # pH: m=6.5, c-b=2 -> |7.5-6.5|/2 = 0.5; gumus c==b -> o'tkaziladi
    assert teng_ball_kaliti({"pH": 7.5, "gumus": 2.0}, chegara) == pytest.approx(0.5)
    assert teng_ball_kaliti({"pH": None, "gumus": 2.0}, chegara) is None
    assert teng_ball_kaliti({}, chegara) is None


def test_tartiblash_guruh_boshiga_nisbatan():
    # A(100) va B(99.6) bitta guruh; C(99.2) guruh boshidan 0.8 uzoq -> ikkinchi guruh (C, D)
    r = tartiblash([
        {"ekin": "A", "S": 100.0, "D": 0.9},
        {"ekin": "B", "S": 99.6, "D": 0.8},
        {"ekin": "C", "S": 99.2, "D": 0.7},
        {"ekin": "D", "S": 98.8, "D": 0.1},
    ])
    assert [x["ekin"] for x in r] == ["B", "A", "D", "C"]


def test_agregat_mu_none_vazni_yoq_jim_otkaziladi():
    r = agregat({"ph": 1, "sovuqsiz": None}, {"ph": 1}, 0.3, {"ph"})
    assert r["S"] == pytest.approx(100)
    assert "sovuqsiz" in r["yoq_omillar"]


def test_agregat_mu_bor_vazni_yoq_xato():
    with pytest.raises(ValueError):
        agregat({"ph": 1, "x": 0.5}, {"ph": 1}, 0.3, {"ph"})
