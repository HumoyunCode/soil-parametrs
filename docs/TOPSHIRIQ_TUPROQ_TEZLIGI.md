# Topshiriq: tuproq ma'lumotini tezlashtirish (ISRIC sekin)

Muammo: `soil_service.get_soil_profile` ISRIC REST (`rest.isric.org/soilgrids/v2.0/properties/query`) ga bitta so'rovda
8 xossa x 5 chuqurlik = 40 qatlam so'raydi; o'lchov: ~27 s (1 qatlam ~7 s). Kesh faqat xotirada, 1 soat.
Bu topshiriq faqat shu muammo uchun. Ob-havo (Copernicus) qismiga tegma.

## Maqsad
Foydalanuvchi nuqta tanlaganda javob < 1 s bo'lsin (oldindan hisoblangan nuqtalar uchun); boshqa nuqtalar uchun jonli ISRIC (hozirgidek) qolsin.

## Tavsiya etilgan reja (Humoyun tasdiqlashi kerak, avval 1-qadamni sinab natijani ayt)
1. **Tekshiruv (Claude Code'da, tarmoq bor):** `files.isric.org` (SoilGrids COG/VRT) dan rasterio/GDAL bilan bitta nuqta qiymatini
   o'qish mumkinmi va qancha vaqt oladi? Agar < 3 s bo'lsa, REST o'rniga to'g'ridan-to'g'ri raster o'qish (250 m aniqlik saqlanadi) eng yaxshi yo'l.
2. Aks holda: `scripts/build_soil_grid.py` - O'zbekiston ichidagi to'r nuqtalari (boshlang'ich: 14 ta viloyat markazi
   `UZBEKISTAN_REGIONS` + 0.1 gradusli to'r, `main.is_inside_uzbekistan` bilan filtr) uchun `get_soil_profile` natijasini
   `soil_data/points.json.gz` ga yozadi. To'xtab qolsa davom etadi (mavjudlarini o'tkazib yuboradi). ISRIC limiti bor (taxminan daqiqasiga
   bir necha so'rov - tekshir): so'rovlar orasida kutish, 429 da kutib qayta urinish.
3. `soil_service.get_cached_soil_profile`: avval kesh, so'ng `points.json.gz` dan eng yaqin nuqta (masofa <= to'r qadamining yarmi),
   topilmasa jonli ISRIC. Javobda manba belgisi bo'lsin (`source_note` da "oldindan hisoblangan, ~X km"), chunki aniqlik pasayadi - maqolada yoziladi.
4. Yaxshilash (ixtiyoriy): jonli so'rovlar muvaffaqiyatli bo'lsa diskka ham yozilsin.

## Qoidalar
- `docs/TEST.md` ga rioya qil. Yangi holatlar uchun test: oddiy (nuqta bazada), chegaraviy (chegaraga yaqin, masofa limiti), xato (fayl yo'q/buzuq -> jonli ISRIC).
- Tarmoq testlarda doim soxta (`tests/fake_isric.py`).
- ISRIC null qaytarsa (shahar piksellari) bu xato emas: "ma'lumot yo'q" holati o'zgarishsiz qolsin.
- Hozirgi chegaralar: server o'qish kutishi 90 s (`SOILGRIDS_READ_TIMEOUT`), brauzer 100 s (`app.js`). Tezlashgach qisqartirish mumkin.
- Tugagach `python -m pytest -q 2>&1 | tail -5` va natijani 3-4 qatorda ayt.

## Holat (2026-10-14): 1-qadam bajarildi, raster asosiy yo'l
- Asl ISRIC VRT (dunyo, ~7700 plitka) 40 tasi: ochish ~1 daq, ~400 MB xotira - yaroqsiz. Shuning uchun
  `scripts/build_soil_vrt.py` faqat O'zbekiston plitkalari bilan kichik VRT quradi: `soil_data/vrt/` (40 fayl, 2.8 MB, repoda).
- `soil_raster.py`: 8 oqim, nuqta ~2-3 s (REST 12-27 s). 40 qatlam REST bilan aynan bir xil (Qarshi yaqinida tekshirildi).
- Manba almashtirish: `SOIL_BACKEND=raster` (standart) yoki `rest`. Raster xatosi/vaqt tugashi/rasterio yo'q -> avtomatik REST.
  Javobda `source`: `isric_raster` yoki `isric_live`.
- 2-4 qadamlar hozircha kerak emas (< 1 s kerak bo'lsa 2-qadam qaytadan ko'riladi).
