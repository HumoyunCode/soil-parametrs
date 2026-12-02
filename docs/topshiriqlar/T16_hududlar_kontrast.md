# T16: hududlar bo'yicha kontrast validatsiya (Xorazm 2015, Samarqand 2016)

## Maqsad
Hozirgacha validatsiya faqat Farg'ona nuqtalarida qilingan. Remelgado (2020) ma'lumotlarida yana uchta hudud bor:

| Hudud | Yil | Yozuvlar | ERA5 |
|---|---|---|---|
| Xorazm | 2015 (+26 ta 2008) | 988 | 2015 tayyor |
| Samarqand | 2016 | 2630 | 2016 tayyor |
| Qashqadaryo | 2018 | 2183 | 2018 navbatda (bu topshiriqqa KIRMAYDI) |

Tekshiriladigan savollar:
1. Sho'rroq Xorazmda model Farg'onaga nisbatan pastroq ball va boshqa cheklovchi omil beradimi?
2. Ekin tarkibi boshqa bo'lgan hududda `nuqta_ichi` o'zgaradimi?

Model, parametrlar (`v1.3.1`) va `MODEL.md` O'ZGARMAYDI. Bu sinov natijasi, maqola raqamlari emas.

## 1. `validatsiya/tanlash.py`: hudud parametri
- Argumentlar: `src out --hudud Fergana --yil ... --prefiks F --kenglik ...`
  - `--hudud`: dbf dagi `region` qiymati.
  - `--yil`: ixtiyoriy, bir nechta qiymat. Berilsa, faqat shu yillar olinadi.
  - `--prefiks`: id harfi (F, X, S).
  - `--kenglik`: blok hisobidagi kenglik. Berilmasa, hududdagi barcha mos poligon nuqtalari o'rtacha kengligining 0.1° gacha yaxlitlangani olinadi.
- `MAP`, `KVOTA`, `USTUN`, `seed=42`, tanlash tartibi va 10 km blok usuli O'ZGARMAYDI. Mavjud nuqtalar kvotadan kam bo'lsa, borining hammasi olinadi va konsolga chiqadi (hozirgi xatti-harakat).
- Ishlatilgan kenglik konsolga chiqsin.
- **Regressiya:** `--hudud Fergana --prefiks F --kenglik 40.7` (yil filtrisiz) joriy `nuqtalar_fargona.csv` ni bayt darajasida bir xil qayta hosil qilishi shart. Bu test qilinsin.

## 2. Nuqtalar fayllari
```
python validatsiya/tanlash.py <shp> validatsiya/nuqtalar_xorazm.csv --hudud Khorezm --yil 2015 --prefiks X
python validatsiya/tanlash.py <shp> validatsiya/nuqtalar_samarqand.csv --hudud Samarkand --yil 2016 --prefiks S
```
`<shp>`: `D:\PhD-ishi\tuproq-namunalari\figshare\CAWa_CropType_samples.shp`. Xorazmdagi 2008 yozuvlari ishlatilmaydi (ERA5 yo'q).

Taxminiy mavjud nuqtalar (`label_1` bo'yicha):

| Hudud | g'o'za | bug'doy | makkajo'xori | sholi | bog' | beda |
|---|---|---|---|---|---|---|
| Xorazm | 488 | 8 + 76 (wheat-other) | 49 | 123 + 203 (wheat-rice) | 1 | 31 |
| Samarqand | 1517 | 495 + 521 | 15 | 0 | 19 | 24 |

Hisobotda har ekin bo'yicha mavjud/olingan soni va kalib/test taqsimoti ko'rsatilsin.

## 3. Hisob
Ishga tushirishdan oldin tekshir:
- **Tuproq:** `soil_data/vrt` rastri Xorazm va Samarqand nuqtalarini qamraydimi? Qamramasa va `ommaviy_hisob` SoilGrids API'ga murojaat qiladigan bo'lsa, ishga tushirma. Vaziyatni hisobotda yoz.
- **Iqlim:** `climate_data/recent_2015` va `recent_2016` bu hududlarni qamraydimi? CDS'ga so'rov YUBORILMAYDI. Qamramasa `iqlim_bor_soni` ni yoz va davom et (iqlim yo'q → omil hisobdan chiqadi, qoida bo'yicha).

```
python scripts/ommaviy_hisob.py --kirish validatsiya/nuqtalar_xorazm.csv --chiqish validatsiya/natija_xorazm
python scripts/kalibrlash.py --natija validatsiya/natija_xorazm --chiqish validatsiya/natija_xorazm/t06_v131 --yil 2015 --teng 0.5 2 5 10 --bootstrap 200

python scripts/ommaviy_hisob.py --kirish validatsiya/nuqtalar_samarqand.csv --chiqish validatsiya/natija_samarqand
python scripts/kalibrlash.py --natija validatsiya/natija_samarqand --chiqish validatsiya/natija_samarqand/t06_v131 --yil 2016 --teng 0.5 2 5 10 --bootstrap 200
```
Chastota modeli har hududning o'z kalib qismidan hisoblanadi (`kalibrlash` shunday ishlasa, o'zgartirish kerak emas). Ishlamasa, hisobotda yoz.

Agar `kalibrlash` ekin kam bo'lgani uchun xato bersa (masalan, Samarqandda sholi 0), uni tuzat: kuzatilmagan ekin metrikadan chiqadi, lekin ball hisoblanadi. Xatoni test bilan yop.

## 4. `scripts/hudud_solishtirish.py` (yangi)
Kirish: `natija`, `natija_xorazm`, `natija_samarqand` papkalari (Farg'ona uchun `--yil 2015` va `--yil 2016` filtrlari alohida). Chiqish: `validatsiya/natija_hududlar/` ga csv.

| Fayl | Mazmun |
|---|---|
| `kirish_taqsimot.csv` | hudud × ko'rsatkich: EC, ESP, pH, SOC, milliy sinf (min, q25, median, q75, max, None soni) |
| `mu_taqsimot.csv` | hudud × ekin × omil: μ (median, min, μ < 0.5 ulushi) |
| `S_taqsimot.csv` | hudud × ekin: gibrid S (median, q25, q75), S < 50 ulushi, veto soni |
| `cheklovchi.csv` | hudud × ekin: `min_omil` chastotasi |
| `metrikalar.csv` | hudud: `nuqta_ichi` (teng 0.5 va 2, 95% oraliq), `auc_makro`, gibrid − chastota, kalib/test soni |

Yangi metrika kiritilmaydi, faqat mavjud natijalar yig'iladi.

## 5. Testlar
| № | Holat | Kirish | Kutilgan natija |
|---|---|---|---|
| 1 | regressiya | Fergana, kenglik 40.7 | `nuqtalar_fargona.csv` bilan bayt darajasida bir xil |
| 2 | yil filtri | sintetik shp, 2008 va 2015 yozuvlari, `--yil 2015` | faqat 2015 |
| 3 | kvotadan kam | ekin uchun 1 ta poligon, kvota 40 | 1 ta olinadi, xato yo'q |
| 4 | kenglik | `--kenglik` yo'q | o'rtacha kenglik 0.1° gacha |
| 5 | prefiks | `--prefiks X` | id `X001`… |
| 6 | yo'q ekin | kalib/testda sholi 0 ta | `kalibrlash` xatosiz, sholi metrikada yo'q |
| 7 | solishtirish | 2 ta sintetik natija papkasi | `S_taqsimot.csv` median qo'lda hisoblangan bilan teng |

## Hisobot
- Har hudud: nuqtalar soni (mavjud/olingan, kalib/test), `iqlim_bor_soni`, tuproq ma'lumoti yo'q nuqtalar.
- 4-bo'limdagi jadvallarning qisqa ko'rinishi: Farg'ona (2015, 2016), Xorazm 2015, Samarqand 2016 yonma-yon.
- Javob: Xorazmda EC va μ_ec Farg'onadan farq qiladimi, S < 50 ulushi va cheklovchi omil o'zgaradimi.

## Qabul mezoni
- `python -m pytest -q` (to'liq) va JS testlar o'tadi.
- `docs/YOL_XARITASI.md`: T16 qatori.
- `climate_data/*.gz` va `validatsiya/natija*` commitga kirmaydi (`.gitignore` bo'yicha). `nuqtalar_xorazm.csv` va `nuqtalar_samarqand.csv` commitga kiradi (`nuqtalar_fargona.csv` kabi).
- Commit: `T16: hududlar kontrast validatsiyasi (Xorazm, Samarqand)`. Bu topshiriq fayli ham commitga kirsin.
