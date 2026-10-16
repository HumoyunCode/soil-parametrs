---
name: maqola-natijalari
description: Maqola uchun namuna nuqtalarini yig'ish, S_final va H ni hisoblash, jadval va rasmlarni qayta yaratish qoidalari. Maqoladagi raqam, jadval yoki rasm bilan ishlaganda ishlat.
---

# Maqola natijalari: qoidalar

## Manbalar (faqat shular)
- Tuproq: `source` = `isric_raster` yoki `isric_live`. `regional_calibrated` yoki boshqa sun'iy manba **taqiqlanadi**.
- Ob-havo: ERA5-Land, `weather_service` fayllari. Mavsum yili va `davr` natijada yoziladi.
- Sho'rlanish: HWSD v2.0 (`soil_data/hwsd/`). Bu sinf darajasidagi baho, maqolada shunday yoziladi.

## Qayta yaratish
- Nuqtalar ro'yxati: `docs/maqola/nuqtalar.csv`. Ustunlar: `id, lat, lon, hudud, yer_turi, izoh`.
- Hisob: `python scripts/maqola_hisob.py`. Natijalar `results/` ga yoziladi:
  - xom JSON;
  - jadvallar CSV;
  - `results/meta.json` (sana, git holati yoki fayl sanalari, `davr`, manbalar).
- Maqoladagi har raqam `results/` dagi faylga bog'lanadi. Qo'lda raqam yozilmaydi.

## Hisoblanadigan ko'rsatkichlar
- Platforma: S_final, mu_i, K_hard, Λ, holat.
- Maqola: z, C (oddiy kosinus), C_w, S, H (`moslik-modeli` skilliga qarang).
- Baza usullar:
  - oddiy kosinus [0;1];
  - vaznli yig'indi Σ w·mu;
  - sof Libix min(mu).
- Moslik:
  - har nuqtada H va S_final reytinglari orasida Spirmen ρ;
  - Top-1 mosligi;
  - teng ballar soni.
- Sezgirlik:
  - EC sinflari (1 → 2 → 4 → 8 dS/m);
  - γ ∈ {0,2; 0,3; 0,5};
  - vaznlar ±20%.

## Maqola matni
- Mavjud matn o'zgartirilmaydi. Qo'shimchalar ko'k rangda, almashtirilgan raqamlar sariq fon bilan belgilanadi (Humoyun ko'rishi uchun).
- Matnni boshqaruvchi (Opus) yozadi. docx ga qo'yish mexanikasini `dasturchi` bajaradi (python-docx, formatni saqlab).
