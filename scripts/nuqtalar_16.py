"""
16 ta eski nuqta: gibrid model va kosinus (eski portal) ballarini bitta jadvalga yig'adi.

    python scripts/nuqtalar_16.py [--natija validatsiya/natija_16]

Kirish: natija/mu.csv va natija/portal.csv (ommaviy_hisob.py chiqishi). Chiqish: natija/jadval.csv.
Ustunlar: id, hudud, ekin, S_gibrid, holat, min_omil, veto_sababi, S_kosinus.
S_gibrid = kalibrlash.modellar_S(mu, gamma, eps)["gibrid"]; gamma va eps JSON dagi "agregatsiya" blokidan.
Mavjud funksiyalar import qilinadi. Ma'lumot yo'q bo'lsa katak bo'sh (None).
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
from typing import Dict, List, Optional

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import ekin_parametrlari  # noqa: E402
import gibrid_model  # noqa: E402
import gibrid_tavsiya  # noqa: E402  (agregatsiya_parametrlari, _holat)
from scripts import kalibrlash  # noqa: E402
from scripts.ommaviy_hisob import csv_yoz  # noqa: E402

JADVAL_USTUNLAR = ["id", "hudud", "ekin", "S_gibrid", "holat", "min_omil", "veto_sababi", "S_kosinus"]


def _hududlar(yol: str) -> Dict[str, str]:
    return {q["id"]: q["hudud"] for q in kalibrlash._oqi(yol)}


def jadval_yasash(natija: str, nuqtalar_csv: str) -> List[dict]:
    prm = gibrid_tavsiya.agregatsiya_parametrlari()
    gamma, eps = prm["gamma"], prm["eps"]
    hudud = _hududlar(nuqtalar_csv)

    kosinus: Dict[tuple, Optional[float]] = {}
    for q in kalibrlash._oqi(os.path.join(natija, "portal.csv")):
        ekin = kalibrlash.portal_ekin_nomi(q["ekin"])
        s = kalibrlash._son(q["S_final"])
        if ekin is not None and s is not None and (q["id"], ekin) not in kosinus:
            kosinus[(q["id"], ekin)] = s * 100.0  # portal 0..1, jadvalda 0..100 (kalibrlash bilan bir xil)

    qatorlar = []
    for q in kalibrlash._oqi(os.path.join(natija, "mu.csv")):
        if q["takroriy"].strip() not in ("0", ""):
            continue
        mu = {k: kalibrlash._son(q[f"mu_{k}"]) for k in kalibrlash.OMILLAR}
        s = kalibrlash.modellar_S(mu, gamma, eps)["gibrid"]
        w = kalibrlash.teng_vaznlar(mu)
        holat = min_omil = veto = None
        if w:
            a = gibrid_model.agregat({k: mu[k] for k in w}, w, gamma, ekin_parametrlari.VETO, eps)
            holat = gibrid_tavsiya._holat(a)
            min_omil, veto = a["min_omil"], a["veto_sababi"]
        qatorlar.append({"id": q["id"], "hudud": hudud.get(q["id"]), "ekin": q["ekin"],
                         "S_gibrid": None if s is None else round(s, 1), "holat": holat or "hisoblanmadi",
                         "min_omil": min_omil, "veto_sababi": veto,
                         "S_kosinus": (None if (q["id"], q["ekin"]) not in kosinus
                                       else round(kosinus[(q["id"], q["ekin"])], 1))})
    return qatorlar


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="16 nuqta: gibrid va kosinus ballari jadvali")
    ap.add_argument("--natija", default="validatsiya/natija_16")
    ap.add_argument("--nuqtalar", default="validatsiya/nuqtalar_16.csv")
    a = ap.parse_args(argv)
    qatorlar = jadval_yasash(a.natija, a.nuqtalar)
    csv_yoz(os.path.join(a.natija, "jadval.csv"), JADVAL_USTUNLAR, qatorlar)
    print(f"jadval.csv: {len(qatorlar)} qator")
    return 0


if __name__ == "__main__":
    sys.exit(main())
