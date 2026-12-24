"""Laboratoriya modeli v3 (docs/MODEL.md, 10-bo'lim): v2 ustiga karbonat va gips, alohida unumdorlik balli.

Moslik balli: S = 100 * K * min(mu'), v2 omillari + karbonat + gips. Karbonat va gips yo'q bo'lsa natija v2 bilan bir xil.
Unumdorlik balli: gumusdan (OC = gumus / 1.724). Moslik balliga qo'shilmaydi: gumusni dehqon o'zgartira oladi.
"""
import json
from functools import lru_cache
from pathlib import Path

import gibrid_v2

YOL = Path(__file__).resolve().parent / "data" / "lab_omillari_v3.json"
QOSHIMCHA = ("karbonat", "gips")
OMILLAR = gibrid_v2.OMILLAR + QOSHIMCHA


@lru_cache(maxsize=1)
def yukla():
    return json.loads(YOL.read_text(encoding="utf-8"))


def qoshimcha_mu(ekin, kirish):
    """(mu, qiymati kiritilmagan omillar, chegarasi yo'q omillar). "Kam yaxshi" omillar: ESP bilan bir xil o'tkazish."""
    e = yukla()["ekinlar"][ekin]
    mu = {k: gibrid_v2.mu_esp(kirish.get(k), e[k]) for k in QOSHIMCHA}
    return (mu, [k for k in QOSHIMCHA if e[k] is not None and kirish.get(k) is None], [k for k in QOSHIMCHA if e[k] is None])


def unumdorlik(ekin, gumus):
    """{"S", "sinf"} yoki None (gumus kiritilmagan yoki ekin chegarasi yo'q)."""
    b = yukla()["ekinlar"][ekin]["oc"]
    if gumus is None or b is None:
        return None
    b50 = min(b["b50"], b["b70"] - 0.01)          # manbada S3|N = S2|S3 bo'lsa pog'ona
    S = round(100 * gibrid_v2.chiziqli(gumus / 1.724, [(0.0, 0.1), (b50, 0.5), (b["b70"], 0.7), (b["b90"], 0.9), (2 * b["b90"], 1.0)]), 1)
    return {"S": S, "sinf": gibrid_v2.sinf(S)}
