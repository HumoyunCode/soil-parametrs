# 02. Sho'rlanish (HWSD v2.0: EC va ESP) ni qo'shish

## Ma'lumot (tayyor, `soil_data/hwsd/`)
- `uzb_hwsd_smu.npy`: uint16, 1080×2160. Har bir katak = SMU ID, 65535 = ma'lumot yo'q. Hudud: lat 37–46, lon 55,5–73,5, katak 1/120°.
- `uzb_hwsd_smu.json`: `ulx_center`, `uly_center`, `dx`, `dy`. Indeks: `row = round((uly_center − lat)/dy)`, `col = round((lon − ulx_center)/dx)`.
- `hwsd_sho_rlik_smu.csv` (272 SMU), ustunlari:
  - `ec_0_30` (dS/m), `esp_0_30` (%);
  - `saline_share_pct_ec_ge_4` (EC ≥ 4 bo'lgan komponentlar ulushi);
  - `nodata_share_pct`;
  - `max_component_ec`.
  - 16 ta SMU da `ec_0_30` bo'sh (shahar, masalan 7001).
- `README_sho_rlik.txt`: hisoblash usuli va havola (FAO & IIASA, 2023).
- Bu fayllarni qayta qurish shart emas. Manbasi: `HWSD2.bil` + `HWSD2.mdb` (repoda yo'q, katta).

## Qadamlar
1. **`shorlanish.py` (yangi modul).**
   - Fayllarni bir marta, kerak bo'lganda yuklash (lock bilan).
   - Funksiya: `get_salinity(lat, lon) -> dict | None`.
   - Qaytaradi: `ec_0_30`, `esp_0_30`, `saline_share_pct`, `smu_id`, `masofa_km`, `manba`, `izoh`.
   - Katak 65535 yoki `ec_0_30` bo'sh bo'lsa: radius ≤ 5 katak (~5 km) ichida eng yaqin ma'lumotli katak, `masofa_km` yoziladi.
   - Topilmasa yoki hudud tashqarisi bo'lsa: `None`.
   - `numpy` ni `requirements.txt` ga qo'shish.
2. **`soil_service.get_soil_profile`.** Javobga `salinity` kalitini qo'shish. `None` bo'lsa: `{"available": false, "message": "Sho'rlanish ma'lumoti yo'q"}`.
3. **`ekin_tavsiya`.**
   - Yangi omil `ec`, a'zolik funksiyasi kamayuvchi (Maas–Hoffman): EC ≤ t bo'lsa mu = 1; t < EC < EC0 bo'lsa mu = 1 − b·(EC − t)/100; EC ≥ EC0 bo'lsa mu = 0. Bunda EC0 = t + 100/b.
   - `EKINLAR` ga `ec: (t, b)` qo'shiladi. **Qiymatlarni Humoyun beradi (FAO 29).** Berilmagan ekin uchun omil tushirib qoldiriladi.
   - mu_ec = 0 bo'lsa K_hard = 0 (rad etish).
   - EC bo'lmasa omil tushiriladi (iqlim bilan qanday qilingan bo'lsa shunday).
   - Vaznlar: `VAZNLAR` va `IQLIM_VAZNLAR` ga `ec` qo'shiladi. **Taklif Humoyun tasdig'i bilan.**
   - `EkinNatija` ga `mu_ec` qo'shiladi.
   - Ogohlantirish matnlarini yangilash: "EC o'lchanmagan (modelga kirmagan)" va `natijani_chiqar` oxiridagi eslatma.
4. **`main.py`.** `/api/recommend` va `/api/soil` javobida `salinity` bo'lsin. `/api/export/csv` ga EC va ESP ustunlari.
5. **`static/js/app.js`.**
   - EC va ESP ni "taxminiy (HWSD v2.0, ~1 km)" belgisi bilan ko'rsatish.
   - `saline_share_pct > 0` bo'lsa ogohlantirish: "maydonning X% ida kuchli sho'rlanish ehtimoli".
   - Testlar `tests/js/run_app_tests.js` da.
6. **Hujjatlar.**
   - `README.md` ga manba va havola.
   - `CLAUDE.md` "Model" bo'limiga 1 qator.
   - `docs/AGRONOM.md` ga 4-bo'lim: EC chegaralari jadvali (tasdiq uchun).

## Testlar (yangi `tests/test_shorlanish.py`)
| Holat | Kirish | Kutilgan natija |
|---|---|---|
| oddiy | 40.41103, 71.54507 | smu 27906, EC ≈ 2,48, ESP ≈ 6,1, saline_share 10 |
| oddiy | 40.34091, 71.24877 | smu 27907, EC = 1,00, ESP ≈ 2,2 |
| chegaraviy | 41.2995, 69.2401 (Toshkent markazi, smu 7001) | eng yaqin smu 27890, masofa ≤ 1 km, EC = 1,0 |
| chegaraviy | EC = t | mu_ec = 1; EC = EC0 → mu_ec = 0 va K_hard = 0 |
| chegaraviy | hudud tashqarisi (47.0, 60.0) | `None` |
| xato | fayllar yo'q yoki CSV buzilgan | `None`, istisno yo'q, tavsiya EC siz hisoblanadi |
| xato | ekin uchun (t, b) berilmagan | omil tushirib qoldiriladi, to'qima qiymat yo'q |

Mutatsiya: `masofa` radiusini 0 qiling — Toshkent testi yiqilishi kerak.

## Ochiq savollar (javobsiz ish boshlanmaydi)
1. 10 ekin uchun FAO 29 (Ayers & Westcot, 1985) t va b qiymatlari. Mosh va kungaboqar jadvalda bo'lmasa, nima olinadi?
2. Vaznlar. Masalan: tuproq bo'yicha pH 0,30 / gumus 0,25 / tekstura 0,25 / ec 0,20. Iqlim bilan: shunga mos qayta taqsimlash.
3. Sho'rlanish faqat sug'oriladigan yerdami yoki lalmida hammi?

## Javoblar (Humoyun, 2026-10-15)
- Bug'doy: oddiy (*T. aestivum*). Gips tuzatishi: yo'q. Sho'rlanish: sug'oriladigan va lalmi, ikkalasida.
- Tuproq vaznlari: pH 0,30 / gumus 0,25 / tekstura 0,25 / ec 0,20.
- Taklif (reja bilan tasdiqlanadi): iqlim vaznlari pH 0,18 / gumus 0,15 / tekstura 0,15 / ec 0,12 / harorat 0,20 / sovuqsiz 0,08 / suv 0,12.
- FAO 29 (t dS/m, b %/dS/m), asl jadval bilan solishtirilsin: bug'doy 6,0/7,1; g'o'za 7,7/5,2; makkajo'xori 1,7/12;
  yeryong'oq 3,2/29; loviya 1,0/19; soya 5,0/20; sabzi 1,0/14; kartoshka 1,7/12. Mosh, kungaboqar: FAO 29 da yo'q -> omil tushiriladi.
