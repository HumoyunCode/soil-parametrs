"""Belgilangan dala suv yoki tik yonbag'irga tushganini aniqlaydi (T33). Moslik balliga ta'sir qilmaydi.

Qatlam: data/yer_qoplami.npz (scripts/build_yer_qoplami.py quradi: ESA WorldCover 2021, Copernicus DEM GLO-90).
"""
from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from i18n_server import tr

YOL = Path(__file__).resolve().parent / "data" / "yer_qoplami.npz"
N = 1200                        # 1 gradusdagi kataklar (3 yoy soniya, ~90 m)
QIYALIK_CHEGARA = 20.0          # %, FAO Soils Bulletin 55 (1985), C.22
KOPCHILIK, SEZILARLI = 0.5, 0.1     # ko'rsatish qoidasi: dalaning yarmi / o'ndan biri
MANBA = "ESA WorldCover 2021; Copernicus DEM GLO-90"
_NUQTA = 40                     # dala ichidan ko'pi bilan 40 x 40 nuqta olinadi


@lru_cache(maxsize=1)
def _fayl():
    return np.load(YOL) if YOL.exists() else None


@lru_cache(maxsize=16)
def _bolak(lat: int, lon: int) -> Optional[np.ndarray]:
    """(2, N, N) bool: [suv, tik]. Qatlamda yo'q joy -> None."""
    f = _fayl()
    nom = f"{lat}_{lon}"
    if f is None or nom not in f.files:
        return None
    return np.unpackbits(f[nom], axis=1).reshape(2, N, N).astype(bool)


def katak(lat: float, lon: float) -> Optional[Tuple[bool, bool]]:
    """Nuqtadagi (suv, tik). Ma'lumot yo'q bo'lsa None."""
    y, x = math.floor(lat), math.floor(lon)
    b = _bolak(y, x)
    if b is None:
        return None
    r, c = min(N - 1, int((y + 1 - lat) * N)), min(N - 1, int((lon - x) * N))
    return bool(b[0, r, c]), bool(b[1, r, c])


def _ichida(lat: float, lon: float, n: Sequence[Sequence[float]]) -> bool:
    ich = False
    for i, (y1, x1) in enumerate(n):
        y2, x2 = n[i - 1]
        if (y1 > lat) != (y2 > lat) and lon < (x2 - x1) * (lat - y1) / (y2 - y1) + x1:
            ich = not ich
    return ich


def _namunalar(n: Sequence[Sequence[float]]) -> List[Tuple[float, float]]:
    """Dala ichida bir tekis nuqtalar. Juda ingichka shaklda birortasi tushmasa burchaklar olinadi."""
    ys, xs = [p[0] for p in n], [p[1] for p in n]
    qadam = lambda a, b: [a + (b - a) * (i + .5) / _NUQTA for i in range(_NUQTA)]      # noqa: E731
    out = [(y, x) for y in qadam(min(ys), max(ys)) for x in qadam(min(xs), max(xs)) if _ichida(y, x, n)]
    return out or [(p[0], p[1]) for p in n]


def tekshir(n: Sequence[Sequence[float]], lang: str = "uz") -> Dict[str, Any]:
    """Dala (burchaklar [kenglik, uzunlik]). holat: suv | tog | qisman | yaroqli | None (ma'lumot yo'q)."""
    k = [katak(*p) for p in _namunalar(n)]
    if any(x is None for x in k):
        return {"holat": None, "suv": None, "tik": None, "xabar": None, "manba": MANBA}
    suv = sum(x[0] for x in k) / len(k)
    tik = sum(x[1] and not x[0] for x in k) / len(k)
    foiz = {"suv": f"{suv * 100:.0f}", "tik": f"{tik * 100:.0f}"}
    holat, xabar = "yaroqli", None
    if suv + tik >= KOPCHILIK:
        holat = "suv" if suv >= tik else "tog"
        xabar = tr("yer_" + holat, lang, foiz=foiz["suv" if holat == "suv" else "tik"])
    elif suv + tik >= SEZILARLI:
        holat = "qisman"
        xabar = " ".join(tr("yer_qisman_" + t, lang, foiz=foiz[t]) for t, q in (("suv", suv), ("tik", tik)) if q >= .05)
    return {"holat": holat, "suv": round(suv, 3), "tik": round(tik, 3), "xabar": xabar, "manba": MANBA}
