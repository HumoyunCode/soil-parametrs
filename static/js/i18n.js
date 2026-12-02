/**
 * Interfeys tillari (uz | en). app.js dan OLDIN yuklanadi.
 * t(key, params), setLang(lang), getLang(), onLangChange(fn).
 * Serverdan keladigan matnlar (ekin nomlari, izohlar, xulosa) bu yerda tarjima qilinmaydi.
 */
(function (root) {
  "use strict";

  var STORAGE_KEY = "lang";
  var LANGS = ["uz", "en"];

  var I18N = {
    uz: {
      // ---- index.html (statik)
      page_title: "O'zbekiston Tuproq Qatlamlari Tahlili (SoilGrids GIS Portal)",
      brand_subtitle: "O'zbekiston Tuproq Resurslari va Qatlamlari Tahlili",
      lang_switch: "Til / Language",
      region_loading: "Yuklanmoqda...",
      region_choose: "-- Viloyatni tanlang --",
      ph_lat: "Kenglik (Lat)",
      ph_lon: "Uzunlik (Lon)",
      btn_analyze: "Tahlil",
      title_analyze: "Koordinatani tahlil qilish",
      title_csv: "Excel / CSV yuklab olish",
      title_json: "JSON formatida nusxalash",
      aria_close: "Yopish",
      map_hint: "Xaritadan istalgan nuqtani bosing yoki belgini kerakli dalaga suring",
      hud_lat: "Kenglik",
      hud_lon: "Uzunlik",
      source_live: "● Jonli ISRIC SoilGrids",
      source_loading_note: "Ma'lumotlar ISRIC SoilGrids v2.0 REST API orqali yuklanmoqda...",
      depth_layer: "Chuqurlik qatlami",
      humus_stock_init: "~32.4 t/ga zaxira",
      tab_0_5: "0 - 5 sm",
      tab_5_15: "5 - 15 sm",
      tab_15_30: "15 - 30 sm",
      tab_30_60: "30 - 60 sm",
      tab_60_100: "60 - 100 sm",
      tab_composite: "0 - 30 sm (Haydalma)",
      title_composite: "0-30 sm haydalma qatlam o'rtachasi",
      tab_table: "Jadval",
      title_table: "Barcha qatlamlar jadvali",
      m_ph: "Tuproq Muhiti (pH)",
      m_humus: "Gumus miqdori (SOM)",
      u_humus: "% chirindi",
      m_soc: "Organik Uglerod (SOC)",
      m_n: "Umumiy Azot (N)",
      m_cec: "Kation almashinuvi (CEC)",
      m_bd: "Tuproq Zichligi",
      u_bd: "g/sm³",
      m_ec: "Sho'rlanish (EC)",
      b_ph_init: "Neytral",
      b_humus_init: "O'rtacha",
      b_soc: "Chirindi asosi",
      b_n: "Makroelement",
      b_cec: "Buferlik qobiliyati",
      b_bd: "Normal zichlik",
      no_data: "Ma'lumot yo'q",
      th_layer: "Qatlam",
      th_soc: "SOC (g/kg)",
      th_humus: "Gumus (%)",
      th_n: "N (g/kg)",
      th_clay: "Loy (%)",
      th_sand: "Qum (%)",
      th_silt: "Chang (%)",
      th_bd: "Zichlik",
      rec_title: "Ekinlar Mosligi va Tavsiyalar",
      rec_subtitle_init: "Tanlangan qatlam: 0–5 sm bo'yicha",
      method_default: "Faziy-Kosinus",
      method_climate: "Tuproq + iqlim",
      land_label: "Yer turi:",
      land_irrigated: "Sug'oriladigan",
      land_rainfed: "Lalmi",
      weather_label: "Ob-havo:",
      davr_observed: "Kuzatilgan mavsum",
      davr_forecast: "Prognoz bilan (6 oy)",
      model_label: "Model:",
      model_cosine: "Kosinus",
      model_hybrid: "Gibrid (yangi)",
      method_hybrid: "Gibrid (Veto + Libix + WGM)",
      gib_banner: "Gibrid model: γ = {gamma}, vaqtinchalik, kalibrlanmagan",
      gib_only_030: "Gibrid model faqat 0–30 sm qatlam uchun",
      gib_weights: "teng (mavjud omillar bo'yicha)",
      gib_st_ok: "Yaroqli",
      gib_st_limited: "Cheklangan",
      gib_st_bad: "Yaroqsiz",
      gib_st_na: "Hisoblanmadi",
      gib_note_veto: "Yaroqsiz: {factor} chegaradan tashqarida",
      gib_note_limit: "Cheklovchi omil: {factor} (μ = {mu})",
      gib_note_missing: "Ma'lumot yo'q: {factors}",
      gib_note_no_param: "Bu ekin uchun parametr yo'q: {factors}",
      gib_f_ph: "pH",
      gib_f_gumus: "gumus",
      gib_f_tekstura: "tekstura",
      gib_f_ec: "sho'rlanish (EC)",
      gib_f_harorat: "mavsum harorati",
      gib_f_sovuqsiz: "sovuqsiz davr",
      gib_f_issiqlik: "issiqlik stressi",
      f_ph: "O'rtacha pH:",
      f_humus: "Gumus:",
      f_texture: "Tekstura:",
      f_weights: "Vaznlar:",
      weights_init: "pH - / Gumus - / Tek -",
      crops_computing: "Ekinlar mosligi hisoblanmoqda...",
      toggle_all: "Barcha ekinlarni ko'rish",
      weather_title: "Ob-havo va iqlim (ERA5-Land)",
      weather_idle: "Nuqta tanlanganda ob-havo ma'lumotlari yuklanadi.",
      tex_title: "Tuproq Mexanik Tarkibi (Tekstura)",
      tex_name_init: "O'rta qumoq (Loam)",
      tex_cat_init: "Optimal",
      bar_clay: "Loy / Gil",
      bar_sand: "Qum",
      bar_silt: "Chang / Soz",
      leg_clay: "Loy (Clay)",
      leg_sand: "Qum (Sand)",
      leg_silt: "Chang (Silt)",
      chart_title: "Qatlamlar Profili Dinamikasi",
      chart_sub: "Chuqurlashgan sari o'zgarish",
      btn_print: "Chop etish (PDF)",
      loading_title: "Tuproq qatlamlari ma'lumotlari olinmoqda...",
      loading_sub: "SoilGrids v2.0 & O'zbekiston GIS bazasi",
      loading_delayed: "ISRIC serveri javobi kechikmoqda, iltimos kuting (1 daqiqagacha)...",
      // ---- app.js
      err_no_soil: "Bu nuqtada tuproq ma'lumoti yo'q (shahar, suv yoki toshloq yer). Yaqindagi ekin maydonini tanlang.",
      err_server_default: "Server xatoligi yuz berdi",
      err_soil_failed: "Tuproq ma'lumotlarini olishda xatolik yuz berdi.",
      err_timeout: "Server javob bermadi. Qayta urinib ko'ring.",
      err_connect: "Serverga ulanib bo'lmadi. Iltimos qayta urining.",
      err_csv_default: "CSV faylni yuklab olishda xatolik yuz berdi",
      alert_coords: "Iltimos, to'g'ri raqamli koordinatalarni kiriting!",
      alert_json_copied: "Tuproq tahlili JSON formatida buferga (clipboard) nusxalandi!",
      marker_title: "Tanlangan tuproq nuqtasi (Suring yoki bosing)",
      base_sat: "🛰️ Sun'iy yo'ldosh (Esri)",
      base_dark: "🗺️ Qorong'u rejim (Dark Matter)",
      base_topo: "🏔️ Relyef / Topografik",
      base_osm: "🚗 Standart ko'cha (OSM)",
      w_ph: "pH",
      w_humus: "Gumus",
      w_tex: "Tek",
      w_ec: "EC",
      w_bd: "Zichlik",
      w_n: "Azot",
      w_temp: "Harorat",
      w_frostfree: "Sovuqsiz",
      w_water: "Suv",
      sal_none: "Sho'rlanish ma'lumoti yo'q",
      sal_line: "Sho'rlanish (0-30 sm): EC {ec} dS/m, ESP {esp} %",
      sal_approx: "taxminiy (HWSD v2.0, ~1 km)",
      sal_nearest: "eng yaqin ma'lumotli katak, {km} km",
      sal_share: "Maydonning {pct}% ida kuchli sho'rlanish ehtimoli (EC ≥ 4 dS/m)",
      tex_clay: "Gilli tuproq", texcat_clay: "Og'ir mexanik tarkibli",
      tex_sandy_clay: "Qumli gilli tuproq", texcat_sandy_clay: "Og'ir",
      tex_silty_clay: "Sozli gilli tuproq", texcat_silty_clay: "Og'ir sozli",
      tex_sandy_clay_loam: "Qumloq og'ir qumoq", texcat_sandy_clay_loam: "O'rta-og'ir qumloq",
      tex_clay_loam: "Og'ir qumoq", texcat_clay_loam: "Og'ir qumoq",
      tex_silty_clay_loam: "Sozloq og'ir qumoq", texcat_silty_clay_loam: "O'rta-og'ir sozloq",
      tex_sand: "Qumli tuproq", texcat_sand: "O'ta engil qum",
      tex_loamy_sand: "Qumloq tuproq", texcat_loamy_sand: "Engil qumloq",
      tex_sandy_loam: "Engil qumoq", texcat_sandy_loam: "Engil mexanik tarkibli",
      tex_loam: "O'rta qumoq", texcat_loam: "O'rta mexanik tarkibli (Optimal)",
      tex_silt_loam: "Sozli qumoq", texcat_silt_loam: "O'rta qumoq",
      tex_silt: "Changli soz", texcat_silt: "Changli engil",
      tex_display: "{name} ({usda})",
      tex_insufficient: "Ma'lumot yetarli emas",
      texture_class: "{n}-sinf",
      ec_vh: "Juda kuchli",
      ec_h: "Kuchli",
      ec_m: "O'rtacha",
      ec_l: "Kuchsiz",
      ec_none: "Sho'rlanmagan",
      ec_note_ok: "HWSD v2.0, ~1 km, taxminiy",
      ec_note_deep: "HWSD faqat 0–40 sm",
      ec_note_none: "HWSD v2.0 ma'lumoti yo'q",
      layer_not_calc: "Bu qatlam uchun hisoblanmadi: {reason}",
      layer_insufficient: "0-30 sm ma'lumotlari yetarli emas",
      layer_no_data: "Bu qatlam uchun ma'lumot yo'q",
      reason_default: "ushbu qatlam uchun ma'lumotlar to'liq emas",
      ph_neutral: "Neytral",
      ph_acid: "Kislotali",
      ph_weak_alk: "Kuchsiz ishqoriy",
      ph_alk: "O'rtacha/Kuchli ishqoriy",
      hum_avg: "O'rtacha chirindi",
      hum_vlow: "Juda kam gumus",
      hum_low: "Kam gumus",
      hum_high: "Yuqori gumus",
      humus_stock: "~{stock} t/ga qatlam zaxirasi",
      ch_ph: "pH darajasi",
      ch_humus: "Gumus miqdori (%)",
      ch_n: "Umumiy Azot (g/kg)",
      ch_ph_axis: "pH birligi",
      ch_som_axis: "Gumus (%) / Azot (g/kg)",
      note_other_layer: "Bu qatlam faqat tuproq ma'lumotlari bo'yicha baholandi (iqlim hisobga olinmadi). Iqlim bilan hisoblangan tavsiya uchun \"{tab}\" qatlamini tanlang.",
      note_loading: "Iqlim ma'lumotlari bilan hisoblanmoqda...",
      note_active: "{message} Yer turi: {land}.",
      land_name_rainfed: "lalmi",
      land_name_irrigated: "sug'oriladigan",
      soilonly_note: "Ob-havo ma'lumotlari yuklanmadi - tavsiya faqat tuproq ma'lumotlari bo'yicha hisoblandi.",
      weather_unavailable: "Ob-havo ma'lumotlari yuklanmadi",
      wx_year_unavailable: "Joriy yil: ob-havo ma'lumotlari yuklanmadi",
      wx_loading: "Ob-havo ma'lumotlari yuklanmoqda...",
      wx_current_year: "Joriy yil",
      wx_normals_head: "1991–2020 me'yor (yillik)",
      wx_cell: "Katak markazi: {lat}, {lon}{elev}",
      wx_elev: ", balandlik ~{m} m",
      wr_t_mean: "O'rtacha harorat",
      wr_precip: "Yog'in",
      wr_et0: "ET₀ (Hargreaves)",
      wr_balance: "Suv balansi (yog'in − ET₀)",
      wr_gdd: "Faol harorat yig'indisi (GDD, 10°C)",
      wr_ffd: "Sovuqsiz davr (o'rtacha)",
      wr_ffd_p10: "Sovuqsiz davr (10 yilning 9 tasida kafolat)",
      wr_hot: "Issiq kunlar (>35°C)",
      u_degc: "°C",
      u_mm: "mm",
      u_gdd: "°C·kun",
      u_day: "kun",
      mr_t: "Harorat, °C",
      mr_p: "Yog'in, mm",
      mr_e: "ET₀, mm",
      mr_h: "Issiq kunlar (>35°C)",
      mon_1: "Yan", mon_2: "Fev", mon_3: "Mar", mon_4: "Apr", mon_5: "May", mon_6: "Iyn",
      mon_7: "Iyl", mon_8: "Avg", mon_9: "Sen", mon_10: "Okt", mon_11: "Noy", mon_12: "Dek",
      wk_monthly: "Oylar bo'yicha (joriy yil)",
      fc_sub: "Prognoz (keyingi {n} oy)",
      fc_default_name: "C3S mavsumiy prognozi",
      fc_init: "boshlanish",
      fc_cell: "katak",
      chip_ec: "EC μ: {v}",
      chip_temp: "Harorat μ: {v}",
      chip_frostfree: "Sovuqsiz μ: {v}",
      chip_water: "Suv μ: {v}",
      chips_ind: "GDD10: {gdd}, ET0: {et0} mm, P−ET0: {bal} mm, issiq kunlar: {hot} (ko'rsatkich, ballga kirmaydi)",
      chips_ind_title: "ko'rsatkich, ballga kirmaydi",
      chips_title: "Iqlim omillari (FAO EcoCrop talablari, ERA5-Land, kuzatilgan mavsum)",
      rec_subtitle: "Tanlangan qatlam: {depth} bo'yicha",
      badge_mod: "O'rtacha",
      badge_opt: "Optimal",
      badge_low: "Past",
      badge_rej: "Yaroqsiz",
      crop_chips_title: "Sim_w (Kosinus): {sim}, Λ (Libix min): {libix}, S_final: {s}",
      crops_not_computed: "Ekinlar mosligi hisoblanmadi",
      toggle_less: "Kamroq ko'rsatish (Top 4)",
      toggle_all_n: "Barcha ekinlarni ko'rish ({n})"
    },
    en: {
      page_title: "Soil Layers Analysis of Uzbekistan (SoilGrids GIS Portal)",
      brand_subtitle: "Soil Resources and Soil Layers Analysis of Uzbekistan",
      lang_switch: "Til / Language",
      region_loading: "Loading...",
      region_choose: "-- Select a region --",
      ph_lat: "Latitude (Lat)",
      ph_lon: "Longitude (Lon)",
      btn_analyze: "Analyze",
      title_analyze: "Analyze the coordinates",
      title_csv: "Download Excel / CSV",
      title_json: "Copy as JSON",
      aria_close: "Close",
      map_hint: "Click any point on the map or drag the marker to the field you need",
      hud_lat: "Latitude",
      hud_lon: "Longitude",
      source_live: "● Live ISRIC SoilGrids",
      source_loading_note: "Data is being loaded via the ISRIC SoilGrids v2.0 REST API...",
      depth_layer: "Depth layer",
      humus_stock_init: "~32.4 t/ha stock",
      tab_0_5: "0 - 5 cm",
      tab_5_15: "5 - 15 cm",
      tab_15_30: "15 - 30 cm",
      tab_30_60: "30 - 60 cm",
      tab_60_100: "60 - 100 cm",
      tab_composite: "0 - 30 cm (Topsoil)",
      title_composite: "Weighted average of the 0-30 cm topsoil layer",
      tab_table: "Table",
      title_table: "Table of all layers",
      m_ph: "Soil Reaction (pH)",
      m_humus: "Humus content (SOM)",
      u_humus: "% organic matter",
      m_soc: "Organic Carbon (SOC)",
      m_n: "Total Nitrogen (N)",
      m_cec: "Cation Exchange (CEC)",
      m_bd: "Bulk Density",
      u_bd: "g/cm³",
      m_ec: "Soil salinity (EC)",
      b_ph_init: "Neutral",
      b_humus_init: "Medium",
      b_soc: "Basis of humus",
      b_n: "Macronutrient",
      b_cec: "Buffering capacity",
      b_bd: "Normal density",
      no_data: "No data",
      th_layer: "Layer",
      th_soc: "SOC (g/kg)",
      th_humus: "Humus (%)",
      th_n: "N (g/kg)",
      th_clay: "Clay (%)",
      th_sand: "Sand (%)",
      th_silt: "Silt (%)",
      th_bd: "Density",
      rec_title: "Crop Suitability and Recommendations",
      rec_subtitle_init: "Selected layer: 0–5 cm",
      method_default: "Fuzzy-Cosine",
      method_climate: "Soil + climate",
      land_label: "Land type:",
      land_irrigated: "Irrigated",
      land_rainfed: "Rainfed",
      weather_label: "Weather:",
      davr_observed: "Observed season",
      davr_forecast: "With forecast (6 months)",
      model_label: "Model:",
      model_cosine: "Cosine",
      model_hybrid: "Hybrid (new)",
      method_hybrid: "Hybrid (Veto + Libix + WGM)",
      gib_banner: "Hybrid model: γ = {gamma}, provisional, not calibrated",
      gib_only_030: "The hybrid model is for the 0–30 cm layer only",
      gib_weights: "equal (over available factors)",
      gib_st_ok: "Suitable",
      gib_st_limited: "Limited",
      gib_st_bad: "Unsuitable",
      gib_st_na: "Not calculated",
      gib_note_veto: "Unsuitable: {factor} is out of range",
      gib_note_limit: "Limiting factor: {factor} (μ = {mu})",
      gib_note_missing: "No data: {factors}",
      gib_note_no_param: "No parameter for this crop: {factors}",
      gib_f_ph: "pH",
      gib_f_gumus: "humus",
      gib_f_tekstura: "texture",
      gib_f_ec: "salinity (EC)",
      gib_f_harorat: "season temperature",
      gib_f_sovuqsiz: "frost-free period",
      gib_f_issiqlik: "heat stress",
      f_ph: "Mean pH:",
      f_humus: "Humus:",
      f_texture: "Texture:",
      f_weights: "Weights:",
      weights_init: "pH - / Humus - / Tex -",
      crops_computing: "Calculating crop suitability...",
      toggle_all: "Show all crops",
      weather_title: "Weather and climate (ERA5-Land)",
      weather_idle: "Weather data is loaded when a point is selected.",
      tex_title: "Soil Mechanical Composition (Texture)",
      tex_name_init: "Loam",
      tex_cat_init: "Optimal",
      bar_clay: "Clay",
      bar_sand: "Sand",
      bar_silt: "Silt",
      leg_clay: "Clay",
      leg_sand: "Sand",
      leg_silt: "Silt",
      chart_title: "Layer Profile Dynamics",
      chart_sub: "Change with depth",
      btn_print: "Print (PDF)",
      loading_title: "Soil layer data is being retrieved...",
      loading_sub: "SoilGrids v2.0 & Uzbekistan GIS database",
      loading_delayed: "The ISRIC server is slow to respond, please wait (up to 1 minute)...",
      err_no_soil: "No soil data at this point (city, water or rocky ground). Select a nearby cropland.",
      err_server_default: "A server error occurred",
      err_soil_failed: "An error occurred while retrieving soil data.",
      err_timeout: "The server did not respond. Please try again.",
      err_connect: "Could not connect to the server. Please try again.",
      err_csv_default: "An error occurred while downloading the CSV file",
      alert_coords: "Please enter valid numeric coordinates!",
      alert_json_copied: "The soil analysis was copied to the clipboard as JSON!",
      marker_title: "Selected soil point (drag or click)",
      base_sat: "🛰️ Satellite (Esri)",
      base_dark: "🗺️ Dark mode (Dark Matter)",
      base_topo: "🏔️ Relief / Topographic",
      base_osm: "🚗 Standard street (OSM)",
      w_ph: "pH",
      w_humus: "Humus",
      w_tex: "Tex",
      w_ec: "EC",
      w_bd: "Density",
      w_n: "Nitrogen",
      w_temp: "Temperature",
      w_frostfree: "Frost-free",
      w_water: "Water",
      sal_none: "No salinity data",
      sal_line: "Soil salinity (0-30 cm): EC {ec} dS/m, ESP {esp} %",
      sal_approx: "approximate (HWSD v2.0, ~1 km)",
      sal_nearest: "nearest cell with data, {km} km",
      sal_share: "{pct}% of the area has a probability of strong salinity (EC ≥ 4 dS/m)",
      tex_clay: "Clay", texcat_clay: "Heavy texture",
      tex_sandy_clay: "Sandy clay", texcat_sandy_clay: "Heavy",
      tex_silty_clay: "Silty clay", texcat_silty_clay: "Heavy silty",
      tex_sandy_clay_loam: "Sandy clay loam", texcat_sandy_clay_loam: "Medium-heavy sandy",
      tex_clay_loam: "Clay loam", texcat_clay_loam: "Heavy loam",
      tex_silty_clay_loam: "Silty clay loam", texcat_silty_clay_loam: "Medium-heavy silty",
      tex_sand: "Sand", texcat_sand: "Very light sand",
      tex_loamy_sand: "Loamy sand", texcat_loamy_sand: "Light sandy",
      tex_sandy_loam: "Sandy loam", texcat_sandy_loam: "Light texture",
      tex_loam: "Loam", texcat_loam: "Medium texture (Optimal)",
      tex_silt_loam: "Silt loam", texcat_silt_loam: "Medium loam",
      tex_silt: "Silt", texcat_silt: "Light silty",
      tex_display: "{name}",
      tex_insufficient: "Insufficient data",
      texture_class: "class {n}",
      ec_vh: "Very strong",
      ec_h: "Strong",
      ec_m: "Moderate",
      ec_l: "Slight",
      ec_none: "Non-saline",
      ec_note_ok: "HWSD v2.0, ~1 km, approximate",
      ec_note_deep: "HWSD covers 0–40 cm only",
      ec_note_none: "No HWSD v2.0 data",
      layer_not_calc: "Not calculated for this layer: {reason}",
      layer_insufficient: "Not enough data for 0-30 cm",
      layer_no_data: "No data for this layer",
      reason_default: "the data for this layer is incomplete",
      ph_neutral: "Neutral",
      ph_acid: "Acidic",
      ph_weak_alk: "Slightly alkaline",
      ph_alk: "Moderately/Strongly alkaline",
      hum_avg: "Medium humus",
      hum_vlow: "Very low humus",
      hum_low: "Low humus",
      hum_high: "High humus",
      humus_stock: "~{stock} t/ha layer stock",
      ch_ph: "pH level",
      ch_humus: "Humus content (%)",
      ch_n: "Total Nitrogen (g/kg)",
      ch_ph_axis: "pH units",
      ch_som_axis: "Humus (%) / Nitrogen (g/kg)",
      note_other_layer: "This layer was assessed from soil data only (climate not taken into account). For a recommendation that includes climate, select the \"{tab}\" layer.",
      note_loading: "Calculating with climate data...",
      note_active: "{message} Land type: {land}.",
      land_name_rainfed: "rainfed",
      land_name_irrigated: "irrigated",
      soilonly_note: "Weather data not loaded - the recommendation was calculated from soil data only.",
      weather_unavailable: "Weather data not loaded",
      wx_year_unavailable: "Current year: weather data not loaded",
      wx_loading: "Weather data is loading...",
      wx_current_year: "Current year",
      wx_normals_head: "1991–2020 normal (annual)",
      wx_cell: "Cell center: {lat}, {lon}{elev}",
      wx_elev: ", elevation ~{m} m",
      wr_t_mean: "Mean temperature",
      wr_precip: "Precipitation",
      wr_et0: "ET₀ (Hargreaves)",
      wr_balance: "Water balance (precipitation − ET₀)",
      wr_gdd: "Growing degree days (GDD, 10°C)",
      wr_ffd: "Frost-free period (mean)",
      wr_ffd_p10: "Frost-free period (guaranteed in 9 of 10 years)",
      wr_hot: "Hot days (>35°C)",
      u_degc: "°C",
      u_mm: "mm",
      u_gdd: "°C·day",
      u_day: "days",
      mr_t: "Temperature, °C",
      mr_p: "Precipitation, mm",
      mr_e: "ET₀, mm",
      mr_h: "Hot days (>35°C)",
      mon_1: "Jan", mon_2: "Feb", mon_3: "Mar", mon_4: "Apr", mon_5: "May", mon_6: "Jun",
      mon_7: "Jul", mon_8: "Aug", mon_9: "Sep", mon_10: "Oct", mon_11: "Nov", mon_12: "Dec",
      wk_monthly: "By month (current year)",
      fc_sub: "Forecast (next {n} months)",
      fc_default_name: "C3S seasonal forecast",
      fc_init: "initialized",
      fc_cell: "cell",
      chip_ec: "EC μ: {v}",
      chip_temp: "Temperature μ: {v}",
      chip_frostfree: "Frost-free μ: {v}",
      chip_water: "Water μ: {v}",
      chips_ind: "GDD10: {gdd}, ET0: {et0} mm, P−ET0: {bal} mm, hot days: {hot} (indicator, not included in the score)",
      chips_ind_title: "indicator, not included in the score",
      chips_title: "Climate factors (FAO EcoCrop requirements, ERA5-Land, observed season)",
      rec_subtitle: "Selected layer: {depth}",
      badge_mod: "Moderate",
      badge_opt: "Optimal",
      badge_low: "Low",
      badge_rej: "Unsuitable",
      crop_chips_title: "Sim_w (Cosine): {sim}, Λ (Liebig min): {libix}, S_final: {s}",
      crops_not_computed: "Crop suitability was not calculated",
      toggle_less: "Show fewer (Top 4)",
      toggle_all_n: "Show all crops ({n})"
    }
  };

  var currentLang = "uz";
  var listeners = [];

  function has(o, k) { return Object.prototype.hasOwnProperty.call(o, k); }
  function normLang(l) { return LANGS.indexOf(l) >= 0 ? l : "uz"; }

  function t(key, params) {
    var s;
    var en = I18N.en, uz = I18N.uz;
    if (currentLang === "en" && has(en, key)) s = en[key];
    else if (has(uz, key)) s = uz[key];
    else return String(key);
    if (params) {
      s = s.replace(/\{(\w+)\}/g, function (m, name) {
        return has(params, name) && params[name] !== undefined && params[name] !== null ? String(params[name]) : m;
      });
    }
    return s;
  }

  function getLang() { return currentLang; }

  function readUrlLang() {
    try {
      var search = (root.location && root.location.search) || "";
      var m = /[?&]lang=([^&#]*)/.exec(search);
      return m ? decodeURIComponent(m[1]) : null;
    } catch (e) { return null; }
  }

  function readStoredLang() {
    try { return root.localStorage ? root.localStorage.getItem(STORAGE_KEY) : null; } catch (e) { return null; }
  }

  function detectLang() {
    var cand = [readUrlLang(), readStoredLang()];
    for (var i = 0; i < cand.length; i++) {
      if (LANGS.indexOf(cand[i]) >= 0) return cand[i];
    }
    return "uz";
  }

  function applyDom() {
    var d = root.document;
    if (!d) return;
    try { if (d.documentElement) d.documentElement.lang = currentLang; } catch (e) { /* e'tiborsiz */ }
    if (typeof d.querySelectorAll !== "function") return;
    d.querySelectorAll("[data-i18n]").forEach(function (el) {
      el.textContent = t(el.getAttribute("data-i18n"));
    });
    // format: "attr:kalit;attr2:kalit2"
    d.querySelectorAll("[data-i18n-attr]").forEach(function (el) {
      String(el.getAttribute("data-i18n-attr") || "").split(";").forEach(function (pair) {
        var i = pair.indexOf(":");
        if (i <= 0) return;
        el.setAttribute(pair.slice(0, i).trim(), t(pair.slice(i + 1).trim()));
      });
    });
    d.querySelectorAll("[data-set-lang]").forEach(function (el) {
      var on = el.getAttribute("data-set-lang") === currentLang;
      if (el.classList) { if (on) el.classList.add("active"); else el.classList.remove("active"); }
      el.setAttribute("aria-pressed", on ? "true" : "false");
    });
  }

  function setLang(lang) {
    currentLang = normLang(lang);
    try { if (root.localStorage) root.localStorage.setItem(STORAGE_KEY, currentLang); } catch (e) { /* saqlanmadi */ }
    applyDom();
    listeners.slice().forEach(function (fn) {
      try { fn(currentLang); } catch (e) { if (root.console) root.console.error(e); }
    });
    return currentLang;
  }

  function onLangChange(fn) { if (typeof fn === "function") listeners.push(fn); }

  currentLang = detectLang();
  applyDom();
  if (root.document && root.document.readyState === "loading" && typeof root.document.addEventListener === "function") {
    root.document.addEventListener("DOMContentLoaded", applyDom);
  }

  root.I18N = I18N;
  root.t = t;
  root.setLang = setLang;
  root.getLang = getLang;
  root.onLangChange = onLangChange;
  if (typeof module !== "undefined" && module.exports) {
    module.exports = { I18N: I18N, t: t, setLang: setLang, getLang: getLang, onLangChange: onLangChange };
  }
})(typeof globalThis !== "undefined" ? globalThis : (typeof window !== "undefined" ? window : this));
