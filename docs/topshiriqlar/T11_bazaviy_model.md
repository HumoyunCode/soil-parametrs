# T11: sodda bazaviy model ("chastota")

## Maqsad
Taqrizchining savoliga javob berish: model "eng ko'p ekiladigan ekinni taxmin qilish"dan yaxshiroqmi? Buning uchun `scripts/kalibrlash.py` dagi modellar ro'yxatiga tuproq va iqlimni umuman ishlatmaydigan bazaviy model qo'shiladi.

`gibrid_model.py`, `ekin_parametrlari.py`, JSON va boshqa modellar hisobiga TEGILMAYDI.

## Model `chastota`
- Faqat **kalibrlash qismi** (`qism = kalib`) nuqtalaridan, yil filtridan keyin hisoblanadi: har ekin uchun p(ekin) = shu ekin kuzatilgan nuqtalar soni / kalibrlash nuqtalari soni.
- Ball hamma nuqtada bir xil: `S = 100 · p(ekin)`. Test qismidagi kuzatilgan ekinlar ishlatilmaydi.
- Kalibrlashda uchramagan ekin uchun S = 0 (None emas).
- Umumiy to'plamda (4 ekin) ham shu ballar ishlatiladi.

## Natijalarga qo'shilishi
- `modellar_test.csv`, `modellar_umumiy.csv`, `nuqta_ichi_ekinlar.csv`, `auc_ekinlar.csv` da `chastota` qatori.
- `farqlar.csv` ga: gibrid − chastota (to'liq to'plam) va kosinus − chastota (umumiy to'plam), `nuqta_ichi` va `auc_makro` uchun, bootstrap oralig'i bilan.
- `meta.json` ga `chastota_ulushlar` (ekin → p).
- `yaroqli_ulush` va `ortiqcha_yaroqli` chastota uchun ham hisoblanadi (ma'nosi kam, lekin jadval to'liq bo'lsin).

## Testlar (`tests/test_kalibrlash.py`)
| № | Holat | Kirish | Kutilgan natija |
|---|---|---|---|
| 1 | ulushlar | kalib: 3 g'o'za, 1 bug'doy | p(g'o'za) 0.75, p(bug'doy) 0.25, qolganlari 0 |
| 2 | test ma'lumoti ishlatilmaydi | test qismidagi kuzatilgan ekinlarni o'zgartirish | `chastota` ballari o'zgarmaydi |
| 3 | nuqta ichida | kalib: hammasi bug'doy; test nuqtasida kuzatilgan bug'doy | c = 1.0 |
| 4 | farq | soxta ma'lumotda gibrid − chastota | `farqlar.csv` da qator bor, qiymati qo'lda hisoblangan bilan teng |

## Ishga tushirish
```
python scripts/kalibrlash.py --natija validatsiya/natija --chiqish validatsiya/natija/t06_2016 --yil 2016 --bootstrap 200
```
Hisobotda: `modellar_test.csv`, `modellar_umumiy.csv`, `farqlar.csv` va `meta.json` dagi `chastota_ulushlar`, to'liq matni bilan.

## Qabul mezoni
- `python -m pytest -q` o'tadi.
- `docs/MODEL.md` validatsiya bo'limiga bir qator: "Bazaviy model `chastota`: ekinlar kalibrlash qismidagi uchrash ulushi bo'yicha tartiblanadi".
- `docs/YOL_XARITASI.md` ga T11 qatori.
- Commit: `T11: chastota bazaviy modeli`.
