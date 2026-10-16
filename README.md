# O'zbekiston Tuproq Qatlamlari Tahlili Tizimi (SoilGrids GIS Portal)

PhD ilmiy tadqiqot loyihasi uchun ishlab chiqilgan interaktiv geoinformatsion (GIS) platforma.

## 📌 Loyiha haqida
Ushbu platforma faqat ISRIC SoilGrids v2.0 global tuproq ma'lumotlar bazasi (250 m model) asosida yaratilgan. Natijalar global model prognozi bo'lib, dala o'lchovi o'rnini bosmaydi. Xarita orqali O'zbekistonning istalgan nuqtasi (dala, tuman, viloyat) tanlanganda, ushbu nuqtadagi tuproqning turli chuqurlik qatlamlari bo'yicha fizik-kimyoviy va agronomik parametrlari avtomatik hisoblanadi va tahlil qilinadi.

### Asosiy Imkoniyatlar:
- **Interaktiv Xarita (Leaflet.js)**:
  - O'zbekiston davlat chegarasi va hududlari bo'yicha markazlashtirilgan.
  - 4 xil qatlam: Sun'iy yo'ldosh (Esri Satellite), Qorong'u rejim (Dark GIS), Relyef (OpenTopoMap) va Standart ko'cha (OSM).
  - Istalgan joyga bosish (click) yoki pinni surish (drag & drop) orqali koordinatani tanlash.
  - O'zbekistonning barcha 14 ta ma'muriy hududlari bo'yicha tezkor o'tish (presets).
- **Qatlamlar Kesimidagi Parametrlar**:
  - Chuqurliklar: `0-5 sm`, `5-15 sm`, `15-30 sm`, `30-60 sm`, `60-100 sm`.
  - Tuproq muhiti ($\text{pH}_{\text{H}_2\text{O}}$).
  - Organik uglerod ($\text{SOC}$, g/kg).
  - Gumus / Chirindi ($\text{SOM} = \text{SOC} \times 1.724 / 10$, %).
  - Gektariga hisoblangan gumus zaxirasi ($t/\text{ga}$).
  - Umumiy Azot ($\text{N}$, g/kg).
  - Kation almashinuv sig'imi ($\text{CEC}$, $\text{cmol}(+)/\text{kg}$).
  - Tuproq zichligi / Hajm massasi ($\text{Bulk Density}$, $\text{g}/\text{sm}^3$).
  - Granulometrik tarkib: Loy ($\text{Clay}$), Qum ($\text{Sand}$), Chang ($\text{Silt}$) foizlari.
  - USDA va milliy tasnif bo'yicha mexanik tarkib (Masalan: *O'rta qumoq*, *Qumloq*, *Gilli*).
- **Vizual Grafika va Tahlil (Chart.js)**:
  - Chuqurlik oshishi bilan parametrlar dinamikasi chiziqli grafigi.
  - Donadorlik (mexanik tarkib) nisbati diagrammasi.
  - Agronomik baholash va ekinlar tavsiyasi (paxta, g'alla, meva-sabzavot).
- **Eksport va Hisobot**:
  - Natijalarni to'liq jadval ko'rinishida Excel / CSV formatida yuklab olish.
  - Ilmiy hisobotlar uchun JSON formatida nusxalash.
  - Chop etish yoki PDF sifatida saqlash.

## 🚀 Ishga Tushirish

1. Kutubxonalarni o'rnatish:
```bash
pip install -r requirements.txt
```

2. Serverni ishga tushirish:
```bash
python main.py
```
yoki:
```bash
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

3. Brauzerda ochish:
```
http://127.0.0.1:8000
```

## 🗺️ Chegara va GeoJSON Ma'lumotlari
O'zbekiston davlat chegarasi poligoni ochiq ma'lumotlar bazasidan olindi va soddalashtirildi:
- **Manba**: Natural Earth 10m admin-0 (public domain)
- **URL**: `https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_admin_0_countries.geojson`
- **Sana**: 2026-10-13
- **Soddalashtirish (simplification)**: Douglas-Peucker algoritmi bo'yicha ~0.01 daraja aniqlikda.

## 🌦️ Ob-havo / iqlim ma'lumoti (faqat Copernicus ERA5-Land)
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

Maqolada keltiriladi (DOI larni dataset sahifasidagi "Citation" bo'limidan tekshirib oling):
- Muñoz Sabater, J. (2019). ERA5-Land hourly data from 1950 to present. Copernicus Climate Change Service (C3S) Climate Data Store (CDS). doi:10.24381/cds.e2161bac
- Muñoz Sabater, J. (2019). ERA5-Land monthly averaged data from 1950 to present. C3S CDS. doi:10.24381/cds.68d2bb30
- "Generated using Copernicus Climate Change Service information"

## 🧂 Sho'rlanish (HWSD v2.0)
- EC (dS/m) va ESP (%), 0–30 sm, SMU bo'yicha komponent ulushli o'rtacha: `soil_data/hwsd/` (`shorlanish.py`, tayyor fayllar, CDS/tarmoq kerak emas).
- Nuqtada ma'lumot bo'lmasa, 5 km ichidagi eng yaqin katak olinadi (masofa ko'rsatiladi); topilmasa EC omili modelga kirmaydi.
- Model: Maas–Hoffman (t, b), Ayers & Westcot (1985) FAO 29. Qiymatlar taxminiy (~1 km), dala o'lchovi emas.
- Manba: FAO & IIASA (2023). Harmonized World Soil Database version 2.0. Rome and Laxenburg. https://doi.org/10.4060/cc3823en
- Ayers, R.S., Westcot, D.W. (1985). Water quality for agriculture. FAO Irrigation and Drainage Paper 29 Rev. 1.

## 🧪 Testlarni ishga tushirish
```bash
pip install -r requirements.txt -r requirements-build.txt   # build testlari uchun xarray/netCDF4 ham kerak (bo'lmasa o'tkazib yuboriladi)
python -m pytest -q          # loyiha ildizidan yoki tests/ papkasidan (ikkalasi ham ishlaydi)
node tests/js/run_app_tests.js   # faqat frontend (Node kerak, qo'shimcha paket shart emas)
```
`pytest` ichida frontend testlari ham (`tests/test_frontend_node.py`) Node orqali ishga tushadi; Node o'rnatilmagan bo'lsa ular o'tkazib yuboriladi. Tarmoq (ISRIC) testlarda doim mock qilinadi.
