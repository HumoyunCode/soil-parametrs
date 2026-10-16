"""
iqlim_model.py va ekin_tavsiya.py ning iqlim qismi testlari.
Kutilgan qiymatlar qo'lda hisoblangan (FAO EcoCrop trapesiyalari) va mustaqil kosinus formulasi bilan.
"""

import math

import pytest

import ekin_tavsiya as et
import iqlim_model as im

T_FLAT = [10.0] * 12


def normals(t=None, p=None, ffd=200.0, available=True, monthly=True):
    n = {"available": available, "metrics": {"frost_free_days": ffd}}
    if monthly:
        n["monthly"] = {"t": t if t is not None else [20.0] * 12, "p": p if p is not None else [50.0] * 12}
    return n


def prof(t=None, p=None, ffd=200.0, yt="sugoriladigan"):
    return im.profil_yasash(normals(t, p, ffd), yt)


DEMO_LAYER = {"phh2o": 7.0, "gumus": 1.5, "clay": 20, "sand": 40, "silt": 40}


# ----------------------------------------------------------------------------
# Jadval yaxlitligi
# ----------------------------------------------------------------------------

def test_iqlim_table_covers_exactly_the_crops():
    assert set(im.EKIN_IQLIM) == set(et.EKINLAR)


@pytest.mark.parametrize("nom", list(im.EKIN_IQLIM))
def test_ecocrop_trapezoids_are_valid_and_months_valid(nom):
    k = im.EKIN_IQLIM[nom]
    assert k["tmin"] < k["topmn"] <= k["topmx"] < k["tmax"]
    assert k["rmin"] < k["ropmn"] <= k["ropmx"] < k["rmax"]
    assert k["gmin"] > 0
    for key in ("harorat_oylar", "yogin_oylar"):
        assert k[key] and all(1 <= m <= 12 for m in k[key]) and len(set(k[key])) == len(k[key])


def test_ecocrop_spot_values_unchanged():
    # FAO EcoCrop (Recocrop ecocrop.rds) dan olingan qiymatlar - tasodifan o'zgarmasin
    c = im.EKIN_IQLIM["G'o'za (paxta)"]
    assert (c["tmin"], c["topmn"], c["topmx"], c["tmax"]) == (15, 22, 36, 42)
    assert (c["rmin"], c["ropmn"], c["ropmx"], c["rmax"]) == (450, 750, 1200, 1500) and c["gmin"] == 150
    w = im.EKIN_IQLIM["Kuzgi bug'doy"]
    assert (w["tmin"], w["topmn"], w["topmx"], w["tmax"]) == (5, 15, 23, 27)
    assert (w["rmin"], w["ropmn"], w["ropmx"], w["rmax"]) == (300, 750, 900, 1600)
    s = im.EKIN_IQLIM["Kungaboqar"]
    assert (s["tmin"], s["topmn"], s["topmx"], s["tmax"]) == (5, 17, 34, 45)


# ----------------------------------------------------------------------------
# profil_yasash: ma'lumot yetishmasa to'qimaydi
# ----------------------------------------------------------------------------

def test_profil_yasash_ok_and_to_dict():
    p = prof(t=[float(i) for i in range(12)], p=[10.0] * 12, ffd=210.0)
    d = p.to_dict()
    assert d["yillik_t_c"] == 5.5 and d["yillik_yogin_mm"] == 120.0 and d["sovuqsiz_kun"] == 210.0
    assert d["yer_turi_nomi"] == "sug'oriladigan yer" and d["davr"] == "1991-2020"


@pytest.mark.parametrize("bad", [
    None, {"available": False}, normals(available=False), normals(monthly=False),
    {"available": True, "monthly": {"t": [1.0] * 11, "p": [1.0] * 12}},          # 11 oy
    {"available": True, "monthly": {"t": [1.0] * 12, "p": [1.0] * 11 + [None]}},  # None oy
    {"available": True, "monthly": {"t": None, "p": [1.0] * 12}},
    {"available": True, "monthly": None},
])
def test_profil_yasash_incomplete_data_raises(bad):
    with pytest.raises(im.IqlimYetarliEmas):
        im.profil_yasash(bad, "sugoriladigan")


def test_profil_yasash_bad_yer_turi():
    with pytest.raises(ValueError):
        im.profil_yasash(normals(), "boshqa")


def test_missing_frost_free_gives_warning_and_no_frost_term():
    p = im.profil_yasash(normals(ffd=None), "sugoriladigan")
    assert p.sovuqsiz_kun is None and p.ogohlantirishlar
    m = im.iqlim_mulari(p, "G'o'za (paxta)")
    assert m["sovuqsiz"] is None


# ----------------------------------------------------------------------------
# a'zolik funksiyalari: qo'lda hisoblangan qiymatlar
# ----------------------------------------------------------------------------

def test_wheat_temperature_uses_growth_months_not_winter():
    # oktabr, noyabr, mart-iyun = 20; dekabr-fevral = -10 (qishki tinim hisobga olinmaydi)
    t = [-10, -10, 20, 20, 20, 20, 30, 30, 30, 20, 20, -10]
    p = prof(t=[float(v) for v in t])
    m = im.iqlim_mulari(p, "Kuzgi bug'doy")
    assert m["t_mavsum"] == 20.0 and m["harorat"] == 1.0       # 20 in [15, 23]


def test_cotton_temperature_trapezoid_and_season():
    # apr-sen = 18.5 -> (18.5-15)/(22-15) = 0.5
    t = [0, 0, 0, 18.5, 18.5, 18.5, 18.5, 18.5, 18.5, 0, 0, 0]
    m = im.iqlim_mulari(prof(t=[float(v) for v in t]), "G'o'za (paxta)")
    assert m["t_mavsum"] == 18.5 and m["harorat"] == pytest.approx(0.5)
    # 15 va undan past -> 0 (qat'iy)
    t0 = [15.0 if 3 <= i <= 8 else 0 for i in range(12)]
    assert im.iqlim_mulari(prof(t=t0), "G'o'za (paxta)")["harorat"] == 0.0
    # yuqori chekka: 39 -> (42-39)/(42-36) = 0.5
    t1 = [39.0 if 3 <= i <= 8 else 0 for i in range(12)]
    assert im.iqlim_mulari(prof(t=t1), "G'o'za (paxta)")["harorat"] == pytest.approx(0.5)


def test_irrigated_water_is_one_regardless_of_rain_rainfed_uses_trapezoid():
    p_dry = [0.0] * 12
    assert im.iqlim_mulari(prof(p=p_dry, yt="sugoriladigan"), "G'o'za (paxta)")["suv"] == 1.0
    # lalmi: apr-sen jami 600 mm -> (600-450)/(750-450) = 0.5
    p600 = [0, 0, 0, 100, 100, 100, 100, 100, 100, 0, 0, 0]
    m = im.iqlim_mulari(prof(p=[float(v) for v in p600], yt="lalmi"), "G'o'za (paxta)")
    assert m["p_mavsum"] == 600.0 and m["suv"] == pytest.approx(0.5)
    # lalmi, quruq -> 0
    assert im.iqlim_mulari(prof(p=p_dry, yt="lalmi"), "G'o'za (paxta)")["suv"] == 0.0
    # lalmi, ortiqcha yog'in: apr-sen 1350 mm (ROPMX 1200 va RMAX 1500 o'rtasi) -> 0.5; 1800 mm (> RMAX) -> 0
    assert im.iqlim_mulari(prof(p=[225.0] * 12, yt="lalmi"), "G'o'za (paxta)")["suv"] == pytest.approx(0.5)
    assert im.iqlim_mulari(prof(p=[300.0] * 12, yt="lalmi"), "G'o'za (paxta)")["suv"] == 0.0


def test_wheat_water_counts_oct_to_june():
    p = [10, 10, 10, 10, 10, 0, 0, 0, 0, 10, 10, 10]           # okt..iyun = 9 oy x 10 = 90 emas: iyul-sen 0
    p = [float(v) for v in p]
    m = im.iqlim_mulari(prof(p=p, yt="lalmi"), "Kuzgi bug'doy")
    assert m["p_mavsum"] == pytest.approx(sum(p[9:] + p[:6]))  # okt-dek + yan-iyun


def test_frost_free_term_only_for_sensitive_crops_and_half_gmin_cutoff():
    # paxta GMIN = 150: ffd=112.5 -> (112.5-75)/75 = 0.5; ffd=75 -> 0; ffd>=150 -> 1
    assert im.iqlim_mulari(prof(ffd=112.5), "G'o'za (paxta)")["sovuqsiz"] == pytest.approx(0.5)
    assert im.iqlim_mulari(prof(ffd=75.0), "G'o'za (paxta)")["sovuqsiz"] == 0.0
    assert im.iqlim_mulari(prof(ffd=150.0), "G'o'za (paxta)")["sovuqsiz"] == 1.0
    for nom in ("Kuzgi bug'doy", "Kungaboqar", "Sabzi"):   # sovuqqa chidamli
        assert im.iqlim_mulari(prof(ffd=10.0), nom)["sovuqsiz"] is None


def test_potato_is_frost_sensitive():
    # kartoshka GMIN = 90: ffd=67.5 -> (67.5-45)/45 = 0.5; ffd<=45 -> 0 (rad etiladi)
    assert im.EKIN_IQLIM["Kartoshka"]["sovuq_sezgir"] is True
    assert im.iqlim_mulari(prof(ffd=67.5), "Kartoshka")["sovuqsiz"] == pytest.approx(0.5)
    assert im.iqlim_mulari(prof(ffd=45.0), "Kartoshka")["sovuqsiz"] == 0.0
    assert im.iqlim_mulari(prof(ffd=200.0), "Kartoshka")["sovuqsiz"] == 1.0


def _normals_ffd(mean=None, p10=None):
    n = normals(ffd=mean)
    n["metrics"] = {"frost_free_days": mean, "frost_free_days_p10": p10}
    return n


def test_frost_free_uses_p10_not_mean_when_available():
    p = im.profil_yasash(_normals_ffd(mean=200.0, p10=112.5), "sugoriladigan")
    assert p.sovuqsiz_kun == 112.5 and p.sovuqsiz_manba == "p10" and p.sovuqsiz_ortacha == 200.0
    assert not p.ogohlantirishlar
    # paxta: P10=112.5 -> 0.5 (o'rtacha 200 bo'lganda 1.0 bo'lardi)
    assert im.iqlim_mulari(p, "G'o'za (paxta)")["sovuqsiz"] == pytest.approx(0.5)
    d = p.to_dict()
    assert d["sovuqsiz_kun"] == 112.5 and d["sovuqsiz_manba"] == "p10" and d["sovuqsiz_ortacha_kun"] == 200.0


def test_frost_free_falls_back_to_mean_with_warning_when_p10_missing():
    p = im.profil_yasash(_normals_ffd(mean=200.0, p10=None), "sugoriladigan")
    assert p.sovuqsiz_kun == 200.0 and p.sovuqsiz_manba == "ortacha"
    assert any("P10" in w for w in p.ogohlantirishlar)


def test_frost_free_p10_without_mean_still_works_and_nothing_gives_none():
    p = im.profil_yasash(_normals_ffd(mean=None, p10=90.0), "sugoriladigan")
    assert p.sovuqsiz_kun == 90.0 and p.sovuqsiz_manba == "p10" and p.sovuqsiz_ortacha is None
    p = im.profil_yasash(_normals_ffd(mean=None, p10=None), "sugoriladigan")
    assert p.sovuqsiz_kun is None and p.sovuqsiz_manba is None and p.ogohlantirishlar


def test_unknown_crop_raises():
    with pytest.raises(KeyError):
        im.iqlim_mulari(prof(), "Noma'lum ekin")


# ----------------------------------------------------------------------------
# ekin_tavsiya: iqlim bilan S_final (mustaqil qo'lda hisob)
# ----------------------------------------------------------------------------

def _cos(mu, w):
    num = sum(a * b for a, b in zip(w, mu))
    den = math.sqrt(sum(a * b * b for a, b in zip(w, mu))) * math.sqrt(sum(w))
    return min(1.0, num / den)


def _result(iqlim, nom="G'o'za (paxta)", layer=DEMO_LAYER):
    r = et.tavsiya_qatlam(layer, "0-5 cm", iqlim=iqlim)
    return next(x for x in r["natijalar"] if x.ekin == nom)


def test_s_final_with_climate_matches_independent_calculation():
    t = [0, 0, 0, 18.5, 18.5, 18.5, 18.5, 18.5, 18.5, 0, 0, 0]          # paxta: mu_harorat = 0.5
    p = [float(v) for v in [0, 0, 0, 100, 100, 100, 100, 100, 100, 0, 0, 0]]  # lalmi: mu_suv = 0.5
    iq = prof(t=[float(v) for v in t], p=p, ffd=112.5, yt="lalmi")      # mu_sovuqsiz = 0.5
    r = _result(iq)
    mu = [r.mu_ph, r.mu_gumus, r.mu_tekstura, 0.5, 0.5, 0.5]
    raw = [0.18, 0.15, 0.15, 0.20, 0.08, 0.12]   # EC berilmagan: "ec" vazni tushiriladi
    w = [x / sum(raw) for x in raw]
    expected = _cos(mu, w) * (min(mu) ** et.GAMMA)
    assert r.s_final == pytest.approx(expected, abs=1e-12)
    assert r.mu_harorat == pytest.approx(0.5) and r.mu_suv == pytest.approx(0.5) and r.mu_sovuqsiz == pytest.approx(0.5)
    assert r.iqlim_ishlatildi is True


def test_non_frost_sensitive_crop_drops_frost_weight_and_renormalizes():
    iq = prof(t=[24.0] * 12, p=[10.0] * 12, ffd=200.0, yt="lalmi")
    r = _result(iq, nom="Kungaboqar")
    assert r.mu_sovuqsiz is None
    mu = [r.mu_ph, r.mu_gumus, r.mu_tekstura, r.mu_harorat, r.mu_suv]
    assert min(mu) < 1.0                                   # tautologiya emas
    raw = [0.18, 0.15, 0.15, 0.20, 0.12]   # EC berilmagan, sovuqsiz tushirilgan
    w = [x / sum(raw) for x in raw]
    assert r.s_final == pytest.approx(_cos(mu, w) * (min(mu) ** et.GAMMA), abs=1e-12)


def test_irrigated_never_worse_than_rainfed_same_climate():
    t, p = [20.0] * 12, [30.0] * 12
    for nom in et.EKINLAR:
        a = _result(prof(t=t, p=p, yt="sugoriladigan"), nom=nom, layer=DEMO_LAYER).s_final
        b = _result(prof(t=t, p=p, yt="lalmi"), nom=nom, layer=DEMO_LAYER).s_final
        assert a >= b - 1e-12, nom


def test_temperature_zero_rejects_crop_with_reason():
    t = [10.0] * 12                         # paxta mavsumi 10 degC < TMIN 15 -> mu_harorat 0
    r = _result(prof(t=t))
    assert r.k_hard == 0 and r.s_final == 0.0 and r.status == "rejected"
    assert "harorat" in r.izoh.lower() and "10.0" in r.izoh


def test_frost_free_zero_rejects_sensitive_crop():
    r = _result(prof(t=[22.0] * 12, ffd=60.0))                         # < 0.5*150
    assert r.k_hard == 0 and r.status == "rejected" and "sovuqsiz" in r.izoh.lower()


def test_rainfed_water_limiting_factor_named_in_note():
    r = _result(prof(t=[22.0] * 12, p=[0.0] * 12, yt="lalmi"))
    assert r.s_final == 0.0 and "suv" in r.izoh.lower()               # Libix: mu_suv = 0 -> S = 0


def test_soil_only_path_unchanged_and_flags_off():
    r = et.tavsiya_qatlam(DEMO_LAYER, "0-5 cm")["natijalar"]
    assert all(x.iqlim_ishlatildi is False and x.mu_harorat is None for x in r)
    d = r[0].to_dict()
    assert d["iqlim_ishlatildi"] is False and d["mu_suv"] is None
    # tuproq-only formula: vaznlar 0.30/0.25/0.25 (EC siz, qayta normallangan)
    x = next(v for v in r if v.ekin == "G'o'za (paxta)")
    mu = [x.mu_ph, x.mu_gumus, x.mu_tekstura]
    assert x.s_final == pytest.approx(_cos(mu, [0.30, 0.25, 0.25]) * (min(mu) ** 0.3), abs=1e-12)


def test_iqlim_weights_sum_and_ratio():
    assert sum(et.IQLIM_VAZNLAR.values()) == pytest.approx(1.0)
    soil = (et.IQLIM_VAZNLAR["ph"] + et.IQLIM_VAZNLAR["gumus"] + et.IQLIM_VAZNLAR["tekstura"]
            + et.IQLIM_VAZNLAR["ec"])
    assert soil == pytest.approx(0.54)
    assert et.IQLIM_VAZNLAR["ph"] / et.IQLIM_VAZNLAR["gumus"] == pytest.approx(0.162 / 0.135)


def test_tavsiya_ber_passes_iqlim_to_all_crops():
    r = et.tavsiya_ber({"0-5 cm": DEMO_LAYER, "5-15 cm": DEMO_LAYER, "15-30 cm": DEMO_LAYER}, iqlim=prof())
    assert all(x.iqlim_ishlatildi for x in r["natijalar"]) and len(r["natijalar"]) == 10


# ----------------------------------------------------------------------------
# Kuzatilgan mavsum yili (profil_kuzatuv) va yetishmagan oylar
# ----------------------------------------------------------------------------

def agro(t=None, p=None, ffd=215.0, ongoing=True, missing=None):
    return {"available": True, "window": {"start": "2025-10", "end": "2026-09"},
            "monthly": {"t": t if t is not None else [20.0] * 12, "p": p if p is not None else [50.0] * 12,
                        "e": [None] * 12, "h": [None] * 12},
            "missing_months": missing or [], "frost_free_days": ffd, "frost_free_ongoing": ongoing}


def test_profil_kuzatuv_basic_fields_and_dict():
    p = im.profil_kuzatuv(agro(), "lalmi")
    assert p.rejim == "kuzatuv" and p.davr == "2025-10 - 2026-09" and p.yer_turi == "lalmi"
    assert p.sovuqsiz_kun == 215.0 and p.sovuqsiz_manba == "kuzatuv_davom" and p.sovuqsiz_ortacha is None
    assert p.yetishmaydigan_oylar() == [] and not p.ogohlantirishlar
    d = p.to_dict()
    assert d["rejim"] == "kuzatuv" and d["oylar_toliq"] is True and d["yillik_t_c"] == 20.0
    assert d["yillik_yogin_mm"] == 600.0 and d["yetishmaydigan_oylar"] == []
    assert im.profil_kuzatuv(agro(ongoing=False), "lalmi").sovuqsiz_manba == "kuzatuv"


def test_profil_kuzatuv_missing_months_kept_as_none_with_warning():
    t = [20.0] * 12
    p = [50.0] * 12
    t[9] = t[10] = t[11] = None
    p[9] = p[10] = p[11] = None
    prof_ = im.profil_kuzatuv(agro(t=t, p=p, missing=["2025-10", "2025-11", "2025-12"]), "sugoriladigan")
    assert prof_.oy_t[9:] == [None, None, None] and prof_.yetishmaydigan_oylar() == [10, 11, 12]
    assert any("2025-10" in w for w in prof_.ogohlantirishlar)
    d = prof_.to_dict()
    assert d["oylar_toliq"] is False and d["yillik_t_c"] is None and d["yillik_yogin_mm"] is None


def test_crop_with_missing_season_month_has_no_climate_but_others_do():
    t = [20.0] * 12
    t[9] = None                                                  # oktyabr yo'q
    prof_ = im.profil_kuzatuv(agro(t=t), "sugoriladigan")
    assert im.iqlim_mulari(prof_, "Kuzgi bug'doy") is None       # bug'doy mavsumi oktyabrni o'z ichiga oladi
    assert im.iqlim_mulari(prof_, "G'o'za (paxta)") is not None  # paxta aprel-sentyabr


def test_rainfed_needs_rain_months_irrigated_does_not():
    p = [50.0] * 12
    p[0] = None                                                  # yanvar yog'ini yo'q (bug'doy yog'in oylariga kiradi)
    irr = im.profil_kuzatuv(agro(p=p), "sugoriladigan")
    m = im.iqlim_mulari(irr, "Kuzgi bug'doy")
    assert m is not None and m["p_mavsum"] is None and m["suv"] == 1.0
    rain = im.profil_kuzatuv(agro(p=p), "lalmi")
    assert im.iqlim_mulari(rain, "Kuzgi bug'doy") is None
    assert im.iqlim_mulari(rain, "G'o'za (paxta)") is not None   # yanvar paxta mavsumida emas


def test_profil_kuzatuv_errors_and_no_invention():
    with pytest.raises(im.IqlimYetarliEmas):
        im.profil_kuzatuv(None, "lalmi")
    with pytest.raises(im.IqlimYetarliEmas):
        im.profil_kuzatuv({"available": False}, "lalmi")
    with pytest.raises(im.IqlimYetarliEmas):
        im.profil_kuzatuv({"available": True, "monthly": None}, "lalmi")
    with pytest.raises(im.IqlimYetarliEmas):
        im.profil_kuzatuv(agro(t=[None] * 12), "lalmi")
    with pytest.raises(im.IqlimYetarliEmas):
        im.profil_kuzatuv(agro(p=[20.0] * 11), "lalmi")          # 12 emas
    with pytest.raises(ValueError):
        im.profil_kuzatuv(agro(), "boshqa")
    p = im.profil_kuzatuv(agro(ffd=None), "lalmi")               # sovuqsiz davr yo'q: omil tashlanadi, ogohlantirish bor
    assert p.sovuqsiz_kun is None and p.sovuqsiz_manba is None and p.ogohlantirishlar


def test_crop_without_climate_is_scored_soil_only_with_note():
    t = [20.0] * 12
    t[9] = None
    prof_ = im.profil_kuzatuv(agro(t=t), "sugoriladigan")
    layers = {"0-5 cm": DEMO_LAYER, "5-15 cm": DEMO_LAYER, "15-30 cm": DEMO_LAYER}
    soil = et.tavsiya_ber(layers)
    with_iq = et.tavsiya_ber(layers, iqlim=prof_)
    a = {r.ekin: r for r in soil["natijalar"]}
    b = {r.ekin: r for r in with_iq["natijalar"]}
    w = "Kuzgi bug'doy"
    assert b[w].iqlim_ishlatildi is False and b[w].mu_harorat is None
    assert b[w].s_final == pytest.approx(a[w].s_final)              # tuproq bo'yicha aynan bir xil ball
    assert "to'liq emas" in b[w].izoh
    assert b["G'o'za (paxta)"].iqlim_ishlatildi is True
