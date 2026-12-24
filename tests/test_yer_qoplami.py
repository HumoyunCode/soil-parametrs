"""T33: belgilangan dala suv yoki tik yonbag'irga tushishi. Haqiqiy qatlam (data/yer_qoplami.npz) bilan, tarmoqsiz."""
import numpy as np
import pytest
from fastapi.testclient import TestClient

import main
import yer_qoplami as yq
from scripts.build_yer_qoplami import kataklar, qiyalik

client = TestClient(main.app)


def _dala(lat, lon, d=0.003):
    return [[lat - d, lon - d], [lat - d, lon + d], [lat + d, lon + d], [lat + d, lon - d]]


@pytest.mark.parametrize("joy,holat", [((40.90, 67.00), "suv"),          # Aydarko'l
                                       ((41.83, 70.05), "tog"),          # Chotqol tizmasi
                                       ((40.70, 71.90), "yaroqli"),      # Farg'ona vodiysi
                                       ((39.80, 64.40), "yaroqli")])     # Buxoro vohasi
def test_haqiqiy_joylar(joy, holat):
    r = client.post("/api/yer", json={"nuqtalar": _dala(*joy)}).json()
    assert r["holat"] == holat, r
    assert bool(r["xabar"]) == (holat != "yaroqli")


def test_qatlam_butun_ozbekistonni_qoplaydi():
    assert {f"{y}_{x}" for y, x in kataklar()} == set(np.load(yq.YOL).files)


def test_malumot_yoq_bolsa_taxmin_qilinmaydi(monkeypatch):
    assert yq.tekshir(_dala(10.5, 10.5))["holat"] is None
    monkeypatch.setattr(yq, "katak", lambda *a: None)
    assert yq.tekshir(_dala(41, 67)) == {"holat": None, "suv": None, "tik": None, "xabar": None, "manba": yq.MANBA}


def test_ulush_va_qisman(monkeypatch):
    monkeypatch.setattr(yq, "katak", lambda lat, lon: (lon < 67 - 0.003 + 0.006 * 0.3, False))
    r = yq.tekshir(_dala(41, 67))
    assert r["holat"] == "qisman" and r["suv"] == pytest.approx(0.3, abs=0.01) and "30 %" in r["xabar"]
    monkeypatch.setattr(yq, "katak", lambda lat, lon: (False, lat > 40.9))
    assert yq.tekshir(_dala(41, 67), "en")["holat"] == "tog" and "mountain" in yq.tekshir(_dala(41, 67), "en")["xabar"]


def test_qiyalik_formulasi():
    m = 111_320.0 / yq.N
    z = np.repeat((np.arange(yq.N) * m * 0.25)[:, None], yq.N, axis=1)      # shimol-janub bo'yicha 25 %
    assert qiyalik(z, 40) == pytest.approx(25.0)
    assert qiyalik(z.T, 40)[-1, 5] == pytest.approx(25 / np.cos(np.radians(40)), rel=1e-3)


def test_api_yer_xato_kirish():
    for n in ([], [[10, 10]], [["a", 1]]):
        assert client.post("/api/yer", json={"nuqtalar": n}).status_code == 422
