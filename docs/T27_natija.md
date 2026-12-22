# T27: v2 ko'rilmagan nuqtalarda (2026-12-22)

Bayonnoma natijadan oldin commit qilingan (`985e6fa`): `docs/topshiriqlar/T27_validatsiya.md`. Kod: `scripts/t27_validatsiya.py`. 1521 yangi nuqta (18 tasi tuproq ma'lumoti yo'qligi uchun chiqdi). Natija fayllari: `validatsiya/natija_t27/` (gitignore, qayta hosil qilinadi).

## Mezonlar: 5 tadan 3 tasi o'tdi
| № | Mezon (Qashqadaryo 2018) | Natija (95 % oraliq) | O'tdimi |
|---|---|---|---|
| M1 | Ekilgan ekin boshqalardan ko'proq "mos" (S ≥ 50) | farq 0.001 (0.000–0.003) | **yo'q** |
| M2 | Tartib tasodifdan yaxshi | `nuqta_ichi` 0.717 (0.678–0.757) | ha |
| M3 | 5 guruhdan ≥ 3 tasida ham | 5 tasida | ha |
| M4 | v2 v1 dan yaxshi (6 ekin) | +0.115 (−0.015 – +0.240) | **yo'q** |
| M5 | GAEZ tartibi bilan mos (13 ekin) | Spearman 0.564 (0.485–0.640) | ha |

## Guruhlar bo'yicha
| Guruh | n | `nuqta_ichi` 14 ekin | v2 − v1 (6 ekin) | v2 − GAEZ (6 ekin) | v2 − kosinus (4 ekin) | Spearman GAEZ (13) |
|---|---|---|---|---|---|---|
| Qashqadaryo 2018 | 322 | 0.717 | +0.115 (−0.015, 0.240) | +0.032 (−0.035, 0.094) | −0.096 (−0.186, −0.013) | 0.564 |
| Farg'ona 2017 | 259 | 0.751 | +0.112 (0.027, 0.189) | −0.001 (−0.056, 0.048) | −0.076 (−0.106, −0.042) | 0.745 |
| Farg'ona 2018 | 245 | 0.721 | +0.055 (0.007, 0.089) | −0.065 (−0.130, −0.018) | −0.099 (−0.112, −0.089) | 0.719 |
| Samarqand 2016 | 306 | 0.638 | +0.102 (0.034, 0.169) | −0.055 (−0.133, 0.014) | −0.114 (−0.156, −0.073) | 0.459 |
| Xorazm 2015 | 389 | 0.739 | +0.361 (0.275, 0.458) | +0.127 (0.087, 0.175) | +0.003 (−0.002, 0.011) | 0.600 |

- v2 v1 dan 4 guruhda aniq yaxshi, Qashqadaryoda farq ishonchli emas.
- **Eski kosinus 4 umumiy ekinda 4 guruhda v2 dan yaxshi**, Xorazmda teng. Bu maqolada yashirilmaydi.
- `chastota` (ekin ulushi, tuproq va iqlimsiz) 14 ekinda hamma guruhda v2 dan yuqori: 0.91–0.96. U fermer odatini biladi, moslikni emas.
- γ = 0, 0.5, Khiddir, Storie natijasi γ = 1 ga yaqin (farq ko'pi bilan 0.03): bu ma'lumot γ ni tanlashga yordam bermaydi.
- Ekin bo'yicha natija notekis (Qashqadaryo): bug'doy 0.93, beda 0.72, g'o'za 0.51 va makkajo'xori 0.51 (tasodif darajasi). Umumiy ko'rsatkichni asosan bug'doy ko'taradi.

## Nega shunday (bayonnomadan KEYIN qilingan tahlil, dalil emas, izoh)
1. **Hamma ekin "mos" chiqadi.** Xorazmdan tashqari 4 guruhda S < 50 amalda yo'q (0–0.1 %). Xorazmda (EC 4.95) ballarning 21 % i "mos emas", farq 0.222. Chegara 70 ga ko'tarilsa Qashqadaryoda ham farq bor: 0.200 (0.144–0.245). Lekin bu chegara natijadan keyin tekshirildi, mezonni almashtirmaydi.
2. **Model bir hudud ichida dalalarni deyarli ajratmaydi.** Hamma nuqtada bir xil tartib qo'yilsa ham natija shunday: Qashqadaryoda 0.726 (model 0.717), Samarqandda 0.730 (model 0.638).
3. **Sabab kirish ma'lumotida.** HWSD butun hududga 1–3 xil EC qiymatini beradi: Xorazmda hamma 389 nuqtada 4.95, Farg'onada 1.0 yoki 2.48, Qashqadaryoda 1.0 yoki 3.57. SoilGrids pH i ham tor: nuqtalarning 90 % i Xorazmda 7.50–7.60, Qashqadaryoda 7.58–7.88. Nuqtadagi asl sho'rlanish ko'rinmaydi.
4. **Harorat deyarli cheklamaydi:** cheklovchi omil 0–2.5 % holatda harorat, pH esa 38–93 %.

## Xulosa
- **Aytsa bo'ladi:** v2 hududlarni sho'rlanish bo'yicha ajratadi, ekinlar tartibi GAEZ bilan mos, tartib tasodifdan yaxshi.
- **Aytib bo'lmaydi:** v2 kosinusdan yaxshi bashorat qiladi; v2 ochiq ma'lumot bilan alohida dalani ajratadi.
- Dala darajasi uchun o'lchangan EC va pH kerak (laboratoriya T21, datchik T23).
- Ekilgan ekin eng mos ekin degani emas. Tavsiyaning asosiy tekshiruvi agronomlar bahosi (T28).

## Hali qilinmagan
`MODEL.md` 7-bo'limidagi sezgirlik tahlilining qolgan qismi: 100 va 10 nuqtalari, chegaralar ±10 %, OC ballga kiritilgan holat, ECe Sys va Duxovniy bilan, sabzi mintaqasi.
