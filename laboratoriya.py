"""Laboratoriya raqamlari bo'yicha v3 hisobi (docs/MODEL.md 10-bo'lim; docs/topshiriqlar/T21, T33, T34).

Formula va parametrlar gibrid_v2 va gibrid_v3 dan. Kiritilmagan raqam to'ldirilmaydi: omil hisobdan chiqadi va eslatma beriladi.
"""
from __future__ import annotations

import io
import json
import zipfile
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import ekin_tavsiya
import gibrid_v2
import gibrid_v2_tavsiya
import gibrid_v3
from i18n_server import tr

YOL = Path(__file__).resolve().parent / "data" / "laboratoriya.json"
MAX_BAYT, MAX_OCHILGAN, MAX_QATOR = 1_000_000, 20_000_000, 200
USTUNLAR = ("Namuna nomi", "Kenglik", "Uzunlik", "pH", "Sho'rlanish (EC), dS/m", "Sho'rlanish turi", "Natriy ulushi (ESP), %",
            "Gumus, %", "Mexanik tarkibi", "Karbonat (CaCO3), %", "Gips, %")
ESKI_USTUNLAR = (7, 9)       # T21 va T33 dagi qisqaroq shablonlar ham o'qiladi
# Excel ro'yxatidagi yozuv -> data/laboratoriya.json kaliti (vergulsiz: Excel ro'yxatida vergul ajratuvchi)
EXCEL_TURLAR = {"ECe": "ece", "EC 1:1": "1:1", "EC 1:5": "1:5", "Quruq qoldiq %": "quruq", "Bilmayman": "bilmayman"}
NOMLAR = {"ph": "pH", "ec": "EC", "esp": "ESP", "gumus": "Gumus", "karbonat": "Karbonat", "gips": "Gips"}


class FaylXato(ValueError):
    """Excel fayli umuman o'qilmaydi (xabar foydalanuvchi tilida)."""


@lru_cache(maxsize=1)
def sozlama() -> Dict[str, Any]:
    return json.loads(YOL.read_text(encoding="utf-8"))


def tekshir(ph, ec, ec_turi, esp, lang="uz", gumus=None, tekstura=None, karbonat=None, gips=None) -> Tuple[Dict[str, Any], List[str]]:
    """(kirish, xatolar). kirish["ece_oraliq"] - modelga beriladigan ECe [past, yuqori] yoki None.
    karbonat va gips (%) moslik balliga, gumus (%) unumdorlik balliga kiradi, tekstura (milliy sinf 1-7) ogohlantirish beradi."""
    s, xato = sozlama(), []
    for k, x in (("ph", ph), ("ec", ec), ("esp", esp), ("gumus", gumus), ("karbonat", karbonat), ("gips", gips)):
        a, b = (0, 100) if k == "ec" and ec_turi == "quruq" else s["chegaralar"][k]     # quruq qoldiq % da
        if x is not None and not a <= x <= b:       # NaN ham shu yerda ushlanadi
            xato.append(tr("lab_oraliq", lang, nom=NOMLAR[k], a=a, b=b))
    if ec_turi not in s["ec_turlari"]:
        return {}, xato + [tr("lab_tur", lang, tur=ec_turi)]
    if tekstura is not None and tekstura not in ekin_tavsiya.MILLIY_SINF_NOMI:
        xato.append(tr("lab_tekstura", lang, x=tekstura))
    if ph is None and ec is None:
        xato.append(tr("lab_kerak", lang))
    t = s["ec_turlari"][ec_turi]
    oraliq = None if ec is None or t["koef"] is None else [ec * c for c in t["koef"]]
    return {"ph": ph, "ec": ec, "ec_turi": ec_turi, "ece_oraliq": oraliq, "esp": esp, "gumus": gumus, "karbonat": karbonat, "gips": gips, "tekstura": tekstura,
            "tekstura_nom": tr(f"tex_{tekstura}", lang) if tekstura in ekin_tavsiya.MILLIY_SINF_NOMI else None}, xato


def _eslatmalar(k: Dict[str, Any], iqlim, sinf_farqi: bool, lang: str) -> List[str]:
    out, o = [], k["ece_oraliq"]
    if k["ph"] is None:
        out.append(tr("lab_ph_yoq", lang))
    if k["ec"] is None:
        out.append(tr("lab_ec_yoq", lang))
    elif o is None:
        out.append(tr("lab_ec_" + k["ec_turi"], lang))
    elif o[0] != o[1]:
        out.append(tr("lab_ec_oraliq", lang, tur=k["ec_turi"], ec=f"{k['ec']:g}", past=f"{o[0]:.1f}", yuqori=f"{o[1]:.1f}",
                      manba=sozlama()["ec_turlari"][k["ec_turi"]]["manba_qisqa"]))
        if sinf_farqi:
            out.append(tr("lab_ece_sorang", lang))
    if o and o[0] > gibrid_v2.EC_SHOR_YUVISH:
        out.append(tr("gib2_shor_yuvish", lang, ec=f"{o[0]:.1f}" if o[0] == o[1] else f"{o[0]:.1f}–{o[1]:.1f}"))
    elif o and o[1] > gibrid_v2.EC_SHOR_YUVISH:
        out.append(tr("lab_shor_ehtimol", lang))
    if iqlim is None:
        out.append(tr("lab_iqlim_yoq", lang))
    return out


def _ekinlar(k: Dict[str, Any], iqlim, lang: str) -> List[Dict[str, Any]]:
    """Ekin ballari. ECe oraliq bo'lsa, ikki chegarada hisoblanadi: qator sho'rroq chegaradan (ehtiyotkor baho),
    oraliq = {"S": [past, yuqori], "sinf": [past, yuqori]}."""
    o = k["ece_oraliq"] or [None, None]
    oc = None if k["gumus"] is None else k["gumus"] / 1.724       # gibrid_v2_tavsiya dagi bilan bir xil
    q = {"karbonat": k["karbonat"], "gips": k["gips"]}
    ekinlar = gibrid_v2_tavsiya.ekinlar_hisobi(k["ph"], o[1], k["esp"], iqlim, oc, k["tekstura"], lang, q)
    past_ec = {}
    if o[0] != o[1]:
        past_ec = {(e["ekin"], e["takroriy"]): e for e in gibrid_v2_tavsiya.ekinlar_hisobi(k["ph"], o[0], k["esp"], iqlim, lang=lang, qoshimcha=q)}
    for e in ekinlar:
        e["unumdorlik"] = gibrid_v3.unumdorlik(e["ekin"], k["gumus"])
        b = past_ec.get((e["ekin"], e["takroriy"]))
        e["oraliq"] = {"S": [e["S"], b["S"]], "sinf": [e["sinf"], b["sinf"]]} if b and e["S"] is not None and b["S"] != e["S"] else None
    return ekinlar


def hisobla(kirish: Dict[str, Any], iqlim, lang="uz") -> Dict[str, Any]:
    ekinlar = _ekinlar(kirish, iqlim, lang)
    sinf_farqi = any(e["oraliq"] and e["oraliq"]["sinf"][0] != e["oraliq"]["sinf"][1] for e in ekinlar)
    return {
        "versiya": gibrid_v3.yukla()["versiya"],
        "kirish": kirish,
        "iqlim": {"used": iqlim is not None, "davr": iqlim.davr if iqlim else None},
        "ekinlar": ekinlar,
        "eslatmalar": _eslatmalar(kirish, iqlim, sinf_farqi, lang),
    }


# ---------------------------------------------------------------- Excel
def shablon() -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    wb = Workbook()
    ws = wb.active
    ws.title = "Tahlil"
    ws.append(USTUNLAR)
    for i, c in enumerate(ws[1]):
        c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="0F6B4C")
        ws.column_dimensions[c.column_letter].width = max(14, len(USTUNLAR[i]) + 3)
    ws.freeze_panes = "A2"
    dv = DataValidation(type="list", formula1='"' + ",".join(EXCEL_TURLAR) + '"', allow_blank=True)
    dv.add(f"F2:F{MAX_QATOR + 1}")
    ws.add_data_validation(dv)
    dt = DataValidation(type="list", formula1='"' + ",".join(ekin_tavsiya.MILLIY_SINF_NOMI.values()) + '"', allow_blank=True)
    dt.add(f"I2:I{MAX_QATOR + 1}")
    ws.add_data_validation(dt)
    y = wb.create_sheet("Yordam")
    for m in ("Har qatorga bitta namuna yozing. Bo'sh katak bo'sh qoladi, o'rniga son qo'yilmaydi.",
              "Kenglik va uzunlik bo'sh bo'lsa, xaritada belgilagan dalangiz olinadi.",
              "Sho'rlanish turi tahlil qog'ozida yozilgan bo'ladi. Eng yaxshisi ECe.",
              "Tahlilda yo'q ko'rsatkichni bo'sh qoldiring.",
              "Karbonat, gips va natriy moslik balliga kiradi. Gumus yer unumdorligini ko'rsatadi. Mexanik tarkib bo'yicha ogohlantirish beriladi."):
        y.append([m])
    y.column_dimensions["A"].width = 95
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


def _son(x) -> Optional[float]:
    """Katakdagi son; "7,9" ham qabul qilinadi. Bo'sh -> None, son bo'lmasa ValueError."""
    if x is None or (isinstance(x, str) and not x.strip()):
        return None
    if isinstance(x, bool) or not isinstance(x, (int, float, str)):
        raise ValueError(x)
    return float(x.strip().replace(",", ".") if isinstance(x, str) else x)


def _tur(x) -> str:
    if x is None or not str(x).strip():
        return "bilmayman"
    matn = str(x).strip()
    return {n.lower(): k for n, k in EXCEL_TURLAR.items()}.get(matn.lower().replace(",", ""), matn)


def _tekstura(x) -> Optional[int]:
    """Mexanik tarkib nomi -> milliy sinf raqami. Noma'lum nom -> ValueError."""
    if x is None or not str(x).strip():
        return None
    matn = str(x).strip().lower().replace("‘", "'").replace("’", "'").replace("ʻ", "'")
    for k, nom in ekin_tavsiya.MILLIY_SINF_NOMI.items():
        if nom == matn:
            return k
    raise ValueError(x)


def _qator(n: int, q: tuple, lang: str) -> Dict[str, Any]:
    xato, son = [], {}
    for i in (1, 2, 3, 4, 6, 7, 9, 10):
        try:
            son[i] = _son(q[i])
        except ValueError:
            son[i] = None
            xato.append(tr("lab_son", lang, nom=USTUNLAR[i]))
    try:
        tekstura = _tekstura(q[8])
    except ValueError:
        tekstura = None
        xato.append(tr("lab_tekstura", lang, x=q[8]))
    kirish = {}
    joy = (son[1], son[2]) if son[1] is not None and son[2] is not None else None
    if not xato:
        kirish, xato = tekshir(son[3], son[4], _tur(q[5]), son[6], lang, son[7], tekstura, son[9], son[10])
        if (son[1] is None) != (son[2] is None):
            xato.append(tr("lab_joy", lang))
    return {"qator": n, "nom": str(q[0]).strip() if q[0] is not None else None, "joy": joy, "kirish": kirish, "xato": xato}


def excel_oqi(b: bytes, lang="uz") -> List[Dict[str, Any]]:
    from openpyxl import load_workbook

    if len(b) > MAX_BAYT:
        raise FaylXato(tr("lab_katta", lang, n=MAX_QATOR))
    try:
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            if sum(i.file_size for i in z.infolist()) > MAX_OCHILGAN:     # siqilgan "bomba" fayl
                raise FaylXato(tr("lab_katta", lang, n=MAX_QATOR))
        ws = load_workbook(io.BytesIO(b), read_only=True, data_only=True).worksheets[0]
        n_u = len(USTUNLAR)
        qatorlar = list(ws.iter_rows(min_row=1, max_row=MAX_QATOR + 2, max_col=n_u, values_only=True))
    except FaylXato:
        raise
    except Exception as e:  # noqa: BLE001  (buzuq fayl turli xato beradi)
        raise FaylXato(tr("lab_fayl", lang)) from e
    qatorlar = [tuple(q) + (None,) * (n_u - len(q)) for q in qatorlar]
    bosh = tuple(str(x or "").strip() for x in qatorlar[0]) if qatorlar else ()
    if bosh not in {USTUNLAR[:n] + ("",) * (n_u - n) for n in (*ESKI_USTUNLAR, n_u)}:
        raise FaylXato(tr("lab_ustun", lang))
    tola = [(i, q) for i, q in enumerate(qatorlar[1:], 2) if any(x is not None and str(x).strip() for x in q)]
    if not tola:
        raise FaylXato(tr("lab_bosh", lang))
    if tola[-1][0] > MAX_QATOR + 1:
        raise FaylXato(tr("lab_katta", lang, n=MAX_QATOR))
    return [_qator(i, q, lang) for i, q in tola]
