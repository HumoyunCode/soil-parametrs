"""T21: laboratoriya raqamlari, Excel shabloni va /api/lab (tarmoqsiz)."""
import io
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

import gibrid_v2_tavsiya as gt2
import laboratoriya as lab
import main
from tests.test_recommend_api import env, write_agro  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent
client = TestClient(main.app)
JOY = {"lat": 41.2995, "lon": 69.2401}


def _excel(*qatorlar):
    wb = load_workbook(io.BytesIO(lab.shablon()))
    for q in qatorlar:
        wb.worksheets[0].append(q)
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


def test_ec_turlari_manbali_va_togri_ogiriladi():
    for t in lab.sozlama()["ec_turlari"].values():
        assert t["koef"] is None or t["manba"]
    ece = lambda tur: lab.tekshir(7.9, 2.0, tur, None)[0]
    assert (ece("ece")["ece"], ece("ece")["ece_taxminiy"]) == (2.0, False)
    assert (ece("1:1")["ece"], ece("1:5")["ece"], ece("1:5")["ece_taxminiy"]) == (7.0, 7.0, True)
    assert ece("quruq")["ece"] is None and ece("bilmayman")["ece"] is None


@pytest.mark.parametrize("ph,ec,tur,esp", [(None, None, "ece", None), (79, 2, "ece", None), (7.9, -1, "ece", None),
                                         (7.9, 2, "boshqa", None), (float("nan"), 2, "ece", None), (7.9, 2, "ece", 101),
                                         (7.9, float("nan"), "quruq", None)])
def test_xato_kirish(ph, ec, tur, esp):
    assert lab.tekshir(ph, ec, tur, esp)[1]


def test_yoq_raqam_toldirilmaydi():
    r = lab.hisobla(lab.tekshir(7.9, 3.0, "bilmayman", None)[0], None)
    assert all(e["mu"]["ec"] is None and e["mu"]["harorat"] is None and e["toliq_emas"] for e in r["ekinlar"])
    assert len(r["eslatmalar"]) == 2


def test_lab_natijasi_v2_bilan_bir_xil():
    r = {e["ekin"]: e for e in lab.hisobla(lab.tekshir(7.9, 5.1, "ece", None)[0], None)["ekinlar"] if not e["takroriy"]}
    assert len(r) == 14
    assert (r["beda"]["S"], r["beda"]["sabab"], r["beda"]["sinf"]) == (77.4, "yer sho'r", "S2")
    assert (r["g'o'za"]["S"], r["g'o'za"]["sabab"]) == (75.0, "yer ishqoriy")
    past = {e["ekin"]: e["sabab"] for e in gt2.ekinlar_hisobi(5.3, None, None, None)}
    assert past["g'o'za"] == "yer nordon"


def test_api_lab(env):  # noqa: F811
    r = client.post("/api/lab", json={**JOY, "ph": 7.9, "ec": 5.1, "ec_turi": "ece"})
    assert r.status_code == 200 and r.json()["iqlim"]["used"] is False
    write_agro(str(env))
    main.weather_service.clear_weather_cache()
    b = client.post("/api/lab", json={**JOY, "ph": 7.9, "ec": 5.1, "ec_turi": "ece"}).json()
    assert b["iqlim"]["used"] is True and any(e["mu"]["harorat"] is not None for e in b["ekinlar"])
    assert client.post("/api/lab", json=JOY).status_code == 422
    assert client.post("/api/lab", json={"lat": 45.5, "lon": 73.5, "ph": 7}).status_code == 422
    en = client.post("/api/lab", json={**JOY, "ph": 7.9, "lang": "en"}).json()
    assert "Salinity was not entered and not used." in en["eslatmalar"]


def test_excel_aylanma_va_qator_xatosi(env):  # noqa: F811
    f = _excel(("A1", None, None, "7,9", 5.1, "ECe", None), ("A2", 41.3, 69.24, 7.5, 0.4, "Quruq qoldiq %", None),
               ("A3", None, None, "yo'q", 1, "ECe", None), ("A4", 41.3, None, 7.5, 1, "ECe", None), (None,) * 7)
    q = client.post("/api/lab/excel", params=JOY, content=f).json()["qatorlar"]
    assert [x["nom"] for x in q] == ["A1", "A2", "A3", "A4"]
    assert [bool(x["xato"]) for x in q] == [False, False, True, True]
    assert q[0]["kirish"]["ph"] == 7.9 and q[0]["lat"] == JOY["lat"] and q[1]["kirish"]["ece"] is None
    joysiz = client.post("/api/lab/excel", content=f).json()["qatorlar"]
    assert joysiz[0]["xato"] and not joysiz[1]["xato"]


def test_excel_yaroqsiz_fayl():
    for f in (b"salom", _excel(), b"0" * (lab.MAX_BAYT + 1), _excel(*[("x", None, None, 7, 1, "ECe", None)] * 201)):
        with pytest.raises(lab.FaylXato):
            lab.excel_oqi(f)
    assert len(lab.excel_oqi(_excel(*[("x", None, None, 7, 1, "ECe", None)] * 200))) == 200
    r = client.get("/api/lab/shablon.xlsx")
    assert r.status_code == 200 and r.content[:2] == b"PK"


def test_dala_sahifasi_va_js():
    r = client.get("/dala")
    assert r.status_code == 200 and "no-cache" in r.headers["cache-control"]
    assert client.get("/api/lab/sozlama").json() == lab.sozlama()
    js = (ROOT / "static" / "js" / "dala.js").read_text(encoding="utf-8")
    idlar = set(re.findall(r'\bid="([^"]+)"', r.text))
    assert set(re.findall(r'\$\("([^"]+)"\)', js)) <= idlar
    assert set(re.findall(r'<option value="([^"]+)"', r.text)) == set(lab.sozlama()["ec_turlari"])


@pytest.mark.skipif(shutil.which("node") is None, reason="node o'rnatilmagan")
def test_dala_js_funksiyalari():
    p = subprocess.run(["node", str(ROOT / "tests" / "js" / "run_dala_tests.js")], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert p.returncode == 0, p.stdout + p.stderr
