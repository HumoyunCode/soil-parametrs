"""T26: data/ekin_parametrlari_v2.json ni manba fayllardan quradi (docs/MODEL.md v2.1).

Kirish: validatsiya/t19_sinov/talablar.json (6 ekin, Sys), data/ekin_parametrlari.json (v1.3.1: FAO 56, EcoCrop, oylar,
Duxovniy), data/yangi_ekinlar_t24.json (8 ekin), data/mahalliy_talablar.json (o'suv davri, pH).
Raqam qo'lda yozilmaydi; manbada yo'q qiymat null.

    python scripts/t26_v2_parametrlar.py
"""
import datetime
import json
import sys
from pathlib import Path

BAZA = Path(__file__).resolve().parent.parent
CHIQISH = BAZA / "data" / "ekin_parametrlari_v2.json"
SYS6 = "SYS (validatsiya/t19_sinov/talablar.json: {bet})"
PH_CHEGARA = ("N|S3 past", "S3|S2 past", "S2|S1 past", "S1|S2 yuqori", "S2|S3 yuqori", "S3|N yuqori")
PH_CHEGARA_T24 = ("n_s3", "s3_s2", "s2_s1", "s1_s2", "s2_s3", "s3_n")

# Asosiy muddat (Humoyun qarori 2026-12-22): (nom, mintaqa)
MUDDAT = {"soya": ("asosiy", None), "mosh": ("asosiy", None), "sabzi": ("bahorgi", "markaziy"),
          "piyoz": ("bahorgi", None), "pomidor": ("ertagi ko'chat", None)}
# pH uchun Sys qatori yo'q ekinlar -> mahalliy pH jadvalidagi qator (AX18: 24)
PH_MAHALLIY = {"soya": "soya", "mosh": "loviya"}
TEKSTURA = {
    "kartoshka": ("ogir", "OS10: 104; AX18: 270"), "sabzi": ("ogir", "OS10: 104"), "piyoz": ("ogir", "OS10: 104"),
    "pomidor": ("ogir", "OS10: 104"), "sholi": ("yengil", "AX18: 155"),
}


def _oqi(yol):
    return json.loads((BAZA / yol).read_text(encoding="utf-8"))


def mavsum_oylari(muddat, davr_kun):
    """Oxirgi ekish oyidan oxirgi yig'im oyigacha; yig'im yo'q bo'lsa oxirgi ekish oyining 1-kuni + davr o'rtasi."""
    bosh = muddat["ekish"][-1]
    if muddat["yigim"]:
        oxir = muddat["yigim"][-1]
    elif davr_kun:
        orta = (davr_kun["dan"] + davr_kun["gacha"]) / 2
        oxir = (datetime.date(2001, bosh, 1) + datetime.timedelta(days=int(orta))).month
    else:
        return None
    return list(range(bosh, oxir + 1)) if oxir >= bosh else list(range(bosh, 13)) + list(range(1, oxir + 1))


def _tekstura(ekin):
    if ekin not in TEKSTURA:
        return None
    tur, manba = TEKSTURA[ekin]
    return {"noqulay": tur, "manba": manba}


def eski_ekin(ekin, v1, t):
    def bet(r):
        return SYS6.format(bet=r["bet"].split(";")[0])
    ph, oc, esp = t["ph"][ekin], t["oc_karbonatsiz"][ekin], t["esp"].get(ekin)
    h = v1["harorat"]
    return {
        "ph": {"tur": "sys", "nuqtalar": [ph[k] for k in PH_CHEGARA], "manba": bet(ph)},
        "oc": {"b90": oc["S2|S1 past"], "b70": oc["S3|S2 past"], "manba": bet(oc)},
        "ec": {"t": v1["ec"]["t"], "b": v1["ec"]["b"], "manba": "F56",
               "duxovniy": v1["ec"]["duxovniy"], "duxovniy_manba": "D04"},
        "esp": None if esp is None else {"b90": esp["S1|S2 yuqori"], "b70": esp["S2|S3 yuqori"],
                                         "b50": esp["S3|N yuqori"], "manba": bet(esp)},
        "harorat": {**{k: h[k] for k in "abcd"}, "manba": "E", "oylar": h["oylar"],
                    "oylar_takroriy": h.get("oylar_takroriy"), "oylar_manba": "v1.3.1: " + h["manba"],
                    "oylar_holati": "manba"},
        "sovuq": {"sezgir": v1["sovuq_sezgir"], "gmin": v1["gmin"], "manba": v1["sovuq_manba"]},
        "tekstura": _tekstura(ekin),
    }


def yangi_ekin(ekin, r, mahalliy, bugdoy_oylar):
    if r["ph_sys"]:
        ph = {"tur": "sys", "nuqtalar": [r["ph_sys"][k] for k in PH_CHEGARA_T24], "manba": r["ph_sys"]["manba"]}
    else:
        e, jad = r["ph_ecocrop"], mahalliy["ph_jadvali"]
        c = jad[PH_MAHALLIY[ekin]][1]
        ph = {"tur": "trapetsiya", "nuqtalar": [e["a"], e["b"], c, max(e["d"], c + 0.5)],
              "manba": f"{e['manba']} (a, b, d); c: {jad['manba']}, {PH_MAHALLIY[ekin]}"}
    oc, esp, h = r["oc_foiz"], r["esp_sys"], r["harorat_ecocrop"]
    oylar, omanba, holat = None, None, None
    if ekin == "arpa":
        oylar, omanba, holat = bugdoy_oylar, "kuzgi bug'doy oylari (Humoyun, 2026-12-22); ekish AX18: 111", "ekspert"
    elif ekin in MUDDAT:
        nom, mintaqa = MUDDAT[ekin]
        m, = [x for x in r["oylar"]["qiymat"] if x["nom"] == nom and x["mintaqa"] == mintaqa]
        davr = None if m["yigim"] else mahalliy["ekinlar"][ekin].get("osuv_davri_kun")
        oylar = mavsum_oylari(m, davr)
        omanba = m["manba"] + (f"; o'suv davri {davr['manba']}" if davr else "")
        holat = "hisoblangan" if davr else "manba"
    return {
        "ph": ph,
        "oc": None if oc is None else {"b90": oc["s2_s1"], "b70": oc["s3_s2"], "manba": oc["manba"]},
        "ec": {"t": r["ece_fao"]["t"], "b": r["ece_fao"]["b"], "manba": r["ece_fao"]["manba"],
               "duxovniy": None, "duxovniy_manba": None},
        "esp": None if esp is None else {"b90": esp["s1_s2"], "b70": esp["s2_s3"], "b50": esp["s3_n"],
                                         "manba": esp["manba"]},
        "harorat": {**{k: h[k] for k in "abcd"}, "manba": h["manba"], "oylar": oylar, "oylar_takroriy": None,
                    "oylar_manba": omanba, "oylar_holati": holat},
        "sovuq": {"sezgir": None, "gmin": None, "manba": None},
        "tekstura": _tekstura(ekin),
    }


def qur():
    v1, t = _oqi("data/ekin_parametrlari.json"), _oqi("validatsiya/t19_sinov/talablar.json")["qiymatlar"]
    t24, mah = _oqi("data/yangi_ekinlar_t24.json"), _oqi("data/mahalliy_talablar.json")
    ekinlar = {e: eski_ekin(e, r, t) for e, r in v1["ekinlar"].items()}
    bugdoy = v1["ekinlar"]["kuzgi bug'doy"]["harorat"]["oylar"]
    ekinlar.update({e: yangi_ekin(e, r, mah, bugdoy) for e, r in t24["ekinlar"].items()})
    manbalar = dict(t24["manbalar"])
    manbalar.update({k: v1["manbalar"][k] for k in ("F56", "D04", "I")})
    return {"versiya": "2.1", "sana": "2026-12-22", "spetsifikatsiya": "docs/MODEL.md",
            "yaratuvchi": "scripts/t26_v2_parametrlar.py (qo'lda tahrirlanmaydi)",
            "agregatsiya": {"gamma": 1.0, "eps": 0.05, "vaznlar": "teng", "holat": "oldindan belgilangan, kalibrlanmaydi"},
            "manbalar": manbalar, "ekinlar": ekinlar}


def main():
    CHIQISH.write_text(json.dumps(qur(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(CHIQISH)
    return 0


if __name__ == "__main__":
    sys.exit(main())
