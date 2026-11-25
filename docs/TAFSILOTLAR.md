# Tafsilotlar

Eski README.md (commit da0d77f) dan o'zgartirilmasdan ko'chirilgan matn, bo'limlarga ajratilgan.

## 1. API

**Ekin tavsiyasi standart holda MAVSUM YILI ob-havosidan hisoblanadi**: (Y-1)-oktyabr ... Y-sentyabr oralig'idagi
KUZATILGAN oylik harorat va yog'in (masalan 2026 uchun 2025-oktyabr ... 2026-sentyabr). Kuzgi bug'doy oktyabrda ekiladi,
yozgi ekinlar aprel-sentyabrda, shuning uchun bitta 12 oylik oyna hamma ekin mavsumini qoplaydi.
Ko'p yillik me'yor ham, kelgusi oylar prognozi ham **ishlatilmaydi** (foydalanuvchiga shu aytiladi).
Ob-havo yoki ba'zi oylar yo'q bo'lsa: shu oyga bog'liq ekin faqat tuproq bo'yicha baholanadi va bu izohda/ogohlantirishda yoziladi;
hech qanday qiymat to'qilmaydi.

`GET /api/recommend?lat=..&lon=..&yer_turi=sugoriladigan|lalmi[&davr=kuzatuv|meyor]` - `davr=meyor` ixtiyoriy eski rejim
(1991-2020 me'yori; `--target normals` fayli kerak, juda uzoq yuklanadi).

`GET /api/weather?lat=..&lon=..` tanlangan nuqta uchun: **recent** (joriy yil, 1-yanvardan oxirgi to'liq oygacha, oylik
qatorlar bilan) va, agar fayl bo'lsa, **normals** (1991-2020).

Ko'rsatkichlar: o'rtacha harorat, yog'in, ET0, yog'in-ET0, GDD (10 °C dan, aprel-oktabr), sovuqsiz davr kunlari, Tmax>35 °C kunlar.
Har katak uchun oylik qatorlar `mon`: `t` (harorat), `p` (yog'in), `e` (ET0, mm), `h` (Tmax>35 °C kunlar).
Sovuqsiz davr: joriy yil faylida oxirgi bahorgi sovuqdan oxirgi to'liq oygacha (kuzgi sovuq hali kelmagan bo'lsa qiymat
pastdan baho: `frost_free_ongoing`). Me'yor rejimida `frost_free_days_p10` (10 yilning 9 tasida kafolat) ishlatiladi.

### /api/soil va /api/export/csv

main.py asosida yozildi (2026-11-25).

Ikkala endpoint uchun umumiy qoidalar:
- Parametrlar: `lat` (majburiy, 37.0–46.0) va `lon` (majburiy, 55.0–74.0). Diapazondan tashqari qiymatga FastAPI 422 qaytaradi.
- Nuqta O'zbekiston chegarasidan (3 km buferli) tashqarida bo'lsa: 422, `detail` = "Koordinatalar O'zbekiston hududidan tashqarida".
- Tuproq `soil_service.get_cached_soil_profile` orqali olinadi (koordinatalar 4 xonagacha yaxlitlangan kalit bo'yicha TTL kesh). Faqat muvaffaqiyatli natija keshlanadi.
- Xatolar: `NoSoilDataError` -> 404; `SoilGridsUnavailable` -> `rate_limit` 429, `timeout`/`server_error`/`bad_response` 503; boshqa istisno -> 500.

**`GET /api/soil?lat=..&lon=..[&lang=uz|en]`**
- Qo'shimcha parametr `lang` (standart `uz`). `uz` bo'lmasa, `assessment` bo'limi shu tilda keshdan qayta hisoblanadi (tarmoq so'rovi yo'q).
- Javob: `{"status": "success", "lat": ..., "lon": ..., "data": <profil>}`.
- `data` (profil) maydonlari:
  - `coordinates`: `{lat, lon}`.
  - `layers`: chuqurlik (`"0-5cm"`, `"5-15cm"`, `"15-30cm"`, `"30-60cm"`, `"60-100cm"`) -> xossa -> `{value, unit, display}`. Xossalar: `phh2o` (pH), `soc` (g/kg), `gumus` (%, `soc*1.724/10`), `clay`, `sand`, `silt` (%), `nitrogen` (g/kg), `cec` (cmol(+)/kg), `bdod` (g/sm3). Qiymati yo'q xossa qatlamda bo'lmaydi.
  - `salinity`: `{"available": true, ec_0_30, esp_0_30, saline_share_pct, ec_d1, ec_d2, esp_d1, esp_d2, smu_id, masofa_km, manba, izoh}` yoki `{"available": false, "message": "Sho'rlanish ma'lumoti yo'q"}` (HWSD).
  - `assessment`: `ph`, `humus` (har biri `value`, `grade`, `status`, `advice`), `nitrogen` (`value`, `status`), `texture`, `recommended_crops`, `crop_suitability`, `weighted_profile`, `crop_warnings`, `recommendations_by_depth`, `recommendation_errors`, `weights`.
  - `zone_name`, `source` (`isric_raster` yoki `isric_live`), `source_note`, `depths`.

**`GET /api/export/csv?lat=..&lon=..`**
- Javob: `text/csv`, UTF-8 BOM bilan (Excel uchun), `Content-Disposition: attachment; filename="tuproq_profili_<lat 4 xona>_<lon 4 xona>.csv"`.
- Har bir chuqurlik uchun bitta qator (`DEPTHS` tartibida: 0-5cm ... 60-100cm).
- Ustunlar: `Qatlam (Chuqurlik)`, `pH (H2O)`, `Organik uglerod (g/kg)`, `Gumus (%)`, `Loy / Gil (%)`, `Qum (%)`, `Chang / Soz (%)`, `Umumiy Azot (g/kg)`, `CEC (cmol(+)/kg)`, `Zichlik (g/sm3)`, `source`, `ec_0_30_dS_m`, `esp_0_30_pct`.
- Qatlamda qiymat yo'q bo'lsa katakka `-` yoziladi. `ec_0_30_dS_m` va `esp_0_30_pct` sho'rlanish ma'lumoti bo'lmasa bo'sh katak bo'ladi. Ular barcha qatorlarda bir xil (0–30 sm qiymati).
- Xatolik matni: 500 holatida `detail` = "CSV eksport qilishda xatolik yuz berdi: ...".

## 2. CDS sozlash va ERA5 eslatmalari

### Ma'lumot qanday olinadi
Veb-ilova Copernicus CDS ga **so'rov yubormaydi** (CDS so'rovlari navbat bilan ishlaydi). Ko'rsatkichlar oldindan
`scripts/build_climatology.py` bilan hisoblanib, `climate_data/` papkasiga yoziladi, `weather_service.py` shu fayllarni o'qiydi:

| Fayl | Mazmuni | Qachon qurish |
|---|---|---|
| `climate_data/recent_<Y>.json.gz` | Y yil, 1-yanvardan oxirgi to'liq oygacha | tavsiya uchun kerak: Y (joriy yil) va Y-1 (to'liq yil) |
| `climate_data/normals_1991_2020.json.gz` | 1991-2020 me'yori | ixtiyoriy (`davr=meyor`), juda uzoq |

Tayyorgarlik (bir marta, o'zingiz bajaring):
1. https://cds.climate.copernicus.eu da ro'yxatdan o'ting; https://cds.climate.copernicus.eu/how-to-api sahifasidagi `url` va `key` ni `~/.cdsapirc` fayliga yozing.
2. ERA5-Land dataset sahifalarida (hourly, monthly, daily statistics) "Licence to use Copernicus Products" ni qo'lda qabul qiling.
3. `pip install -r requirements-build.txt`

Ishga tushirish:
```bash
python scripts/build_climatology.py --smoke                      # 3 ta kichik so'rov: format/birlik tekshiruvi (avval shuni)
python scripts/build_climatology.py --target recent --year 2026 --through 2026-09 --chunk year   # 2026 (3 so'rov, parallel)
python scripts/build_climatology.py --target recent --year 2025 --chunk year                     # 2025 butun yil (okt-dek kuzgi ekin uchun)
python scripts/build_climatology.py --target normals             # ixtiyoriy: 1991-2020 (~90 so'rov, navbatga qarab soatlar)
```
Yangi oy tugagach 2026 faylini `--through` ni yangilab qayta quring (xom fayllar keshdan olinadi, faqat yangi so'rovlar yuboriladi).
Xom fayllar `climate_raw/` ga tushadi; to'xtab qolsa qayta ishga tushirish mavjudlarini o'tkazib yuboradi.
`--chunk month` - agar `year` so'rovi CDS da xato bersa. Skript oxirida qiymatlar fizik oraliqqa tushganini tekshiradi.

Manbalar: `derived-era5-land-daily-statistics` (kunlik Tmax/Tmin/Tmean, UTC+05:00), `reanalysis-era5-land-monthly-means`
(oylik yog'in: m/kun x oydagi kunlar), `reanalysis-era5-land` (balandlik, geopotential/9.80665).

### Eslatmalar (hisobotda aytib o'tish kerak)
- ERA5-Land - model asosidagi reanaliz (panjara ~11 km), **stansiya o'lchovi emas**; tog'li joylarda qiyalik/balandlik ta'siri silliqlanadi.
- **ET0** ERA5-Land da tayyor o'zgaruvchi emas: Hargreaves-Samani (FAO-56, tenglama 52) bilan Tmax/Tmin dan hisoblanadi (quruq hududlarda Penman-Monteith dan yuqoriroq chiqishi mumkin). Faylda `et0_method` yoziladi.
- Yog'in oylik ma'lumotdan yig'iladi, shuning uchun "recent" davri oy oxirigacha.
- Tavsiya KUZATILGAN mavsum yiliga tayanadi (bitta yil): u odatdagidan farq qilsa, tavsiya ham siljiydi. Maqolada shuni yozing.
- Yetishmagan qiymat hech qachon to'qilmaydi (`null`/`None`); me'yor uchun kamida 25 ta to'liq yil kerak.
  Fayl yo'q/buzuq/eskirgan bo'lsa "Ob-havo ma'lumotlari yuklanmadi" xabari qaytadi va tuproq qismi ishlayveradi.

## 3. Ma'lumot manbalari va DOI'lar

### SoilGrids v2.0

Poggio, L., de Sousa, L. M., Batjes, N. H., Heuvelink, G. B. M., Kempen, B., Ribeiro, E., Rossiter, D. (2021). SoilGrids 2.0: producing soil information for the globe with quantified spatial uncertainty. SOIL, 7, 217–240. https://doi.org/10.5194/soil-7-217-2021

### GeoJSON chegara manbasi

O'zbekiston davlat chegarasi poligoni ochiq ma'lumotlar bazasidan olindi va soddalashtirildi:
- **Manba**: Natural Earth 10m admin-0 (public domain)
- **URL**: `https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_admin_0_countries.geojson`
- **Sana**: 2026-10-13
- **Soddalashtirish (simplification)**: Douglas-Peucker algoritmi bo'yicha ~0.01 daraja aniqlikda.

### ERA5-Land

Maqolada keltiriladi (DOI larni dataset sahifasidagi "Citation" bo'limidan tekshirib oling):
- Muñoz Sabater, J. (2019). ERA5-Land hourly data from 1950 to present. Copernicus Climate Change Service (C3S) Climate Data Store (CDS). doi:10.24381/cds.e2161bac
- Muñoz Sabater, J. (2019). ERA5-Land monthly averaged data from 1950 to present. C3S CDS. doi:10.24381/cds.68d2bb30
- "Generated using Copernicus Climate Change Service information"

### HWSD v2.0 (sho'rlanish)

- EC (dS/m) va ESP (%), 0–30 sm, SMU bo'yicha komponent ulushli o'rtacha: `soil_data/hwsd/` (`shorlanish.py`, tayyor fayllar, CDS/tarmoq kerak emas).
- Nuqtada ma'lumot bo'lmasa, 5 km ichidagi eng yaqin katak olinadi (masofa ko'rsatiladi); topilmasa EC omili modelga kirmaydi.
- Model: Maas–Hoffman (t, b), Ayers & Westcot (1985) FAO 29. Qiymatlar taxminiy (~1 km), dala o'lchovi emas.
- Manba: FAO & IIASA (2023). Harmonized World Soil Database version 2.0. Rome and Laxenburg. https://doi.org/10.4060/cc3823en
- Ayers, R.S., Westcot, D.W. (1985). Water quality for agriculture. FAO Irrigation and Drainage Paper 29 Rev. 1.

