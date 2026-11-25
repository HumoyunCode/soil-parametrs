# Agronom uchun: ekin iqlim talablarini tekshirish

Dastur har bir ekin uchun mavsum haroratini va (lalmida) mavsum yog'inini FAO EcoCrop trapesiyasi bilan baholaydi. EcoCrop qiymatlari o'zgartirilmagan. **Mavsum oylari va sovuqqa sezgirlik belgilari - dasturchining taxmini**, iltimos tasdiqlang yoki to'g'rilang (ustun `To'g'rimi?` ga yozing).

Mavsum yili: oldingi yil oktyabr - joriy yil sentyabr (kuzgi bug'doy oktyabrda ekiladi). 10-12 oylar oldingi yildan olinadi.

## 1. Mavsum oylari va belgilar

| Ekin | Harorat oylari | Yog'in oylari (lalmi) | Sovuqqa sezgir | Min. o'suv davri, kun (EcoCrop) | To'g'rimi? |
|---|---|---|---|---|---|
| Kuzgi bug'doy | 10, 11, 3, 4, 5, 6 | 10-6 oylar (9 oy) | yo`q | 90 | |
| G'o'za (paxta) | 4, 5, 6, 7, 8, 9 | 4-9 oylar (6 oy) | ha | 150 | |
| Makkajo'xori (don) | 5, 6, 7, 8, 9 | 5-9 oylar (5 oy) | ha | 65 | |
| Mosh (takroriy) | 7, 8, 9 | 7-9 oylar (3 oy) | ha | 50 | |
| Yeryong'oq | 5, 6, 7, 8, 9 | 5-9 oylar (5 oy) | ha | 90 | |
| Loviya | 5, 6, 7, 8 | 5-8 oylar (4 oy) | ha | 50 | |
| Soya | 5, 6, 7, 8, 9 | 5-9 oylar (5 oy) | ha | 75 | |
| Kungaboqar | 4, 5, 6, 7, 8 | 4-8 oylar (5 oy) | yo`q | 70 | |
| Sabzi | 3, 4, 5, 6, 7 | 3-7 oylar (5 oy) | yo`q | 40 | |
| Kartoshka | 3, 4, 5, 6, 7 | 3-7 oylar (5 oy) | ha | 90 | |

## 2. EcoCrop harorat va yog'in trapesiyasi (ma'lumot uchun)

| Ekin | Harorat mavsum o'rtachasi: min / opt.min / opt.maks / maks, °C | Yog'in: min / opt.min / opt.maks / maks, mm |
|---|---|---|
| Kuzgi bug'doy | 5 / 15 / 23 / 27 | 300 / 750 / 900 / 1600 |
| G'o'za (paxta) | 15 / 22 / 36 / 42 | 450 / 750 / 1200 / 1500 |
| Makkajo'xori (don) | 10 / 18 / 33 / 47 | 400 / 600 / 1200 / 1800 |
| Mosh (takroriy) | 8 / 21 / 36 / 40 | 500 / 650 / 900 / 1250 |
| Yeryong'oq | 10 / 22 / 32 / 45 | 400 / 600 / 1500 / 4000 |
| Loviya | 7 / 16 / 25 / 32 | 300 / 500 / 2000 / 4300 |
| Soya | 10 / 20 / 33 / 38 | 450 / 600 / 1500 / 1800 |
| Kungaboqar | 5 / 17 / 34 / 45 | 300 / 600 / 1000 / 1600 |
| Sabzi | 3 / 15 / 24 / 30 | 400 / 600 / 1200 / 4000 |
| Kartoshka | 7 / 15 / 25 / 30 | 250 / 500 / 800 / 2000 |

## 3. Agronomga savollar (javoblar dasturga qo'shiladi)

1. **Lalmi suv.** EcoCrop yog'in talabi global (masalan bug'doy opt. 750 mm), O'zbekiston adirida lalmi bug'doy 300-450 mm bilan ham o'sadi. Lalmi uchun qaysi yog'in/ET0 chegaralarini olamiz? Har bir lalmi ekin uchun minimal va optimal yog'in (mm) yoki yog'in/ET0 nisbati.
2. **Issiqlik stressi.** Qaysi ekin uchun qaysi oylarda qanday kritik harorat (masalan g'o'za gullashi >38 °C, kartoshka tugunak >30 °C)? Necha issiq kun (Tmax > 35 °C) ekin uchun xavfli?
3. **Kuzgi bug'doy qishlashi.** O'ldiruvchi qishki minimal harorat chegarasi (°C) va qor qoplamisiz xavfli davr.
4. **Sovuqsiz davr.** Sezgir ekinlar ro'yxati to'g'rimi (kartoshka sezgir deb belgilangan)? Mosh takroriy ekin sifatida alohida tizimmi?
5. **Ekish muddatlari** hududlar bo'yicha (Qoraqalpog'iston, Farg'ona vodiysi, tog' oldi) farq qilsa, har hudud uchun oylar.
6. Jadvalda yo'q, lekin kerak ekinlar yoki mahalliy navlar (talablari farq qilsa).

Manba: FAO EcoCrop (Hijmans va boshq.); jadval `iqlim_model.py` (`EKIN_IQLIM`) dan olingan. O'zgartirish shu faylda qilinadi.

## 4. Sho'rlanishga chidamlilik (EC chegaralari, tasdiq uchun)

Model: Maas–Hoffman. EC ≤ t bo'lsa mu = 1; t < EC < EC0 bo'lsa mu = 1 − b·(EC − t)/100; EC ≥ EC0 = t + 100/b bo'lsa mu = 0 (ekin rad etiladi).
EC: HWSD v2.0, 0–30 sm, taxminiy (~1 km). Manba: Ayers & Westcot (1985), FAO 29, 4-jadval. Qiymatlar `ekin_tavsiya.py` (`EKINLAR[..]["ec"]`).

| Ekin | t (dS/m) | b (%/dS/m) | EC0 (dS/m) |
|---|---|---|---|
| Kuzgi bug'doy (*T. aestivum*) | 6,0 | 7,1 | 20,1 |
| G'o'za | 7,7 | 5,2 | 26,9 |
| Makkajo'xori (don) | 1,7 | 12 | 10,0 |
| Yeryong'oq | 3,2 | 29 | 6,6 |
| Loviya | 1,0 | 19 | 6,3 |
| Soya | 5,0 | 20 | 10,0 |
| Sabzi | 1,0 | 14 | 8,1 |
| Kartoshka | 1,7 | 12 | 10,0 |
| Mosh (takroriy) (FAO 61) | 1,8 | 20,7 | 6,6 |
| Kungaboqar (FAO 61) | 4,8 | 5,0 | 24,8 |

Mosh va kungaboqar manbasi: FAO 61 (2007), A1.1-jadval.

Savollar: (1) Qiymatlar mahalliy navlar uchun mosmi? (2) Mosh va kungaboqar uchun FAO 61 qiymatlari mosmi? (3) G'o'za ko'chat davrida sezgirroq — alohida hisobga olish kerakmi?


## Inglizcha atamalar (agronom tekshirdi, 2026-10-22)
- bo'z tuproq -> sierozem; lalmi -> rainfed; sug'oriladigan -> irrigated; gumus -> humus; mavsum yili -> crop year (Y-1 oktyabr ... Y sentyabr)
- qat'iy to'siq -> critical threshold; cheklovchi omil -> limiting factor; sovuqsiz davr -> frost-free period; sho'rlanish (tuproq ko'rsatkichi) -> soil salinity
- Ekinlar: winter wheat (Triticum aestivum L.), cotton (Gossypium hirsutum L.), maize (grain) (Zea mays L.), mung bean (second crop) (Vigna radiata (L.) R. Wilczek), groundnut (peanut) (Arachis hypogaea L.), common bean (Phaseolus vulgaris L.), soybean (Glycine max (L.) Merr.), sunflower (Helianthus annuus L.), carrot (Daucus carota L.), potato (Solanum tuberosum L.)
- Tekstura sinflari: qum -> sand; yengil qumloq -> loamy sand; qumloq -> sandy loam; yengil qumoq -> light loam; o'rta qumoq -> medium loam; og'ir qumoq -> heavy loam; gil -> clay
- Sinflar Kachinskiy bo'yicha (fizik loy, <0.01 mm ulushi). USDA eng yaqin mosligi: qum->sand, yengil qumloq->loamy sand, qumloq->sandy loam, yengil qumoq->sandy loam/loam, o'rta qumoq->loam/silt loam, og'ir qumoq->clay loam/silty clay loam, gil->clay/silty clay.
- Bo'z tuproq WRB da Calcisols. Maqolada "humus" "humus (SOM)" bilan yonma-yon ishlatilishi mumkin.
