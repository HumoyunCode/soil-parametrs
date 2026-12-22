"""T24: 8 yangi ekin uchun manbali talablar jadvali (MODEL.md va ekin_parametrlari.json O'ZGARMAYDI).

    python scripts/t24_yangi_ekinlar.py --alues ALUES_0.2.1.tar.gz

ALUES: https://cran.r-project.org/src/contrib/ALUES_0.2.1.tar.gz (Sys 1993 raqamli nusxasi). Tuproq va harorat chegaralari
paketdan dastur bilan o'qiladi. ECe (FAO 61), ESP sinfi (FAO 29) va EcoCrop qiymatlari quyida manbasi bilan yozilgan.
Manbada yo'q qiymat None. Chiqish: data/yangi_ekinlar_t24.json
"""
import argparse
import bz2
import gzip
import json
import lzma
import math
import os
import struct
import tarfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHIQISH = os.path.join(ROOT, "data", "yangi_ekinlar_t24.json")
MAHALLIY = os.path.join(ROOT, "data", "mahalliy_talablar.json")
MANBALAR = {
    "SYS": "Sys va boshq. (1993), Land Evaluation Part III; raqamli nusxa: ALUES R paketi v0.2.1 (CRAN), asl bet tekshirilmagan",
    "F61": "Tanji & Kielen (2002), FAO 61, A1.1-jadval, https://www.fao.org/4/y4263e/y4263e0e.htm",
    "F29": "Ayers & Westcot (1985), FAO 29, 15-jadval (ESP), https://www.fao.org/4/t0234e/T0234E05.htm",
    "E": "FAO EcoCrop, https://ecocrop.apps.fao.org/ecocrop/srv/en/dataSheet?id=<ecocrop_id>",
    "OS10": "Ostonaqulov, Zuyev, Qodirxo'jayev (2010), Sabzavotchilik; data/mahalliy_talablar.json",
    "AX18": "Atabayeva, Xudayqulov (2018), O'simlikshunoslik; data/mahalliy_talablar.json",
    "OS16": "Ostonaqulov va boshq. (2016), Sabzavotchilikdan amaliy mashg'ulotlar; data/mahalliy_talablar.json",
}
# ekin: (ALUES nomi, GAEZ v5 kodi, EcoCrop id, EcoCrop pH, EcoCrop harorat [a, b, c, d], FAO 61 (t, b), FAO 29 ESP sinfi)
EKINLAR = {
    "kungaboqar": ("SUNFLOWER", "SFL", 1191, (5.5, 6.0, 7.5, 8.0), (5, 17, 34, 45), (4.8, 5.0), None),
    "soya": ("SOYA", "SOY", 1150, (4.5, 5.5, 6.5, 8.4), (10, 20, 33, 38), (5.0, 20.0), None),
    "mosh": (None, None, 2150, (4.3, 5.5, 6.2, 8.3), (8, 21, 36, 40), (1.8, 20.7), "sezgir (ESP < 15)"),
    "sabzi": ("CARROTS", "CAR", 871, (4.2, 5.8, 6.8, 8.7), (3, 15, 24, 30), (1.0, 14.0), "yarim chidamli (15-40)"),
    "piyoz": ("ONION", "ONI", 364, (4.3, 6.0, 7.0, 8.3), (4, 12, 25, 30), (1.2, 16.0), "yarim chidamli (15-40)"),
    "pomidor": ("TOMATO", "TOM", 1379, (5.0, 5.5, 6.8, 7.5), (7, 20, 27, 35), (2.5, 9.9), "yarim chidamli (15-40)"),
    "arpa": ("BARLEY", "BRL", 1232, (6.0, 6.5, 7.5, 8.0), (2, 15, 20, 40), (8.0, 5.0), "chidamli (> 40)"),
    "oq jo'xori": ("SORGHUM", "SRG", 48747, (5.0, 5.5, 7.5, 8.0), (8, 22, 35, 40), (6.8, 16.0), "yarim chidamli (15-40)"),
}


# --- .rda (RDX2/RDX3, XDR) o'quvchi: faqat baytlarni o'qiydi, kod bajarmaydi ---
def ochish(b):
    if b[:2]==b'\x1f\x8b': return gzip.decompress(b)
    if b[:3]==b'BZh': return bz2.decompress(b)
    if b[:6]==b'\xfd7zXZ\x00': return lzma.decompress(b)
    return b
class R:
    def __init__(s,b): s.b=b; s.p=0; s.refs=[]
    def i(s): v=struct.unpack_from('>i',s.b,s.p)[0]; s.p+=4; return v
    def n(s,k): v=s.b[s.p:s.p+k]; s.p+=k; return v
    def attrs(s,has):
        return s.item() if has else None
    def item(s):
        f=s.i(); t=f&0xff; obj=f&0x100; at=bool(f&0x200); tag=bool(f&0x400)
        if t in (254,253,251,242,241,252,247): return None
        if t==255:
            k=f>>8; k=k or s.i(); return s.refs[k-1]
        if t==1: v=s.item(); s.refs.append(v); return v
        if t==2:
            out={}; first=True
            while True:
                if at: s.item()
                tg=s.item() if tag else None
                out[tg]=s.item()
                f=s.i(); t=f&0xff; at=bool(f&0x200); tag=bool(f&0x400)
                if t==254: return out
                if t!=2: raise ValueError(t)
        if t==9:
            k=s.i(); return None if k==-1 else s.n(k).decode('utf-8','replace')
        if t in (10,13):
            k=s.i(); v=[s.i() for _ in range(k)]; v=[None if x==-2147483648 else x for x in v]
        elif t==14:
            k=s.i(); v=list(struct.unpack_from(f'>{k}d',s.b,s.p)); s.p+=8*k; v=[None if math.isnan(x) else x for x in v]
        elif t in (16,19,20): k=s.i(); v=[s.item() for _ in range(k)]
        elif t==238:
            info=s.item(); state=s.item(); s.item(); v=state
            return v
        else: raise ValueError(f'tur {t} @ {s.p}')
        a=s.attrs(at)
        if a:
            if t==13 and a.get('levels'): v=[None if x is None else a['levels'][x-1] for x in v]
            if t==19 and a.get('names'): return dict(zip(a['names'],v))
        return v
def oqi(b):
    b=ochish(b); assert b[:5] in (b'RDX2\n',b'RDX3\n'),b[:8]
    r=R(b); r.p=5; assert r.n(2)==b'X\n'
    ver=r.i(); r.i(); r.i()
    if ver==3: r.n(r.i())
    return r.item()


def _yax(x):
    return None if x is None else round(float(x), 4)


def alues_jadval(tar, nom, tur):
    d = list(oqi(tar.extractfile(f"ALUES/data/{nom}{tur}.rda").read()).values())[0]
    ust = ["s3_a", "s2_a", "s1_a", "s1_b", "s2_b", "s3_b"]
    return {k: [_yax(d[u][i]) for u in ust] for i, k in enumerate(d["code"])}


def oylar(ekin):
    """Mahalliy darslikdagi barcha ekish/yig'im muddatlari; kitobda yo'q ekin: None (taxmin yozilmaydi)."""
    with open(MAHALLIY, encoding="utf-8") as f:
        r = json.load(f)["ekinlar"].get(ekin)
    if not r or not r["muddatlar"]:
        return {"qiymat": None, "manba": None}
    kodlar = sorted({q.split(":")[0] for d in r["muddatlar"] for q in d["manba"].split("; ")})
    return {"qiymat": r["muddatlar"], "manba": "; ".join(kodlar) + " (betlar har muddatda)"}


def yozuv(tar, ekin):
    alues, gaez, eid, eph, et, (t, b), esp_sinf = EKINLAR[ekin]
    s = alues_jadval(tar, alues, "Soil") if alues else {}
    tm = alues_jadval(tar, alues, "Temp") if alues else {}

    def kam(kod):      # kam yaxshi: [N|S3, S3|S2, S2|S1] ustunlari -> S1|S2, S2|S3, S3|N
        r = s.get(kod)
        return None if r is None else {"s1_s2": r[2], "s2_s3": r[1], "s3_n": r[0], "manba": f"SYS: {alues}Soil {kod}"}

    oc_kod = "OC7" if "OC7" in s else ("OC" if "OC" in s else None)   # OC7: kaolinitsiz, karbonatsiz qator
    ph = s.get("pHH2O")
    tg = tm.get("TgAv")
    return {
        "gaez_v5_kod": gaez, "ecocrop_id": eid,
        "ph_sys": None if ph is None else {"n_s3": ph[0], "s3_s2": ph[1], "s2_s1": ph[2], "s1_s2": ph[3], "s2_s3": ph[4],
                                           "s3_n": ph[5], "manba": f"SYS: {alues}Soil pHH2O"},
        "ph_ecocrop": dict(zip("abcd", eph), manba=f"E: {eid}"),
        "oc_foiz": None if oc_kod is None else {"n_s3": s[oc_kod][0], "s3_s2": s[oc_kod][1], "s2_s1": s[oc_kod][2],
                                                "manba": f"SYS: {alues}Soil {oc_kod}"},
        "ece_fao": {"t": t, "b": b, "manba": "F61"},
        "ece_sys": kam("ECedS"),
        "esp_sys": kam("ESP"),
        "esp_fao_sinf": None if esp_sinf is None else {"sinf": esp_sinf, "manba": "F29"},
        "harorat_ecocrop": dict(zip("abcd", et), manba=f"E: {eid}"),
        "harorat_sys_mavsum": None if tg is None else {"n_s3": tg[0], "s3_s2": tg[1], "s2_s1": tg[2], "s1_s2": tg[3],
                                                       "s2_s3": tg[4], "s3_n": tg[5], "manba": f"SYS: {alues}Temp TgAv"},
        "oylar": oylar(ekin),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--alues", required=True)
    a = ap.parse_args(argv)
    with tarfile.open(a.alues) as tar:
        d = {"holat": "T24 taklifi: Humoyun ko'rib chiqmaguncha modelga kirmaydi", "sana": "2026-12-22",
             "manbalar": MANBALAR, "ekinlar": {e: yozuv(tar, e) for e in EKINLAR}}
    with open(CHIQISH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    print(CHIQISH)


if __name__ == "__main__":
    main()
