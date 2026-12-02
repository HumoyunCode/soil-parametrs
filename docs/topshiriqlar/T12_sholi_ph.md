# T12: sholi uchun pH faqat veto sifatida (parametrlar v1.2)

## Qaror (Humoyun, 2026-12-01)
Sholi suv bostirib yetishtiriladi. Suv bostirilganda tuproq pH i neytral tomonga siljiydi (ishqoriy tuproqda pasayadi), shuning uchun quruq tuproqning pH i sholi uchun boshqa ekinlardagidek cheklovchi emas. Mahalliy dalillar sholining pH 7.8–8.0 li dalalarda ekilishini ko'rsatadi. Yangi optimum raqami o'ylab topilmaydi: pH faqat EcoCrop'ning absolyut chegaralarida veto bo'lib qoladi.

**Halollik sharti:** bu o'zgarish 2016 sinov natijasidan keyin kiritilmoqda. Shuning uchun v1.1 va v1.2 natijalari ikkalasi saqlanadi va maqolada ikkalasi ko'rsatiladi.

## 1. `data/ekin_parametrlari.json`
- `versiya` "v1.2", `sana` "2026-12-01", `izoh` ga: "v1.2: sholida pH faqat veto (a, d chegaralari)".
- `ekinlar.sholi.ph` ga `"faqat_veto": true` qo'shiladi. a, b, c, d qiymatlariga TEGILMAYDI.
- `manbalar` ga qo'shiladi:
  - `"PN": "Ponnamperuma F.N. (1972), The chemistry of submerged soils, Advances in Agronomy 24, IV.B bo'lim (pH), 51-bet"`
  - `"K22": "Karimov va boshq. (2022), Change of the mechanical composition... grassland-alluvial soils with rice plantation, EJARE, 2-jadval (sholi dalasi pH 7.78-7.98)"`
  - `"ST": "O'zbekiston Milliy statistika qo'mitasi (2026), SIAT: barcha toifadagi xo'jaliklarda yetishtirilgan sholi, 2025 (Farg'ona 47.4, Andijon 40.6, Namangan 23.2 ming t)"`
- `sholi.ph` ning manba maydoniga "PN, K22, ST" qo'shiladi.

## 2. `ekin_parametrlari.py`
pH μ hisoblanadigan joyda: agar `ph.get("faqat_veto") is True` bo'lsa,
```
μ_ph = 0  agar pH <= a yoki pH >= d
μ_ph = 1  aks holda
```
Boshqa ekinlar va boshqa omillar o'zgarmaydi. `faqat_veto` belgisi yo'q bo'lsa, eski trapetsiya ishlaydi. `_tekshir` `faqat_veto` ni faqat bool sifatida qabul qilsin.

Portal (`gibrid_tavsiya.py`) `ekin_mu` ni ishlatgani uchun o'zgarish u yerga ham avtomatik o'tadi. Kosinus modeli (`ekin_tavsiya.py`) o'zgarmaydi.

## 3. v1.1 natijalarini saqlash (ishga tushirishdan OLDIN)
- `validatsiya/natija/t06_2016` papkasining nomi `validatsiya/natija/t06_2016_v11` ga o'zgartiriladi.
- `validatsiya/natija/mu.csv` dan nusxa olinadi: `validatsiya/natija/mu_v11.csv`.

## 4. Testlar
| № | Holat | Kirish | Kutilgan natija |
|---|---|---|---|
| 1 | ishqoriy | sholi, pH 7.9 | μ_ph = 1.0 |
| 2 | yuqori chegara | sholi, pH 9.0 | μ_ph = 0, gibridda K = 0, `veto_sababi` "ph" |
| 3 | quyi chegara | sholi, pH 4.5 | μ_ph = 0 |
| 4 | boshqa ekin | g'o'za, pH 7.9 | μ_ph v1.1 dagi bilan bir xil |
| 5 | belgi yo'q | soxta JSON'da `faqat_veto` yo'q | eski trapetsiya natijasi |
| 6 | noto'g'ri belgi | `"faqat_veto": "ha"` | `ValueError` |

## 5. Ishga tushirish
```
python scripts/ommaviy_hisob.py --kirish validatsiya/nuqtalar_fargona.csv --chiqish validatsiya/natija
python scripts/kalibrlash.py --natija validatsiya/natija --chiqish validatsiya/natija/t06_2016_v12 --yil 2016 --bootstrap 200
```

## Hisobot
Bitta jadval: v1.1 va v1.2 yonma-yon. Ustunlar: `nuqta_ichi` (95% oraliq), `auc_makro`, gibrid va chastota uchun, to'liq va umumiy to'plam. Yana:
- `nuqta_ichi_ekinlar.csv` dan sholi qatori (v1.1 va v1.2);
- `farqlar.csv` dan gibrid − chastota;
- tanlangan γ.

Bu sinov natijasi, maqola raqamlari emas.

## Qabul mezoni
- `python -m pytest -q` va JS testlar o'tadi.
- `docs/MODEL.md` parametrlar bo'limiga: "Sholi: pH faqat veto (a, d), suv bostirilgan tuproq pH i neytral tomonga siljiydi (Ponnamperuma 1972); mahalliy dalil K22, ST".
- `docs/YOL_XARITASI.md` ga T12 qatori.
- Commit: `T12: sholida pH faqat veto (v1.2)`.
