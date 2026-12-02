"""Remelgado (2020) poligonlaridan hudud bo'yicha validatsiya nuqtalarini tanlash.

python validatsiya/tanlash.py <shp> <chiqish.csv> --hudud Fergana --prefiks F --kenglik 40.7
python validatsiya/tanlash.py <shp> <chiqish.csv> --hudud Khorezm --yil 2015 --prefiks X
"""
import argparse, csv, math, random, collections

MAP = {  # label_1 -> (asosiy ekin, to'g'ri deb hisoblanadigan ekinlar)
 "cotton": ("g'o'za", "g'o'za"), "cotton-other": ("g'o'za", "g'o'za"),
 "wheat": ("kuzgi bug'doy", "kuzgi bug'doy"), "wheat-other": ("kuzgi bug'doy", "kuzgi bug'doy"),
 "maize": ("makkajo'xori", "makkajo'xori"), "wheat-maize": ("makkajo'xori", "makkajo'xori;kuzgi bug'doy"),
 "rice": ("sholi", "sholi"), "wheat-rice": ("sholi", "sholi;kuzgi bug'doy"),
 "orchard": ("bog'", "bog'"), "alfalfa": ("beda", "beda"),
}
KVOTA = {"g'o'za": 80, "kuzgi bug'doy": 70, "makkajo'xori": 40, "sholi": 40, "bog'": 40, "beda": 15}
# yakka ekinli belgilar birinchi olinadi, yetmasa takroriy (wheat-maize, wheat-rice)
USTUN = {"maize": 0, "rice": 0, "wheat-maize": 1, "wheat-rice": 1}
COLS = ["id","lon","lat","ekin","ekinlar","label_1","label_2","yil","sana","maydon_ga","blok","qism","fid"]


def oqi(src, hudud, yillar=None):
    """shp dan hudud (va ixtiyoriy yillar) bo'yicha mos poligonlar: {ekin: [nuqta, ...]} (shp tartibida)."""
    import shapefile
    from shapely.geometry import shape
    yillar = None if not yillar else {str(y) for y in yillar}
    guruh = collections.defaultdict(list)
    for i, sr in enumerate(shapefile.Reader(src).iterShapeRecords()):
        rec = sr.record
        if rec["region"] != hudud or rec["label_1"] not in MAP: continue
        if yillar is not None and str(rec["year"]) not in yillar: continue
        g = shape(sr.shape.__geo_interface__)
        if g.is_empty: continue
        p = g.representative_point()
        ekin, ekinlar = MAP[rec["label_1"]]
        guruh[ekin].append(dict(fid=i, lon=round(p.x, 6), lat=round(p.y, 6), ekin=ekin, ekinlar=ekinlar,
            label_1=rec["label_1"], label_2=rec["label_2"], yil=rec["year"], sana=rec["date"],
            maydon_ga=round(rec["area"] / 1e4, 2)))
    return guruh


def ortacha_kenglik(guruh):
    """Hududdagi barcha mos poligon nuqtalari o'rtacha kengligi, 0.1° gacha yaxlitlangan."""
    lat = [d["lat"] for xs in guruh.values() for d in xs]
    if not lat:
        raise ValueError("mos poligon yo'q: kenglik hisoblanmadi")
    return round(sum(lat) / len(lat), 1)


def tanla(guruh, prefiks, kenglik, log=print):
    """Kvota bo'yicha tanlash, 10 km bloklar, kalib/test. seed=42; tartib o'zgarmagan."""
    rng = random.Random(42)
    tanlangan = []
    for ekin, n in KVOTA.items():
        xs = guruh.get(ekin, []); rng.shuffle(xs)
        xs.sort(key=lambda d: USTUN.get(d["label_1"], 0))  # barqaror saralash: yakka ekinlar oldinda
        tanlangan += xs[:n]
        log(f"{ekin} mavjud {len(xs)} olindi {min(n, len(xs))}")
    # 10 km fazoviy bloklar (kenglik bo'yicha)
    KX = 111.32 * math.cos(math.radians(kenglik)); KY = 110.95
    for d in tanlangan:
        d["blok"] = f"{math.floor(d['lon']*KX/10)}_{math.floor(d['lat']*KY/10)}"
    bloklar = sorted({d["blok"] for d in tanlangan}); rng.shuffle(bloklar)
    qism = {b: ("kalib" if i % 2 == 0 else "test") for i, b in enumerate(bloklar)}
    for k, d in enumerate(tanlangan, 1):
        d["qism"] = qism[d["blok"]]; d["id"] = f"{prefiks}{k:03d}"
    return tanlangan, bloklar


def yoz(yol, tanlangan):
    with open(yol, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS); w.writeheader(); w.writerows(tanlangan)


def main(argv=None, log=print):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--hudud", required=True, help="dbf dagi region qiymati (Fergana, Khorezm, Samarkand)")
    ap.add_argument("--yil", nargs="+", default=None, help="faqat shu yillar (ixtiyoriy)")
    ap.add_argument("--prefiks", required=True, help="id harfi (F, X, S)")
    ap.add_argument("--kenglik", type=float, default=None,
                    help="blok hisobidagi kenglik; berilmasa mos nuqtalar o'rtacha kengligi (0.1° gacha)")
    a = ap.parse_args(argv)
    guruh = oqi(a.src, a.hudud, a.yil)
    kenglik = a.kenglik if a.kenglik is not None else ortacha_kenglik(guruh)
    log(f"kenglik {kenglik}" + ("" if a.kenglik is not None else " (o'rtacha, avtomatik)"))
    tanlangan, bloklar = tanla(guruh, a.prefiks, kenglik, log)
    yoz(a.out, tanlangan)
    log(f"jami {len(tanlangan)} bloklar {len(bloklar)}")
    c = collections.Counter((d["ekin"], d["qism"]) for d in tanlangan)
    for e in KVOTA: log(f"{e} kalib {c[(e,'kalib')]} test {c[(e,'test')]}")
    log(collections.Counter(d["yil"] for d in tanlangan))
    return tanlangan


if __name__ == "__main__":
    main()
