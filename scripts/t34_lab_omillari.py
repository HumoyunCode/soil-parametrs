"""T34: laboratoriya modeli (v3) uchun karbonat, gips va organik uglerod chegaralari -> data/lab_omillari_v3.json.

    python -m scripts.t34_lab_omillari --alues ALUES_0.2.1.tar.gz

Manba: Sys va boshq. (1993), raqamli nusxa ALUES v0.2.1 (cran.r-project.org/src/contrib/ALUES_0.2.1.tar.gz).
b90 = S1|S2, b70 = S2|S3, b50 = S3|N chegarasi. Manbada qator yo'q bo'lsa null (boshqa ekindan olinmaydi).
"""
import argparse
import json
import tarfile
from pathlib import Path

from scripts.t24_yangi_ekinlar import MANBALAR, alues_jadval

CHIQISH = Path(__file__).resolve().parent.parent / "data" / "lab_omillari_v3.json"
ALUES = {"g'o'za": "COTTON", "kuzgi bug'doy": "WHEAT", "makkajo'xori": "MAIZE", "sholi": "RICEIW", "kartoshka": "POTATO",
         "beda": "ALFALFA", "kungaboqar": "SUNFLOWER", "soya": "SOYA", "mosh": None, "sabzi": "CARROTS", "piyoz": "ONION",
         "pomidor": "TOMATO", "arpa": "BARLEY", "oq jo'xori": "SORGHUM"}


def blok(jadval, nom, kodlar, kam_yaxshi):
    kod = next((k for k in kodlar if k in jadval and any(x is not None for x in jadval[k])), None)
    if kod is None:
        return None
    q = jadval[kod]
    if q[3] is not None and kam_yaxshi:       # oq jo'xori CaCO3: chegaralar yuqori ustunlarda yozilgan
        b90, b70, b50 = q[3:6]
    else:
        b50, b70, b90 = q[:3]
    return {"b90": b90, "b70": b70, "b50": b50, "manba": f"SYS: {nom}Soil {kod}"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--alues", required=True)
    ekinlar = {}
    with tarfile.open(ap.parse_args().alues) as tar:
        for ekin, nom in ALUES.items():
            j = alues_jadval(tar, nom, "Soil") if nom else {}
            ekinlar[ekin] = {"karbonat": blok(j, nom, ("CaCO3",), True), "gips": blok(j, nom, ("Gyps",), True),
                             "oc": blok(j, nom, ("OC7", "OC"), False)}
    d = {"versiya": "3.0", "sana": "2026-12-24", "spetsifikatsiya": "docs/MODEL.md, 10-bo'lim",
         "birlik": "karbonat, gips, oc: %", "manbalar": {"SYS": MANBALAR["SYS"]}, "ekinlar": ekinlar}
    CHIQISH.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
