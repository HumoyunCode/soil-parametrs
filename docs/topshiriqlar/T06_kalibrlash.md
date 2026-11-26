# T06: kalibrlash va metrikalar (`scripts/kalibrlash.py`)

## Maqsad
T05 natijalari (`validatsiya/natija/mu.csv`, `kirish.csv`, `portal.csv`) asosida:
1. gibrid modelda γ ni kalibrlash qismida (`qism = kalib`) tanlash;
2. 6 ta modelni test qismida (`qism = test`) bir xil metrikalar bilan solishtirish.

Skript tarmoq va CDS'ga murojaat qilmaydi, faqat T05 CSV fayllarini o'qiydi. ERA5 (T04) hali tayyor bo'lmasa ham ishlaydi: `mu_harorat` bo'sh bo'lsa, omil hisobdan chiqariladi va `meta.json` da `iqlim_bor_soni` ko'rsatiladi.

Bu topshiriqda quyidagilarga TEGILMAYDI: `gibrid_model.py`, `ekin_parametrlari.py`, `data/ekin_parametrlari.json`, `scripts/ommaviy_hisob.py`, `ekin_tavsiya.py`. Ular faqat import qilinadi.

## Qarorlar (Humoyun, 2026-11-26)
- **Vaznlar:** teng, wᵢ = 1/|A|, A — shu nuqta va ekinda μ mavjud omillar. AHP yo'q; keyin qo'shiladi. T06 da vaznlar KALIBRLANMAYDI, ±30% tahlili T07 da teng vazndan boshlab qilinadi.
- **Asosiy mezon (ikki qism, birga):**
  - `yaroqli_ulush`: kuzatilgan ekin uchun S ≥ 50 bo'lgan nuqtalar ulushi;
  - `auc_makro`: ekinlar bo'yicha AUC o'rtachasi (kuzatilgan va kuzatilmagan ekin ballarini ajratish).
  - S ≥ 50 yolg'iz ishlatilmaydi: hamma ekinga yuqori ball beradigan model ham undan o'tadi. Shuning uchun `ortiqcha_yaroqli` ham chiqariladi (pastda).
- **Qo'shimcha:** Top-1, Top-3. Teng ballar ko'pligi (o'rtacha 4.3 ekin) hisobotda ochiq yoziladi.
- **Sug'orish:** hamma nuqtalar sug'oriladigan yerda, "suv" omili yo'q. Lalmi yerlar bu validatsiyada tekshirilmaydi.
- **Modellar:** kosinus (portal), sof Libix, WGM, SAW, Storie, gibrid.

## Formula (gibrid)
```
S = 100 · 1[μᵢ > 0, i ∈ A∩V] · (min μ'ᵢ)^γ · Π μ'ᵢ^((1−γ)·wᵢ/Σwⱼ)
μ'ᵢ = max(μᵢ, ε) veto bo'lmagan omillar uchun; veto omillari (V = {ph, ec, harorat}) uchun μ'ᵢ = μᵢ
```
Hisob `gibrid_model.agregat(mu, w, gamma, veto=ekin_parametrlari.VETO, eps)` bilan qilinadi, qayta yozilmaydi.

## Ishga tushirish
```
python scripts/kalibrlash.py --natija validatsiya/natija --chiqish validatsiya/natija/t06 [--eps 0.05] [--bootstrap 1000] [--seed 42]
```

## 1. Ma'lumotni yig'ish
- `kirish.csv` dan faqat `holat = ok` nuqtalar olinadi (281 ta).
- Kuzatilgan ekin `label_1` dan, quyidagi jadval bo'yicha:

| label_1 | kuzatilgan ekin |
|---|---|
| cotton | g'o'za |
| wheat, wheat-other | kuzgi bug'doy |
| maize | makkajo'xori |
| rice | sholi |
| orchard | olma (proksi) |
| alfalfa | beda |
| wheat-maize, potato-maize | kuzgi bug'doy (asosiy ekin); takroriy makkajo'xori alohida hisoblanmaydi |
| boshqa | nuqta chiqariladi, sababi `meta.json` ga yoziladi |

- `mu.csv` dan har nuqta × 7 ekin uchun `takroriy = 0` qatori olinadi. μ ustunlari: `ph, gumus, tekstura, ec, harorat, sovuqsiz`. Bo'sh katak → None.
- Kartoshka kuzatilmagan: u faqat "kuzatilmagan" ball sifatida qatnashadi, uning AUC si hisoblanmaydi.

## 2. Modellar (hammasi bir xil μ dan)
`A` — shu nuqta va ekinda None bo'lmagan omillar. Teng vazn wᵢ = 1/|A|.

| Model | S |
|---|---|
| gibrid | `agregat(mu, w, gamma, VETO, eps)["S"]` |
| libix | `agregat(..., gamma=1)` |
| wgm | `agregat(..., gamma=0)` (veto va ε bilan) |
| saw | 100 · Σ wᵢ·μᵢ (veto yo'q, ε yo'q) |
| storie | 100 · Π μᵢ (veto yo'q, ε yo'q) |
| kosinus | `portal.csv` dagi `S_final` × 100 |

- `portal.csv` dagi ekin nomlari 7 ta ekinga moslashtiriladi (katta-kichik harf farqi va "(takroriy)" qo'shimchasi). Ro'yxatdagi boshqa ekinlar (masalan, Mosh) tashlab yuboriladi. Moslik jadvali skriptda aniq yoziladi; topilmagan ekin bo'lsa `ValueError`.
- `A` bo'sh bo'lsa S = None, bu ekin shu nuqtada metrikaga kirmaydi.

## 3. Metrikalar (`metrikalar(df, model)`)
`n` — nuqtalar soni, `S_obs` — kuzatilgan ekinning bali.
- `yaroqli_ulush` = ulush(S_obs ≥ 50).
- `ortiqcha_yaroqli` = nuqta boshiga S ≥ 50 bo'lgan KUZATILMAGAN ekinlar sonining o'rtachasi.
- `auc[ekin]`: ijobiy — shu ekin kuzatilgan nuqtalar, salbiy — qolgan nuqtalar, ball — shu ekinning S i. Teng ballar 0.5 deb sanaladi (Mann–Whitney). Faqat ijobiy va salbiy soni ≥ 5 bo'lgan ekinlar uchun.
- `auc_makro` = `auc[ekin]` larning oddiy o'rtachasi.
- `top1`, `top3`: ekinlar `gibrid_model.tartiblash` bilan tartiblanadi (D uchun ph va mavsum harorati, chegaralar JSON dan). Boshqa modellarda D = None.
- `top3_teng`: teng ballar tasodifiy tartiblanganda Top-3 ehtimolining o'rtachasi (analitik: guruhdagi o'rinlar bo'yicha). Bu Top-3 qanchalik teng ballarga bog'liqligini ko'rsatadi.
- `teng_soni`: birinchi o'rinda teng (farq < 0.5) turgan ekinlar sonining o'rtachasi.

## 4. Kalibrlash (faqat `kalib` qismi)
- γ to'ri: 0.00, 0.05, ..., 1.00 (21 qiymat). ε `--eps` bilan belgilanadi (standart 0.05).
- **Maqsad funksiyasi:** `auc_makro` maksimum. Teng bo'lsa (farq < 0.005) `yaroqli_ulush` kattasi, u ham teng bo'lsa kichik γ tanlanadi.
- Har γ uchun `yaroqli_ulush`, `auc_makro`, `ortiqcha_yaroqli`, `top3` yoziladi (`gamma_tori.csv`).
- ε tekshiruvi: tanlangan γ da ε ∈ {0.01, 0.05, 0.10} uchun kalib metrikalari (`eps_tekshiruv.csv`). ε o'zgartirilmaydi, faqat hisobot.

## 5. Test va ishonch oralig'i
- Tanlangan γ bilan 6 model `test` qismida baholanadi.
- 95% ishonch oralig'i: `blok` bo'yicha bootstrap (bloklar qaytarib tanlanadi, `--bootstrap` marta, `--seed`). `yaroqli_ulush` va `auc_makro` uchun.
- Juft solishtirish: gibrid − kosinus va gibrid − WGM farqi uchun bir xil bootstrap namunalarida 95% oraliq.

## Chiqish fayllari (`<chiqish>/`)
1. `ballar.csv`: `id, qism, blok, kuzatilgan, model, ekin, S` (tanlangan γ bilan).
2. `gamma_tori.csv`: `gamma, yaroqli_ulush, auc_makro, ortiqcha_yaroqli, top1, top3`.
3. `eps_tekshiruv.csv`.
4. `modellar_test.csv`: `model, n, yaroqli_ulush, yaroqli_q2.5, yaroqli_q97.5, auc_makro, auc_q2.5, auc_q97.5, ortiqcha_yaroqli, top1, top3, top3_teng, teng_soni`.
5. `auc_ekinlar.csv`: `model, ekin, n_ijobiy, n_salbiy, auc`.
6. `farqlar.csv`: juft solishtirish.
7. `meta.json`: `sana`, `git_commit`, `gamma`, `eps`, `nuqtalar_soni` (kalib/test), `chiqarilgan` (sabab bo'yicha), `iqlim_bor_soni`, `mu_ec_bor_soni`, `seed`, `bootstrap`.

Format: None → bo'sh katak, sonlar 4 xona, UTF-8. `validatsiya/natija/` allaqachon `.gitignore` da.

## Testlar (`tests/test_kalibrlash.py`)
Haqiqiy T05 fayllari ishlatilmaydi, `tmp_path` da kichik soxta CSV lar yasaladi.

| № | Holat | Kirish | Kutilgan natija |
|---|---|---|---|
| 1 | label moslash | `wheat-other`, `orchard`, `unknown` | kuzgi bug'doy, olma; `unknown` chiqariladi, `meta.json` da sanalgan |
| 2 | gibrid = agregat | bitta nuqta, μ = {ph 1, gumus 0.9, tekstura 0.8}, γ 0.5 | S `gibrid_model.agregat` natijasiga teng (1e-9) |
| 3 | veto | mu_ph = 0 | gibrid, libix, wgm, storie S = 0; saw S > 0 |
| 4 | yo'q omil | mu_ec va mu_harorat bo'sh | vaznlar 1/3 dan; xato yo'q |
| 5 | SAW, Storie | μ = {0.5, 1.0} | saw 75.0; storie 50.0 |
| 6 | AUC mukammal | kuzatilgan ekin balli doim eng katta | auc = 1.0 |
| 7 | AUC teng ballar | hamma ballar teng | auc = 0.5 |
| 8 | AUC kam namuna | ijobiy soni 3 | shu ekin `auc_makro` ga kirmaydi |
| 9 | yaroqli va ortiqcha | 2 nuqta: S_obs 60 va 40; boshqa ekinlardan 2 tasi ≥ 50 va 0 tasi | `yaroqli_ulush` 0.5; `ortiqcha_yaroqli` 1.0 |
| 10 | top3_teng | 5 ekin teng, kuzatilgan ular orasida | `top3_teng` = 0.6 |
| 11 | γ tanlash teng holatda | ikki γ da auc farqi < 0.005, yaroqli teng | kichik γ tanlanadi |
| 12 | kosinus nomlari | `Kuzgi bug'doy`, `Mosh (takroriy)` | birinchisi moslanadi, ikkinchisi tashlanadi; noma'lum 7-ekin nomi bo'lsa `ValueError` |
| 13 | bootstrap takrorlanuvchan | bir xil seed bilan 2 marta | oraliqlar bir xil |
| 14 | kalib/test ajratish | kalibrlash | γ tanlashda `test` qatorlari ishlatilmaydi (test qatorlarini o'zgartirish γ ni o'zgartirmaydi) |

## Haqiqiy ishga tushirish (testlardan keyin)
```
python scripts/kalibrlash.py --natija validatsiya/natija --chiqish validatsiya/natija/t06 --bootstrap 200
```
ERA5 hali yo'q bo'lsa natija faqat tuproq va EC bo'yicha chiqadi. Bu XATO EMAS, maqola raqamlari emas.

Hisobotda: `meta.json`, `modellar_test.csv` va `gamma_tori.csv` ning to'liq matni.

## Qabul mezoni
- `python -m pytest tests/test_kalibrlash.py -q` va `python -m pytest -q`: hamma testlar o'tadi.
- `docs/YOL_XARITASI.md` da T06 qatori: "kod tayyor, ERA5 dan keyin qayta ishga tushiriladi".
- Commit: `T06: kalibrlash va metrikalar skripti`.
