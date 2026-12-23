# soil-parametrs: tuproq va iqlim asosida ekin moslik tavsiyasi

FastAPI + Leaflet veb-ilova. Foydalanuvchi xaritadan yer tanlaydi. Tizim SoilGrids tuproq ko'rsatkichlarini,
HWSD sho'rlanishini (EC/ESP) va Copernicus ERA5-Land ob-havosini oladi va ekinlar uchun moslik ballini hisoblaydi.
Loyiha PhD tadqiqoti uchun yangi gibrid modelni Remelgado va boshq. (2020) dala ma'lumotlari bilan tekshiradi.

## Ishga tushirish
```bash
python -m venv .venv
.venv\Scripts\activate            # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```
Brauzerda: http://127.0.0.1:8000

`/dala` xaritasi uchun ochiq Mapbox kaliti (`pk.`) repodan tashqarida turadi: yonidagi papkada `xarita_kalitlari.txt`
(`MAPBOX=pk...` qatori) yoki `MAPBOX_TOKEN` muhit o'zgaruvchisi. Kalit bo'lmasa Esri rasmi ishlatiladi.

## Modellar
- **Eski kosinus modeli** (`ekin_tavsiya.py`): `S = K · Sim_w · min(μ)^0.3`. Portal hozir shuni ishlatadi.
  O'chirilmaydi: validatsiyada taqqoslash modeli bo'lib qoladi.
- **Gibrid model v1** (`gibrid_model.py`, `data/ekin_parametrlari.json`): `S = 100 · K · min(μ')^γ · WGM^(1−γ)`,
  6 ekin. Taqqoslash uchun qoladi. Spetsifikatsiya: `docs/MODEL_v1.md`.
- **Gibrid model v2** (`gibrid_v2.py`, `data/ekin_parametrlari_v2.json`): 14 ekin, γ = 1 (ballni eng cheklovchi omil
  belgilaydi), "yaxshilash mumkin" va ogohlantirishlar bilan. Spetsifikatsiya: `docs/MODEL.md`.
  Portalda "Gibrid v2" tugmasi, API da `model=gibrid_v2`.

## Ma'lumotlar
- **SoilGrids v2.0** (ISRIC): pH, SOC, tekstura, 0–30 sm vaznli o'rtacha (`soil_service.py`, `soil_raster.py`).
- **HWSD v2.0** (FAO/IIASA): EC va ESP (`shorlanish.py`, fayllar `soil_data/hwsd/`).
- **ERA5-Land** (Copernicus): oylik harorat, yog'in, sovuqsiz davr. Veb-ilova CDS ga so'rov yubormaydi,
  fayllarni `scripts/build_climatology.py` quradi va `weather_service.py` ularni `climate_data/` dan o'qiydi.
- **Remelgado va boshq. (2020)**: validatsiya uchun dala ma'lumoti, figshare 10.6084/m9.figshare.12047478.v2.
  Fayllar repodan tashqarida.

Iqlim fayllarini qurish (CDS kaliti `~/.cdsapirc` da, so'rovlar bittadan: `--workers 1`):
```bash
python scripts/build_climatology.py --target recent --year 2010 --from 2010-10 --through 2010-12 --workers 1
python scripts/build_climatology.py --target recent --year 2011 --chunk year --workers 1
python scripts/build_climatology.py --target recent --year 2014 --from 2014-10 --through 2014-12 --workers 1
python scripts/build_climatology.py --target recent --year 2015 --chunk year --workers 1
python scripts/build_climatology.py --target recent --year 2016 --chunk year --workers 1
python scripts/build_climatology.py --target recent --year 2017 --chunk year --workers 1
python scripts/build_climatology.py --target recent --year 2018 --through 2018-09 --chunk year --workers 1
```
Hech qachon to'qima qiymat qo'shilmaydi: ma'lumot yo'q bo'lsa qiymat `None`, omil hisobdan chiqariladi.

## Validatsiya
Farg'ona nuqtalari: `validatsiya/nuqtalar_fargona.csv` (285 nuqta, seed 42, `validatsiya/tanlash.py`).
Ommaviy hisob: tuproq + EC + iqlim → omillarning μ qiymatlari va portal ballari:
```bash
python scripts/ommaviy_hisob.py --kirish validatsiya/nuqtalar_fargona.csv --chiqish validatsiya/natija [--limit N] [--qayta]
```
Natija `validatsiya/natija/` ga yoziladi (`kirish.csv`, `mu.csv`, `portal.csv`, `meta.json`; git'ga qo'shilmaydi).
Keshda faqat tuproq saqlanadi; `--qayta` tuproqni qayta so'raydi.

## Testlar
```bash
python -m pytest -q
node tests/js/run_app_tests.js      # faqat frontend (Node kerak)
```

## Hujjatlar
- `CLAUDE.md`: loyiha qoidalari va ish tartibi.
- `AGENTS.md`: rollar va dasturchi qoidalari.
- `docs/MODEL.md`: gibrid model v2 spetsifikatsiyasi (`gibrid_v2.py`); v1: `docs/MODEL_v1.md`.
- `docs/YOL_XARITASI.md`: topshiriqlar holati.
- `docs/TAFSILOTLAR.md`: API, CDS sozlash, ERA5 eslatmalari, ma'lumot manbalari va DOI'lar.
