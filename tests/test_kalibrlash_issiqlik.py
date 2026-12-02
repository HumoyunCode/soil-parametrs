"""T15: kalibrlash.py da issiqlik omili umumiy.issiqlik_yoqilgan / --issiqlik bilan boshqariladi."""
import csv
import json

import pytest

import ekin_parametrlari as ep
from scripts import kalibrlash as kb
from tests.test_kalibrlash import _sintetik, _yoz


def _issiqlik_bilan(tmp_path, qiym=0.5):
    """mu.csv ga mu_issiqlik ustunini to'ldirib qo'shadi (v1.4 formati)."""
    mu = list(csv.DictReader(open(tmp_path / "mu.csv", encoding="utf-8")))
    for q in mu:
        q["mu_issiqlik"] = qiym
    _yoz(tmp_path / "mu.csv", list(mu[0].keys()), mu)


def _S(natija, **kw):
    nuq, *_ = kb.nuqtalarni_yig(str(natija), **kw)
    return [[kb.modellar_S(m, 0.5, 0.05)["gibrid"] for m in n["mu"].values()] for n in nuq], nuq


def test_1_oddiy_bosh_issiqlik(tmp_path):
    _sintetik(tmp_path)                              # mu_issiqlik ustuni yo'q (bo'sh)
    assert kb.faol_omillar() == tuple(k for k in ep.OMILLAR if k != "issiqlik")
    S, nuq = _S(tmp_path)
    assert all(v["issiqlik"] is None for n in nuq for v in n["mu"].values())
    assert all("issiqlik" not in kb.teng_vaznlar(v) for n in nuq for v in n["mu"].values())
    assert kb.ogohlantirishlar(str(tmp_path), None) == []


def test_2_eski_fayl_toldirilgan_ogohlantirish(tmp_path):
    _sintetik(tmp_path)
    S1, _ = _S(tmp_path)
    _issiqlik_bilan(tmp_path)
    S2, nuq = _S(tmp_path)
    assert S1 == S2                                  # issiqlik hisobga olinmaydi
    assert all(v["issiqlik"] is None for n in nuq for v in n["mu"].values())
    assert "mu faylida issiqlik qiymatlari bor, hisobga olinmadi" in kb.ogohlantirishlar(str(tmp_path), None)
    meta = kb.ishga_tushir(str(tmp_path), str(tmp_path / "c"), bootstrap=5)
    assert meta["issiqlik_hisobda"] is False
    assert "mu faylida issiqlik qiymatlari bor, hisobga olinmadi" in meta["ogohlantirishlar"]
    assert json.load(open(tmp_path / "c" / "meta.json", encoding="utf-8"))["issiqlik_hisobda"] is False


def test_3_issiqlik_bayrog_i_hisobga_oladi(tmp_path, capsys):
    _sintetik(tmp_path)
    S1, _ = _S(tmp_path)
    _issiqlik_bilan(tmp_path, 0.2)
    S3, nuq = _S(tmp_path, issiqlik=True)
    assert all(v["issiqlik"] == 0.2 for n in nuq for v in n["mu"].values())
    assert "issiqlik" in kb.faol_omillar(True) and S3 != S1
    assert kb.ogohlantirishlar(str(tmp_path), None, issiqlik=True) == []
    meta = kb.ishga_tushir(str(tmp_path), str(tmp_path / "c"), bootstrap=5, issiqlik=True)
    assert meta["issiqlik_hisobda"] is True and meta["ogohlantirishlar"] == []
    assert "OGOHLANTIRISH" not in capsys.readouterr().err


def test_4_sozlama_true_ustun_yoq(tmp_path, monkeypatch):
    _sintetik(tmp_path)                              # v1.3 fayli: mu_issiqlik ustuni yo'q
    monkeypatch.setattr(ep, "issiqlik_yoqilgan", lambda: True)
    assert "issiqlik" in kb.faol_omillar()
    nuq, *_ = kb.nuqtalarni_yig(str(tmp_path))       # xato yo'q
    assert all(v["issiqlik"] is None for n in nuq for v in n["mu"].values())
    meta = kb.ishga_tushir(str(tmp_path), str(tmp_path / "c"), bootstrap=5)
    assert meta["issiqlik_hisobda"] is True and meta["ogohlantirishlar"] == []


def test_5_versiya_ogohlantirishi(tmp_path, capsys):
    _sintetik(tmp_path)
    (tmp_path / "meta.json").write_text(json.dumps({"parametrlar_versiya": "v1.4"}), encoding="utf-8")
    xabar = kb.ogohlantirishlar(str(tmp_path), None)
    assert len(xabar) == 1 and "v1.4" in xabar[0] and ep.yukla()["versiya"] in xabar[0]
    # --mu berilsa ogohlantirilmaydi
    assert kb.ogohlantirishlar(str(tmp_path), str(tmp_path / "mu.csv")) == []
    kb.ishga_tushir(str(tmp_path), str(tmp_path / "c"), bootstrap=5)
    assert "OGOHLANTIRISH" in capsys.readouterr().err
    # versiya mos kelsa ogohlantirish yo'q
    (tmp_path / "meta.json").write_text(json.dumps({"parametrlar_versiya": ep.yukla()["versiya"]}), encoding="utf-8")
    assert kb.ogohlantirishlar(str(tmp_path), None) == []
