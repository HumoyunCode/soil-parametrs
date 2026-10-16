"""Sho'rlanish (HWSD v2.0: EC va ESP, 0-30 sm) ni koordinata bo'yicha o'qish.

Ma'lumot: soil_data/hwsd/ (SMU rasteri + SMU jadvali). Fayl yo'q/buzilgan bo'lsa get_salinity() None qaytaradi.
"""
import csv
import json
import logging
import math
import os
import threading
from typing import Any, Dict, Optional

import numpy as np

logger = logging.getLogger("shorlanish")

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "soil_data", "hwsd")
RASTER_FILE = "uzb_hwsd_smu.npy"
META_FILE = "uzb_hwsd_smu.json"
TABLE_FILE = "hwsd_sho_rlik_smu.csv"
NODATA = 65535
MAX_RADIUS_CELLS = 5
MANBA = "HWSD v2.0 (FAO & IIASA, 2023)"

_LOCK = threading.Lock()
_STATE: Dict[str, Any] = {"loaded": False, "data": None}


def _num(s: Optional[str]) -> Optional[float]:
    if s is None or str(s).strip() == "":
        return None
    try:
        v = float(s)
    except ValueError:
        return None
    return v if math.isfinite(v) else None


def _load() -> Optional[dict]:
    try:
        grid = np.load(os.path.join(DATA_DIR, RASTER_FILE), mmap_mode="r")
        with open(os.path.join(DATA_DIR, META_FILE), encoding="utf-8") as f:
            meta = json.load(f)
        table: Dict[int, dict] = {}
        with open(os.path.join(DATA_DIR, TABLE_FILE), encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                smu = int(float(row["smu_id"]))
                table[smu] = {
                    "ec": _num(row.get("ec_0_30")),
                    "esp": _num(row.get("esp_0_30")),
                    "share": _num(row.get("saline_share_pct_ec_ge_4")),
                    "ec_d1": _num(row.get("ec_d1_0_20")),
                    "ec_d2": _num(row.get("ec_d2_20_40")),
                    "esp_d1": _num(row.get("esp_d1")),
                    "esp_d2": _num(row.get("esp_d2")),
                }
        return {
            "grid": grid,
            "ulx": float(meta["ulx_center"]),
            "uly": float(meta["uly_center"]),
            "dx": abs(float(meta["dx"])),
            "dy": abs(float(meta["dy"])),
            "table": table,
        }
    except Exception as e:  # noqa: BLE001
        logger.warning("Sho'rlanish ma'lumoti yuklanmadi: %s", e)
        return None


def _data() -> Optional[dict]:
    with _LOCK:
        if not _STATE["loaded"]:
            _STATE["data"] = _load()
            _STATE["loaded"] = True
        return _STATE["data"]


def _reset() -> None:
    """Keshni tozalash (testlar uchun)."""
    with _LOCK:
        _STATE["loaded"] = False
        _STATE["data"] = None


def _cell_info(d: dict, r: int, c: int) -> Optional[tuple]:
    rows, cols = d["grid"].shape
    if not (0 <= r < rows and 0 <= c < cols):
        return None
    smu = int(d["grid"][r, c])
    if smu == NODATA:
        return None
    rec = d["table"].get(smu)
    if rec is None or rec["ec"] is None:
        return None
    return smu, rec


QATLAM_MANBA = "HWSD 0–20/20–40 sm dan qalinlik bo'yicha"


def ec_qatlam(sal: Optional[dict], depth_label: str) -> Optional[float]:
    """Chuqurlik qatlami (SoilGrids) uchun EC (dS/m): HWSD d1 (0-20) va d2 (20-40) dan qalinlik bo'yicha.
    0-5, 5-15 -> d1; 15-30 -> (5*d1 + 10*d2)/15. Boshqa qatlam yoki ma'lumot yo'q -> None.
    Eng yaqin katakda d1/d2 bo'sh bo'lsa boshqa katak qidirilmaydi: o'sha qatlamda EC None."""
    if not sal:
        return None
    lab = str(depth_label).replace(" ", "").replace("–", "-").lower()
    if lab.endswith("sm"):
        lab = lab[:-2] + "cm"
    d1, d2 = sal.get("ec_d1"), sal.get("ec_d2")

    def ok(v):
        return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v >= 0

    if lab in ("0-5cm", "5-15cm"):
        return float(d1) if ok(d1) else None
    if lab == "15-30cm":
        return (5.0 * d1 + 10.0 * d2) / 15.0 if ok(d1) and ok(d2) else None
    return None


def esp_qatlam(sal: Optional[dict], depth_label: str) -> Optional[float]:
    """Chuqurlik qatlami uchun ESP (%): ec_qatlam bilan bir xil formula (esp_d1 / esp_d2).
    0-5, 5-15 -> d1; 15-30 -> (5*d1 + 10*d2)/15; "0-30" -> esp_0_30. Ma'lumot yo'q -> None."""
    if not sal:
        return None
    lab = str(depth_label).replace(" ", "").replace("–", "-").lower()
    if lab.endswith("sm"):
        lab = lab[:-2] + "cm"
    d1, d2 = sal.get("esp_d1"), sal.get("esp_d2")

    def ok(v):
        return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v >= 0

    if lab in ("0-5cm", "5-15cm"):
        return float(d1) if ok(d1) else None
    if lab == "15-30cm":
        return (5.0 * d1 + 10.0 * d2) / 15.0 if ok(d1) and ok(d2) else None
    if lab in ("0-30cm", "0-30"):
        v = sal.get("esp_0_30")
        return float(v) if ok(v) else None
    return None


def get_salinity(lat: float, lon: float) -> Optional[dict]:
    d = _data()
    if d is None:
        return None
    try:
        r0 = int(round((d["uly"] - lat) / d["dy"]))
        c0 = int(round((lon - d["ulx"]) / d["dx"]))
    except (TypeError, ValueError, OverflowError):
        return None
    rows, cols = d["grid"].shape
    if not (0 <= r0 < rows and 0 <= c0 < cols):
        return None

    found = _cell_info(d, r0, c0)
    dist_km = 0.0
    if found is None:
        best = None
        for r in range(r0 - MAX_RADIUS_CELLS, r0 + MAX_RADIUS_CELLS + 1):
            for c in range(c0 - MAX_RADIUS_CELLS, c0 + MAX_RADIUS_CELLS + 1):
                if (r, c) == (r0, c0) or max(abs(r - r0), abs(c - c0)) > MAX_RADIUS_CELLS:
                    continue
                info = _cell_info(d, r, c)
                if info is None:
                    continue
                clat = d["uly"] - r * d["dy"]
                clon = d["ulx"] + c * d["dx"]
                dy_km = (clat - lat) * 111.195
                dx_km = (clon - lon) * 111.195 * math.cos(math.radians((clat + lat) / 2))
                km = math.hypot(dx_km, dy_km)
                if best is None or km < best[0]:
                    best = (km, info)
        if best is None:
            return None
        dist_km, found = best

    smu, rec = found
    return {
        "ec_0_30": rec["ec"],
        "esp_0_30": rec["esp"],
        "saline_share_pct": rec["share"],
        "ec_d1": rec.get("ec_d1"),
        "ec_d2": rec.get("ec_d2"),
        "esp_d1": rec.get("esp_d1"),
        "esp_d2": rec.get("esp_d2"),
        "smu_id": smu,
        "masofa_km": round(dist_km, 3) if dist_km else 0.0,
        "manba": MANBA,
        "izoh": f"eng yaqin ma'lumotli katak, {dist_km:.1f} km" if dist_km else "",
    }
