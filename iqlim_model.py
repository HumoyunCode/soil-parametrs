# -*- coding: utf-8 -*-
"""
iqlim_model.py - ekin moslik modeliga iqlim a'zolik funksiyalari (harorat, sovuqsiz davr, suv).

Ekin talablari: FAO EcoCrop ma'lumotlar bazasi (Hijmans va boshq.; R paketi "Recocrop" ichidagi ecocrop.rds, 1710 ekin).
EcoCrop parametrlari (har bir ekin uchun):
    TMIN, TOPMN, TOPMX, TMAX  - o'suv mavsumi o'rtacha haroratining trapesiyasi (degC)
    RMIN, ROPMN, ROPMX, RMAX  - o'suv davri uchun jami suv (yog'in) trapesiyasi (mm)
    GMIN                      - eng qisqa o'suv davri (kun)

Model (ekin_tavsiya.py ga qo'shimcha):
    mu_harorat  = trapesiya(T_mavsum;  TMIN, TOPMN, TOPMX, TMAX)
    mu_sovuqsiz = osuvchi(sovuqsiz_kun;  0.5*GMIN, GMIN)            (faqat sovuqqa sezgir issiqsevar ekinlar)
                  sovuqsiz_kun = P10: 10 yilning 9 tasida kafolatlangan sovuqsiz davr (o'rtacha emas);
                  P10 faylda bo'lmasa o'rtacha ishlatiladi va ogohlantirish beriladi
    mu_suv      = trapesiya(P_mavsum;  RMIN, ROPMN, ROPMX, RMAX)    (lalmi yer)
                = 1.0                                                (sug'oriladigan yer: suv taqchilligi minimal)

Iqlim kirishi (ikki rejim):
    "kuzatuv" (standart): MAVSUM YILI (Y-1)-oktyabr ... Y-sentyabr kuzatilgan oylik harorat va yog'in (ERA5-Land,
              recent fayllari). Ekin mavsumi shu 12 oydan olinadi. Ko'p yillik me'yor ham, kelgusi prognoz ham ishlatilmaydi.
              Yetishmagan oy None bo'ladi (to'qilmaydi): shu oyga bog'liq ekin faqat tuproq bo'yicha baholanadi.
    "meyor"   : 1991-2020 YILLIK ko'p yillik me'yor (normals fayli).

DIQQAT - agronom tasdiqlashi kerak bo'lgan qiymatlar (EcoCrop da yo'q, mening taklifim):
    MAVSUM oylari (har bir ekin uchun ekish-yig'ish oylari) va sovuq_sezgir bayrog'i.
    Ular quyidagi jadvalda ochiq turibdi; o'zingizning agronomik ma'lumotingiz bo'lsa almashtiring.
"""

import calendar
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from i18n_server import tr

# Issiqlik stressi (T14): oylik "h{T}" qatorlari shu Tmax chegaralari uchun quriladi (scripts/build_climatology.py
# dagi ISSIQ_CHEGARALAR bilan bir xil bo'lishi shart; testda tekshiriladi).
ISSIQ_CHEGARALAR = (29, 36, 37, 40)

YER_TURLARI = ("sugoriladigan", "lalmi")
YER_TURI_NOMI = {"sugoriladigan": "sug'oriladigan yer", "lalmi": "lalmi yer"}

MANBA = (
    "Ekin talablari: FAO EcoCrop (R paketi Recocrop, ecocrop.rds). "
    "Iqlim: ERA5-Land reanalizi (Copernicus C3S)."
)

# ---------------------------------------------------------------------------
# Ekin iqlim jadvali. Kalitlar ekin_tavsiya.EKINLAR kalitlari bilan bir xil bo'lishi shart.
#   EcoCrop maydonlari (tmin..rmax, gmin): FAO EcoCrop qiymatlari, o'zgartirilmagan.
#   harorat_oylar / yogin_oylar: ekin mavsumi (MENING TAKLIFIM, agronom tekshirsin)
#   sovuq_sezgir: issiqsevar ekin (sovuqsiz davr cheklov) - MENING TAKLIFIM
# ---------------------------------------------------------------------------
EKIN_IQLIM: Dict[str, Dict[str, Any]] = {
    "Kuzgi bug'doy": {
        "ecocrop": "Wheat, common (Triticum aestivum L.)",
        "gmin": 90, "tmin": 5, "topmn": 15, "topmx": 23, "tmax": 27,
        "rmin": 300, "ropmn": 750, "ropmx": 900, "rmax": 1600,
        # kuzgi ekin: harorat uchun qishki tinim oylari (dek-fev) hisobga olinmaydi, suv uchun oktabr-iyun
        "harorat_oylar": (10, 11, 3, 4, 5, 6), "yogin_oylar": (10, 11, 12, 1, 2, 3, 4, 5, 6),
        "sovuq_sezgir": False,
    },
    "G'o'za (paxta)": {
        "ecocrop": "Cotton, American upland (Gossypium hirsutum L.)",
        "gmin": 150, "tmin": 15, "topmn": 22, "topmx": 36, "tmax": 42,
        "rmin": 450, "ropmn": 750, "ropmx": 1200, "rmax": 1500,
        "harorat_oylar": (4, 5, 6, 7, 8, 9), "yogin_oylar": (4, 5, 6, 7, 8, 9),
        "sovuq_sezgir": True,
    },
    "Makkajo'xori (don)": {
        "ecocrop": "Maize (Zea mays L. s. mays)",
        "gmin": 65, "tmin": 10, "topmn": 18, "topmx": 33, "tmax": 47,
        "rmin": 400, "ropmn": 600, "ropmx": 1200, "rmax": 1800,
        "harorat_oylar": (5, 6, 7, 8, 9), "yogin_oylar": (5, 6, 7, 8, 9),
        "sovuq_sezgir": True,
    },
    "Mosh (takroriy)": {
        "ecocrop": "Mung bean (Vigna radiata (L.) Wilczek)",
        "gmin": 50, "tmin": 8, "topmn": 21, "topmx": 36, "tmax": 40,
        "rmin": 500, "ropmn": 650, "ropmx": 900, "rmax": 1250,
        "harorat_oylar": (7, 8, 9), "yogin_oylar": (7, 8, 9),
        "sovuq_sezgir": True,
    },
    "Yeryong'oq": {
        "ecocrop": "Groundnut (Arachis hypogaea L.)",
        "gmin": 90, "tmin": 10, "topmn": 22, "topmx": 32, "tmax": 45,
        "rmin": 400, "ropmn": 600, "ropmx": 1500, "rmax": 4000,
        "harorat_oylar": (5, 6, 7, 8, 9), "yogin_oylar": (5, 6, 7, 8, 9),
        "sovuq_sezgir": True,
    },
    "Loviya": {
        "ecocrop": "Bean, Common (Phaseolus vulgaris L.)",
        "gmin": 50, "tmin": 7, "topmn": 16, "topmx": 25, "tmax": 32,
        "rmin": 300, "ropmn": 500, "ropmx": 2000, "rmax": 4300,
        "harorat_oylar": (5, 6, 7, 8), "yogin_oylar": (5, 6, 7, 8),
        "sovuq_sezgir": True,
    },
    "Soya": {
        "ecocrop": "Soyabean (Glycine max (L.) Merrill)",
        "gmin": 75, "tmin": 10, "topmn": 20, "topmx": 33, "tmax": 38,
        "rmin": 450, "ropmn": 600, "ropmx": 1500, "rmax": 1800,
        "harorat_oylar": (5, 6, 7, 8, 9), "yogin_oylar": (5, 6, 7, 8, 9),
        "sovuq_sezgir": True,
    },
    "Kungaboqar": {
        "ecocrop": "Sunflower (Helianthus annuus L v macro)",
        "gmin": 70, "tmin": 5, "topmn": 17, "topmx": 34, "tmax": 45,
        "rmin": 300, "ropmn": 600, "ropmx": 1000, "rmax": 1600,
        "harorat_oylar": (4, 5, 6, 7, 8), "yogin_oylar": (4, 5, 6, 7, 8),
        "sovuq_sezgir": False,
    },
    "Sabzi": {
        "ecocrop": "Carrot (Daucus carota L.)",
        "gmin": 40, "tmin": 3, "topmn": 15, "topmx": 24, "tmax": 30,
        "rmin": 400, "ropmn": 600, "ropmx": 1200, "rmax": 4000,
        "harorat_oylar": (3, 4, 5, 6, 7), "yogin_oylar": (3, 4, 5, 6, 7),
        "sovuq_sezgir": False,
    },
    "Kartoshka": {
        "ecocrop": "Potato (Solanum tuberosum L.)",
        "gmin": 90, "tmin": 7, "topmn": 15, "topmx": 25, "tmax": 30,
        "rmin": 250, "ropmn": 500, "ropmx": 800, "rmax": 2000,
        "harorat_oylar": (3, 4, 5, 6, 7), "yogin_oylar": (3, 4, 5, 6, 7),
        "sovuq_sezgir": True,      # kartoshka nihollari bahorgi sovuqda zararlanadi
    },
}


class IqlimYetarliEmas(ValueError):
    """Iqlim ma'lumoti modelga kiritish uchun to'liq emas (oylik qator yoki me'yor yo'q)."""


@dataclass
class IqlimProfil:
    oy_t: List[Optional[float]]    # 12 ta oylik o'rtacha harorat, degC (yanvar..dekabr); yetishmagan oy None
    oy_p: List[Optional[float]]    # 12 ta oylik yog'in, mm; yetishmagan oy None
    sovuqsiz_kun: Optional[float]  # modelda ishlatiladigan sovuqsiz davr (kun): P10, yo'q bo'lsa o'rtacha; None bo'lsa omil yo'q
    yer_turi: str                  # "sugoriladigan" | "lalmi"
    davr: str = "1991-2020"
    rejim: str = "meyor"                       # "meyor" | "kuzatuv" | "prognoz" (kuzatuv + C3S prognoz oylari)
    ogohlantirishlar: List[str] = field(default_factory=list)
    sovuqsiz_manba: Optional[str] = None       # "p10" | "ortacha" | None
    sovuqsiz_ortacha: Optional[float] = None   # ma'lumot uchun: yillik o'rtacha sovuqsiz davr (kun)
    oy_e: List[Optional[float]] = field(default_factory=lambda: [None] * 12)  # oylik ET0, mm (faqat ko'rsatish)
    oy_h: List[Optional[float]] = field(default_factory=lambda: [None] * 12)  # oylik issiq kunlar >35 C (faqat ko'rsatish)
    # T14: {T_krit: 12 oylik qator (yanvar..dekabr)} - oyda Tmax > T_krit bo'lgan kunlar; fayl eski bo'lsa qatorlar None
    issiq_kunlar: Dict[int, List[Optional[float]]] = field(default_factory=dict)
    yil: Optional[int] = None   # mavsum yili (kuzatuv rejimi): oktyabr-dekabr oylari yil-1 ga tegishli; me'yorda None

    def yetishmaydigan_oylar(self) -> List[int]:
        """Harorat yoki yog'ini yo'q kalendar oylari (1..12)."""
        return [m for m in range(1, 13) if self.oy_t[m - 1] is None or self.oy_p[m - 1] is None]

    def to_dict(self, lang: str = "uz") -> Dict[str, Any]:
        toliq = not self.yetishmaydigan_oylar()
        return {
            "yer_turi": self.yer_turi,
            "yer_turi_nomi": YER_TURI_NOMI[self.yer_turi] if lang == "uz" else tr("land_" + self.yer_turi, lang),
            "davr": self.davr,
            "rejim": self.rejim,
            "oylar_toliq": toliq,
            "yetishmaydigan_oylar": self.yetishmaydigan_oylar(),
            "yillik_t_c": round(sum(self.oy_t) / 12.0, 2) if toliq else None,
            "yillik_yogin_mm": round(sum(self.oy_p), 1) if toliq else None,
            "sovuqsiz_kun": self.sovuqsiz_kun,
            "sovuqsiz_manba": self.sovuqsiz_manba,
            "sovuqsiz_ortacha_kun": self.sovuqsiz_ortacha,
            "manba": MANBA if lang == "uz" else tr("iq_manba", lang),
        }


def _qator12(q: Any) -> List[Optional[float]]:
    """12 elementli qator -> float/None ro'yxati; noto'g'ri yoki yo'q bo'lsa 12 ta None."""
    if not isinstance(q, list) or len(q) != 12:
        return [None] * 12
    return [None if v is None else float(v) for v in q]


def _issiq_qatorlar(mon: Dict[str, Any]) -> Dict[int, List[Optional[float]]]:
    """mon["h29"], mon["h36"], ... -> {chegara: 12 oylik qator}; qator yo'q bo'lsa 12 ta None."""
    return {k: _qator12(mon.get(f"h{k}")) for k in ISSIQ_CHEGARALAR}


def profil_yasash(normals: Optional[Dict[str, Any]], yer_turi: str, lang: str = "uz") -> IqlimProfil:
    """
    weather_service.get_weather()["normals"] bo'limidan IqlimProfil yasaydi.
    Ma'lumot yetarli bo'lmasa IqlimYetarliEmas (hech narsa to'qilmaydi, taxminiy qiymat yo'q).
    """
    if yer_turi not in YER_TURLARI:
        raise ValueError(f"yer_turi {YER_TURLARI} dan biri bo'lishi kerak, berilgan: {yer_turi!r}")
    if not normals or not normals.get("available"):
        raise IqlimYetarliEmas("1991-2020 iqlim me'yori mavjud emas")
    mon = normals.get("monthly")
    if not isinstance(mon, dict):
        raise IqlimYetarliEmas("iqlim faylida oylik qatorlar yo'q (iqlim fayllarini qayta quring)")
    t, p = mon.get("t"), mon.get("p")
    for nom, qator in (("harorat", t), ("yog'in", p)):
        if not isinstance(qator, list) or len(qator) != 12 or any(v is None for v in qator):
            raise IqlimYetarliEmas(f"oylik {nom} qatori to'liq emas (12 oy kerak)")
    ogoh: List[str] = []
    metrics = normals.get("metrics") or {}
    ffd_mean = metrics.get("frost_free_days")
    ffd_p10 = metrics.get("frost_free_days_p10")
    if ffd_p10 is not None:
        ffd, manba = float(ffd_p10), "p10"
    elif ffd_mean is not None:
        ffd, manba = float(ffd_mean), "ortacha"
        ogoh.append(tr("iq_ffd_p10_missing", lang))
    else:
        ffd, manba = None, None
        ogoh.append(tr("iq_ffd_missing", lang))
    return IqlimProfil(
        oy_t=[float(v) for v in t], oy_p=[float(v) for v in p],
        sovuqsiz_kun=ffd, yer_turi=yer_turi, ogohlantirishlar=ogoh,
        sovuqsiz_manba=manba, sovuqsiz_ortacha=None if ffd_mean is None else float(ffd_mean),
        oy_e=_qator12(mon.get("e")), oy_h=_qator12(mon.get("h")),
        issiq_kunlar=_issiq_qatorlar(mon),
    )


def profil_kuzatuv(agro: Optional[Dict[str, Any]], yer_turi: str, lang: str = "uz") -> IqlimProfil:
    """
    weather_service.get_agro_year() natijasidan (kuzatilgan mavsum yili) IqlimProfil yasaydi.
    Oylik qatorda yetishmagan oy None bo'lib qoladi; shu oyga bog'liq ekinlar faqat tuproq bo'yicha baholanadi.
    Hech bir oy bo'lmasa IqlimYetarliEmas.
    """
    if yer_turi not in YER_TURLARI:
        raise ValueError(f"yer_turi {YER_TURLARI} dan biri bo'lishi kerak, berilgan: {yer_turi!r}")
    if not agro or not agro.get("available"):
        raise IqlimYetarliEmas("mavsum yili ob-havosi mavjud emas")
    mon = agro.get("monthly")
    if not isinstance(mon, dict):
        raise IqlimYetarliEmas("mavsum yili oylik qatorlari yo'q (iqlim fayllarini qayta quring)")
    t, p = mon.get("t"), mon.get("p")
    for nom, qator in (("harorat", t), ("yog'in", p)):
        if not isinstance(qator, list) or len(qator) != 12:
            raise IqlimYetarliEmas(f"mavsum yili {nom} qatori 12 oydan iborat bo'lishi kerak")
    if all(v is None for v in t) or all(v is None for v in p):
        raise IqlimYetarliEmas("mavsum yili oylik qatorlari bo'sh")
    w = agro.get("window") or {}
    davr = f"{w.get('start', '?')} - {w.get('end', '?')}"
    ogoh: List[str] = []
    ffd = agro.get("frost_free_days")
    ffd_f = None if ffd is None else float(ffd)
    if ffd_f is None:
        manba = None
        ogoh.append(tr("iq_ffd_missing", lang))
    else:
        manba = "kuzatuv_davom" if agro.get("frost_free_ongoing") else "kuzatuv"
    profil = IqlimProfil(
        oy_t=[None if v is None else float(v) for v in t],
        oy_p=[None if v is None else float(v) for v in p],
        sovuqsiz_kun=ffd_f, yer_turi=yer_turi, davr=davr, rejim=agro.get("rejim") or "kuzatuv", ogohlantirishlar=ogoh,
        sovuqsiz_manba=manba, sovuqsiz_ortacha=None,
        oy_e=_qator12(mon.get("e")), oy_h=_qator12(mon.get("h")),
        issiq_kunlar=_issiq_qatorlar(mon), yil=agro.get("year") if isinstance(agro.get("year"), int) else None,
    )
    fc = agro.get("forecast_months") or []
    if fc:
        ogoh.append(tr("iq_fc_months", lang, oylar=", ".join(fc)))
    if agro.get("rejim") == "prognoz" and agro.get("forecast_note"):
        ogoh.append(tr("iq_fc_failed", lang, note=agro["forecast_note"]))
    yet = agro.get("missing_months") or []
    if yet:
        ogoh.append(tr("iq_missing_months", lang, oylar=", ".join(yet)))
    return profil


def mavsum_harorati(profil: IqlimProfil, oylar: Sequence[int]) -> Optional[float]:
    vals = [profil.oy_t[m - 1] for m in oylar]
    return None if any(v is None for v in vals) else sum(vals) / len(vals)


def mavsum_yogini(profil: IqlimProfil, oylar: Sequence[int]) -> Optional[float]:
    vals = [profil.oy_p[m - 1] for m in oylar]
    return None if any(v is None for v in vals) else sum(vals)


OY_KUNLARI = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]  # oddiy yil


def _oy_kunlari(profil: IqlimProfil, oy: int) -> int:
    """Oydagi kunlar soni (kabisa yilini hisobga oladi). Yil noma'lum bo'lsa (me'yor) - oddiy yil."""
    if profil.yil is None:
        return OY_KUNLARI[oy - 1]
    y = profil.yil - 1 if oy >= 10 else profil.yil     # mavsum yili: oktyabr-dekabr oldingi kalendar yilida
    return calendar.monthrange(y, oy)[1]


def issiqlik_ulushi(profil: IqlimProfil, oylar: Sequence[int], t_krit: int) -> Optional[float]:
    """f = (muhim oylarda Tmax > t_krit bo'lgan kunlar) / (shu oylardagi kunlar). Oy yoki qator yo'q bo'lsa None."""
    if profil is None or not oylar:
        return None
    qator = (profil.issiq_kunlar or {}).get(t_krit)
    if qator is None:
        return None
    vals = [qator[m - 1] for m in oylar]
    if any(v is None for v in vals):
        return None
    return sum(vals) / sum(_oy_kunlari(profil, m) for m in oylar)


def korsatkichlar(profil: IqlimProfil, ekin: str, lang: str = "uz") -> Optional[Dict[str, Any]]:
    """
    C guruhi ko'rsatkichlari (faqat ko'rsatish uchun, ballga ta'sir qilmaydi). Mavsum = ekinning harorat_oylar i.
    Mavsumning birorta oyida kerakli qiymat None bo'lsa, o'sha ko'rsatkich None (qisman yig'indi berilmaydi).
    Ekin jadvalda yo'q bo'lsa None.
    """
    if ekin not in EKIN_IQLIM:
        return None
    oylar = EKIN_IQLIM[ekin]["harorat_oylar"]

    def yig(vals):
        return None if any(v is None for v in vals) else sum(vals)

    t = [profil.oy_t[m - 1] for m in oylar]
    gdd = None if any(v is None for v in t) else sum(max(0.0, v - 10.0) * OY_KUNLARI[m - 1] for v, m in zip(t, oylar))
    et0 = yig([profil.oy_e[m - 1] for m in oylar])
    p = yig([profil.oy_p[m - 1] for m in oylar])
    h = yig([profil.oy_h[m - 1] for m in oylar])

    def r(v):
        return None if v is None else round(v, 1)

    return {
        "gdd10": r(gdd),
        "et0_mm": r(et0),
        "p_mm": r(p),
        "suv_balansi_mm": None if p is None or et0 is None else r(p - et0),
        "issiq_kunlar": r(h),
        "izoh": tr("iq_c_izoh", lang),
    }


def iqlim_mulari(profil: IqlimProfil, ekin: str) -> Optional[Dict[str, Any]]:
    """
    Bitta ekin uchun iqlim a'zolik darajalari.
    Qaytaradi: {"harorat": mu, "sovuqsiz": mu | None, "suv": mu, "t_mavsum": degC, "p_mavsum": mm}
    Ekin mavsumi oylaridan birining ob-havosi yo'q bo'lsa (lalmi yerda yog'in ham) - None: iqlim baholanmaydi
    (to'qilmaydi), ekin faqat tuproq bo'yicha baholanadi.
    """
    from ekin_tavsiya import osuvchi, trapesiya  # kech import: doiraviy bog'liqlikdan qochish uchun

    if ekin not in EKIN_IQLIM:
        raise KeyError(f"'{ekin}' uchun iqlim talablari jadvalda yo'q")
    k = EKIN_IQLIM[ekin]
    t_m = mavsum_harorati(profil, k["harorat_oylar"])
    p_m = mavsum_yogini(profil, k["yogin_oylar"])
    if t_m is None or (profil.yer_turi == "lalmi" and p_m is None):
        return None

    mu_t = trapesiya(t_m, k["tmin"], k["topmn"], k["topmx"], k["tmax"])

    mu_f: Optional[float] = None
    if k["sovuq_sezgir"] and profil.sovuqsiz_kun is not None:
        mu_f = osuvchi(profil.sovuqsiz_kun, 0.5 * k["gmin"], float(k["gmin"]))

    if profil.yer_turi == "sugoriladigan":
        mu_w = 1.0        # sug'oriladigan yer: suv taqchilligi minimal (0), omil modelda qoladi
    else:
        mu_w = trapesiya(p_m, k["rmin"], k["ropmn"], k["ropmx"], k["rmax"])

    return {"harorat": mu_t, "sovuqsiz": mu_f, "suv": mu_w, "t_mavsum": t_m, "p_mavsum": p_m}
