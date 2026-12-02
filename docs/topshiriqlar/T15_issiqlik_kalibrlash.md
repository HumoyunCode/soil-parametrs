# T15: kalibrlashda issiqlik sozlamasi va v1.3.1 natijasini qayta hisoblash

## Maqsad
T14.1 (commit `75b1be0`) issiqlik omilini `umumiy.issiqlik_yoqilgan: false` bilan o'chirdi. Lekin `scripts/kalibrlash.py` bu sozlamani tekshirmaydi: `mu.csv` dagi `mu_issiqlik` to'ldirilgan bo'lsa, uni omil sifatida oladi (145-qator `nuqtalarni_yig`, 201-qator `teng_vaznlar`). Hozirgi `validatsiya/natija/mu.csv` v1.4 bilan hisoblangan (`meta.json`: `parametrlar_versiya: "v1.4"`, commit `8b5375a`). Shu sababli validatsiya jimgina v1.4 natijasini beradi.

Parametrlar va `MODEL.md` O'ZGARMAYDI.

## 1. `scripts/kalibrlash.py`
- Issiqlik omili faqat quyidagi holatlarda hisobga olinadi:
  - `ekin_parametrlari.issiqlik_yoqilgan()` True bo'lsa;
  - yoki yangi `--issiqlik` bayrog'i berilsa. Bu bayroq faqat tajriba uchun, masalan `--mu mu_v14_farazi.csv` bilan T14 natijasini takrorlash.
- Aks holda `mu_issiqlik` o'qilmaydi va `teng_vaznlar` ga kirmaydi. Omillar ro'yxati bitta joyda hosil qilinsin (masalan, `faol_omillar(issiqlik: bool)`), qattiq yozilmasin.
- Ogohlantirishlar (xato emas, hisobot faylida va konsolda chiqadi):
  - Omil o'chiq, lekin mu faylida `mu_issiqlik` qiymatlari bor: "mu faylida issiqlik qiymatlari bor, hisobga olinmadi".
  - `meta.json` dagi `parametrlar_versiya` joriy JSON `versiya` siga teng emas, va `--mu` berilmagan.
- Natija hisobotiga (meta yoki xulosa faylida) `issiqlik_hisobda: true/false` yozilsin.

## 2. `ekin_parametrlari.py:35`
`_tekshir`: `umumiy` da `issiqlik_yoqilgan` kaliti bor bo'lsa, faqat bool qabul qilinsin. Hozir `null` ham o'tib ketadi. Kalit umuman yo'q bo'lsa standart false bo'lib qoladi.

## 3. Testlar
| № | Holat | Kirish | Kutilgan natija |
|---|---|---|---|
| 1 | oddiy | flag false, `mu_issiqlik` bo'sh csv | issiqlik omillarda yo'q; S v1.3 bilan bir xil |
| 2 | xato (eski fayl) | flag false, `mu_issiqlik` to'ldirilgan csv | issiqlik hisobga olinmaydi; S 1-test bilan bir xil; ogohlantirish chiqadi |
| 3 | chegaraviy | flag false, `--issiqlik`, to'ldirilgan csv | issiqlik hisobga olinadi (T14 xatti-harakati) |
| 4 | chegaraviy | flag true, `mu_issiqlik` ustuni yo'q (v1.3 fayli) | xato yo'q, omil chiqadi (`ESKI_FAYLDA_YOQ_MUMKIN`) |
| 5 | versiya | `meta.json` v1.4, JSON v1.3.1, `--mu` yo'q | versiya ogohlantirishi |
| 6 | xato | `"issiqlik_yoqilgan": null` | `ValueError` |
| 7 | ommaviy_hisob | flag false, iqlim bor | `mu.csv` da `mu_issiqlik`, `f_issiqlik` bo'sh |

## 4. Eski natijani saqlash va qayta hisoblash
Avval saqla (ustidan yozma):
```
validatsiya/natija/mu.csv     -> mu_v14.csv
validatsiya/natija/meta.json  -> meta_v14.json
validatsiya/natija/kirish.csv -> kirish_v14.csv
validatsiya/natija/portal.csv -> portal_v14.csv
```
Keyin:
```
python scripts/ommaviy_hisob.py --kirish validatsiya/nuqtalar_fargona.csv --chiqish validatsiya/natija
python scripts/kalibrlash.py --natija validatsiya/natija --chiqish validatsiya/natija/t06_v131_3yil --yil 2015 2016 2017 --teng 0.5 2 5 10 --bootstrap 200
```
Tuproq keshi bor, `--qayta` ishlatilmaydi. CDS'ga so'rov ketmaydi. Agar so'rov ketsa, to'xtat va hisobotda yoz.

## 5. Solishtirish (kutilgan: farq 0)
- `mu.csv` (v1.3.1) va `mu_v13.csv`: 6 ta omil ustuni (`mu_ph` … `mu_sovuqsiz`) va `t_mavsum` har bir `id` + `ekin` + `takroriy` bo'yicha bir xil bo'lishi kerak. Maksimal |farq| ni yoz.
- `t06_v131_3yil` va `t06_v13_3yil`: `nuqta_ichi` (teng 0.5 va 2), `auc_makro`, gibrid − chastota bir xil bo'lishi kerak.
- Farq chiqsa TUZATMA. Qaysi nuqta, ekin va omilda farq borligini va mumkin sababini (masalan, `mu_v13.csv` boshqa yillar yoki boshqa kesh bilan hisoblangan) hisobotda yoz.

## Hisobot
- O'zgargan fayllar va har birida 1 qatorlik izoh.
- 5-bo'lim jadvali: v1.3 va v1.3.1 yonma-yon, maksimal |farq|.
- Ogohlantirishlar haqiqiy holatda chiqdimi: eski `mu_v14.csv` ni `--mu` bilan va `--issiqlik` siz yurgizganda.

## Qabul mezoni
- `python -m pytest -q` (to'liq) va JS testlar o'tadi.
- `docs/YOL_XARITASI.md`: T15 qatori.
- `climate_data/*.gz` commitga qo'shilmaydi (bu topshiriqqa kirmaydi).
- Commit: `T15: kalibrlashda issiqlik sozlamasi, v1.3.1 qayta hisob`. Bu topshiriq fayli ham commitga kirsin. `validatsiya/natija` dagi fayllar avvalgi topshiriqlardagi tartibda commitga kiradi.
