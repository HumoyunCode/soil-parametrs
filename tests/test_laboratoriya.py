"""T21: laboratoriya raqamlari, Excel shabloni va /api/lab (tarmoqsiz)."""
import io
import json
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
    ece = lambda tur: lab.tekshir(7.9, 2.0, tur, None)[0]["ece_oraliq"]
    assert ece("ece") == [2.0, 2.0]
    assert ece("1:1") == pytest.approx([4.12, 7.2]) and ece("1:5") == pytest.approx([7.0, 13.3])
    assert ece("quruq") is None and ece("bilmayman") is None


@pytest.mark.parametrize("ph,ec,tur,esp", [(None, None, "ece", None), (79, 2, "ece", None), (7.9, -1, "ece", None),
                                         (7.9, 2, "boshqa", None), (float("nan"), 2, "ece", None), (7.9, 2, "ece", 101),
                                         (7.9, float("nan"), "quruq", None)])
def test_xato_kirish(ph, ec, tur, esp):
    assert lab.tekshir(ph, ec, tur, esp)[1]


def test_yoq_raqam_toldirilmaydi():
    r = lab.hisobla(lab.tekshir(7.9, 3.0, "bilmayman", None)[0], None)
    assert all(e["mu"]["ec"] is None and e["mu"]["harorat"] is None and e["toliq_emas"] for e in r["ekinlar"])
    assert len(r["eslatmalar"]) == 2


def test_oraliq_ikki_chegarada_hisoblanadi():
    r = lab.hisobla(lab.tekshir(7.9, 1.1, "1:5", None)[0], None)
    chegara = [{(e["ekin"], e["takroriy"]): e for e in gt2.ekinlar_hisobi(7.9, ec, None, None)} for ec in (1.1 * 6.65, 1.1 * 3.5)]
    assert any(e["oraliq"] for e in r["ekinlar"])
    for e in r["ekinlar"]:
        past, yuqori = (c[(e["ekin"], e["takroriy"])] for c in chegara)
        assert e["S"] == past["S"] and past["S"] <= yuqori["S"]      # sho'r oshsa ball oshmaydi
        assert e["oraliq"] == (None if past["S"] == yuqori["S"] else
                               {"S": [past["S"], yuqori["S"]], "sinf": [past["sinf"], yuqori["sinf"]]})
    for lang in ("uz", "en"):
        m = lab.hisobla(lab.tekshir(7.9, 1.1, "1:5", None, lang)[0], None, lang)["eslatmalar"]
        assert all(x in m[0] for x in ("EC 1:5 = 1.1", "3.9–7.3", "WUFMAS, 1997", "Akramkhanov et al., 2010")) and "ECe" in m[1]


def test_ece_bitta_natija_va_shor_ogohlantirishi():
    r = lab.hisobla(lab.tekshir(7.9, 5.1, "ece", None)[0], None)
    assert all(e["oraliq"] is None for e in r["ekinlar"]) and len(r["eslatmalar"]) == 1      # faqat ob-havo yo'qligi
    es = lambda ec, tur: " ".join(lab.hisobla(lab.tekshir(7.9, ec, tur, None)[0], None)["eslatmalar"])
    assert "bo'lishi mumkin" in es(1.5, "1:5") and "Kuchli sho'rlangan" not in es(1.5, "1:5")     # 5.3-10.0
    assert "Kuchli sho'rlangan" in es(3.0, "1:5") and "Kuchli sho'rlangan" in es(9, "ece")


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
    assert q[0]["kirish"]["ph"] == 7.9 and q[0]["lat"] == JOY["lat"] and q[1]["kirish"]["ece_oraliq"] is None
    joysiz = client.post("/api/lab/excel", content=f).json()["qatorlar"]
    assert joysiz[0]["xato"] and not joysiz[1]["xato"]


def test_excel_yaroqsiz_fayl():
    for f in (b"salom", _excel(), b"0" * (lab.MAX_BAYT + 1), _excel(*[("x", None, None, 7, 1, "ECe", None)] * 201)):
        with pytest.raises(lab.FaylXato):
            lab.excel_oqi(f)
    assert len(lab.excel_oqi(_excel(*[("x", None, None, 7, 1, "ECe", None)] * 200))) == 200
    r = client.get("/api/lab/shablon.xlsx")
    assert r.status_code == 200 and r.content[:2] == b"PK"


def test_bosh_sahifa_va_eski_portal():
    bosh = client.get("/")
    assert bosh.status_code == 200 and "no-cache" in bosh.headers["cache-control"]
    assert "Mos ekin" in bosh.text and bosh.text == client.get("/dala").text
    assert 'href="/portal"' in bosh.text
    portal = client.get("/portal")
    assert portal.status_code == 200 and "SoilGrids UZ" in portal.text


def test_dala_sahifasi_va_js():
    r = client.get("/dala")
    assert r.status_code == 200 and "no-cache" in r.headers["cache-control"]
    assert client.get("/api/lab/sozlama").json() == lab.sozlama()
    js = (ROOT / "static" / "js" / "dala.js").read_text(encoding="utf-8")
    idlar = set(re.findall(r'\bid="([^"]+)"', r.text))
    assert set(re.findall(r'\$\("([^"]+)"\)', js)) <= idlar
    assert {f"{m}{q}" for m in ("ph", "ec") for q in ("", "Izoh", "Maydon", "Shkala")} <= idlar
    assert {f"{m}{q}" for m in ("esp", "gumus", "karbonat", "gips") for q in ("", "Izoh", "Maydon")} <= idlar      # JS da nomi yig'iladigan id'lar
    royxat = lambda i: dict(re.findall(r'<option value="([^"]*)"[^>]*>([^<]+)<', re.search(rf'<select id="{i}">(.*?)</select>', r.text, re.S)[1]))
    assert set(royxat("ecTuri")) == set(lab.sozlama()["ec_turlari"])
    assert {int(k): v.lower() for k, v in royxat("tekstura").items() if k} == lab.ekin_tavsiya.MILLIY_SINF_NOMI


def test_gumus_va_tekstura_ballni_ozgartirmaydi():
    asosiy = lab.hisobla(lab.tekshir(7.9, 5.1, "ece", None)[0], None)
    r = lab.hisobla(lab.tekshir(7.9, 5.1, "ece", None, "uz", 0.8, 6)[0], None)
    b = lambda x: {(e["ekin"], e["takroriy"]): e for e in x["ekinlar"]}
    a, k = b(asosiy), b(r)
    assert {i: (e["S"], e["mu"]) for i, e in a.items()} == {i: (e["S"], e["mu"]) for i, e in k.items()}
    assert not any(e["yaxshilash"] for e in a.values()) and "0.46 %" in k[("kuzgi bug'doy", False)]["yaxshilash"][0]     # 0.8 / 1.724
    assert any("og'ir" in x for x in k[("kartoshka", False)]["ogoh"]) and not any("og'ir" in x for x in a[("kartoshka", False)]["ogoh"])
    assert r["kirish"]["tekstura_nom"] == "og'ir qumoq"
    esp = b(lab.hisobla(lab.tekshir(7.9, 5.1, "ece", 25)[0], None))
    assert esp[("makkajo'xori", False)]["mu"]["esp"] is not None and esp[("makkajo'xori", False)]["S"] <= a[("makkajo'xori", False)]["S"]
    assert lab.tekshir(7.9, 2, "ece", None, "uz", 31, None)[1] and lab.tekshir(7.9, 2, "ece", None, "uz", None, 8)[1]


def test_excel_yangi_ustunlar_va_eski_shablon():
    q = lab.excel_oqi(_excel(("A", None, None, 7.9, 5, "ECe", 12, "1,2", "Og'ir qumoq"), ("B", None, None, 7.9, 5, "ECe", None, None, "loy")))
    assert (q[0]["kirish"]["gumus"], q[0]["kirish"]["tekstura"], q[0]["xato"]) == (1.2, 6, []) and "loy" in q[1]["xato"][0]
    for n in lab.ESKI_USTUNLAR:
        wb = load_workbook(io.BytesIO(_excel(("A", None, None, 7.9, 5, "ECe", None))))
        wb.worksheets[0].delete_cols(n + 1, len(lab.USTUNLAR) - n)
        b = io.BytesIO()
        wb.save(b)
        e = lab.excel_oqi(b.getvalue())
        assert not e[0]["xato"] and e[0]["kirish"]["gumus"] is None and e[0]["kirish"]["gips"] is None
    y = lab.excel_oqi(_excel(("A", None, None, 7.9, 5, "ECe", None, None, None, 15, "1,5")))[0]["kirish"]
    assert (y["karbonat"], y["gips"]) == (15, 1.5)


def test_xarita_kaliti(monkeypatch, tmp_path):
    f = tmp_path / "k.txt"
    monkeypatch.delenv("MAPBOX_TOKEN", raising=False)
    monkeypatch.setenv("XARITA_KALITLARI", str(f))

    def javob():
        r = client.get("/api/xarita")
        assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
        return r.json()["mapbox"]

    assert javob() is None      # fayl yo'q
    for matn, kutilgan in (("ESRI=\nMAPBOX=\n", None), ("MAPBOX=sk.maxfiy\n", None), ("ESRI=x\r\nMAPBOX= pk.ochiq \r\n", "pk.ochiq")):
        f.write_text(matn, encoding="utf-8-sig")
        assert javob() == kutilgan
    monkeypatch.setenv("MAPBOX_TOKEN", "pk.muhit")
    assert javob() == "pk.muhit"
    monkeypatch.setenv("MAPBOX_TOKEN", "sk.maxfiy")
    assert javob() is None


@pytest.mark.skipif(shutil.which("node") is None, reason="node o'rnatilmagan")
def test_dala_js_funksiyalari():
    p = subprocess.run(["node", str(ROOT / "tests" / "js" / "run_dala_tests.js")], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert p.returncode == 0, p.stdout + p.stderr


ESBUILD = ROOT / "frontend" / "node_modules" / "esbuild" / "bin" / "esbuild"


@pytest.mark.skipif(shutil.which("node") is None or not ESBUILD.exists(), reason="frontend vositalari o'rnatilmagan (frontend/: npm install)")
def test_yigilgan_dala_js_manbaga_mos():
    """static/js/dala.js gitda turadi: manba o'zgarib, `npm run yig` unutilsa shu test yiqiladi."""
    buyruq = json.loads((ROOT / "frontend" / "package.json").read_text(encoding="utf-8"))["scripts"]["yig"].split()
    arg = [a for a in buyruq[1:] if not a.startswith("--outfile")]
    p = subprocess.run(["node", str(ESBUILD), *arg], cwd=ROOT / "frontend", capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert p.returncode == 0, p.stderr
    assert p.stdout == (ROOT / "static" / "js" / "dala.js").read_text(encoding="utf-8")
