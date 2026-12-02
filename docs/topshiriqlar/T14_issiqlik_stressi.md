# T14: issiqlik stressi omili (parametrlar v1.4)

## Maqsad
Mavsumiy o'rtacha harorat (EcoCrop) O'zbekistonda ekinlarni ajratmaydi: deyarli hamma joyda μ = 1. Yangi omil ekinning **muhim rivojlanish davrida** Tmax zararli chegaradan oshgan kunlar ulushini hisobga oladi. Chegaralar mahalliy darsliklardan olinadi. Yangi CDS yuklash KERAK EMAS: kunlik Tmax `.nc` fayllari `climate_raw/daily/` da bor.

## Formula
```
f = (muhim oylarda Tmax > T_krit bo'lgan kunlar soni) / (muhim oylardagi kunlar soni)
μ_issiqlik = 1 − f
```
Qo'shimcha parametr yo'q. Omil veto emas (ε chegarasi boshqa veto bo'lmagan omillar kabi qo'llanadi).

## 1. `scripts/build_climatology.py`
- Mavjud `h` (Tmax > 35 °C kunlar) o'zgarmaydi.
- Qo'shimcha oylik qatorlar: `h29`, `h36`, `h37`, `h40` — Tmax shu chegaradan **qat'iy katta** bo'lgan kunlar soni. Hisob mavjud `h` bilan bir xil joyda va usulda bajarilsin. Chegaralar ro'yxati konstanta: `ISSIQ_CHEGARALAR = (29, 36, 37, 40)`.
- Kerakli `.nc` fayllar mavjud bo'lsa, skript CDS'ga murojaat qilmasdan JSON'ni qayta qursin (mavjud skip mantig'i). JSON mavjud bo'lsa, ustidan yozilsin. Agar hozirgi kod JSON'ni qayta yozmasa, `--qayta-qurish` bayrog'i qo'shilsin.
- **Ehtiyot:** boshqa terminalda shu skript bilan ERA5 zanjiri (2011, 2018, 2014, 2010) ishlab turibdi. Har bir yil alohida `python` jarayonida ishga tushadi. Shuning uchun skriptga o'zgarishni **testlar o'tgandan keyingina** saqla, yarim tayyor holda qoldirma. Zanjir keyingi yillarni yangi kod bilan quradi, bu to'g'ri.

## 2. `iqlim_model.py`
- `IqlimProfil` ga oylik issiq kunlar qo'shiladi: `issiq_kunlar: dict[int, list[float|None]]` (kalit — chegara, qiymat — mavsum oylari bo'yicha, `t` bilan bir xil tartibda).
- Yangi funksiya `issiqlik_ulushi(profil, oylar, t_krit) -> float | None`: muhim oylardagi `h{t_krit}` yig'indisi / shu oylardagi kunlar soni (kabisa yilini hisobga ol). Biror oy yoki qator yo'q bo'lsa → None. Eski fayllarda `h29` va boshqalar yo'q bo'ladi → None (xato emas).

## 3. `data/ekin_parametrlari.json` → v1.4
- `versiya` "v1.4", `sana` "2026-12-02", `izoh` ga: "v1.4: issiqlik stressi omili (muhim davrda Tmax > T_krit kunlar ulushi)".
- `manbalar` ga:
  - `"AB15": "Abdullayev, Arg'inboyev, Abdullayev (2015), Agrometeorologiya, 143-bet"`
  - `"AX20": "Atabayeva, Xudayqulov (2020), O'simlikshunoslik, 98, 115-betlar"`
  - `"OS10": "Ostonaqulov, Zuyev, Qodirxo'jayev (2010), Sabzavotchilik, 183-bet"`
  - `"IS18": "Ishonqulova (2018), Donni saqlash va dastlabki ishlash texnologiyasi, 36-bet"`
- Har ekinga `issiqlik` bloki (oylar hozircha FARAZ, keyin manba bilan tasdiqlanadi):

| Ekin | t_krit | oylar | manba | oylar_holati |
|---|---|---|---|---|
| g'o'za | 37 | [7, 8] | AB15 | farazi |
| kuzgi bug'doy | 40 | [5, 6] | IS18 | farazi |
| makkajo'xori (asosiy) | 36 | [7] | AX20 | farazi |
| makkajo'xori (takroriy) | 36 | [8] | AX20 | farazi |
| sholi | 40 | [8] | AX20 | farazi |
| kartoshka | 29 | [5, 6] | OS10 | farazi |
| beda | `null` (manbada chegara yo'q) | — | — | — |

  Format: `"issiqlik": {"t_krit": 37, "oylar": [7, 8], "takroriy_oylar": [8], "manba": "AB15", "oylar_holati": "farazi"}`. `takroriy_oylar` faqat makkajo'xorida. `t_krit` faqat `ISSIQ_CHEGARALAR` dagi qiymat bo'lishi mumkin. `_tekshir` buni nazorat qilsin.

## 4. `ekin_parametrlari.py`
- `OMILLAR` ga `"issiqlik"` qo'shiladi (veto EMAS).
- `ekin_mu` kirishida yangi kalit `issiq_ulush` (f). μ = 1 − f. `issiqlik` bloki `null` bo'lsa → μ None (parametr yo'q). `issiq_ulush` None bo'lsa → μ None (kirish yo'q).
- Takroriy makkajo'xori uchun `takroriy_oylar` ishlatiladi.

## 5. Ma'lumot oqimi
- `scripts/ommaviy_hisob.py`: har ekin uchun `issiqlik_ulushi` hisoblanadi va `ekin_mu` ga uzatiladi. `mu.csv` ga `mu_issiqlik` va `f_issiqlik` ustunlari.
- `gibrid_tavsiya.py`: xuddi shunday. `yoq_omillar` va `parametr_yoq` mantig'i: beda → `parametr_yoq` ["issiqlik"]; JSON'da `h37` yo'q (eski fayl) → `yoq_omillar` ["issiqlik"]. Frontend va i18n: omil nomi "issiqlik stressi" (uz), "heat stress" (en).
- `scripts/kalibrlash.py`: `mu_issiqlik` boshqa omillar qatori o'qiladi (omillar ro'yxati qattiq yozilgan bo'lsa, `ekin_parametrlari.OMILLAR` dan olinsin). `--yil` bir nechta qiymat qabul qilsin (`--yil 2015 2016 2017`).

## 6. Testlar
| № | Holat | Kirish | Kutilgan natija |
|---|---|---|---|
| 1 | ulush | iyul h37 = 4, avgust h37 = 2; oylar [7, 8] | f = 6/62, μ = 0.9032 |
| 2 | stress yo'q | hamma h = 0 | μ = 1.0 |
| 3 | to'liq stress | h = oydagi kunlar | f = 1, μ = 0 → ε = 0.05 (veto yo'q, K = 1) |
| 4 | eski fayl | `h37` qatori yo'q | `issiqlik_ulushi` None; `yoq_omillar` da "issiqlik" |
| 5 | beda | iqlim bor | μ None; `parametr_yoq` da "issiqlik" |
| 6 | takroriy | makkajo'xori takroriy, avgust h36 = 31 | f = 1 (iyul hisobga olinmaydi) |
| 7 | kabisa | fevral, 2016 | kunlar 29 |
| 8 | build | sintetik kunlik Tmax massivi | `h37` = qo'lda sanalgan qiymat |
| 9 | noto'g'ri t_krit | t_krit 38 | `ValueError` |
| 10 | ko'p yil | `--yil 2015 2016` | faqat shu yillar olinadi |

## 7. Qayta qurish va ishga tushirish
```
python scripts/build_climatology.py --target recent --year 2015 --chunk year --workers 1
python scripts/build_climatology.py --target recent --year 2016 --chunk year --workers 1
python scripts/build_climatology.py --target recent --year 2017 --chunk year --workers 1
python scripts/build_climatology.py --target recent --year 2025 --from 2025-10 --through 2025-12 --chunk year --workers 1
python scripts/build_climatology.py --target recent --year 2026 --through 2026-09 --chunk year --workers 1
```
(Fayllar mavjud, CDS'ga so'rov ketmasligi kerak. Agar biror buyruq CDS'ga so'rov yuborsa — to'xtat va menga yoz. 2025/2026 buyruqlari mavjud fayl nomlariga mos bo'lsin, mos kelmasa portal fayllarini qayta qurishni o'tkazib yubor va hisobotda yoz.)

v1.3 natijalarini saqlash: `validatsiya/natija/mu.csv` → `mu_v13.csv`. Keyin:
```
python scripts/ommaviy_hisob.py --kirish validatsiya/nuqtalar_fargona.csv --chiqish validatsiya/natija
python scripts/kalibrlash.py --natija validatsiya/natija --chiqish validatsiya/natija/t06_v14 --yil 2015 2016 2017 --teng 0.5 2 5 10 --bootstrap 200
```
v1.3 ni ham shu yillar bilan qayta hisobla (solishtirish uchun): `mu_v13.csv` asosida `validatsiya/natija/t06_v13_3yil` (kerak bo'lsa `kalibrlash.py` ga `--mu` fayl yo'li parametri qo'shilsin).

## Hisobot
- 2015–2017 nuqtalarida har ekin uchun `mu_issiqlik` (min / o'rtacha / max) va f > 0 bo'lgan nuqtalar soni.
- v1.3 va v1.4 yonma-yon (3 yil): `nuqta_ichi` (95% oraliq) teng = 0.5 va 2 da, `auc_makro`; gibrid va chastota; to'liq va umumiy to'plam.
- `nuqta_ichi_ekinlar.csv`: gibrid, v1.3 va v1.4.
- gibrid − chastota (v1.4, teng 0.5 va 2).
- Tanlangan γ, nuqtalar soni (kalib/test).

Bu sinov natijasi, maqola raqamlari emas.

## Qabul mezoni
- `python -m pytest -q` (to'liq) va JS testlar o'tadi.
- `docs/MODEL.md`: issiqlik omili bo'limi (formula, chegaralar jadvali, manbalar, "oylar farazi" belgisi).
- `docs/YOL_XARITASI.md`: T14 qatori.
- Commit: `T14: issiqlik stressi omili (v1.4)`. Bu topshiriq fayli ham commitga kirsin.
