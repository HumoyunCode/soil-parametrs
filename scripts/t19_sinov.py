"""T19: ekinga xos tuproq talablari bilan "agar shunday bo'lsa" sinovi (MODEL.md va ekin_parametrlari.json O'ZGARMAYDI).

    python scripts/t19_sinov.py --xlsx Pilot_skript/manbalar/ekin_tuproq_talablari.xlsx          # talablar.json ni quradi va sinaydi
    python scripts/t19_sinov.py --chiqish validatsiya/natija_t19                                  # talablar.json tayyor bo'lsa

Excel jadvalidan (ochiq manbalar: Sys 1993/ALUES, Ayers-Westcot FAO 29, AbdelRahman 2025) tanlangan qatorlar
`validatsiya/t19_sinov/talablar.json` ga manba va bet bilan yoziladi. Har variant uchun mavjud T05 natijasi
(kirish.csv, mu.csv, portal.csv) nusxalanadi, unda tanlangan omillar mu qiymati ekinga xos qiymatga almashtiriladi,
keyin `kalibrlash` va `hudud_solishtirish` o'z holicha ishlaydi.

Qoidalar:
  * jadvalda qiymat bo'sh bo'lsa to'ldirilmaydi: shu omil uchun eski mu qoladi (ESP da eski qiymat yo'q: omil chiqariladi);
  * Excel "Izoh" varag'idagi o'tkazish: pH trapetsiya a=N|S3 past, b=S2|S1 past, c=S1|S2 yuqori, d=S3|N yuqori;
    OC o'suvchi (a=N|S3, b=S2|S1); ECe/ESP kamayuvchi (1 gacha S1|S2, 0 da S3|N); FAO ECe: 1 gacha "Hosil 100%", 0 da "Hosil 0%";
  * tekstura sinflari (S1, S2, S3, N) uchun mu: S1=1, S2=2/3, S3=1/3, N=0 (SINOV TAXMINI, Excelda yo'q;
    amalda faqat S1 uchraydi, shuning uchun natijaga ta'sir qilmaydi, hisobotda sanab ko'rsatiladi).
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import sys
import zipfile
import xml.etree.ElementTree as ET
from typing import Dict, List, Optional

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import gibrid_model  # noqa: E402
from scripts import hudud_solishtirish as hs  # noqa: E402
from scripts import kalibrlash as kb  # noqa: E402

M = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
TALABLAR_YOL = os.path.join(ROOT, "validatsiya", "t19_sinov", "talablar.json")

G, B, MK, SH, KA, BE = "g'o'za", "kuzgi bug'doy", "makkajo'xori", "sholi", "kartoshka", "beda"
# (omil, ekin) -> Excel 'Jadval' qator raqami. Tekshiruv: ekin va ko'rsatkich nomi mos kelishi shart.
QATORLAR = {
    "ph": {G: 7, B: 30, MK: 64, SH: 106, KA: 133, BE: 152},
    "oc_karbonatli": {G: 6, B: 29, MK: 59, SH: 103, KA: 132, BE: 151},
    "oc_karbonatsiz": {G: 5, B: 28, MK: 58, SH: 103, KA: 132, BE: 151},
    "ece_sys": {G: 9, B: 33, MK: 71, SH: 110, KA: 135, BE: 154},
    "ece_fao": {G: 10, B: 34, MK: 72, SH: 111, KA: 136, BE: 155},
    "esp": {B: 38, MK: 80, SH: 115, KA: 139, BE: 159},          # g'o'za: Sys da ESP qatori yo'q
    "tekstura": {B: 25, MK: 55},                                  # boshqa 4 ekin: jadvalda sinflar bo'sh
}
KUTILGAN = {"ph": "pH", "oc": "Organik uglerod", "ece": "Sho'rlanish", "esp": "Almashinuvchi natriy", "tekstura": "Tekstura"}
USTUNLAR = {"F": "N|S3 past", "G": "S3|S2 past", "H": "S2|S1 past", "I": "S1|S2 yuqori", "J": "S2|S3 yuqori",
            "K": "S3|N yuqori", "L": "h100", "P": "h0"}

# USDA sinfi (kirish.csv `usda`) -> Sys belgisi. 'clay' (struktura/gil % noaniq) va 'sand' (fS/S/cS) kiritilmagan: noaniq.
USDA_SYS = {"clay loam": "CL", "silty clay loam": "SiCL", "silt loam": "SiL", "silt": "Si", "loam": "L",
            "sandy clay": "SC", "sandy clay loam": "SCL", "sandy loam": "SL", "loamy sand": "LS",
            "silty clay": "SiC"}
SINF_MU = {"S1": 1.0, "S2": 2.0 / 3.0, "S3": 1.0 / 3.0, "N": 0.0}   # SINOV TAXMINI

# variantlar: omillar to'plami, OC qatori, ECe manbasi
ASOS = ("ph", "gumus", "ec", "esp", "tekstura")
VARIANTLAR = {
    "A": {"omillar": ASOS, "oc": "oc_karbonatli", "ece": "ece_sys", "boot": 200},
    "A_oc_karbonatsiz": {"omillar": ASOS, "oc": "oc_karbonatsiz", "ece": "ece_sys", "boot": 200},
    "B_ece_fao": {"omillar": ASOS, "oc": "oc_karbonatli", "ece": "ece_fao", "boot": 200},
    "faqat_ph": {"omillar": ("ph",), "oc": "oc_karbonatli", "ece": "ece_sys", "boot": 0},
    "faqat_gumus": {"omillar": ("gumus",), "oc": "oc_karbonatli", "ece": "ece_sys", "boot": 0},
    "faqat_gumus_karbonatsiz": {"omillar": ("gumus",), "oc": "oc_karbonatsiz", "ece": "ece_sys", "boot": 0},
    "faqat_ec": {"omillar": ("ec",), "oc": "oc_karbonatli", "ece": "ece_sys", "boot": 0},
    "faqat_esp": {"omillar": ("esp",), "oc": "oc_karbonatli", "ece": "ece_sys", "boot": 0},
    "faqat_tekstura": {"omillar": ("tekstura",), "oc": "oc_karbonatli", "ece": "ece_sys", "boot": 0},
}
BAZA = "baza"
GURUHLAR = [  # (slug, nom, manba natija papkasi, yil)
    ("f2015", "Farg'ona 2015", "validatsiya/natija", "2015"),
    ("f2016", "Farg'ona 2016", "validatsiya/natija", "2016"),
    ("xorazm2015", "Xorazm 2015", "validatsiya/natija_xorazm", "2015"),
    ("samarqand2016", "Samarqand 2016", "validatsiya/natija_samarqand", "2016"),
]
MU_USTUNLAR_QOSHIMCHA = ["mu_esp"]


# ---------------------------------------------------------------------------
# Excel (openpyxl o'rnatilmagan: zipfile bilan)
# ---------------------------------------------------------------------------

def excel_oqi(yol: str, varaq: str = "Jadval") -> Dict[int, Dict[str, str]]:
    z = zipfile.ZipFile(yol)
    ss = []
    if "xl/sharedStrings.xml" in z.namelist():
        ss = [''.join(t.text or '' for t in si.iter(M + 't'))
              for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(M + 'si')]
    nomlar = [s.get("name") for s in ET.fromstring(z.read("xl/workbook.xml")).iter(M + "sheet")]
    i = nomlar.index(varaq) + 1
    out = {}
    for row in ET.fromstring(z.read(f"xl/worksheets/sheet{i}.xml")).iter(M + "row"):
        d = {}
        for c in row.findall(M + "c"):
            ust = re.match(r"[A-Z]+", c.get("r")).group()
            if c.get("t") == "inlineStr":
                d[ust] = ''.join(t.text or '' for t in c.iter(M + 't'))
                continue
            v = c.find(M + "v")
            if v is None:
                continue
            d[ust] = ss[int(v.text)] if c.get("t") == "s" else v.text
        out[int(row.get("r"))] = d
    return out


def _son(s) -> Optional[float]:
    try:
        return round(float(s), 6)   # Excel suzuvchi nuqta qoldig'i (8.199999999999999) ni olib tashlaydi
    except (TypeError, ValueError):
        return None


def sinflar_ajrat(matn: str) -> Dict[str, List[str]]:
    """'S1: C, SiC; S2: SCL; S3: SL; N: Cm' -> {'S1': [...], ...}."""
    out = {}
    for qism in matn.split(";"):
        k, _, v = qism.partition(":")
        out[k.strip()] = [t.strip() for t in v.split(",") if t.strip()]
    return out


def talablar_qur(xlsx: str) -> dict:
    jad = excel_oqi(xlsx)
    out = {"izoh": "Excel 'Jadval' varag'idan tanlangan qatorlar; MODEL.md ga kirmagan (T19 sinovi)", "qiymatlar": {}}
    for guruh, ekinlar in QATORLAR.items():
        asos = guruh.split("_")[0]
        for ekin, r in ekinlar.items():
            q = jad[r]
            if q["A"].lower() != ekin or KUTILGAN[asos] not in q["B"]:
                raise ValueError(f"Excel qator {r}: kutilgan {ekin}/{KUTILGAN[asos]}, topildi {q['A']}/{q['B']}")
            rec = {"excel_qator": r, "korsatkich": q["B"], "manba": q.get("V"), "bet": q.get("W")}
            if asos == "tekstura":
                rec["sinflar"] = sinflar_ajrat(q["U"])
            else:
                rec.update({nom: _son(q.get(k)) for k, nom in USTUNLAR.items() if q.get(k) not in (None, "")})
            out["qiymatlar"].setdefault(guruh, {})[ekin] = rec
    return out


# ---------------------------------------------------------------------------
# a'zolik
# ---------------------------------------------------------------------------

def kam_yaxshi(x, c, d):
    """x <= c: 1, x >= d: 0, oraliqda chiziqli."""
    if x is None or c is None or d is None:
        return None
    if x <= c:
        return 1.0
    if x >= d:
        return 0.0
    return (d - x) / (d - c)


def mu_yangi(omil: str, ekin: str, q: dict, t: dict, oc: str, ece: str) -> Optional[float]:
    """Bitta nuqta/ekin uchun yangi mu; talab jadvalda bo'lmasa yoki kirish yo'q bo'lsa None."""
    v = t["qiymatlar"]
    if omil == "ph":
        r = v["ph"].get(ekin)
        return gibrid_model.trapetsiya(q["ph"], r["N|S3 past"], r["S2|S1 past"], r["S1|S2 yuqori"], r["S3|N yuqori"])
    if omil == "gumus":     # OC % = SOC g/kg / 10
        r = v[oc].get(ekin)
        return gibrid_model.osuvchi(None if q["soc"] is None else q["soc"] / 10.0, r["N|S3 past"], r["S2|S1 past"])
    if omil == "ec":
        r = v[ece].get(ekin)
        if ece == "ece_fao":
            return kam_yaxshi(q["ec"], r["h100"], r["h0"])
        return kam_yaxshi(q["ec"], r["S1|S2 yuqori"], r["S3|N yuqori"])
    if omil == "esp":
        r = v["esp"].get(ekin)
        return None if r is None else kam_yaxshi(q["esp"], r["S1|S2 yuqori"], r["S3|N yuqori"])
    if omil == "tekstura":
        r = v["tekstura"].get(ekin)
        belgi = USDA_SYS.get((q["usda"] or "").strip().lower())
        if r is None or belgi is None:
            return None
        for sinf, belgilar in r["sinflar"].items():
            if belgi in belgilar:
                return SINF_MU[sinf]
        return None
    raise KeyError(omil)


# ---------------------------------------------------------------------------
# fayllar
# ---------------------------------------------------------------------------

def _oqi(yol):
    with open(yol, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _yoz(yol, ustunlar, qatorlar):
    with open(yol, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=ustunlar, extrasaction="ignore")
        w.writeheader()
        w.writerows(qatorlar)


def _fmt(x):
    return "" if x is None else repr(round(x, 6))


def variant_papka(manba: str, chiqish: str, nom: str, t: Optional[dict], v: Optional[dict]) -> dict:
    """manba natija papkasidan variant papkasini quradi. Qaytaradi: {(ekin, omil): [yangi, eski_qoldi, yoq]} hisobi."""
    os.makedirs(chiqish, exist_ok=True)
    for f in ("kirish.csv", "portal.csv", "meta.json"):
        shutil.copy(os.path.join(manba, f), os.path.join(chiqish, f))
    mu_q = _oqi(os.path.join(manba, "mu.csv"))
    hisob: Dict[tuple, List[int]] = {}
    if v is None:                                          # baza: mu.csv aynan o'sha
        shutil.copy(os.path.join(manba, "mu.csv"), os.path.join(chiqish, "mu.csv"))
        return hisob
    kirish = {k["id"]: k for k in _oqi(os.path.join(manba, "kirish.csv"))}
    ustun = list(mu_q[0].keys()) + MU_USTUNLAR_QOSHIMCHA
    for q in mu_q:
        q["mu_esp"] = ""
        if q["ekin"] not in kb.EKINLAR or q["takroriy"].strip() not in ("0", ""):
            continue
        k = kirish[q["id"]]
        nuqta = {"ph": kb._son(k["ph"]), "soc": kb._son(k["soc_g_kg"]), "ec": kb._son(k["ec"]),
                 "esp": kb._son(k["esp"]), "usda": k["usda"]}
        for omil in ASOS:
            if omil not in v["omillar"]:
                continue
            yangi = mu_yangi(omil, q["ekin"], nuqta, t, v["oc"], v["ece"])
            h = hisob.setdefault((q["ekin"], omil), [0, 0, 0])
            if yangi is not None:
                h[0] += 1
                q[f"mu_{omil}"] = _fmt(yangi)
            elif omil == "esp":
                h[2] += 1                                  # eski qiymat yo'q: omil chiqariladi
            else:
                h[1] += 1                                  # bo'sh qiymat to'ldirilmaydi: eski mu qoladi
    _yoz(os.path.join(chiqish, "mu.csv"), ustun, mu_q)
    return hisob


def ishga_tushir(chiqish: str, t: dict, variantlar: List[str], boot_baza: int = 200) -> dict:
    jami = {}
    for nom in [BAZA] + variantlar:
        v = None if nom == BAZA else VARIANTLAR[nom]
        boot = boot_baza if v is None else v["boot"]
        eski = kb.OMILLAR
        kb.OMILLAR = eski if v is None else eski + ("esp",)          # faqat shu jarayonda; fayl o'zgarmaydi
        try:
            guruhlar = []
            for slug, hudud, manba, yil in GURUHLAR:
                p = os.path.join(chiqish, nom, slug)
                jami[(nom, slug)] = variant_papka(os.path.join(ROOT, manba), p, nom, t, v)
                kalib = os.path.join(p, "t06")
                kb.ishga_tushir(p, kalib, bootstrap=boot, yil=int(yil))
                guruhlar.append((hudud, p, yil, kalib))
            hs.yig(guruhlar, os.path.join(chiqish, nom, "hududlar"))
        finally:
            kb.OMILLAR = eski
    return jami


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xlsx", default=None, help="Excel; berilsa talablar.json qayta quriladi")
    ap.add_argument("--chiqish", default="validatsiya/natija_t19")
    ap.add_argument("--variant", nargs="+", default=list(VARIANTLAR))
    a = ap.parse_args(argv)
    if a.xlsx:
        t = talablar_qur(a.xlsx)
        os.makedirs(os.path.dirname(TALABLAR_YOL), exist_ok=True)
        with open(TALABLAR_YOL, "w", encoding="utf-8") as f:
            json.dump(t, f, ensure_ascii=False, indent=1)
    else:
        with open(TALABLAR_YOL, encoding="utf-8") as f:
            t = json.load(f)
    jami = ishga_tushir(a.chiqish, t, a.variant)
    with open(os.path.join(a.chiqish, "almashtirish_hisobi.json"), "w", encoding="utf-8") as f:
        json.dump({f"{n}|{s}|{e}|{o}": h for (n, s), d in jami.items() for (e, o), h in d.items()}, f,
                  ensure_ascii=False, indent=0)
    print(f"Tayyor: {a.chiqish}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
