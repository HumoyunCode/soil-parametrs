"""
SoilGrids API va Tuproq Parametrlari Xizmati
PhD tadqiqotlari uchun O'zbekiston tuproq qatlamlari tahlili moduli
"""

import os
import time
import logging
import threading
from typing import Dict, Any, List, Optional, Tuple
import requests
import ekin_tavsiya
import soil_raster
import shorlanish

logger = logging.getLogger("soilgrids")


class SoilGridsUnavailable(Exception):
    """ISRIC SoilGrids serveri bilan bog'lanishda xatolik yuz berganda chaqiriladi."""
    def __init__(self, kind: str, message: str):
        super().__init__(message)
        self.kind = kind  # "timeout" | "rate_limit" | "server_error" | "bad_response"
        self.message = message


class NoSoilDataError(Exception):
    """Berilgan koordinatada tuproq qatlamlari ma'lumotlari mavjud bo'lmaganda chaqiriladi."""
    def __init__(self, message: str = "Bu nuqtada SoilGrids tuproq ma'lumoti yo'q (suv, shahar yoki toshloq yer bo'lishi mumkin). Boshqa nuqta tanlang."):
        super().__init__(message)
        self.message = message


# Tuproq qatlamlari chuqurliklari
DEPTHS = ["0-5cm", "5-15cm", "15-30cm", "30-60cm", "60-100cm"]

# O'rganiladigan asosiy parametrlar
PROPERTIES = ["phh2o", "soc", "clay", "sand", "silt", "nitrogen", "cec", "bdod"]

# Server vaqt chegaralari (soniyalarda)
SOILGRIDS_CONNECT_TIMEOUT = 5
SOILGRIDS_READ_TIMEOUT = 90  # to'liq so'rov (40 qatlam) ISRIC'da ~25-45 s olishi mumkin
CACHE_TTL_SECONDS = 3600.0  # 1 soat TTL (tuproq ma'lumotlari statik)

# Tuproq manbai: "raster" (files.isric.org COG, ~2 s; xato bo'lsa REST ga o'tadi) yoki "rest" (faqat REST API, ~27 s).
# Muhit o'zgaruvchisi SOIL_BACKEND bilan almashtiriladi.
DEFAULT_SOIL_BACKEND = "raster"

# O'zbekiston viloyatlari va ma'lumot markazlari (Preset hududlar)
# Nuqtalar dalaga ko'chirilgan (SoilGrids shahar hududida ma'lumot bermaydi). Buxoro, Navoiy, Qarshi, Termiz, Urganch, Nukus:
# foydalanuvchi tanlagan dala nuqtalari, maqola nuqtalari 11-16 bilan bir xil (docs/maqola/nuqtalar.csv).
UZBEKISTAN_REGIONS = [
    {"name": "Toshkent shahri", "lat": 41.2485, "lon": 69.1723, "desc": "Chirchiq vohasi, sug'oriladigan tipik bo'z"},
    {"name": "Toshkent viloyati (Chirchiq)", "lat": 41.5410, "lon": 69.5822, "desc": "Tog' oldi to'q bo'z tuproqlari"},
    {"name": "Samarqand viloyati", "lat": 39.7263, "lon": 66.9597, "desc": "Zarafshon vodiysi, qadimdan sug'oriladigan bo'z"},
    {"name": "Buxoro viloyati", "lat": 39.7702, "lon": 64.4665, "desc": "Quyi Zarafshon, o'tloqi-voha va qumloq"},
    {"name": "Andijon viloyati", "lat": 40.8331, "lon": 72.4115, "desc": "Farg'ona vodiysi sharqiy qismi, serunum o'tloqi-bo'z"},
    {"name": "Farg'ona viloyati", "lat": 40.4563, "lon": 71.7843, "desc": "Janubiy Farg'ona, och bo'z va o'tloqi tuproqlar"},
    {"name": "Namangan viloyati", "lat": 41.0703, "lon": 71.6725, "desc": "Shimoliy Farg'ona, adir va tekislik bo'z tuproqlari"},
    {"name": "Qashqadaryo viloyati (Qarshi)", "lat": 38.8409, "lon": 65.7211, "desc": "Qarshi cho'li, och bo'z va taqirsimon tuproqlar"},
    {"name": "Surxondaryo viloyati (Termiz)", "lat": 37.2700, "lon": 67.2970, "desc": "Janubiy subtropik zona, och bo'z va o'tloqi tuproqlar"},
    {"name": "Jizzax viloyati (Mirzacho'l)", "lat": 40.1879, "lon": 67.8422, "desc": "Mirzacho'l sug'oriladigan och bo'z tuproqlari"},
    {"name": "Sirdaryo viloyati (Guliston)", "lat": 40.5618, "lon": 68.7842, "desc": "Mirzacho'l quyi qismi, o'tloqi-allyuvial tuproqlar"},
    {"name": "Navoiy viloyati", "lat": 40.0993, "lon": 65.4117, "desc": "Zarafshon o'rta qismi va cho'l zonasi chegarasi"},
    {"name": "Xorazm viloyati (Urganch)", "lat": 41.5638, "lon": 60.6724, "desc": "Quyi Amudaryo, qadimiy sug'oriladigan o'tloqi-allyuvial"},
    {"name": "Qoraqalpog'iston (Nukus)", "lat": 42.4137, "lon": 59.5428, "desc": "Amudaryo deltasi, sho'rlangan o'tloqi va taqirli tuproqlar"},
]

USDA_TEXTURE_MAP: Dict[str, Dict[str, str]] = {
    "clay": {
        "usda": "Clay",
        "uz": "Gilli tuproq",
        "category": "Og'ir mexanik tarkibli",
    },
    "sandy clay": {
        "usda": "Sandy clay",
        "uz": "Qumli gilli tuproq",
        "category": "Og'ir",
    },
    "silty clay": {
        "usda": "Silty clay",
        "uz": "Sozli gilli tuproq",
        "category": "Og'ir sozli",
    },
    "sandy clay loam": {
        "usda": "Sandy clay loam",
        "uz": "Qumloq og'ir qumoq",
        "category": "O'rta-og'ir qumloq",
    },
    "clay loam": {
        "usda": "Clay loam",
        "uz": "Og'ir qumoq",
        "category": "Og'ir qumoq",
    },
    "silty clay loam": {
        "usda": "Silty clay loam",
        "uz": "Sozloq og'ir qumoq",
        "category": "O'rta-og'ir sozloq",
    },
    "sand": {
        "usda": "Sand",
        "uz": "Qumli tuproq",
        "category": "O'ta engil qum",
    },
    "loamy sand": {
        "usda": "Loamy sand",
        "uz": "Qumloq tuproq",
        "category": "Engil qumloq",
    },
    "sandy loam": {
        "usda": "Sandy loam",
        "uz": "Engil qumoq",
        "category": "Engil mexanik tarkibli",
    },
    "loam": {
        "usda": "Loam",
        "uz": "O'rta qumoq",
        "category": "O'rta mexanik tarkibli (Optimal)",
    },
    "silt loam": {
        "usda": "Silt loam",
        "uz": "Sozli qumoq",
        "category": "O'rta qumoq",
    },
    "silt": {
        "usda": "Silt",
        "uz": "Changli soz",
        "category": "Changli engil",
    },
}


def classify_texture(clay: float, sand: float, silt: float) -> Dict[str, str]:
    """USDA va O'zbekiston agronomik tasnifi bo'yicha tuproq mexanik tarkibini aniqlaydi.
    
    ekin_tavsiya.usda_sinf dan foydalanadi va alohida nomlar xaritasiga moslaydi.
    """
    total = clay + sand + silt
    if total > 0:
        c = (clay / total) * 100.0
        s = (sand / total) * 100.0
        si = (silt / total) * 100.0
    else:
        c, s, si = clay, sand, silt

    usda_raw = ekin_tavsiya.usda_sinf(qum=s, chang=si, gil=c)
    usda_key = usda_raw.lower().strip()

    if usda_key in USDA_TEXTURE_MAP:
        return USDA_TEXTURE_MAP[usda_key].copy()

    return {
        "usda": usda_raw.capitalize(),
        "uz": USDA_TEXTURE_MAP.get(usda_key, {}).get("uz", "O'rta qumoq"),
        "category": "O'rta mexanik tarkibli",
    }


def ec_from_salinity(salinity: Optional[Dict[str, Any]]) -> Optional[float]:
    """salinity bloki (API) dan 0-30 sm EC (dS/m); available False yoki qiymat yo'q bo'lsa None."""
    if not salinity or not salinity.get("available"):
        return None
    v = salinity.get("ec_0_30")
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def esp_from_salinity(salinity: Optional[Dict[str, Any]]) -> Optional[float]:
    """salinity bloki (API) dan 0-30 sm ESP (%); available False yoki qiymat yo'q bo'lsa None."""
    if not salinity or not salinity.get("available"):
        return None
    v = salinity.get("esp_0_30")
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def interpret_soil_parameters(parsed_layers: Dict[str, Any], ec: Optional[float] = None,
                              salinity: Optional[Dict[str, Any]] = None, lang: str = "uz") -> Dict[str, Any]:
    """Agronomik xulosa va agromeliorativ baholashni ishlab chiqadi."""
    parsed_layers = parsed_layers or {}
    top = parsed_layers.get("0-5cm", {})

    # Matematik model (Faziy-kosinus va Libix modeli) bo'yicha ekinlar tavsiyasi.
    # pH, gumus va tekstura shu 0-30 sm vaznli profildan olinadi (fallback yo'q).
    recommendation_errors: Dict[str, str] = {}
    crops_suitability = []
    profile_calc = {}
    crop_warnings = []
    recommendations_by_depth = {}
    crops = ""
    profil = None

    # 1. 0-30 sm haydalma qatlam umumiy profili
    try:
        recommendation_res = ekin_tavsiya.tavsiya_ber(parsed_layers, ec=ec, esp=esp_from_salinity(salinity),
                                                       lang=lang)
        profil = recommendation_res["profil"]
        crops_suitability = recommendation_res["natijalar_list"]
        profile_calc = recommendation_res["profil_dict"]
        crop_warnings = list(recommendation_res["profil"].ogohlantirishlar)

        recommendations_by_depth["0-30cm"] = {
            "crop_suitability": crops_suitability,
            "profile": profile_calc,
            "warnings": crop_warnings,
            "depth_label": "0–30 sm Haydalma qatlam",
        }

        top_crops = [
            f"{c['ekin']} ({c['percent']}%)"
            for c in crops_suitability
            if c["s_final"] > 0.0
        ][:4]
        if top_crops:
            crops = ", ".join(top_crops)
        else:
            crops = "Mos ekinlar topilmadi (pH yoki boshqa cheklovlar sababli rad etildi)"
    except Exception as e:
        recommendation_errors["0-30cm"] = str(e)
        profil = None
        profile_calc = {}
        crop_warnings = []
        crops = f"Hisoblanmadi: {str(e)}"

    # Azot: model ishlatadigan 0-30 sm vaznli o'rtacha (profil.azot)
    n_raw = getattr(profil, "azot", None) if profil is not None else None
    ph_raw = profil.ph if profil is not None else None
    som_raw = profil.gumus if profil is not None else None

    # pH bahosi
    if ph_raw is None:
        ph_val = None
        ph_grade = "Ma'lumot yo'q"
        ph_status = "unknown"
        ph_advice = ""
    else:
        ph_val = round(float(ph_raw), 2)
        if ph_val < 6.5:
            ph_grade = "Kuchsiz kislotali"
            ph_status = "warning"
            ph_advice = "Ohaklash talab etilishi mumkin (kam uchraydi)."
        elif 6.5 <= ph_val <= 7.5:
            ph_grade = "Neytral (Optimal)"
            ph_status = "success"
            ph_advice = "Ko'pgina qishloq xo'jaligi ekinlari uchun eng qulay muhit."
        elif 7.5 < ph_val <= 8.2:
            ph_grade = "Kuchsiz ishqoriy"
            ph_status = "success"
            ph_advice = (
                "O'zbekiston sug'oriladigan bo'z tuproqlari uchun xos me'yoriy"
                " ko'rsatkich."
            )
        elif 8.2 < ph_val <= 8.6:
            ph_grade = "O'rtacha ishqoriy"
            ph_status = "warning"
            ph_advice = (
                "Fosfor va mikroelementlar (Fe, Zn) o'zlashtirilishi pasayadi."
                " Fiziologik nordon o'g'itlar tavsiya etiladi."
            )
        else:
            ph_grade = "Kuchli ishqoriy (Sho'rxok/Taqirli)"
            ph_status = "danger"
            ph_advice = (
                "Sho'r yuvish va gipslash talab etiladi. Sho'rga chidamli ekinlar"
                " ekish lozim."
            )

    # Gumus bahosi
    if som_raw is None:
        som_val = None
        som_grade = "Ma'lumot yo'q"
        som_status = "unknown"
        som_advice = ""
    else:
        som_val = round(float(som_raw), 2)
        if som_val < 0.8:
            som_grade = "Juda kam ta'minlangan"
            som_status = "danger"
            som_advice = (
                "Gektariga 20-25 tonna go'ng yoki kompost solish va siderat ekinlar"
                " ekish zarur."
            )
        elif 0.8 <= som_val < 1.2:
            som_grade = "Kam ta'minlangan"
            som_status = "warning"
            som_advice = (
                "Gumus zaxirasini oshirish uchun organik o'g'itlar va almashlab"
                " ekishni yo'lga qo'yish lozim."
            )
        elif 1.2 <= som_val < 1.8:
            som_grade = "O'rtacha ta'minlangan"
            som_status = "success"
            som_advice = (
                "Me'yordagi agrotexnik tadbirlar bilan hosildorlikni barqaror saqlash"
                " mumkin."
            )
        else:
            som_grade = "Yuqori ta'minlangan"
            som_status = "success"
            som_advice = (
                "Tuproq biologik faolligi va unumdorligi yuqori darajada."
            )

    # Azot bahosi
    if n_raw is None:
        n_val = None
        n_status = "unknown"
    else:
        n_val = round(float(n_raw), 2)
        n_status = "normal" if n_val >= ekin_tavsiya.AZOT_OPT else "low"

    # 2. Har bir chuqurlik qatlami uchun alohida tavsiyalar
    for d in DEPTHS:
        if d in parsed_layers:
            try:
                sal_ok = salinity if (salinity and salinity.get("available")) else None
                ec_d = shorlanish.ec_qatlam(sal_ok, d)
                rec_d = ekin_tavsiya.tavsiya_qatlam(parsed_layers[d], d, ec=ec_d,
                                                    esp=shorlanish.esp_qatlam(sal_ok, d), lang=lang)
                recommendations_by_depth[d] = {
                    "crop_suitability": rec_d["natijalar_list"],
                    "profile": rec_d["profil_dict"],
                    "warnings": rec_d["profil"].ogohlantirishlar,
                    "depth_label": f"{d} qatlami",
                    "weights": ekin_tavsiya.ishlatilgan_vaznlar(
                        False, ec_d is not None,
                        rec_d["profil"].bdod is not None, rec_d["profil"].azot is not None),
                    "ec": ec_d,
                    "ec_manba": shorlanish.QATLAM_MANBA if ec_d is not None else None,
                }
            except Exception as e:
                recommendation_errors[d] = str(e)

    # Mexanik tarkib: 0-30 sm vaznli profildan (profil bo'lmasa None)
    if profil is not None:
        texture_info = classify_texture(clay=profil.gil, sand=profil.qum, silt=profil.chang)
    else:
        texture_info = None

    return {
        "ph": {
            "value": ph_val,
            "grade": ph_grade,
            "status": ph_status,
            "advice": ph_advice,
        },
        "humus": {
            "value": som_val,
            "grade": som_grade,
            "status": som_status,
            "advice": som_advice,
        },
        "nitrogen": {
            "value": n_val,
            "status": n_status,
        },
        "texture": texture_info,
        "recommended_crops": crops,
        "crop_suitability": crops_suitability,
        "weighted_profile": profile_calc,
        "crop_warnings": crop_warnings,
        "recommendations_by_depth": recommendations_by_depth,
        "recommendation_errors": recommendation_errors,
        "weights": ekin_tavsiya.ishlatilgan_vaznlar(
            False, any(c.get("mu_ec") is not None for c in crops_suitability),
            profil is not None and profil.bdod is not None,
            profil is not None and profil.azot is not None),
    }


def get_soilgrids_live(lat: float, lon: float) -> Dict[str, Any]:
    """ISRIC SoilGrids v2.0 REST API orqali jonli tuproq ma'lumotlarini so'raydi."""
    url = "https://rest.isric.org/soilgrids/v2.0/properties/query"
    params = {
        "lat": lat,
        "lon": lon,
        "property": PROPERTIES,
        "depth": DEPTHS,
        "value": "mean",
    }
    headers = {
        "Accept": "application/json",
        "User-Agent": "SoilGridsUzbekistanPhD/1.0",
    }

    for attempt in (1, 2):
        start_time = time.time()
        try:
            response = requests.get(
                url,
                params=params,
                headers=headers,
                timeout=(SOILGRIDS_CONNECT_TIMEOUT, SOILGRIDS_READ_TIMEOUT),
            )
        except requests.exceptions.ReadTimeout as e:
            elapsed = time.time() - start_time
            logger.info("SoilGrids API so'rovi davomiyligi: %.2f soniya (lat=%.4f, lon=%.4f) - ReadTimeout", elapsed, lat, lon)
            raise SoilGridsUnavailable("timeout", f"ISRIC SoilGrids read timeout: {e}")
        except requests.exceptions.ConnectTimeout as e:
            elapsed = time.time() - start_time
            logger.info("SoilGrids API so'rovi davomiyligi: %.2f soniya (lat=%.4f, lon=%.4f) - ConnectTimeout", elapsed, lat, lon)
            raise SoilGridsUnavailable("timeout", f"ISRIC SoilGrids connect timeout: {e}")
        except requests.exceptions.ConnectionError as e:
            elapsed = time.time() - start_time
            logger.info("SoilGrids API so'rovi davomiyligi: %.2f soniya (lat=%.4f, lon=%.4f) - ConnectionError", elapsed, lat, lon)
            if attempt == 1:
                time.sleep(1.0)
                continue
            raise SoilGridsUnavailable("server_error", f"ISRIC SoilGrids connection error: {e}")
        except Exception as e:
            elapsed = time.time() - start_time
            logger.info("SoilGrids API so'rovi davomiyligi: %.2f soniya (lat=%.4f, lon=%.4f) - Xato: %s", elapsed, lat, lon, e)
            raise SoilGridsUnavailable("bad_response", f"ISRIC SoilGrids so'rovida kutilmagan xatolik: {e}")

        elapsed = time.time() - start_time
        logger.info("SoilGrids API so'rovi davomiyligi: %.2f soniya (lat=%.4f, lon=%.4f, status=%d)", elapsed, lat, lon, response.status_code)

        if response.status_code == 429:
            raise SoilGridsUnavailable("rate_limit", "ISRIC so'rovlar limitiga yetildi (429)")

        if 500 <= response.status_code < 600:
            if attempt == 1:
                time.sleep(1.0)
                continue
            raise SoilGridsUnavailable("server_error", f"ISRIC SoilGrids server xatosi ({response.status_code})")

        if response.status_code != 200:
            raise SoilGridsUnavailable("bad_response", f"ISRIC SoilGrids kutilmagan status kod ({response.status_code})")

        try:
            data = response.json()
        except Exception as e:
            raise SoilGridsUnavailable("bad_response", f"ISRIC SoilGrids JSON formati noto'g'ri: {e}")

        if not isinstance(data, dict) or "properties" not in data or "layers" not in data.get("properties", {}):
            raise SoilGridsUnavailable("bad_response", "ISRIC SoilGrids javobida 'properties.layers' mavjud emas")

        return data

    raise SoilGridsUnavailable("server_error", "ISRIC SoilGrids so'rovlari muvaffaqiyatsiz tugadi")


def parse_soilgrids_layers(data: dict) -> Dict[str, Any]:
    """SoilGrids rasmiy JSON natijasini agronomik birliklarga aylantiradi."""
    layers_raw = data.get("properties", {}).get("layers", [])
    if not layers_raw:
        raise NoSoilDataError()

    # R4: non-null "mean" tekshiruvi (agar birorta ham qatlamda qiymat bo'lmasa -> NoSoilDataError)
    has_any_mean = False
    for layer in layers_raw:
        for depth_info in layer.get("depths", []):
            if depth_info.get("values", {}).get("mean") is not None:
                has_any_mean = True
                break
        if has_any_mean:
            break

    if not has_any_mean:
        raise NoSoilDataError()

    results: Dict[str, Dict[str, Any]] = {d: {} for d in DEPTHS}

    for layer in layers_raw:
        prop_name = layer.get("name")
        unit = layer.get("unit_measure", {}).get("target_units", "")

        for depth_info in layer.get("depths", []):
            depth_label = depth_info.get("label")
            if depth_label not in results:
                results[depth_label] = {}

            raw_value = depth_info.get("values", {}).get("mean")
            if raw_value is None:
                continue

            if prop_name == "phh2o":
                converted_val = raw_value / 10.0
                unit_display = "pH birligi"
                unit_str = "pH"
            elif prop_name == "soc":
                converted_val = raw_value / 10.0  # g/kg
                unit_display = "g/kg (uglerod)"
                unit_str = "g/kg"
            elif prop_name in ["clay", "sand", "silt"]:
                converted_val = raw_value / 10.0  # %
                unit_display = "%"
                unit_str = "%"
            elif prop_name == "nitrogen":
                converted_val = raw_value / 100.0  # g/kg
                unit_display = "g/kg (azot)"
                unit_str = "g/kg"
            elif prop_name == "cec":
                converted_val = raw_value / 10.0  # cmol(+)/kg
                unit_display = "cmol(+)/kg"
                unit_str = "cmol(+)/kg"
            elif prop_name == "bdod":
                converted_val = raw_value / 100.0  # g/cm³
                unit_display = "g/sm³"
                unit_str = "g/cm³"
            else:
                converted_val = float(raw_value)
                unit_display = unit
                unit_str = unit

            results[depth_label][prop_name] = {
                "value": round(converted_val, 2),
                "unit": unit_str,
                "display": f"{converted_val:.2f} {unit_display}",
            }

    # Har bir qatlamda Gumus % va Silt hisoblash
    for depth_label, props in results.items():
        if "soc" in props and props["soc"].get("value") is not None:
            soc_v = props["soc"]["value"]
            som_v = round(soc_v * 1.724 / 10.0, 2)
            props["gumus"] = {
                "value": som_v,
                "unit": "%",
                "display": f"{som_v:.2f} % (gumus/chirindi)",
            }

        if "clay" in props and "sand" in props and "silt" not in props:
            clay_val = props["clay"].get("value")
            sand_val = props["sand"].get("value")
            if clay_val is not None and sand_val is not None:
                silt_v = round(
                    max(0.0, 100.0 - (clay_val + sand_val)), 1
                )
                props["silt"] = {
                    "value": silt_v,
                    "unit": "%",
                    "display": f"{silt_v:.1f} %",
                }

    return {
        "layers": results,
        "zone_name": "ISRIC SoilGrids v2.0 Global ma'lumotlar bazasi",
        "source": "isric_live",
        "source_note": (
            "Ma'lumotlar to'g'ridan-to'g'ri ISRIC SoilGrids v2.0 REST API serveri"
            " orqali yuklandi."
        ),
    }


def soil_backend() -> str:
    v = os.environ.get("SOIL_BACKEND", DEFAULT_SOIL_BACKEND).strip().lower()
    return v if v in ("raster", "rest") else DEFAULT_SOIL_BACKEND


def _read_raster(lat: float, lon: float) -> Optional[dict]:
    """Raster yo'li; ishlamasa None (REST ga o'tiladi). Barcha qiymat nodata bo'lsa ham javob qaytadi (REST ham null beradi)."""
    if soil_backend() != "raster" or not soil_raster.available(PROPERTIES, DEPTHS):
        return None
    start_time = time.time()
    try:
        data = soil_raster.read_point(lat, lon, PROPERTIES, DEPTHS)
    except soil_raster.RasterUnavailable as e:
        logger.warning("SoilGrids raster o'qilmadi, REST API ga o'tiladi (lat=%.4f, lon=%.4f): %s", lat, lon, e)
        return None
    logger.info("SoilGrids raster o'qish davomiyligi: %.2f soniya (lat=%.4f, lon=%.4f)", time.time() - start_time, lat, lon)
    return data


def get_soil_profile(lat: float, lon: float) -> Dict[str, Any]:
    """Koordinata bo'yicha to'liq tuproq profilini oladi (avval raster, so'ng REST API)."""
    raster_data = _read_raster(lat, lon)
    profile_data = parse_soilgrids_layers(raster_data if raster_data is not None else get_soilgrids_live(lat, lon))
    if raster_data is not None:
        profile_data["source"] = "isric_raster"
        profile_data["source_note"] = (
            "Ma'lumotlar ISRIC SoilGrids v2.0 rasterlaridan (files.isric.org, 250 m) to'g'ridan-to'g'ri o'qildi."
        )
    sal = shorlanish.get_salinity(lat, lon)
    salinity = ({**sal, "available": True} if sal is not None
                else {"available": False, "message": "Sho'rlanish ma'lumoti yo'q"})
    assessment = interpret_soil_parameters(profile_data["layers"], ec=ec_from_salinity(salinity),
                                            salinity=salinity)

    return {
        "coordinates": {"lat": lat, "lon": lon},
        "salinity": salinity,
        "layers": profile_data["layers"],
        "assessment": assessment,
        "zone_name": profile_data["zone_name"],
        "source": profile_data["source"],
        "source_note": profile_data["source_note"],
        "depths": DEPTHS,
    }


_SOIL_PROFILE_CACHE: Dict[Tuple[float, float], Tuple[float, Dict[str, Any]]] = {}
_CACHE_MAX_ENTRIES = 1000

# _CACHE_LOCK keshni va _KEY_LOCKS lug'atini himoya qiladi (qisqa vaqtga ushlanadi, tarmoq so'rovi vaqtida emas).
_CACHE_LOCK = threading.Lock()
# Bir xil nuqtaga bir vaqtda kelgan so'rovlar uchun: kalit -> [Lock, kutayotganlar soni]
_KEY_LOCKS: Dict[Tuple[float, float], list] = {}


def _with_coords(profile: Dict[str, Any], lat: float, lon: float) -> Dict[str, Any]:
    res = dict(profile)
    res["coordinates"] = {"lat": lat, "lon": lon}
    return res


def _cache_lookup(key: Tuple[float, float], ttl: float) -> Optional[Dict[str, Any]]:
    with _CACHE_LOCK:
        item = _SOIL_PROFILE_CACHE.get(key)
        if item is None:
            return None
        cached_time, cached_data = item
        if time.time() - cached_time < ttl:
            return cached_data
        return None


def _cache_store(key: Tuple[float, float], profile: Dict[str, Any], ttl: float) -> None:
    with _CACHE_LOCK:
        now = time.time()
        if key not in _SOIL_PROFILE_CACHE and len(_SOIL_PROFILE_CACHE) >= _CACHE_MAX_ENTRIES:
            # Avval muddati o'tganlarni tozalaymiz
            for k in [k for k, (t, _) in _SOIL_PROFILE_CACHE.items() if now - t >= ttl]:
                _SOIL_PROFILE_CACHE.pop(k, None)
            # Hali ham to'la bo'lsa, eng eskilarini o'chiramiz
            if len(_SOIL_PROFILE_CACHE) >= _CACHE_MAX_ENTRIES:
                oldest = sorted(_SOIL_PROFILE_CACHE.items(), key=lambda kv: kv[1][0])
                for k, _ in oldest[: len(_SOIL_PROFILE_CACHE) - (_CACHE_MAX_ENTRIES - 1)]:
                    _SOIL_PROFILE_CACHE.pop(k, None)
        _SOIL_PROFILE_CACHE[key] = (now, profile)


def get_cached_soil_profile(
    lat: float, lon: float, ttl: float = CACHE_TTL_SECONDS
) -> Dict[str, Any]:
    """
    Koordinatalar (4 xonagacha yaxlitlangan) bo'yicha profilni TTL keshdan qaytaradi yoki yangitdan hisoblaydi.
    Bir xil nuqtaga bir vaqtda kelgan so'rovlar ISRIC'ga bitta so'rov yuboradi; qolganlari natijani kutib, keshdan oladi.
    Faqat muvaffaqiyatli natija keshlanadi; xatolikda exception ko'tariladi va keshga yozilmaydi.
    """
    key = (round(lat, 4), round(lon, 4))

    hit = _cache_lookup(key, ttl)
    if hit is not None:
        return _with_coords(hit, lat, lon)

    with _CACHE_LOCK:
        entry = _KEY_LOCKS.get(key)
        if entry is None:
            entry = [threading.Lock(), 0]
            _KEY_LOCKS[key] = entry
        entry[1] += 1

    try:
        with entry[0]:
            # Kutish paytida boshqa oqim natijani keshga yozgan bo'lishi mumkin
            hit = _cache_lookup(key, ttl)
            if hit is not None:
                return _with_coords(hit, lat, lon)
            profile = get_soil_profile(lat, lon)
            _cache_store(key, profile, ttl)
            return _with_coords(profile, lat, lon)
    finally:
        with _CACHE_LOCK:
            entry[1] -= 1
            if entry[1] == 0 and _KEY_LOCKS.get(key) is entry:
                del _KEY_LOCKS[key]


def clear_soil_cache() -> None:
    """Keshni tozalash (testlar uchun)."""
    with _CACHE_LOCK:
        _SOIL_PROFILE_CACHE.clear()
