# T27: v2 ni ko'rilmagan nuqtalarda tekshirish (bayonnoma)

**Bu bayonnoma natija hisoblanishidan OLDIN yozildi va commit qilindi (2026-12-22).** Natijadan keyin mezon ham, parametr ham o'zgartirilmaydi. Bayonnomadan chetga chiqish bo'lsa, hisobotda alohida yoziladi.

Model: `docs/MODEL.md` v2.1, `data/ekin_parametrlari_v2.json` (commit `f961094`). Kalibrlash yo'q.

## Nuqtalar
Manba: Remelgado va boshq. (2020). Avval ishlatilgan poligonlar (`validatsiya/nuqtalar_*.csv`, `fid`) chiqariladi.

| Guruh | Yangiligi | O'rni |
|---|---|---|
| Qashqadaryo 2018 | hudud umuman ko'rilmagan | **asosiy sinov** |
| Farg'ona 2017, Farg'ona 2018 | hudud ko'rilgan, nuqtalar yangi | yordamchi |
| Samarqand 2016, Xorazm 2015 | hudud va yil ko'rilgan, nuqtalar yangi | yordamchi |

Farg'ona 2011 olinmaydi (2010 yil kuz ob-havosi yo'q). Xorazm 2015 da 2014 yil oktyabr–dekabr ob-havosi yo'q: bug'doy va arpada harorat hisoblanmaydi.

- **Ekin belgisi:** cotton, cotton-other → g'o'za; wheat va wheat-* → kuzgi bug'doy (asosiy ekin); maize → makkajo'xori; rice, rice-vegetables → sholi; alfalfa → beda; carrots → sabzi. Boshqa belgilar (bog', uzumzor, shudgor, sabzavotlar, poliz, aralash) chiqariladi.
- **Tanlash:** 0.0025° katakda (SoilGrids pikseli atrofida) har ekindan bitta poligon, har guruhda har ekindan ko'pi bilan 150 ta, seed = 42.
- **Oraliqlar:** 10 km bloklar bo'yicha bootstrap, 1000 marta, 95 %.

## Ko'rsatkichlar
- `yaroqli`: ekilgan ekinda S ≥ 50 ulushi.
- `farq_yaroqli`: yaroqli − shu nuqtadagi boshqa ekinlarda S ≥ 50 ulushi. Model hammasiga "mos" desa, bu 0 ga yaqin bo'ladi.
- `nuqta_ichi`: ta'rif `docs/MODEL_v1.md`, 5-bo'lim (0.5 = tasodif). 14 ekin; yana ekinlar bo'yicha o'rtacha (makro).
- `spearman_gaez`: nuqta ichida ekinlar tartibining GAEZ v5 SI bilan korrelyatsiyasi (13 ekin, moshda kod yo'q).

## Oldindan belgilangan mezonlar
| № | Mezon | O'tdi deb hisoblanadi |
|---|---|---|
| M1 | Model ekilgan ekinni boshqalardan ko'proq "mos" deydi | Qashqadaryoda `farq_yaroqli` oralig'i 0 dan yuqori |
| M2 | Tartib tasodifdan yaxshi | Qashqadaryoda `nuqta_ichi` oralig'i 0.5 dan yuqori |
| M3 | M2 barqaror | 5 guruhdan kamida 3 tasida ham shunday |
| M4 | v2 v1 dan yaxshi (6 umumiy ekin) | Qashqadaryoda `nuqta_ichi` farqi oralig'i 0 dan yuqori |
| M5 | GAEZ bilan mos tartib | Qashqadaryoda `spearman_gaez` oralig'i 0 dan yuqori |

Faqat ko'rsatish uchun, mezon emas: kosinus (4 umumiy ekin), γ = 0 va 0.5, Khiddir, Storie, `chastota` (oldingi nuqtalardagi ekin ulushi; unda tuproq va iqlim yo'q), "ma'lumot to'liq emas" ekinlarsiz hisob.

**Cheklov:** ekilgan ekin eng mos ekin degani emas (davlat buyurtmasi, suv, bozor). Shuning uchun M2–M4 yordamchi dalil, tavsiyaning asosiy tekshiruvi T28 (agronomlar).
