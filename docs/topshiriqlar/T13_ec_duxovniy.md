# T13: sho'rlanish omili mintaqaviy jadval bo'yicha (parametrlar v1.3)

**T12 tugagandan keyin bajariladi.**

## Qaror (Humoyun, 2026-12-01)
EC omili uchun FAO 56 (Maas–Hoffman) o'rniga Orol dengizi havzasi uchun tuzilgan mintaqaviy jadval ishlatiladi:

Duxovniy V.A. (tahr.) (2004), *Дренаж в бассейне Аральского моря в направлении стратегии устойчивого развития*, Toshkent, SIC ICWC, 9.26-jadval «Усредненные понижающие коэффициенты для расчета урожайности сельхозкультур в условиях различной степени засоления земель» (306-bet). PDF: https://www.cawater-info.net/library/rus/drainage_2.pdf

Faqat **"без промывки" (sho'r yuvilmagan)** ustunlari ishlatiladi. "После промывки" ustunida qiymatlar soni ekinlar soniga mos emas, shuning uchun u ishonchsiz.

FAO qiymatlari JSON'da saqlanib qoladi: v1.2 bilan solishtirish uchun kerak.

## 1. `data/ekin_parametrlari.json`
- `versiya` "v1.3", `sana` "2026-12-01", `izoh` ga: "v1.3: EC omili Duxovniy (2004) 9.26-jadvali bo'yicha".
- `manbalar` ga:
  `"D04": "Duxovniy V.A. (tahr.) (2004), Дренаж в бассейне Аральского моря..., SIC ICWC, 9.26-jadval, 306-bet (без промывки ustunlari)"`
- `umumiy` ga:
  ```json
  "ec_usul": "duxovniy",
  "ec_sinflar": {"nuqtalar_ds_m": [2, 3, 6, 12], "manba": "D04", "izoh": "0-2 sho'rlanmagan; 2-4, 4-8, 8-16 sinflar o'rtasi 3, 6, 12"}
  ```
- Har bir ekinning `ec` bo'limiga `"duxovniy": [k2_4, k4_8, k8_16]` (manba D04):

| Ekin | duxovniy |
|---|---|
| g'o'za | [0.96, 0.72, 0.45] |
| kuzgi bug'doy | [0.90, 0.57, 0.34] |
| makkajo'xori (asosiy ham, takroriy ham; "кукуруза на зерно") | [0.95, 0.67, 0.42] |
| sholi | [1.00, 0.90, 0.80] |
| kartoshka | [1.08, 0.84, 0.53] |
| beda | [0.89, 0.68, 0.43] |

  Mavjud `t`, `b` qiymatlariga TEGILMAYDI.

## 2. `ekin_parametrlari.py`: μ_ec
`umumiy.ec_usul == "duxovniy"` bo'lsa:
```
k = duxovniy ro'yxati, har biri min(k, 1.0) bilan cheklanadi (kartoshka 1.08 → 1.0)
EC ≤ 2          → μ = 1.0
2 < EC < 3      → 1.0 dan k[0] gacha chiziqli
3 ≤ EC < 6      → k[0] dan k[1] gacha chiziqli
6 ≤ EC < 12     → k[1] dan k[2] gacha chiziqli
EC ≥ 12         → μ = k[2]
EC > 16         → μ = k[2] va ogohlantirish "ec_jadvaldan_tashqari"
EC None         → μ None (avvalgidek)
```
`ec_usul == "fao"` yoki belgi yo'q bo'lsa, eski Maas–Hoffman ishlaydi. `_tekshir`: `duxovniy` 3 ta musbat son, `ec_usul` faqat "duxovniy" yoki "fao".

Ogohlantirish `ekin_mu` natijasidan portal va T05 ga uzatiladi. Bu mavjud ogohlantirish mexanizmi orqali qilinsin. Agar mexanizm yo'q bo'lsa, `gibrid_tavsiya` da EC > 16 bo'lsa ogohlantirish qo'shilsin.

**Eslatma (MODEL.md ga):** v1.3 da μ_ec ≥ 0.34, shuning uchun EC amalda veto bo'lmaydi, faqat ballni pasaytiradi. Mintaqa ma'lumotiga ko'ra 16 dS/m gacha ekinlar 34–100% hosil beradi.

## 3. v1.2 natijalarini saqlash (ishga tushirishdan OLDIN)
- `validatsiya/natija/mu.csv` → nusxa `validatsiya/natija/mu_v12.csv`.
- `validatsiya/natija/t06_2016_v12` papkasi o'z holicha qoladi.

## 4. Testlar
| № | Holat | Kirish | Kutilgan natija |
|---|---|---|---|
| 1 | sho'rlanmagan | g'o'za, EC 1.5 | μ = 1.0 |
| 2 | sinf o'rtasi | g'o'za, EC 3 / 6 / 12 | 0.96 / 0.72 / 0.45 |
| 3 | interpolatsiya | bug'doy, EC 4.5 | 0.90 + (0.57 − 0.90)·(1.5/3) = 0.735 |
| 4 | 2 va 3 orasida | beda, EC 2.5 | 1.0 + (0.89 − 1.0)·0.5 = 0.945 |
| 5 | yuqori | sholi, EC 14 | 0.80 |
| 6 | jadvaldan tashqari | makkajo'xori, EC 20 | 0.42 + ogohlantirish |
| 7 | kartoshka cheklovi | kartoshka, EC 3 | 1.0 (1.08 emas) |
| 8 | eski usul | soxta JSON, `ec_usul` "fao" | v1.2 dagi Maas–Hoffman natijasi |
| 9 | veto yo'q | g'o'za, EC 15, gibrid | K = 1, S > 0 |
| 10 | noto'g'ri | `duxovniy` 2 ta son | `ValueError` |

## 5. Ishga tushirish
```
python scripts/ommaviy_hisob.py --kirish validatsiya/nuqtalar_fargona.csv --chiqish validatsiya/natija
python scripts/kalibrlash.py --natija validatsiya/natija --chiqish validatsiya/natija/t06_2016_v13 --yil 2016 --bootstrap 200
```

## Hisobot
- Bitta jadval: v1.1, v1.2, v1.3 yonma-yon. Ustunlar: `nuqta_ichi` (95% oraliq) va `auc_makro`, gibrid va chastota uchun, to'liq va umumiy to'plamda.
- `nuqta_ichi_ekinlar.csv`: 6 ekin × 3 versiya (gibrid).
- `farqlar.csv` dan gibrid − chastota (v1.3).
- 2016 nuqtalarida har ekin uchun `mu_ec` ning min, o'rtacha va max (v1.2 va v1.3).
- Tanlangan γ.

Bu sinov natijasi, maqola raqamlari emas.

## Qabul mezoni
- `python -m pytest -q` va JS testlar o'tadi.
- `docs/MODEL.md`: EC bo'limi yangilanadi (formula, manba D04, veto eslatmasi).
- `docs/YOL_XARITASI.md`: T13 qatori.
- Commit: `T13: EC Duxovniy (2004) jadvali bo'yicha (v1.3)`.
