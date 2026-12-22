# T24: 8 yangi ekin uchun manbali talablar (2026-12-22)

Manbalar va to'liq qiymatlar: `data/yangi_ekinlar_t24.json`. Modelga hali kiritilmagan. "—" = manbada yo'q, to'ldirilmagan.

| Ekin | pH yuqori: 90/70/50 ball (Sys) | pH optimum, chegara (EcoCrop) | OC %: 90/70 ball (Sys) | ECe t, b (FAO 61) | ESP %: 90/70/50 (Sys) | ESP sinfi (FAO 29) | Harorat a/b/c/d (EcoCrop) |
|---|---|---|---|---|---|---|---|
| kungaboqar | 7.5 / 8 / 8.5 | 6–7.5, 8 | 1.2 / 0.8 | 4.8, 5 | 15 / 20 / 25 | — | 5 / 17 / 34 / 45 |
| soya | — | 5.5–6.5, 8.4 | 1.2 / 0.8 | 5, 20 | 15 / 20 / 25 | — | 10 / 20 / 33 / 38 |
| mosh | — | 5.5–6.2, 8.3 | — | 1.8, 20.7 | — | sezgir (ESP < 15) | 8 / 21 / 36 / 40 |
| sabzi | 7 / 7.6 / 8.2 | 5.8–6.8, 8.7 | 1.2 / 0.8 | 1, 14 | 20 / 35 / 50 | yarim chidamli (15-40) | 3 / 15 / 24 / 30 |
| piyoz | 7.8 / 8 / 8.2 | 6–7, 8.3 | 1.2 / 0.8 | 1.2, 16 | 20 / 35 / 50 | yarim chidamli (15-40) | 4 / 12 / 25 / 30 |
| pomidor | 7.5 / 8 / 8.2 | 5.5–6.8, 7.5 | 1.2 / 0.8 | 2.5, 9.9 | 15 / 25 / 35 | yarim chidamli (15-40) | 7 / 20 / 27 / 35 |
| arpa | 8 / 8.2 / 8.5 | 6.5–7.5, 8 | 0.8 / 0.4 | 8, 5 | 25 / 35 / 45 | chidamli (> 40) | 2 / 15 / 20 / 40 |
| oq jo'xori | 8.2 / 8.3 / 8.5 | 5.5–7.5, 8 | 0.4 / 0.3 | 6.8, 16 | 20 / 28 / 35 | yarim chidamli (15-40) | 8 / 22 / 35 / 40 |

Sys qiymatlari ALUES raqamli nusxasidan dastur bilan o'qildi, asl kitob beti tekshirilmagan. O'quvchi makkajo'xorida Excel jadvali bilan bir xil natija berdi. ECe: FAO 61 (t, b) dan hisoblangan nol hosil nuqtasi FAO 29 4-jadvali bilan mos (6 ekinda, ±0.5 dS/m).

## Dastlabki tuproq balli (γ = 1, faqat tuproq; iqlim yo'q), qavsda cheklovchi omil
| Ekin | Farg'ona (EC 2.48) | Xorazm (EC 4.95) | EC = 8 | EC = 12 |
|---|---|---|---|---|
| kungaboqar | 79 (pH) | 78 (OC) | 78 (OC) | 64 (EC) |
| soya | 83 (OC) | 78 (OC) | 40 (EC) | 0 (EC) |
| mosh | 86 (EC) | 35 (EC) | 0 (EC) | 0 (EC) |
| sabzi | 64 (pH) | 45 (EC) | 2 (EC) | 0 (EC) |
| piyoz | 80 (EC) | 40 (EC) | 0 (EC) | 0 (EC) |
| pomidor | 79 (pH) | 76 (EC) | 46 (EC) | 6 (EC) |
| arpa | 92 (pH) | 94 (OC) | 94 (OC) | 80 (EC) |
| oq jo'xori | 94 (pH) | 95 (pH) | 81 (EC) | 17 (EC) |

Kirish: pH 7.78, OC 1.06 %, ESP 6.1 (Farg'ona); pH 7.55, OC 0.95 %, ESP 13.5 (Xorazm va EC = 8, 12). Bu hisob, dala validatsiyasi emas. Soyada Sys pH yo'q, moshda faqat ECe bor: ularning ballari to'liq emas.

## Mahalliy darsliklardan (2026-12-22)
Manba: OS10 (Sabzavotchilik, 2010) va OS16 (Amaliy mashg'ulotlar, 2016). To'liq: `data/mahalliy_talablar.json` (17 ekin guruhi, bet raqamlari bilan).

| Ekin | Ekish → yig'im | Qulay harorat, °C | Sho'rga chidamlilik (OS10: 44) |
|---|---|---|---|
| sabzi (markaziy mintaqa) | 1–15 mart → iyun; 10 iyun–10 iyul → okt–noy; 10 noy–10 dek → — | 20–25 | chidamsiz |
| piyoz | fev oxiri–mart boshi → sen–okt; avg–sen → iyul–avg; noy oxiri–dek boshi → sen–okt | 20–30 (piyozbosh) | o'rtacha |
| pomidor (ko'chat) | 10–20 apr yoki 20 apr–10 may → iyun–okt; iyun oxiri–iyul boshi → — | 25 atrofida | o'rtacha |

Dala ekinlari, AX18 (Atabayeva, Xudayqulov 2018, O'simlikshunoslik):

| Ekin | Ekish | O'suv davri, kun | pH (4-jadval, 24-bet) | Sho'rga munosabati |
|---|---|---|---|---|
| arpa | kuzgi: sen oxiri–okt boshi; yarim kuzgi: okt 2–3-dekada; bahorgi: martdan kechikmay (111) | 55–120 (108) | 6.0–7.5 | — |
| oq jo'xori | janub: mart oxiri–apr boshi; markaz: apr 2-yarmi; Qoraqalpog'iston: may boshi (145) | — | — (hamma tuproq tiplarida o'sadi, 143) | don uchun 0.6 % tuzgacha (143) |
| kungaboqar | — | 100–125 (323) | 6.0–7.5 | chidamli (323) |
| soya | apr oxiri–may 1-dekada (204) | 80–170, navga bog'liq (203) | 6.3–7.5 | — |
| mosh | apr oxiri yoki may; takroriy: iyun oxiri (198) | 75–120 (197) | 6.3–7.5 (loviya) | kam sho'rlangan yerda ekiladi (197) |

Shu jadvalda mavjud ekinlar: bug'doy va makkajo'xori 6.0–7.5, sholi 5.5–6.5, kartoshka 5.0–6.0, beda 6.5–7.8; g'o'za yo'q. Bu maqbul oraliq, yaroqsizlik chegarasi emas. Farg'ona pH 7.78 va Xorazm 7.55 bu oraliqdan (bedadan boshqa hammasida) yuqori, shuning uchun undan 0/1 veto sifatida foydalanib bo'lmaydi.

Kitob ichidagi va manbalar orasidagi farqlar (hal qilinmagan, ikkalasi ham yozib qo'yildi):
- Piyoz: OS10 44-bet "o'rtacha chidamli", 397-bet "sho'rlangan tuproq yaroqsiz"; FAO 61 t = 1.2 (sezgir). Bahorgi piyoz yig'imi 399-betda sentyabr–oktyabr, 429-betdagi kalendarda ertagi piyoz iyunda. Jadvalga 399-bet olindi.
- Karam: 44-bet "chidamli", 356-bet "sho'rlangan yer yaroqsiz".
- Kitobdagi tuz miqdori foizda, ECe emas; o'girilmadi. Shuning uchun ECe manbasi FAO 61 bo'lib qoladi.
- Kartoshka: qulay pH 5–6, lekin "neytral va kuchsiz ishqoriy tuproqlarda ham yaxshi o'sib, yuqori hosil beradi" (OS10: 185). Bu JAMRIS 4-e'tirozi (kartoshka hamma nuqtada rad) uchun mahalliy dalil.

## Ochiq joylar
1. Ekish oylari 8 ekindan 7 tasida bor. Kungaboqarda yo'q (`null`). Arpa, oq jo'xori, soya va moshda yig'im oyi kitobda berilmagan (`null`), faqat o'suv davri bor.
2. Mosh: ALUES da yo'q. OC va ESP soni uchun manba kerak.
3. Soya: Sys da pH qatori yo'q, faqat EcoCrop (optimum 5.5–6.5). O'zbekiston tuprog'ida (pH 7.5–8) mahalliy dalil kerak.
4. Arpa kuzgi yoki bahorgi: oylar shunga bog'liq.
5. Sabzi, piyoz va pomidorda qaysi muddat asosiy hisoblanishini Humoyun tanlaydi.
