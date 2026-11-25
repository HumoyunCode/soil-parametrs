import sys, csv, math, random, collections, shapefile
from shapely.geometry import shape
src = sys.argv[1]; out = sys.argv[2]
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
r = shapefile.Reader(src)
guruh = collections.defaultdict(list)
for i, sr in enumerate(r.iterShapeRecords()):
    rec = sr.record
    if rec["region"] != "Fergana" or rec["label_1"] not in MAP: continue
    g = shape(sr.shape.__geo_interface__)
    if g.is_empty: continue
    p = g.representative_point()
    ekin, ekinlar = MAP[rec["label_1"]]
    guruh[ekin].append(dict(fid=i, lon=round(p.x, 6), lat=round(p.y, 6), ekin=ekin, ekinlar=ekinlar,
        label_1=rec["label_1"], label_2=rec["label_2"], yil=rec["year"], sana=rec["date"],
        maydon_ga=round(rec["area"] / 1e4, 2)))
rng = random.Random(42)
tanlangan = []
for ekin, n in KVOTA.items():
    xs = guruh[ekin]; rng.shuffle(xs)
    xs.sort(key=lambda d: USTUN.get(d["label_1"], 0))  # barqaror saralash: yakka ekinlar oldinda
    tanlangan += xs[:n]
    print(ekin, "mavjud", len(xs), "olindi", min(n, len(xs)))
# 10 km fazoviy bloklar (lat ~40.7)
KX = 111.32 * math.cos(math.radians(40.7)); KY = 110.95
for d in tanlangan:
    d["blok"] = f"{math.floor(d['lon']*KX/10)}_{math.floor(d['lat']*KY/10)}"
bloklar = sorted({d["blok"] for d in tanlangan}); rng.shuffle(bloklar)
qism = {b: ("kalib" if i % 2 == 0 else "test") for i, b in enumerate(bloklar)}
for k, d in enumerate(tanlangan, 1):
    d["qism"] = qism[d["blok"]]; d["id"] = f"F{k:03d}"
cols = ["id","lon","lat","ekin","ekinlar","label_1","label_2","yil","sana","maydon_ga","blok","qism","fid"]
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(tanlangan)
print("jami", len(tanlangan), "bloklar", len(bloklar))
c = collections.Counter((d["ekin"], d["qism"]) for d in tanlangan)
for e in KVOTA: print(e, "kalib", c[(e,"kalib")], "test", c[(e,"test")])
print(collections.Counter(d["yil"] for d in tanlangan))
