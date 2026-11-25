# soil-parametrs: Claude uchun ko'rsatmalar

Javob o'zbekcha (lotin) va qisqa bo'lsin. Foydalanuvchi: Humoyun, tadqiqotchi (PhD). Platforma maqola uchun validatsiya vositasi.

@AGENTS.md

## Loyiha
FastAPI + Leaflet veb-ilova. Foydalanuvchi xaritadan yer tanlaydi. Tizim SoilGrids tuproq ko'rsatkichlari, HWSD EC va Copernicus ERA5-Land ob-havosini oladi va ekin moslik tavsiyasini beradi.

## Hozirgi bosqich: yangi gibrid model va validatsiya
- Yangi model spetsifikatsiyasi: `docs/MODEL.md`. Uni o'zgartirish faqat Humoyun qarori bilan bo'ladi.
- Ish tartibi va holati: `docs/YOL_XARITASI.md`. Har bir topshiriq: `docs/topshiriqlar/Txx_*.md`.
- Eski model (`ekin_tavsiya.py`: kosinus, `S = K·Sim_w·min(μ)^0.3`) O'CHIRILMAYDI. U validatsiyada taqqoslash modeli bo'lib qoladi.
- Yangi model alohida modulda yoziladi: `gibrid_model.py`. Ekin parametrlari `data/ekin_parametrlari.json` da saqlanadi va har bir qiymatda manba ko'rsatiladi.

## Ma'lumot manbalari
- **Tuproq:** SoilGrids v2.0 (`soil_service.py`, `soil_raster.py`). Profil 0–30 sm bo'yicha vaznli o'rtacha.
- **EC/ESP:** HWSD v2.0 (`shorlanish.py`).
- **Ob-havo:** faqat Copernicus ERA5-Land. Veb-ilova CDS ga o'zi so'rov yubormaydi. Fayllarni `scripts/build_climatology.py` quradi, `weather_service.py` ularni `climate_data/` dan o'qiydi.
- **Validatsiya:** Remelgado va boshq. (2020), figshare 10.6084/m9.figshare.12047478.v2. Fayllar repodan tashqarida: `D:\PhD-ishi\tuproq-namunalari\figshare\`.

## Qat'iy qoidalar
1. Hech qachon to'qima ma'lumot qo'shilmaydi: tuproq, ob-havo, EC, parametr yoki natija raqami. Ma'lumot yo'q bo'lsa qiymat `None` bo'ladi va "ma'lumot yo'q" deb ko'rsatiladi.
2. Jim standart qiymatlar taqiqlanadi (masalan, pH 7.5, gumus 1.0, tekstura 33.3). Omil yo'q bo'lsa hisobdan chiqariladi, vaznlar qayta normallanadi.
3. Parametrga manba bo'lmasa, JSON'da `null` va `"manba": null` yoziladi. Son taxmin qilinmaydi.
4. CDS kalitlari va parollar hech qayerga yozilmaydi (`~/.cdsapirc` ni Humoyun o'zi sozlagan).
5. CDS so'rovlari parallel yuborilmaydi (`--workers 1`).

## Testlar
`python -m pytest -q 2>&1 | tail -5`: hammasi o'tishi shart. JS testlar: `node tests/js/run_app_tests.js`.

## Token tejash
- Bitta sessiyada bitta topshiriq bajariladi.
- Katta fayllar to'liq o'qilmaydi, kerakli qismi `grep` yoki `offset` bilan olinadi.
- Uzun chiqish `| tail` bilan qisqartiriladi.
- `climate_raw/`, `*.gz`, `*.nc`, `*.npy`, `soil_data/vrt/`, `.venv/` o'qilmaydi.
