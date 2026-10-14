"""
Qurilgan Copernicus iqlim fayllarini (climate_data/) 5 ta shahar uchun qo'lda tekshirish.
Tarmoq KERAK EMAS (fayllar oldindan scripts/build_climatology.py bilan qurilgan bo'lishi kerak):

    python scripts/check_weather_api.py

Nimani ko'rsatadi: har bir shahar uchun ERA5-Land katagi, balandlik, joriy yil ko'rsatkichlari, mavsum yili (tavsiya\nishlatadigan oylik qatorlar) va, agar fayl bo'lsa, 1991-2020 me'yori.
Qiymatlarni o'zingiz bilgan iqlim bilan solishtiring (Toshkent ~ 14-15 degC, ~400-450 mm yog'in; Termiz issiqroq, Samarqand salqinroq).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import weather_service as ws  # noqa: E402

CITIES = {
    "Toshkent": (41.2995, 69.2401),
    "Samarqand": (39.6542, 66.9597),
    "Nukus": (42.4531, 59.6103),
    "Termiz": (37.2242, 67.2783),
    "Farg'ona": (40.3864, 71.7864),
}


def main() -> int:
    bad = 0
    for name, (lat, lon) in CITIES.items():
        w = ws.get_weather(lat, lon)
        loc = w["location"]
        print(f"\n=== {name} ({lat}, {lon}) -> katak ({loc['cell_lat']}, {loc['cell_lon']}), balandlik: {loc['elevation_m']} m")
        for sec in ("recent", "normals"):
            s = w[sec]
            if not s["available"]:
                if sec == "recent":
                    bad += 1                     # joriy yil majburiy; me'yor ixtiyoriy
                print(f"  {sec}: {s['message']} [{s['reason']}] {s['detail']}" + ("" if sec == "recent" else "  (ixtiyoriy)"))
                continue
            print(f"  {sec}: {s['period']['start']} .. {s['period']['end']}")
            for k, v in s["metrics"].items():
                print(f"      {k:22s} {v}")
        # Ekin tavsiyasi ishlatadigan mavsum yili (oktyabr-sentyabr), oylik qatorlar
        try:
            a = ws.get_agro_year(ws._cell(lat, lon))
            print(f"  MAVSUM YILI {a['window']['start']} .. {a['window']['end']} (yetishmaydigan oylar: {a['missing_months'] or 'yo`q'})")
            for k, label in (("t", "harorat degC"), ("p", "yog'in mm"), ("e", "ET0 mm"), ("h", "issiq kun")):
                print(f"      {label:14s}", [None if v is None else round(v, 1) for v in a["monthly"][k]])
        except ws.WeatherUnavailable as e:
            bad += 1
            print(f"  MAVSUM YILI: {e.message} [{e.kind}]")
    print("\nHAMMASI OK" if not bad else f"\n{bad} ta muammo")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
