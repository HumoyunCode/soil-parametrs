# T10: olmani chiqarish va nuqta ichidagi metrika

## Qarorlar (Humoyun, 2026-11-30)
1. **Olma modeldan chiqariladi.** Model faqat dala ekinlari bilan ishlaydi: g'o'za, kuzgi bug'doy, makkajo'xori, sholi, kartoshka, beda (+ takroriy makkajo'xori). Sabab: olma ko'p yillik daraxt, EC parametri yo'q, bir yillik o'rinbosar uchun validatsiya ma'lumoti yetarli emas.
2. **Validatsiyaning asosiy natijasi uch qatlamdan iborat bo'ladi:**
   - **yaroqlilik:** `yaroqli_ulush` (kuzatilgan ekin uchun S ≥ 50);
   - **farqlash (asosiy):** `nuqta_ichi` — nuqta ichidagi solishtirish (pastda);
   - **qo'shimcha:** nuqtalar aro `auc_makro`, Top-1, Top-3.

   Nuqtalar aro AUC yer sifatiga bog'liq bo'lib chalg'itadi: gumus va tekstura ekinga xos emas, paxta va bug'doy esa ko'pincha sifati pastroq yerlarga ekiladi. Nuqta ichida bu ta'sir yo'qoladi.

## A. Olmani chiqarish
1. `data/ekin_parametrlari.json`:
   - `ekinlar` dan `olma` o'chiriladi;
   - `versiya` "v1.1", `sana` "2026-11-30";
   - `izoh` ga qo'shiladi: "v1.1: olma chiqarildi (faqat dala ekinlari)".
   - `manbalar` ga tegilmaydi.
2. Butun repoda `olma`, `orchard`, `Bog'` so'zlarini qidir (kod, testlar, i18n, frontend). Har birini olib tashla yoki moslashtir. Ekinlar soni (7 ta) qattiq yozilgan joylar bo'lsa, ularni JSON'dan o'qiladigan qil.
3. `scripts/kalibrlash.py`: `orchard` endi chiqariladigan label bo'ladi, `meta.json` dagi sababi `olma_chiqarilgan`. Kosinusning portal nomlari moslashtirilishi ham shunga mos yangilansin.
4. `gibrid_tavsiya.py`, `i18n_server.py`, `static/js/i18n.js`: `gib_crop_olma` va unga bog'liq matnlar olib tashlansin.
5. T08 dagi "olma: `parametr_yoq` = [ec, sovuqsiz]" testi o'rniga: **sholi**, iqlim bor → `yoq_omillar` bo'sh, `parametr_yoq` = ["sovuqsiz"].
6. Kosinus modeli (`ekin_tavsiya.py`) va uning 10 ta ekinli ro'yxatiga TEGILMAYDI.

## B. Nuqta ichidagi metrika (`scripts/kalibrlash.py`)
Har bir nuqta i uchun (faqat `takroriy = 0` qatorlari):
```
o  = kuzatilgan ekin, S_o — uning balli (None bo'lsa nuqta chiqariladi)
J  = shu nuqtadagi boshqa ekinlar, S_j ≠ None
c_i = ( #{j: S_o − S_j ≥ 0.5} + 0.5 · #{j: |S_o − S_j| < 0.5} ) / |J|     (|J| = 0 bo'lsa nuqta chiqariladi)
nuqta_ichi = c_i larning o'rtachasi
```
Teng ball chegarasi 0.5 modeldagi `tartiblash` bilan bir xil. U `TENG_FARQ` konstantasidan olinadi, qayta yozilmaydi. Qiymatlar: 0.5 = tasodif, 1.0 = kuzatilgan ekin har doim eng yuqori, 0.0 = har doim eng past.

Chiqishlar:
- `modellar_test.csv` ga ustunlar: `nuqta_ichi`, `nuqta_ichi_q2.5`, `nuqta_ichi_q97.5` (blok bo'yicha bootstrap, mavjud mexanizm bilan), `nuqta_ichi_gozasiz` (kuzatilgan ekini g'o'za bo'lgan nuqtalarsiz).
- Yangi fayl `nuqta_ichi_ekinlar.csv`: `toplam, model, ekin, n, nuqta_ichi` (kuzatilgan ekin bo'yicha c_i o'rtachasi).
- `farqlar.csv` ga gibrid − kosinus (umumiy to'plam) va gibrid − WGM (to'liq to'plam) uchun `nuqta_ichi` farqlari qo'shiladi.
- Umumiy to'plamda (kosinus bilan solishtirish) J faqat 4 ta umumiy ekindan olinadi.

**Kalibrlash maqsadi o'zgaradi:** γ `nuqta_ichi` maksimumi bo'yicha tanlanadi. Teng bo'lsa (farq < 0.005) `yaroqli_ulush` kattasi, u ham teng bo'lsa kichik γ. `gamma_tori.csv` ga `nuqta_ichi` ustuni qo'shiladi.

## C. Hujjatlar
- `docs/MODEL.md`: ekinlar ro'yxati yangilanadi. Validatsiya bo'limiga yuqoridagi uch qatlam va nuqta ichidagi metrika formulasi yoziladi (yuqoridagi matndan).
- `docs/YOL_XARITASI.md`: T10 qatori.

## Testlar
| № | Holat | Kirish | Kutilgan natija |
|---|---|---|---|
| 1 | mukammal | 1 nuqta, S_o 90, boshqalar 50, 60 | `nuqta_ichi` = 1.0 |
| 2 | teng | S_o 80, boshqalar 80, 80 | 0.5 |
| 3 | eng past | S_o 10, boshqalar 50, 60 | 0.0 |
| 4 | teng chegarasi | S_o 80.3, boshqa 80.0 | 0.5 (farq < 0.5) |
| 5 | aralash | S_o 70, boshqalar 50, 70, 90 | (1 + 0.5 + 0) / 3 = 0.5 |
| 6 | S_o yo'q | S_o None | nuqta chiqariladi |
| 7 | boshqa ekin yo'q | J bo'sh | nuqta chiqariladi |
| 8 | g'o'zasiz | 2 nuqta: g'o'za c = 0, bug'doy c = 1 | `nuqta_ichi` 0.5, `nuqta_ichi_gozasiz` 1.0 |
| 9 | γ tanlash | ikki γ: `nuqta_ichi` 0.60 va 0.62 | 0.62 li γ tanlanadi |
| 10 | olma yo'q | `ekin_parametrlari.yukla()["ekinlar"]` | 6 ta ekin, `olma` yo'q |
| 11 | orchard | `label_1 = orchard` | nuqta chiqariladi, sababi `olma_chiqarilgan` |

## Ishga tushirish (testlardan keyin)
```
python scripts/ommaviy_hisob.py --kirish validatsiya/nuqtalar_fargona.csv --chiqish validatsiya/natija
python scripts/kalibrlash.py --natija validatsiya/natija --chiqish validatsiya/natija/t06_2016 --yil 2016 --bootstrap 200
```
Hisobotda: `meta.json`, `modellar_test.csv`, `nuqta_ichi_ekinlar.csv`, `gamma_tori.csv`, to'liq matni bilan. Bu sinov natijasi (2015 iqlimi hali yo'q), maqola raqamlari emas.

## Qabul mezoni
- `python -m pytest -q` va JS testlar o'tadi.
- Commit: `T10: olma chiqarildi, nuqta ichidagi metrika`.
