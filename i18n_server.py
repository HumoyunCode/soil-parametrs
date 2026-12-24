# -*- coding: utf-8 -*-
"""
i18n_server.py - serverdan keladigan ko'rinadigan matnlar (ekin tavsiyasi): o'zbekcha (uz) va inglizcha (en).

tr(key, lang, **kw): matnni tilga qarab qaytaradi; kalit en da bo'lmasa o'zbekcha, umuman bo'lmasa kalitning o'zi.
norm_lang(lang): faqat "uz" | "en", boshqasi -> "uz".
Ekin ichki identifikatori (o'zbekcha nom) o'zgarmaydi; ko'rsatish nomi "crop_<nom>" kalitida.
"""
from typing import Any

LANGS = ("uz", "en")

T = {
    "uz": {
        # --- umumiy
        "sm": "sm",
        # --- ekin ko'rsatish nomlari (kalit = ichki identifikator)
        "crop_Kuzgi bug'doy": "Kuzgi bug'doy",
        "crop_G'o'za (paxta)": "G'o'za (paxta)",
        "crop_Makkajo'xori (don)": "Makkajo'xori (don)",
        "crop_Mosh (takroriy)": "Mosh (takroriy)",
        "crop_Yeryong'oq": "Yeryong'oq",
        "crop_Loviya": "Loviya",
        "crop_Soya": "Soya",
        "crop_Kungaboqar": "Kungaboqar",
        "crop_Sabzi": "Sabzi",
        "crop_Kartoshka": "Kartoshka",
        # --- gibrid model (T08)
        "gib_crop_g'o'za": "G'o'za (paxta)",
        "gib_crop_kuzgi bug'doy": "Kuzgi bug'doy",
        "gib_crop_makkajo'xori": "Makkajo'xori",
        "gib_crop_sholi": "Sholi",
        "gib_crop_kartoshka": "Kartoshka",
        "gib_crop_beda": "Beda",
        "gib_crop_kungaboqar": "Kungaboqar",
        "gib_crop_soya": "Soya",
        "gib_crop_mosh": "Mosh",
        "gib_crop_sabzi": "Sabzi (bahorgi)",
        "gib_crop_piyoz": "Piyoz (bahorgi)",
        "gib_crop_pomidor": "Pomidor (ertagi)",
        "gib_crop_arpa": "Kuzgi arpa",
        "gib_crop_oq jo'xori": "Oq jo'xori",
        "gib2_oc_kam": "organik modda kam (uglerod {oc} %, yaxshi daraja {chegara} % dan): organik o'g'it va almashlab ekish foydali",
        "gib2_ogir": "tuproq og'ir, bu ekinga yengil yoki o'rta qumoq ma'qul",
        "gib2_yengil": "tuproq yengil, bu ekinga og'irroq tarkibli tuproq yaxshi",
        "gib2_suv": "faqat suv yetarli bo'lsa (bostirib sug'oriladi)",
        "gib2_shor_yuvish": "Kuchli sho'rlangan (EC {ec} dS/m): ekishdan oldin sho'r yuvish masalasini ko'ring",
        "gib2_sabab_ec": "yer sho'r",
        "gib2_sabab_ph_yuqori": "yer ishqoriy",
        "gib2_sabab_ph_past": "yer nordon",
        "gib2_sabab_esp": "natriy ko'p",
        "gib2_sabab_karbonat": "karbonat ko'p",
        "gib2_sabab_gips": "gips ko'p",
        "gib2_sabab_salqin": "mavsum salqin",
        "gib2_sabab_issiq": "mavsum issiq",
        "gib2_sabab_sovuqsiz": "iliq kunlar kam",
        "lab_kerak": "pH yoki sho'rlanishdan kamida bittasini kiriting",
        "lab_son": "{nom}: raqam yozing",
        "lab_oraliq": "{nom} {a} dan {b} gacha bo'lishi kerak",
        "lab_tur": "Sho'rlanish turi noto'g'ri: {tur}",
        "lab_tekstura": "Mexanik tarkib nomi noto'g'ri: {x}",
        "yer_suv": "Bu joy suv havzasi: belgilangan maydonning {foiz} % i suv (2021-yil sun'iy yo'ldosh xaritasi).",
        "yer_tog": "Bu joy tog' yonbag'ri: maydonning {foiz} % ida qiyalik 20 % dan katta. Sug'oriladigan ekin uchun juda tik.",
        "yer_qisman_suv": "Belgilangan maydonning {foiz} % i suv.",
        "yer_qisman_tik": "Belgilangan maydonning {foiz} % i juda tik (qiyalik 20 % dan katta).",
        "lab_ec_oraliq": "Tahlilingizdagi raqam: EC {tur} = {ec}. Ekin chegaralari ECe da berilgan. Nashr etilgan koeffitsiyentlar bo'yicha bu ECe {past}–{yuqori} ga to'g'ri keladi ({manba}).",
        "lab_ece_sorang": "Ayrim ekinlarning bahosi shu oraliqda o'zgaradi. Bitta aniq natija uchun laboratoriyadan ECe so'rang.",
        "lab_shor_ehtimol": "Yer kuchli sho'rlangan bo'lishi mumkin: ekishdan oldin sho'r yuvish kerakmi, aniqlab oling.",
        "lab_ec_quruq": "Quruq qoldiq (%) sho'rlanish ko'rsatkichiga ishonchli o'girilmaydi. Sho'rlanish hisobga olinmadi.",
        "lab_ec_bilmayman": "Sho'rlanish qanday o'lchangani noma'lum, shuning uchun hisobga olinmadi. Laboratoriyadan so'rang: bu ECe mi?",
        "lab_ec_yoq": "Sho'rlanish kiritilmagan, hisobga olinmadi.",
        "lab_ph_yoq": "pH kiritilmagan, hisobga olinmadi.",
        "lab_iqlim_yoq": "Bu joy uchun ob-havo topilmadi, natija faqat tuproq bo'yicha.",
        "lab_fayl": "Fayl o'qilmadi. Shablonni yuklab olib, .xlsx holatida saqlang.",
        "lab_katta": "Fayl juda katta: 1 MB va {n} qatorgacha.",
        "lab_ustun": "Ustunlar shablonga mos emas. Shablonni qayta yuklab oling.",
        "lab_bosh": "Faylda to'ldirilgan qator yo'q.",
        "lab_joy": "Joy noma'lum: kenglik va uzunlikni yozing yoki xaritada dalani belgilang",
        "gib_takroriy": "{nom} (takroriy)",
        "gib_no_rainfed": "Gibrid modelda lalmi yer uchun suv omili hali yo'q: faqat sug'oriladigan yer hisoblanadi.",
        "gib_no_texture": "tekstura uchun manbada ball yo'q",
        "gib_ec_out_of_table": "EC 16 dS/m dan yuqori: mintaqaviy jadval (Duxovniy, 2004) dan tashqari, oxirgi sinf qiymati ishlatildi (ec_jadvaldan_tashqari)",
        # --- tekstura sinflari
        "tex_1": "qum",
        "tex_2": "yengil qumloq",
        "tex_3": "qumloq",
        "tex_4": "yengil qumoq",
        "tex_5": "o'rta qumoq",
        "tex_6": "og'ir qumoq",
        "tex_7": "gil",
        # --- omil nomlari (izohda)
        "f_ph": "pH",
        "f_gumus": "gumus",
        "f_tekstura": "tekstura",
        "f_ec": "sho'rlanish (EC)",
        "f_harorat": "harorat",
        "f_sovuqsiz": "sovuqsiz davr",
        "f_issiqlik": "issiqlik stressi",
        "f_suv": "suv (yog'in)",
        "f_bdod": "zichlik",
        "f_azot": "azot",
        # --- profil ogohlantirishlari
        "warn_soc": "{belgi}: gumus yo'q, soc dan hisoblandi (soc/10*1.724)",
        "warn_norm": "{belgi}: clay+sand+silt={s:.1f} (100 ga normallashtirildi)",
        "warn_ph_profile": "pH > {lim} qatlamlar: {layers} sm. Sho'rlanish xavfi bor (EC bo'yicha alohida ogohlantirish)",
        "warn_ec_invalid": "EC qiymati yaroqsiz (modelga kirmagan)",
        "warn_ec_missing": "EC ma'lumoti yo'q (modelga kirmagan)",
        "warn_ec_invalid_layer": "EC qiymati yaroqsiz (bu qatlamda modelga kirmagan)",
        "warn_ec_missing_layer": "EC ma'lumoti yo'q (bu qatlamda modelga kirmagan)",
        "warn_ph_layer": "pH ({ph:.2f}) > {lim} ({belgi}). Ushbu qatlamda ishqoriy sho'rlanish xavfi mavjud!",
        # --- ekin izohlari
        "izoh_ph": "pH={ph:.2f} ekin uchun yaroqsiz (qat'iy to'siq)",
        "izoh_ec": "Sho'rlanish: EC={ec:.2f} dS/m ≥ EC0={ec0:.2f} dS/m (qat'iy to'siq)",
        "izoh_esp": "ESP={esp:.1f}% > {lim}% (FAO 29, 15-jadval; qat'iy to'siq)",
        "izoh_temp": "Mavsum harorati {t:.1f} °C ekin uchun yaroqsiz (qat'iy to'siq)",
        "izoh_frost": "Sovuqsiz davr ekin uchun yetarli emas (qat'iy to'siq)",
        "izoh_limit": "Cheklovchi omil: {omil} (mu={mu:.2f})",
        "izoh_optimal": "Barcha omillar optimal darajada",
        "izoh_partial": " (ob-havo ma'lumoti to'liq emas: faqat tuproq bo'yicha baholandi)",
        # --- iqlim_model
        "land_sugoriladigan": "sug'oriladigan yer",
        "land_lalmi": "lalmi yer",
        "iq_manba": "Ekin talablari: FAO EcoCrop (R paketi Recocrop, ecocrop.rds). "
                    "Iqlim: ERA5-Land reanalizi (Copernicus C3S).",
        "iq_ffd_p10_missing": "sovuqsiz davrning 90% ishonchli (P10) qiymati faylda yo'q: o'rtacha qiymat ishlatildi "
                              "(iqlim fayllarini yangi skript bilan qayta quring)",
        "iq_ffd_missing": "sovuqsiz davr ma'lumoti yo'q: issiqsevar ekinlar uchun sovuqsiz omili hisobga olinmadi",
        "iq_fc_months": "Prognoz oylari (C3S ECMWF SEAS5, ~100 km, ansambl o'rtachasi, kuzatuv emas): {oylar}. "
                        "Prognoz noaniqligi katta; shu oylarga tayangan baholar taxminiy.",
        "iq_fc_failed": "Prognoz yuklanmadi: {note}",
        "iq_missing_months": "Ob-havo qatorida yetishmaydigan oylar: {oylar}. "
                             "Shu oylar mavsumiga kiradigan ekinlar faqat tuproq bo'yicha baholandi.",
        "iq_c_izoh": "GDD10 oylik o'rtacha haroratdan taxminiy hisoblangan (oddiy yil, fevral 28 kun); "
                     "ET0 Hargreaves-Samani; issiq kun: >35 C.",
        # --- main.py: iqlim xabarlari
        "note_annual": "Ekin tavsiyasi 1991-2020 ko'p yillik YILLIK iqlim me'yori (ERA5-Land, Copernicus) asosida hisoblandi; "
                       "joriy yil ma'lumoti tavsiyaga kirmaydi.",
        "note_observed": "Ekin tavsiyasi {davr} oralig'idagi (mavsum yili) KUZATILGAN ob-havo (ERA5-Land, Copernicus) "
                         "asosida hisoblandi; ko'p yillik me'yor ham, kelgusi oylar prognozi ham ishlatilmadi.",
        "note_forecast": "Ekin tavsiyasi {davr} mavsum yili uchun hisoblandi: {manba}. Prognoz taxminiy; prognoz ham, "
                         "kuzatuv ham bo'lmagan oylar mavsumidagi ekinlar faqat tuproq bo'yicha baholandi.",
        "note_no_crop": "Ob-havo ma'lumoti ({oylar}) birorta ham ekinning butun o'suv mavsumini qamramaydi - tavsiya "
                        "faqat tuproq ma'lumotlari bo'yicha hisoblandi.",
        "note_soilonly": "Ob-havo ma'lumotlari yuklanmadi - tavsiya faqat tuproq ma'lumotlari bo'yicha hisoblandi.",
        "src_observed": "kuzatilgan ob-havo {oylar} (ERA5-Land)",
        "src_forecast": "Copernicus C3S mavsumiy prognozi {oylar} (ECMWF SEAS5)",
        "src_none": "ob-havo yo'q",
        "detail_missing": "ob-havosi yo'q oylar (kalendar): {oylar}",
        "wx_no_data": "ob-havo ma'lumoti bu nuqta yoki davr uchun mavjud emas",
        "wx_bad": "ob-havo fayli o'qilmadi yoki formati kutilganga mos emas",
        "wx_generic": "ob-havo ma'lumotini olib bo'lmadi",
        "warn_partial_weather": "Ob-havo to'liq bo'lmagani uchun faqat tuproq bo'yicha baholangan ekinlar (ballari boshqa "
                                "ekinlar bilan to'liq solishtirilmaydi): {ekinlar}",
        # --- sho'rlanish bloki (javobda)
        "sal_none": "Sho'rlanish ma'lumoti yo'q",
        "sal_nearest": "eng yaqin ma'lumotli katak, {km:.1f} km",
        # --- xatolar
        "err_outside": "Koordinatalar O'zbekiston hududidan tashqarida",
        "err_generic": "Xatolik yuz berdi: {err}",
        "err_calc": "Tavsiyani hisoblab bo'lmadi: {err}",
        "err_no_soil": "Bu nuqtada SoilGrids tuproq ma'lumoti yo'q (suv, shahar yoki toshloq yer bo'lishi mumkin). "
                       "Boshqa nuqta tanlang.",
        "sg_rate_limit": "ISRIC so'rovlar limitiga yetildi. Bir daqiqadan keyin qayta urinib ko'ring.",
        "sg_timeout": "ISRIC SoilGrids serveri bilan bog'lanishda kechikish bor. Iltimos, 1-2 daqiqadan keyin qayta urinib ko'ring.",
        "sg_server_error": "ISRIC SoilGrids serveri vaqtincha ishlamayapti. 1-2 daqiqadan keyin qayta urinib ko'ring.",
        "sg_bad_response": "ISRIC SoilGrids kutilmagan javob qaytardi. Birozdan keyin qayta urinib ko'ring.",
    },
    "en": {
        "sm": "cm",
        "crop_Kuzgi bug'doy": "Winter wheat",
        "crop_G'o'za (paxta)": "Cotton",
        "crop_Makkajo'xori (don)": "Maize (grain)",
        "crop_Mosh (takroriy)": "Mung bean (second crop)",
        "crop_Yeryong'oq": "Groundnut (peanut)",
        "crop_Loviya": "Common bean",
        "crop_Soya": "Soybean",
        "crop_Kungaboqar": "Sunflower",
        "crop_Sabzi": "Carrot",
        "crop_Kartoshka": "Potato",
        # --- hybrid model (T08)
        "gib_crop_g'o'za": "Cotton",
        "gib_crop_kuzgi bug'doy": "Winter wheat",
        "gib_crop_makkajo'xori": "Maize",
        "gib_crop_sholi": "Rice",
        "gib_crop_kartoshka": "Potato",
        "gib_crop_beda": "Alfalfa",
        "gib_crop_kungaboqar": "Sunflower",
        "gib_crop_soya": "Soybean",
        "gib_crop_mosh": "Mung bean",
        "gib_crop_sabzi": "Carrot (spring)",
        "gib_crop_piyoz": "Onion (spring)",
        "gib_crop_pomidor": "Tomato (early)",
        "gib_crop_arpa": "Winter barley",
        "gib_crop_oq jo'xori": "Sorghum",
        "gib2_oc_kam": "low organic matter (carbon {oc} %, good level from {chegara} %): organic fertiliser and crop rotation help",
        "gib2_ogir": "heavy soil; this crop prefers light or medium loam",
        "gib2_yengil": "light soil; this crop does better on heavier soil",
        "gib2_suv": "only if water is sufficient (flood irrigation)",
        "gib2_shor_yuvish": "Strongly saline (EC {ec} dS/m): consider leaching before sowing",
        "gib2_sabab_ec": "saline soil",
        "gib2_sabab_ph_yuqori": "alkaline soil",
        "gib2_sabab_ph_past": "acid soil",
        "gib2_sabab_esp": "high sodium",
        "gib2_sabab_karbonat": "too much lime",
        "gib2_sabab_gips": "too much gypsum",
        "gib2_sabab_salqin": "season too cool",
        "gib2_sabab_issiq": "season too hot",
        "gib2_sabab_sovuqsiz": "frost-free period too short",
        "lab_kerak": "Enter at least pH or salinity",
        "lab_son": "{nom}: enter a number",
        "lab_oraliq": "{nom} must be between {a} and {b}",
        "lab_tur": "Unknown salinity type: {tur}",
        "lab_tekstura": "Unknown soil texture name: {x}",
        "yer_suv": "This place is a water body: {foiz} % of the marked area is water (2021 satellite map).",
        "yer_tog": "This place is a mountain slope: {foiz} % of the area is steeper than 20 %. Too steep for irrigated crops.",
        "yer_qisman_suv": "{foiz} % of the marked area is water.",
        "yer_qisman_tik": "{foiz} % of the marked area is very steep (slope above 20 %).",
        "lab_ec_oraliq": "Your analysis: EC {tur} = {ec}. Crop limits are given as ECe. With published conversion factors this corresponds to ECe {past}–{yuqori} ({manba}).",
        "lab_ece_sorang": "The rating of some crops changes within this range. Ask the laboratory for ECe to get a single result.",
        "lab_shor_ehtimol": "The soil may be strongly saline: check whether leaching is needed before planting.",
        "lab_ec_quruq": "Dry residue (%) cannot be converted reliably. Salinity was not used.",
        "lab_ec_bilmayman": "The salinity method is unknown, so it was not used. Ask the laboratory whether it is ECe.",
        "lab_ec_yoq": "Salinity was not entered and not used.",
        "lab_ph_yoq": "pH was not entered and not used.",
        "lab_iqlim_yoq": "No weather data for this place; the result uses soil only.",
        "lab_fayl": "The file could not be read. Use the template and save it as .xlsx.",
        "lab_katta": "The file is too large: up to 1 MB and {n} rows.",
        "lab_ustun": "The columns do not match the template. Download the template again.",
        "lab_bosh": "The file has no filled rows.",
        "lab_joy": "Unknown place: enter latitude and longitude or mark the field on the map",
        "gib_takroriy": "{nom} (second crop)",
        "gib_no_rainfed": "The hybrid model has no water factor for rainfed land yet: only irrigated land is calculated.",
        "gib_no_texture": "no source score for this texture class",
        "gib_ec_out_of_table": "EC above 16 dS/m: outside the regional table (Dukhovny, 2004); the last class value was used (ec_jadvaldan_tashqari)",
        "tex_1": "sand",
        "tex_2": "loamy sand",
        "tex_3": "sandy loam",
        "tex_4": "light loam",
        "tex_5": "medium loam",
        "tex_6": "heavy loam",
        "tex_7": "clay",
        "f_ph": "pH",
        "f_gumus": "humus",
        "f_tekstura": "texture",
        "f_ec": "soil salinity (EC)",
        "f_harorat": "temperature",
        "f_sovuqsiz": "frost-free period",
        "f_issiqlik": "heat stress",
        "f_suv": "water (precipitation)",
        "f_bdod": "bulk density",
        "f_azot": "nitrogen",
        "warn_soc": "{belgi}: humus missing, calculated from SOC (soc/10*1.724)",
        "warn_norm": "{belgi}: clay+sand+silt={s:.1f} (normalised to 100)",
        "warn_ph_profile": "Layers with pH > {lim}: {layers} cm. Salinity risk (see the separate EC warning)",
        "warn_ec_invalid": "EC value is invalid (not used in the model)",
        "warn_ec_missing": "EC data not available (not used in the model)",
        "warn_ec_invalid_layer": "EC value is invalid (not used in the model for this layer)",
        "warn_ec_missing_layer": "EC data not available (not used in the model for this layer)",
        "warn_ph_layer": "pH ({ph:.2f}) > {lim} ({belgi}). Risk of alkaline salinization in this layer!",
        "izoh_ph": "pH={ph:.2f} is unsuitable for the crop (critical threshold)",
        "izoh_ec": "Soil salinity: EC={ec:.2f} dS/m >= EC0={ec0:.2f} dS/m (critical threshold)",
        "izoh_esp": "ESP={esp:.1f}% > {lim}% (FAO 29, Table 15; critical threshold)",
        "izoh_temp": "Season temperature {t:.1f} °C is unsuitable for the crop (critical threshold)",
        "izoh_frost": "Frost-free period is not sufficient for the crop (critical threshold)",
        "izoh_limit": "Limiting factor: {omil} (mu={mu:.2f})",
        "izoh_optimal": "All factors are at an optimal level",
        "izoh_partial": " (weather data incomplete: assessed by soil only)",
        "land_sugoriladigan": "irrigated land",
        "land_lalmi": "rainfed land",
        "iq_manba": "Crop requirements: FAO EcoCrop (R package Recocrop, ecocrop.rds). "
                    "Climate: ERA5-Land reanalysis (Copernicus C3S).",
        "iq_ffd_p10_missing": "the 90% reliable (P10) frost-free period is not in the file: the mean value was used "
                              "(rebuild the climate files with the new script)",
        "iq_ffd_missing": "frost-free period data not available: the frost-free factor was not applied to "
                          "warm-season crops",
        "iq_fc_months": "Forecast months (C3S ECMWF SEAS5, ~100 km, ensemble mean, not observations): {oylar}. "
                        "Forecast uncertainty is high; scores relying on these months are approximate.",
        "iq_fc_failed": "Forecast could not be loaded.",
        "iq_missing_months": "Months missing from the weather series: {oylar}. "
                             "Crops whose season includes these months were assessed by soil only.",
        "iq_c_izoh": "GDD10 is approximated from monthly mean temperature (common year, February 28 days); "
                     "ET0 by Hargreaves-Samani; hot day: >35 C.",
        "note_annual": "The crop recommendation was computed from the 1991-2020 multi-year ANNUAL climate normal "
                       "(ERA5-Land, Copernicus); current-year data are not included.",
        "note_observed": "The crop recommendation was computed from OBSERVED weather (ERA5-Land, Copernicus) for {davr} "
                         "(crop year); neither the multi-year normal nor a forecast of coming months was used.",
        "note_forecast": "The crop recommendation was computed for the {davr} crop year: {manba}. The forecast "
                         "is approximate; crops whose season covers months with neither forecast nor observation were "
                         "assessed by soil only.",
        "note_no_crop": "Weather data ({oylar}) do not cover the whole growing season of any crop - the recommendation "
                        "was computed from soil data only.",
        "note_soilonly": "Weather data were not loaded - the recommendation was computed from soil data only.",
        "src_observed": "observed weather {oylar} (ERA5-Land)",
        "src_forecast": "Copernicus C3S seasonal forecast {oylar} (ECMWF SEAS5)",
        "src_none": "no weather data",
        "detail_missing": "months without weather data (calendar): {oylar}",
        "wx_no_data": "weather data not available for this point or period",
        "wx_bad": "weather data file is unreadable or has an unexpected format",
        "wx_generic": "weather data could not be obtained",
        "warn_partial_weather": "Because the weather data are incomplete, these crops were assessed by soil only (their "
                                "scores are not fully comparable with other crops): {ekinlar}",
        "sal_none": "Salinity data not available",
        "sal_nearest": "nearest cell with data, {km:.1f} km",
        "err_outside": "The coordinates are outside Uzbekistan",
        "err_generic": "An error occurred: {err}",
        "err_calc": "The recommendation could not be computed: {err}",
        "err_no_soil": "No SoilGrids soil data at this point (it may be water, a city or rocky ground). "
                       "Choose another point.",
        "sg_rate_limit": "The ISRIC request limit was reached. Try again in a minute.",
        "sg_timeout": "The connection to the ISRIC SoilGrids server is delayed. Please try again in 1-2 minutes.",
        "sg_server_error": "The ISRIC SoilGrids server is temporarily unavailable. Try again in 1-2 minutes.",
        "sg_bad_response": "ISRIC SoilGrids returned an unexpected response. Try again shortly.",
    },
}


def norm_lang(lang: Any) -> str:
    """Faqat "uz" | "en"; boshqasi (None, "xx", "EN" emas) -> "uz"."""
    return lang if lang in LANGS else "uz"


def tr(key: str, lang: Any = "uz", **kw: Any) -> str:
    """Kalit bo'yicha matn. en da yo'q -> o'zbekcha; umuman yo'q -> kalitning o'zi."""
    lang = norm_lang(lang)
    s = T[lang].get(key)
    if s is None:
        s = T["uz"].get(key, key)
    return s.format(**kw) if kw else s


def crop_name(ekin: str, lang: Any = "uz") -> str:
    """Ekin ko'rsatish nomi (ichki identifikator -> tilga qarab nom)."""
    return tr("crop_" + ekin, lang)
