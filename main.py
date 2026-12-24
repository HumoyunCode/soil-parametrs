"""
Tuproq Parametrlari GIS Veb-Ilovasi (FastAPI Server)
PhD Ilmiy Tadqiqot Loyihasi: O'zbekiston hududlari bo'yicha SoilGrids qatlamlari
"""

import io
import csv
import json
import os
import math
import logging
from typing import List, Optional, Tuple

from fastapi import Body, FastAPI, Query, HTTPException
from fastapi.responses import HTMLResponse, FileResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import soil_service
import weather_service
import iqlim_model
import ekin_tavsiya
import gibrid_tavsiya
import gibrid_v2_tavsiya
import laboratoriya
import yer_qoplami
from i18n_server import tr, norm_lang, crop_name

# Loglar (masalan ISRIC so'rovi davomiyligi) konsolda ko'rinishi uchun
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
# Root logger'da boshqa handler oldindan bo'lsa ham (basicConfig e'tiborsiz qoladi) ISRIC loglari INFO bo'lib chiqsin
logging.getLogger("soilgrids").setLevel(logging.INFO)

app = FastAPI(
    title="O'zbekiston Tuproq Qatlamlari Tahlili (SoilGrids GIS)",
    description="Tuproq xususiyatlarini (pH, gumus, loy, qum, azot, CEC, zichlik) koordinatalar bo'yicha tahlil qilish tizimi",
    version="1.0.0"
)

# CORS sozlamalari: "*" bilan allow_credentials=True olib tashlangan
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_cache_control_header(request, call_next):
    """Statik fayllar brauzerda eskirib qolmasligi uchun no-cache sarlavhasini qo'shadi."""
    response = await call_next(request)
    if request.url.path.startswith("/static/") or request.url.path in ("/", "/dala"):
        response.headers["Cache-Control"] = "no-cache, must-revalidate"
    return response


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")

# Statik fayllarni ulash
if os.path.exists(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def _load_uzbekistan_polygon():
    """O'zbekiston chegarasi GeoJSON poligon koordinatalarini yuklaydi."""
    file_path = os.path.join(STATIC_DIR, "data", "uzbekistan.geojson")
    if not os.path.exists(file_path):
        raise RuntimeError(f"O'zbekiston GeoJSON chegaralar fayli topilmadi: {file_path}")
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        geom = data.get("geometry", {})
        coords = geom.get("coordinates", [])
        geom_type = geom.get("type", "Polygon")
        if not coords:
            raise RuntimeError("O'zbekiston GeoJSON faylida poligon koordinatalari bo'sh")
        return coords, geom_type
    except Exception as e:
        if isinstance(e, RuntimeError):
            raise
        raise RuntimeError(f"O'zbekiston GeoJSON faylini o'qishda xatolik: {e}")


UZBEKISTAN_COORDINATES, UZBEKISTAN_GEOM_TYPE = _load_uzbekistan_polygon()


def _point_in_ring(x: float, y: float, ring: list) -> bool:
    """Ray-casting algoritmi orqali nuqtaning halqa ichida ekanligini tekshiradi."""
    inside = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            x_int = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < x_int:
                inside = not inside
    return inside


def _dist_to_segment_km(plat: float, plon: float, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Nuqtadan to'g'ri chiziq kesmasigacha bo'lgan masofani (km) hisoblaydi."""
    cos_lat = math.cos(math.radians((lat1 + lat2 + plat) / 3.0))
    x = (plon - lon1) * 111.32 * cos_lat
    y = (plat - lat1) * 110.57
    dx = (lon2 - lon1) * 111.32 * cos_lat
    dy = (lat2 - lat1) * 110.57
    seg_len_sq = dx * dx + dy * dy
    if seg_len_sq == 0:
        return math.hypot(x, y)
    t = max(0.0, min(1.0, (x * dx + y * dy) / seg_len_sq))
    return math.hypot(x - t * dx, y - t * dy)


def is_inside_uzbekistan(lon: float, lat: float) -> bool:
    """
    Ray-casting va chegara yaqinligi (3 km bufer) orqali (lon, lat) nuqtasi
    O'zbekiston GeoJSON chegarasi ichida ekanligini aniqlaydi.
    """
    # 1. To'g'ridan-to'g'ri poligon ichida ekanligini tekshirish
    if UZBEKISTAN_GEOM_TYPE == "MultiPolygon":
        for poly in UZBEKISTAN_COORDINATES:
            if _point_in_ring(lon, lat, poly[0]):
                in_hole = False
                for hole in poly[1:]:
                    if _point_in_ring(lon, lat, hole):
                        in_hole = True
                        break
                if not in_hole:
                    return True
    else:
        if _point_in_ring(lon, lat, UZBEKISTAN_COORDINATES[0]):
            in_hole = False
            for hole in UZBEKISTAN_COORDINATES[1:]:
                if _point_in_ring(lon, lat, hole):
                    in_hole = True
                    break
            if not in_hole:
                return True

    # 2. Chegara chizig'idan 3 km masofagacha bo'lgan nuqtalarni ham qabul qilish
    min_dist = float("inf")
    rings = []
    if UZBEKISTAN_GEOM_TYPE == "MultiPolygon":
        for poly in UZBEKISTAN_COORDINATES:
            rings.append(poly[0])
    else:
        rings.append(UZBEKISTAN_COORDINATES[0])

    for ring in rings:
        n = len(ring)
        for i in range(n):
            p1 = ring[i]
            p2 = ring[(i + 1) % n]
            d = _dist_to_segment_km(lat, lon, p1[1], p1[0], p2[1], p2[0])
            if d < min_dist:
                min_dist = d
                if min_dist <= 3.0:
                    return True

    return min_dist <= 3.0


_SOILGRIDS_ERROR_MAP = {
    "rate_limit": (429, "ISRIC so'rovlar limitiga yetildi. Bir daqiqadan keyin qayta urinib ko'ring."),
    "timeout": (503, "ISRIC SoilGrids serveri bilan bog'lanishda kechikish bor. Iltimos, 1-2 daqiqadan keyin qayta urinib ko'ring."),
    "server_error": (503, "ISRIC SoilGrids serveri vaqtincha ishlamayapti. 1-2 daqiqadan keyin qayta urinib ko'ring."),
    "bad_response": (503, "ISRIC SoilGrids kutilmagan javob qaytardi. Birozdan keyin qayta urinib ko'ring."),
}


def _soilgrids_http_error(e: "soil_service.SoilGridsUnavailable", lang: str = "uz") -> HTTPException:
    """SoilGridsUnavailable turini (kind) mos HTTP status va xabarga (uz|en) aylantiradi."""
    kind = e.kind if e.kind in _SOILGRIDS_ERROR_MAP else "bad_response"
    status, detail = _SOILGRIDS_ERROR_MAP[kind]
    if norm_lang(lang) != "uz":
        detail = tr("sg_" + kind, lang)
    return HTTPException(status_code=status, detail=detail)


@app.get("/portal", response_class=HTMLResponse)
async def portal():
    """Eski portal: modellarni taqqoslash uchun qoladi (T32)."""
    html_path = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(html_path):
        with open(html_path, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    return HTMLResponse("<h1>SoilGrids tizimi yuklanmoqda...</h1>")


@app.get("/api/soil")
def get_soil_data(
    lat: float = Query(..., ge=37.0, le=46.0, description="Kenglik (Latitude), masalan 41.3"),
    lon: float = Query(..., ge=55.0, le=74.0, description="Uzunlik (Longitude), masalan 69.2"),
    lang: str = Query("uz", description="Til: uz | en")
):
    """Berilgan koordinatalar bo'yicha tuproq qatlamlari ma'lumotlarini qaytaradi."""
    if not is_inside_uzbekistan(lon, lat):
        raise HTTPException(
            status_code=422,
            detail="Koordinatalar O'zbekiston hududidan tashqarida"
        )
    try:
        profile = soil_service.get_cached_soil_profile(lat=lat, lon=lon)
        if norm_lang(lang) != "uz" and isinstance(profile.get("layers"), dict):
            # Kesh tilga bog'liq emas: nusxada assessment qayta hisoblanadi (tarmoq so'rovi yo'q)
            sal = profile.get("salinity")
            profile = {**profile, "assessment": soil_service.interpret_soil_parameters(
                profile["layers"], ec=soil_service.ec_from_salinity(sal), salinity=sal,
                lang=norm_lang(lang))}
        return {
            "status": "success",
            "lat": lat,
            "lon": lon,
            "data": profile
        }
    except soil_service.NoSoilDataError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except soil_service.SoilGridsUnavailable as e:
        raise _soilgrids_http_error(e)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Xatolik yuz berdi: {str(e)}")


@app.get("/api/weather")
def get_weather_data(
    lat: float = Query(..., ge=37.0, le=46.0, description="Kenglik (Latitude)"),
    lon: float = Query(..., ge=55.0, le=74.0, description="Uzunlik (Longitude)")
):
    """
    Tanlangan nuqta uchun ob-havo (ERA5-Land): joriy yil (recent) va 1991-2020 me'yori (normals).
    Yuklab bo'lmasa ham 200 qaytadi: tegishli bo'limda available=false va "Ob-havo ma'lumotlari yuklanmadi" xabari bo'ladi,
    tuproq ma'lumotiga (/api/soil) ta'sir qilmaydi.
    """
    if not is_inside_uzbekistan(lon, lat):
        raise HTTPException(
            status_code=422,
            detail="Koordinatalar O'zbekiston hududidan tashqarida"
        )
    try:
        weather = weather_service.get_weather(lat=lat, lon=lon)
    except Exception as e:
        logging.getLogger("weather").exception("Ob-havo xizmatida kutilmagan xatolik")
        raise HTTPException(status_code=500, detail=f"Xatolik yuz berdi: {str(e)}")
    return {"status": "success", "lat": lat, "lon": lon, "weather": weather}


# O'zbekcha matnlar i18n_server.T["uz"] da (eski nomlar moslik uchun saqlangan)
IQLIM_ANNUAL_NOTE = tr("note_annual", "uz")
IQLIM_OBSERVED_NOTE = tr("note_observed", "uz")
IQLIM_FORECAST_NOTE = tr("note_forecast", "uz")
IQLIM_NO_CROP_NOTE = tr("note_no_crop", "uz")
IQLIM_SOILONLY_NOTE = tr("note_soilonly", "uz")


def _oylar_matni(oylar: list) -> str:
    return f"{oylar[0]} - {oylar[-1]}" if len(oylar) > 1 else (oylar[0] if oylar else "")


def _prognoz_manbai(agro: dict, lang: str = "uz") -> str:
    obs, fc = agro.get("observed_months") or [], agro.get("forecast_months") or []
    parts = []
    if obs:
        parts.append(tr("src_observed", lang, oylar=_oylar_matni(obs)))
    if fc:
        parts.append(tr("src_forecast", lang, oylar=_oylar_matni(fc)))
    return " + ".join(parts) if parts else tr("src_none", lang)


def _tuzat_sho_rlanish(sal, lang: str):
    """Javobdagi salinity blokining matn maydonlarini (message, izoh) tilga o'tkazadi; uz da o'zgarmaydi."""
    if not isinstance(sal, dict) or norm_lang(lang) == "uz":
        return sal
    out = dict(sal)
    if "message" in out:
        out["message"] = tr("sal_none", lang)
    if out.get("izoh"):
        out["izoh"] = tr("sal_nearest", lang, km=float(out.get("masofa_km") or 0.0))
    return out


@app.get("/api/recommend")
def get_recommendation(
    lat: float = Query(..., ge=37.0, le=46.0, description="Kenglik (Latitude)"),
    lon: float = Query(..., ge=55.0, le=74.0, description="Uzunlik (Longitude)"),
    yer_turi: str = Query("sugoriladigan", pattern="^(sugoriladigan|lalmi)$",
                          description="Yer turi: sugoriladigan yoki lalmi"),
    davr: str = Query("kuzatuv", pattern="^(kuzatuv|prognoz|meyor)$",
                      description="Iqlim manbai: kuzatuv (mavsum yili, kuzatilgan ob-havo), prognoz (joriy mavsum: "
                                  "kuzatuv + C3S mavsumiy prognozi) yoki meyor (1991-2020)"),
    lang: str = Query("uz", description="Matnlar tili: uz yoki en (boshqasi -> uz)"),
    model: str = Query("kosinus", pattern="^(kosinus|gibrid|gibrid_v2)$",
                       description="Model: kosinus (eski, standart) gibrid (v1, docs/MODEL_v1.md) yoki gibrid_v2 (docs/MODEL.md)"),
):
    """
    Tuproq + iqlim asosida ekinlar moslik indeksi. davr=kuzatuv (standart): mavsum yili (oldingi yil oktyabr -
    joriy yil sentyabr) KUZATILGAN ob-havosi; davr=prognoz: joriy (yangi) mavsum yili, kuzatilgan oylar + C3S
    prognozi (6 oy); davr=meyor: 1991-2020 ko'p yillik yillik me'yor.
    sug'oriladigan yerda suv taqchilligi minimal (suv omili 1), lalmi yerda yog'in bo'yicha baholanadi.
    Ob-havo yuklanmasa: tavsiya faqat tuproq bo'yicha hisoblanadi va aniq xabar beriladi (taxminiy iqlim qiymati qo'shilmaydi).
    """
    lang = norm_lang(lang)
    if not is_inside_uzbekistan(lon, lat):
        raise HTTPException(status_code=422, detail=tr("err_outside", lang))
    try:
        profile = soil_service.get_cached_soil_profile(lat=lat, lon=lon)
    except soil_service.NoSoilDataError as e:
        raise HTTPException(status_code=404, detail=str(e) if lang == "uz" else tr("err_no_soil", lang))
    except soil_service.SoilGridsUnavailable as e:
        raise _soilgrids_http_error(e, lang)
    except Exception as e:
        raise HTTPException(status_code=500, detail=tr("err_generic", lang, err=str(e)))

    iqlim = None
    agro = None
    iqlim_message = tr("note_soilonly", lang)
    iqlim_detail = None
    try:
        if davr == "meyor":
            weather = weather_service.get_weather(lat=lat, lon=lon)
            iqlim = iqlim_model.profil_yasash(weather.get("normals"), yer_turi, lang)
            iqlim_message = tr("note_annual", lang)
        elif davr == "prognoz":
            agro = weather_service.get_agro_year_forecast(lat, lon)
            iqlim = iqlim_model.profil_kuzatuv(agro, yer_turi, lang)
            iqlim_message = tr("note_forecast", lang, davr=iqlim.davr, manba=_prognoz_manbai(agro, lang))
        else:
            agro = weather_service.get_agro_year(weather_service._cell(lat, lon))
            iqlim = iqlim_model.profil_kuzatuv(agro, yer_turi, lang)
            iqlim_message = tr("note_observed", lang, davr=iqlim.davr)
    except weather_service.WeatherUnavailable as e:
        iqlim_detail = e.message if lang == "uz" else tr("wx_no_data" if e.kind == "no_data" else "wx_bad", lang)
    except iqlim_model.IqlimYetarliEmas as e:
        iqlim_detail = str(e) if lang == "uz" else tr("wx_no_data", lang)
    except Exception as e:  # noqa: BLE001
        logging.getLogger("weather").exception("Tavsiya uchun ob-havo olinmadi")
        iqlim_detail = str(e) if lang == "uz" else tr("wx_generic", lang)

    if model in ("gibrid", "gibrid_v2"):
        hisobla = gibrid_tavsiya.gibrid_tavsiya if model == "gibrid" else gibrid_v2_tavsiya.gibrid_v2_tavsiya
        try:
            p = ekin_tavsiya.profil_tayyorla(profile["layers"], 0, 30, lang=lang)
            gib = hisobla(profile["layers"], profile.get("salinity"), iqlim, yer_turi, lang)
        except ValueError as e:
            raise HTTPException(status_code=422, detail=tr("err_calc", lang, err=str(e)) if lang == "uz"
                                else tr("err_calc", lang, err="invalid or incomplete soil data"))
        return {
            "status": "success",
            "lat": lat,
            "lon": lon,
            "yer_turi": yer_turi,
            "davr": davr,
            "model": model,
            "iqlim": {
                "used": iqlim is not None,
                "message": iqlim_message,
                "detail": iqlim_detail,
                "info": iqlim.to_dict(lang) if iqlim else None,
            },
            "profile": p.to_dict(lang),
            "salinity": _tuzat_sho_rlanish(profile.get("salinity"), lang),
            "gibrid": gib,
            "warnings": gib.get("ogohlantirishlar", []),
        }

    try:
        res = ekin_tavsiya.tavsiya_ber(profile["layers"], iqlim=iqlim,
                                        ec=soil_service.ec_from_salinity(profile.get("salinity")),
                                        esp=soil_service.esp_from_salinity(profile.get("salinity")),
                                        lang=lang)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=tr("err_calc", lang, err=str(e)) if lang == "uz"
                            else tr("err_calc", lang, err="invalid or incomplete soil data"))

    # Ob-havo bor, lekin birorta ham ekin iqlim bilan baholanmadi (masalan oktyabr prognozi okt-mar, ekin mavsumlari
    # esa apr-sen): natija aslida faqat tuproq bo'yicha - shunday qayta hisoblanadi va shunday ko'rsatiladi
    # (aks holda "tuproq + iqlim" belgisi va iqlim vaznlari chalg'itadi).
    if iqlim is not None and not any(c.get("iqlim_ishlatildi") for c in res["natijalar_list"]):
        if agro is not None and davr == "prognoz":
            oylar = _oylar_matni(sorted((agro.get("observed_months") or []) + (agro.get("forecast_months") or [])))
        else:
            oylar = iqlim.davr
        iqlim_detail = tr("detail_missing", lang, oylar=", ".join(str(m) for m in iqlim.yetishmaydigan_oylar()))
        iqlim_message = tr("note_no_crop", lang, oylar=oylar)
        iqlim = None
        res = ekin_tavsiya.tavsiya_ber(profile["layers"], iqlim=None,
                                       ec=soil_service.ec_from_salinity(profile.get("salinity")),
                                        esp=soil_service.esp_from_salinity(profile.get("salinity")), lang=lang)

    warnings = list(res["profil"].ogohlantirishlar) + (iqlim.ogohlantirishlar if iqlim else [])
    if iqlim is not None:
        soil_only = [c.get("ekin_nom", c["ekin"]) for c in res["natijalar_list"] if not c.get("iqlim_ishlatildi")]
        if soil_only:
            warnings.append(tr("warn_partial_weather", lang, ekinlar=", ".join(soil_only)))
    return {
        "status": "success",
        "lat": lat,
        "lon": lon,
        "yer_turi": yer_turi,
        "davr": davr,
        "model": "kosinus",
        "iqlim": {
            "used": iqlim is not None,
            "message": iqlim_message,
            "detail": iqlim_detail,
            "info": iqlim.to_dict(lang) if iqlim else None,
        },
        "profile": res["profil_dict"],
        "salinity": _tuzat_sho_rlanish(profile.get("salinity"), lang),
        "crop_suitability": res["natijalar_list"],
        "warnings": warnings,
        "weights": ekin_tavsiya.ishlatilgan_vaznlar(
            iqlim is not None, any(c.get("mu_ec") is not None for c in res["natijalar_list"]),
            res["profil"].bdod is not None, res["profil"].azot is not None),
        "gamma": res["gamma"],
    }


@app.get("/")
@app.get("/dala")
async def dala_sahifasi():
    """Bosh sahifa "Mos ekin" (/dala eski havolalar uchun qoladi): dalani belgilash, laboratoriya raqamlari va ekinlar mosligi (T21)."""
    return FileResponse(os.path.join(STATIC_DIR, "dala.html"), media_type="text/html")


def _mapbox_kaliti() -> Optional[str]:
    """Ochiq (pk.) Mapbox kaliti: MAPBOX_TOKEN yoki repodan tashqaridagi fayl. Maxfiy (sk.) kalit hech qachon berilmaydi."""
    kalit = os.environ.get("MAPBOX_TOKEN", "").strip()
    if not kalit:
        fayl = os.environ.get("XARITA_KALITLARI") or os.path.join(os.path.dirname(BASE_DIR), "xarita_kalitlari.txt")
        try:
            with open(fayl, encoding="utf-8-sig") as f:
                kalit = next((q.split("=", 1)[1].strip() for q in f if q.strip().startswith("MAPBOX=")), "")
        except (OSError, UnicodeDecodeError):
            return None
    return kalit if kalit.startswith("pk.") else None


@app.get("/api/xarita")
def xarita_sozlamasi(response: Response):
    """Dala sahifasi xaritasi uchun kalit. None bo'lsa sahifa Esri rasmini ko'rsatadi."""
    response.headers["Cache-Control"] = "no-store"
    return {"mapbox": _mapbox_kaliti()}


class Dala(BaseModel):
    nuqtalar: List[Tuple[float, float]] = Field(min_length=1, max_length=500)      # [kenglik, uzunlik]
    lang: str = "uz"


@app.post("/api/yer")
def yer_holati(d: Dala):
    """Belgilangan dala suv yoki tik yonbag'irga tushganmi (T33). Ball hisoblanmaydi."""
    if not all(37.0 <= y <= 46.0 and 55.0 <= x <= 74.0 for y, x in d.nuqtalar):
        raise HTTPException(status_code=422, detail=tr("err_outside", norm_lang(d.lang)))
    return yer_qoplami.tekshir(d.nuqtalar, norm_lang(d.lang))


def _kuzatilgan_iqlim(lat: float, lon: float, lang: str):
    """Tanlangan joyning kuzatilgan mavsumi. Ma'lumot bo'lmasa None (o'rniga taxminiy qiymat qo'yilmaydi)."""
    try:
        agro = weather_service.get_agro_year(weather_service._cell(lat, lon))
        return iqlim_model.profil_kuzatuv(agro, "sugoriladigan", lang)
    except (weather_service.WeatherUnavailable, iqlim_model.IqlimYetarliEmas):
        return None
    except Exception:  # noqa: BLE001
        logging.getLogger("weather").exception("Laboratoriya hisobi uchun ob-havo olinmadi")
        return None


class LabKirish(BaseModel):
    lat: float = Field(ge=37.0, le=46.0)
    lon: float = Field(ge=55.0, le=74.0)
    ph: Optional[float] = None
    ec: Optional[float] = None
    ec_turi: str = "bilmayman"
    esp: Optional[float] = None
    gumus: Optional[float] = None
    tekstura: Optional[int] = None
    karbonat: Optional[float] = None
    gips: Optional[float] = None
    lang: str = "uz"


@app.post("/api/lab")
def lab_hisobi(k: LabKirish):
    """Laboratoriya raqamlari bo'yicha v3 balli. Raqamlar saqlanmaydi."""
    lang = norm_lang(k.lang)
    if not is_inside_uzbekistan(k.lon, k.lat):
        raise HTTPException(status_code=422, detail=tr("err_outside", lang))
    kirish, xato = laboratoriya.tekshir(k.ph, k.ec, k.ec_turi, k.esp, lang, k.gumus, k.tekstura, k.karbonat, k.gips)
    if xato:
        raise HTTPException(status_code=422, detail=". ".join(xato))
    return {"status": "success", "lat": k.lat, "lon": k.lon,
            **laboratoriya.hisobla(kirish, _kuzatilgan_iqlim(k.lat, k.lon, lang), lang)}


XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@app.get("/api/lab/sozlama")
def lab_sozlama():
    """EC turlari va kiritish chegaralari (data/laboratoriya.json): sahifadagi jonli shkala uchun."""
    return laboratoriya.sozlama()


@app.get("/api/lab/shablon.xlsx")
def lab_shablon():
    """Laboratoriya raqamlari uchun bo'sh Excel shabloni."""
    return Response(laboratoriya.shablon(), media_type=XLSX,
                    headers={"Content-Disposition": 'attachment; filename="tuproq_tahlili.xlsx"'})


@app.post("/api/lab/excel")
def lab_excel(
    fayl: bytes = Body(..., media_type=XLSX),
    lat: Optional[float] = Query(None, ge=37.0, le=46.0),
    lon: Optional[float] = Query(None, ge=55.0, le=74.0),
    lang: str = Query("uz"),
):
    """Shablon bo'yicha to'ldirilgan fayl: har qatorga alohida natija yoki xato. Joyi yo'q qatorga lat/lon ishlatiladi."""
    lang = norm_lang(lang)
    try:
        qatorlar = laboratoriya.excel_oqi(fayl, lang)
    except laboratoriya.FaylXato as e:
        raise HTTPException(status_code=422, detail=str(e))
    iqlimlar, natija = {}, []
    for q in qatorlar:
        joy, xato = q["joy"] or ((lat, lon) if lat is not None and lon is not None else None), list(q["xato"])
        if joy is None and not xato:
            xato.append(tr("lab_joy", lang))
        if joy is not None and not is_inside_uzbekistan(joy[1], joy[0]):
            xato.append(tr("err_outside", lang))
        r = {"qator": q["qator"], "nom": q["nom"], "lat": joy and joy[0], "lon": joy and joy[1], "xato": xato}
        if not xato:
            katak = weather_service._cell(*joy)
            if katak not in iqlimlar:
                iqlimlar[katak] = _kuzatilgan_iqlim(*joy, lang)
            r.update(laboratoriya.hisobla(q["kirish"], iqlimlar[katak], lang))
        natija.append(r)
    return {"status": "success", "qatorlar": natija}


@app.get("/api/regions")
async def get_regions():
    """O'zbekistonning tezkor tanlanuvchi hududlar ro'yxati."""
    return {
        "status": "success",
        "regions": soil_service.UZBEKISTAN_REGIONS
    }


@app.get("/api/weights")
def get_weights():
    """Ekin tavsiya modeli uchun parametr vaznlarini qaytaradi."""
    return {
        "status": "success",
        "weights": ekin_tavsiya.VAZNLAR
    }


@app.get("/api/geojson/uzbekistan")
async def get_uzbekistan_geojson():
    """O'zbekiston xarita chegaralari GeoJSON fayli."""
    file_path = os.path.join(STATIC_DIR, "data", "uzbekistan.geojson")
    if os.path.exists(file_path):
        return FileResponse(file_path, media_type="application/json")
    raise HTTPException(status_code=404, detail="GeoJSON fayli topilmadi")


@app.get("/api/export/csv")
def export_csv(
    lat: float = Query(..., ge=37.0, le=46.0, description="Kenglik"),
    lon: float = Query(..., ge=55.0, le=74.0, description="Uzunlik")
):
    """Tanlangan nuqta tuproq profili ma'lumotlarini CSV formatida yuklab beradi."""
    if not is_inside_uzbekistan(lon, lat):
        raise HTTPException(
            status_code=422,
            detail="Koordinatalar O'zbekiston hududidan tashqarida"
        )
    try:
        profile = soil_service.get_cached_soil_profile(lat=lat, lon=lon)
        layers = profile.get("layers", {})
        source_val = profile.get("source", "isric_live")
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Sarlavhalar - source ustuni bilan
        writer.writerow([
            "Qatlam (Chuqurlik)", 
            "pH (H2O)", 
            "Organik uglerod (g/kg)", 
            "Gumus (%)", 
            "Loy / Gil (%)", 
            "Qum (%)", 
            "Chang / Soz (%)", 
            "Umumiy Azot (g/kg)", 
            "CEC (cmol(+)/kg)", 
            "Zichlik (g/sm3)",
            "source",
            "ec_0_30_dS_m",
            "esp_0_30_pct"
        ])
        sal = profile.get("salinity") or {}
        ec_val = sal.get("ec_0_30") if sal.get("available") else None
        esp_val = sal.get("esp_0_30") if sal.get("available") else None
        
        for depth in soil_service.DEPTHS:
            layer_data = layers.get(depth, {})
            writer.writerow([
                depth,
                layer_data.get("phh2o", {}).get("value", "-"),
                layer_data.get("soc", {}).get("value", "-"),
                layer_data.get("gumus", {}).get("value", "-"),
                layer_data.get("clay", {}).get("value", "-"),
                layer_data.get("sand", {}).get("value", "-"),
                layer_data.get("silt", {}).get("value", "-"),
                layer_data.get("nitrogen", {}).get("value", "-"),
                layer_data.get("cec", {}).get("value", "-"),
                layer_data.get("bdod", {}).get("value", "-"),
                source_val,
                "" if ec_val is None else ec_val,
                "" if esp_val is None else esp_val
            ])
        
        output.seek(0)
        filename = f"tuproq_profili_{lat:.4f}_{lon:.4f}.csv"
        
        return StreamingResponse(
            io.BytesIO(output.getvalue().encode("utf-8-sig")),  # UTF-8 with BOM for Excel
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'}
        )
    except soil_service.NoSoilDataError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except soil_service.SoilGridsUnavailable as e:
        raise _soilgrids_http_error(e)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"CSV eksport qilishda xatolik yuz berdi: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
