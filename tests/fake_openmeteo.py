"""Soxta Open-Meteo arxiv javobi (testlar uchun). Haqiqiy API hech qachon chaqirilmaydi."""

from datetime import date, timedelta
from typing import Callable, Dict, Optional

VARS = [
    "temperature_2m_max",
    "temperature_2m_min",
    "temperature_2m_mean",
    "precipitation_sum",
    "et0_fao_evapotranspiration",
]

DEFAULT_DAY = {
    "temperature_2m_max": 20.0,
    "temperature_2m_min": 10.0,
    "temperature_2m_mean": 15.0,
    "precipitation_sum": 1.0,
    "et0_fao_evapotranspiration": 3.0,
}


def build_response(
    start: date,
    end: date,
    day_fn: Optional[Callable[[date], Dict[str, Optional[float]]]] = None,
    elevation: float = 480.0,
) -> dict:
    """start..end (ikkala chegara kiritilgan) uchun kunlik javob. day_fn(date) -> {o'zgaruvchi: qiymat|None}."""
    times, cols = [], {v: [] for v in VARS}
    d = start
    while d <= end:
        vals = dict(DEFAULT_DAY)
        if day_fn:
            vals.update(day_fn(d))
        times.append(d.isoformat())
        for v in VARS:
            cols[v].append(vals[v])
        d += timedelta(days=1)
    return {
        "latitude": 41.3,
        "longitude": 69.2,
        "elevation": elevation,
        "daily_units": {"time": "iso8601"},
        "daily": {"time": times, **cols},
    }


class FakeResponse:
    def __init__(self, status_code=200, body=None, json_error=False):
        self.status_code = status_code
        self._body = body
        self._json_error = json_error

    def json(self):
        if self._json_error:
            raise ValueError("JSON emas")
        return self._body
