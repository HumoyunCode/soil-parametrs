# soil-parametrs: loyiha bo'yicha ko'rsatmalar (Claude uchun)

Javoblar o'zbekcha (lotin) va qisqa bo'lsin. Foydalanuvchi: Humoyun (tadqiqotchi, maqola yozmoqda).

## Agentlar va bosqichlar
@AGENTS.md
- Keyingi ishlar: `docs/bosqichlar/00_YOL_XARITASI.md` (bajarish tartibi: `/bosqich` skilli).
- Token qoidalari batafsil: `docs/TOKEN_TEJASH.md` (faqat kerak bo'lsa o'qing).

## Loyiha
FastAPI + Leaflet veb-ilova. Foydalanuvchi xaritadan yer tanlaydi -> SoilGrids tuproq ko'rsatkichlari + Copernicus
ERA5-Land ob-havo -> ekin moslik tavsiyasi.

## Model
- Tuproq: `ekin_tavsiya.py` (pH, gumus, tekstura; 0-30 sm). Iqlim: `iqlim_model.py` (FAO EcoCrop: harorat, sovuqsiz davr, suv).
- Formula: S_final = K_hard * Sim_w * min(mu)^0.3 (vaznli kosinus o'xshashlik + Libix minimumi).
- Ekin tavsiyasi MAVSUM YILI (Y-1 oktyabr ... Y sentyabr, hozir 2025-10..2026-09) KUZATILGAN ob-havosidan hisoblanadi.
  Ko'p yillik me'yor ishlatilmaydi (`davr=meyor` faqat ixtiyoriy eski rejim). Foydalanuvchiga shu aytiladi.
- `davr=prognoz` (frontendda "Prognoz bilan (6 oy)"): JORIY mavsum (oktyabrdan yangi), har oy avval kuzatuv, bo'lmasa
  C3S ECMWF SEAS5 prognozi (6 oy, 1 daraja, ansambl o'rtachasi, bias tuzatishsiz), ikkalasi yo'q oy -> o'sha ekin faqat tuproq.
  Oktyabr prognozi okt-mar: hech bir ekin to'liq qamralmaydi; aprel prognozi apr-sen yozgi ekinlarni qamraydi.
- Sug'oriladigan yerda suv omili 1.0, lalmida yog'in bo'yicha baholanadi.
- Sho'rlanish: EC (HWSD v2.0, `shorlanish.py`) Maas-Hoffman omili (FAO 29 t/b), vazn 0.20 (iqlim bilan 0.12); EC yo'q yoki ekinda t/b yo'q -> omil tushiriladi; mu_ec=0 -> rad.
  Qatlam rejimida EC HWSD d1 (0-20) / d2 (20-40) dan: 0-5, 5-15 -> d1; 15-30 -> (5·d1+10·d2)/15 (`shorlanish.ec_qatlam`). Tekstura/pH/gumus ekranda ham 0-30 sm profildan.
- Hech qachon to'qima ob-havo qiymati qo'shilmasin. Ob-havo (yoki ekin mavsumi oyi) yo'q bo'lsa shu ekin faqat tuproq bo'yicha
  baholanadi, xabar: "Ob-havo ma'lumotlari yuklanmadi".

## Ob-havo
- Faqat Copernicus ERA5-Land (CDS). Veb-ilova CDS ga so'rov yubormaydi: `scripts/build_climatology.py` fayl quradi,
  `weather_service.py` shu fayllarni o'qiydi (`climate_data/recent_<yil>.json.gz`).
- Kerak fayllar: `recent_2026` (yanvar-sentyabr) va `recent_2025` (butun yil, okt-dek ishlatiladi):
  `python scripts/build_climatology.py --target recent --year 2026 --through 2026-09 --chunk year`
  `python scripts/build_climatology.py --target recent --year 2025 --chunk year`
- Prognoz: `python scripts/build_forecast.py` (har oy 13-sanadan keyin) -> `climate_data/forecast_<yil>_<oy>.json.gz`.
  CDS da `seasonal-monthly-single-levels` litsenziyasi qabul qilingan bo'lishi shart. CDS navbat limiti: so'rovlarni
  parallel yubormang (`--workers 1`, bitta jarayon).
- Tekshirish: `python scripts/check_weather_api.py` (5 shahar). Xom fayllar `climate_raw/` da keshlanadi.
- Foydalanuvchi ~/.cdsapirc va CDS litsenziyalarini o'zi sozlagan. Parol/kalitni hech qayerga yozmang.

## Testlar
`python -m pytest -q 2>&1 | tail -5` - hammasi o'tishi shart. Batafsil: `docs/TEST.md` (faqat kerak bo'lsa o'qing).

## Ochiq vazifalar
1. Ikki recent faylni qurish va tekshirish (yuqoridagi buyruqlar).
2. (bajarildi 2026-10-16) `tests/fake_openmeteo.py` o'chirildi.
3. Lalmi suv (P/ET0 nisbati), issiqlik stressi (oylik issiq kunlar `h`), kuzgi bug'doy qishlashi: agronom qiymatlari kelganda.
   Oylik ET0 (`e`) va issiq kunlar (`h`) fayllarda bor, modelda hali ishlatilmaydi.
4. Mavsum oylari va sovuqqa sezgirlik belgilari - agronom tasdiqlashi kerak: `docs/AGRONOM.md` (agronomga beriladi, javoblar `iqlim_model.py` ga).
5. CSV eksportiga ob-havo ustunlari (ixtiyoriy). Dataset DOI larini CDS sahifasidan tekshirish.
6. C3S prognozi qilindi (`scripts/build_forecast.py`, `davr=prognoz`). Ixtiyoriy: bias tuzatish (ERA5-Land me'yori kerak).

## Maqola uchun eslatma
Tavsiya bitta mavsum ob-havosiga tayanadi; o'sha yil odatdagidan farq qilsa tavsiya siljiydi. ERA5-Land model reanalizi
(~11 km), stansiya o'lchovi emas; ET0 Hargreaves-Samani bilan hisoblangan.

## Token tejash
Bitta sessiya = bitta vazifa. Katta fayllarni to'liq o'qima (kerakli qismini `grep`/`offset` bilan). Uzun chiqishni `| tail` bilan qisqartir.

## Ochiq vazifalar (alohida fayl)
- Sho'rlanish (HWSD EC/ESP), maqola hisobi va maqola tahriri: `docs/bosqichlar/`.
- Tuproq: raster yo'li qilindi (`soil_raster.py`, `SOIL_BACKEND=raster|rest`), holat: `docs/TOPSHIRIQ_TUPROQ_TEZLIGI.md`.
