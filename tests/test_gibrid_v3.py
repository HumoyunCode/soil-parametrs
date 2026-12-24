"""T34: laboratoriya modeli v3 (docs/MODEL.md, 10-bo'lim)."""
import pytest
from fastapi.testclient import TestClient

import gibrid_v2
import gibrid_v2_tavsiya as gt2
import gibrid_v3 as v3
import laboratoriya as lab
import main

EKINLAR = gibrid_v2.yukla()["ekinlar"]


def _lab(**k):
    kir, xato = lab.tekshir(7.9, 2.0, "ece", 6.0, **k)
    assert not xato
    return {(e["ekin"], e["takroriy"]): e for e in lab.hisobla(kir, None)["ekinlar"]}


def test_parametrlar_manbali_va_v2_bilan_izchil():
    p = v3.yukla()["ekinlar"]
    assert set(p) == set(EKINLAR)
    for ekin, e in p.items():
        for k in ("karbonat", "gips"):
            assert e[k] is None or (e[k]["manba"].startswith("SYS") and 0 < e[k]["b90"] < e[k]["b70"] < e[k]["b50"])
        oc2 = EKINLAR[ekin]["oc"]
        assert (e["oc"] is None) == (oc2 is None)
        assert oc2 is None or (e["oc"]["b90"], e["oc"]["b70"]) == (oc2["b90"], oc2["b70"])
    assert [k for k, e in p.items() if e["karbonat"] is None] == ["mosh"]
    assert {k for k, e in p.items() if e["gips"] is None} == {"mosh", "kartoshka"}


def test_kiritilmasa_v2_bilan_bir_xil():
    a = _lab()
    b = {(e["ekin"], e["takroriy"]): e for e in gt2.ekinlar_hisobi(7.9, 2.0, 6.0, None)}
    assert {k: (e["S"], e["sinf"], e["min_omil"]) for k, e in a.items()} == {k: (e["S"], e["sinf"], e["min_omil"]) for k, e in b.items()}
    assert all("karbonat" not in e["mu"] for e in b.values()) and all(e["mu"]["karbonat"] is None for e in a.values())


def test_karbonat_va_gips_ballga_kiradi():
    a, k, g = _lab(), _lab(karbonat=15.0), _lab(gips=3.0)
    i = ("piyoz", False)
    assert (a[i]["S"], k[i]["S"], k[i]["min_omil"], k[i]["sabab"]) == (80.0, 60.0, "karbonat", "karbonat ko'p")
    assert (g[i]["S"], g[i]["sabab"]) == (70.0, "gips ko'p")
    assert all(k[x]["S"] <= a[x]["S"] and g[x]["S"] <= a[x]["S"] for x in a)
    assert k[("mosh", False)]["S"] == a[("mosh", False)]["S"] and "karbonat" in k[("mosh", False)]["parametr_yoq"]


def test_sys_chegaralarida_90_70_50():
    for e in v3.yukla()["ekinlar"]:
        for om in v3.QOSHIMCHA:
            b = v3.yukla()["ekinlar"][e][om]
            if b:
                assert [v3.qoshimcha_mu(e, {om: b[q]})[0][om] for q in ("b90", "b70", "b50")] == pytest.approx([.9, .7, .5])


def test_unumdorlik_alohida_ball():
    a, u = _lab(), _lab(gumus=0.95)
    assert {k: e["S"] for k, e in a.items()} == {k: e["S"] for k, e in u.items()}
    assert u[("g'o'za", False)]["unumdorlik"]["sinf"] == "N" and u[("oq jo'xori", False)]["unumdorlik"]["sinf"] == "S1"
    assert u[("mosh", False)]["unumdorlik"] is None and a[("g'o'za", False)]["unumdorlik"] is None
    ballar = [v3.unumdorlik("g'o'za", x / 10)["S"] for x in range(0, 60)]
    assert ballar == sorted(ballar) and ballar[-1] == 100
    assert v3.unumdorlik("g'o'za", 0.7 * 1.724)["S"] == 70.0


def test_api_v3_faqat_laboratoriyada():
    r = TestClient(main.app).post("/api/lab", json={"lat": 41.2995, "lon": 69.2401, "ph": 7.9, "karbonat": 15, "gips": 1, "gumus": 0.95})
    d = r.json()
    assert r.status_code == 200 and d["versiya"] == "3.0" and d["kirish"]["karbonat"] == 15
    assert lab.tekshir(7.9, 2, "ece", None, karbonat=101)[1] and lab.tekshir(7.9, 2, "ece", None, gips=-1)[1]
