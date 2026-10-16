# -*- coding: utf-8 -*-
"""C guruhi (GDD10, ET0, suv balansi, issiq kunlar): faqat ko'rsatish, ballga ta'sir qilmaydi."""
import ekin_tavsiya as et
import iqlim_model as im

EKIN = "G'o'za (paxta)"  # mavsum: 4..9 oylar
BAZA = {"phh2o": 7.0, "gumus": 1.6, "clay": 20, "sand": 40, "silt": 40}


def _profil(t=None, e=True, h=True):
    oy_t = [5.0] * 12
    for m, v in zip(range(4, 10), t or [15, 20, 25, 30, 28, 20]):
        oy_t[m - 1] = float(v)
    oy_e = [None] * 12
    oy_h = [None] * 12
    if e:
        for m, v in zip(range(4, 10), [100, 140, 180, 200, 170, 110]):
            oy_e[m - 1] = float(v)
    if h:
        for m, v in zip(range(4, 10), [0, 1, 3, 8, 5, 0]):
            oy_h[m - 1] = float(v)
    return im.IqlimProfil(oy_t=oy_t, oy_p=[30.0] * 12, sovuqsiz_kun=200.0, yer_turi="sugoriladigan",
                          oy_e=oy_e, oy_h=oy_h)


def test_qolda_hisoblangan():
    k = im.korsatkichlar(_profil(), EKIN)
    assert k["gdd10"] == 2388.0  # 5*30+10*31+15*30+20*31+18*31+10*30
    assert k["et0_mm"] == 900.0
    assert k["p_mm"] == 180.0
    assert k["suv_balansi_mm"] == -720.0
    assert k["issiq_kunlar"] == 17.0
    assert "taxminiy" in k["izoh"]


def test_sovuq_oy_gdd_ga_nol():
    k = im.korsatkichlar(_profil(t=[15, 20, 25, 30, 28, 8]), EKIN)
    assert k["gdd10"] == 2388.0 - 300.0  # sentyabr T=8 < 10 -> 0


def test_h_none_faqat_issiq_kunlar_none():
    p = _profil()
    p.oy_h[6] = None
    k = im.korsatkichlar(p, EKIN)
    assert k["issiq_kunlar"] is None
    assert k["gdd10"] == 2388.0 and k["et0_mm"] == 900.0 and k["suv_balansi_mm"] == -720.0


def test_e_yoq():
    k = im.korsatkichlar(_profil(e=False), EKIN)
    assert k["et0_mm"] is None and k["suv_balansi_mm"] is None
    assert k["p_mm"] == 180.0 and k["gdd10"] == 2388.0


def test_notanish_ekin_none():
    assert im.korsatkichlar(_profil(), "yo'q ekin") is None


def test_profil_kuzatuv_e_h_va_kalit_yoqligi():
    t = [None] * 12
    t[3] = 15.0
    agro = {"available": True, "monthly": {"t": t, "p": [1.0] * 12, "e": [2.0] * 12}}
    p = im.profil_kuzatuv(agro, "lalmi")
    assert p.oy_e == [2.0] * 12 and p.oy_h == [None] * 12
    assert p.yetishmaydigan_oylar() == [m for m in range(1, 13) if m != 4]


def test_ballga_taosir_yoq():
    prof = et.profil_qatlamdan(dict(BAZA))
    talab = et.EKINLAR[EKIN]
    bor = et.ekinni_ball(prof, EKIN, talab, iqlim=_profil())
    yoq = et.ekinni_ball(prof, EKIN, talab, iqlim=_profil(e=False, h=False))
    assert (bor.s_final, bor.sim, bor.libix, bor.k_hard) == (yoq.s_final, yoq.sim, yoq.libix, yoq.k_hard)
    assert bor.to_dict()["korsatkichlar"]["et0_mm"] == 900.0
    assert yoq.korsatkichlar["et0_mm"] is None
    assert et.ekinni_ball(prof, EKIN, talab).korsatkichlar is None


def test_oy_t_none_gdd_none_et0_p_saqlanadi():
    p = _profil()
    p.oy_t[6] = None
    k = im.korsatkichlar(p, EKIN)
    assert k["gdd10"] is None
    assert k["et0_mm"] == 900.0 and k["p_mm"] == 180.0
