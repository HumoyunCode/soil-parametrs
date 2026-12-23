# T31 natijasi: nashr etilgan dala tajribalari bilan tekshirish (2026-12-22)

**Xulosa: dalil yetarli emas.** Bayonnoma kamida 8 mustaqil tajriba talab qiladi, qat'iy shartga 5 tasi mos keldi. Model hosil bilan tasdiqlandi ham, rad etildi ham deyilmaydi.

Bayonnoma: `docs/topshiriqlar/T31_nashr_tajribalari.md` (commit `837b222`). Ma'lumot ball hisoblanishidan oldin commit qilingan (`b0222f6`): `data/t31_tajribalar.json`, `data/t31_nuqtalar.csv`. Hisob: `python -m scripts.t31_tajribalar`.

## Natija

E1: EC farq qilgan juftlikda ball va hosil yo'nalishi mos kelgan ulush (0.5 = tasodif darajasi). Xato: nisbiy hosil va μ_EC orasidagi o'rtacha mutlaq farq, ikkala shkala ham bor nuqtalarda.

| Kod | Ekin, joy | n | ECe, dS/m | E1 | Ball teng juftliklar | Xato: FAO | Xato: Duxovniy |
|---|---|---|---|---|---|---|---|
| P1 | paxta, Markaziy Osiyo (WUFMAS) | 92 dala | 0–12.3 | 0.540 | 87 % | 0.258 | 0.218 |
| P2 | paxta, Qoraqalpog'iston | 35 nuqta | 4.2–10.5 | 0.597 | 78 % | 0.334 | 0.148 |
| SH1 | sholi, Qizilo'rda | 5 variant | 2.3–3.0 | 0.700 | 60 % | 0.442 | 0.443 |
| SH2 | sholi, Ili | 4 variant | 6.5–7.6 | 0.167 | 0 % | 0.441 | 0.087 |
| J1 | oq jo'xori, Sirdaryo | 12 variant | 8.5–15.8 (o'girilgan) | 1.000 | 0 % | 0.530 | — |

**Asosiy: 5 tajriba, E1 = 0.601 (95 % oraliq 0.348–0.848).** Tajriba soni 8 dan kam, oraliq 0.5 ni ham o'z ichiga oladi.

Shartli guruh (EC usuli maqolada yozilmagan, Buxoro bug'doy va makkajo'xori) qo'shilsa: 7 tajriba, 0.715 (0.477–0.934), xulosa o'zgarmaydi. Bu ikki juftlikda shudgorsiz ekish ta'siri EC ta'siridan ajratilmagan.

## Nimani ko'rsatdi
1. **Paxta uchun FAO chegarasi (7.7 dS/m) Qoraqalpog'iston ma'lumotiga mos emas.** P2 da o'rtacha nisbiy hosil: ECe 4–5 da 0.79 (n = 20), 5–7.7 da 0.53 (n = 11), 7.7 dan yuqorida 0.35 (n = 4). Maqola mualliflari pasayish 4 dS/m dan boshlanishini yozadi. FAO shkalasi 7.7 gacha yo'qotish yo'q deydi, shuning uchun ball juftliklarning 78 % ida teng chiqadi. Duxovniy shkalasining xatosi ikki baravar kam.
2. **WUFMAS buni tasdiqlamaydi.** 5 davlatdagi 92 paxta dalasida, hosili nol 2 dala chiqarilsa, manba "bog'liqlik yo'q" deydi (bizda E1 = 0.518). Demak paxta bo'yicha ikki manba bir-biriga zid.
3. **Sholida tuproq ECe si yolg'iz yetarli emas.** SH1 da hosil 11 baravar farq qiladi (0.59–6.56 t/ga), ECe esa 2.3–3.0 oralig'ida. Farqni sug'orish suvining sho'rligi beradi, model suv sifatini hisobga olmaydi.
4. **SH2 modelga qarshi:** eng sho'r variantda hosil eng yuqori. Variantlar sug'orish usuli bilan farq qiladi va maqola jadvallari o'zaro mos emas.
5. **J1 da yo'nalish to'g'ri, miqdor noto'g'ri:** kuzatilgan yo'qotish 15–26 %, model ancha kattasini beradi. Sababi noaniq: EC1:5 → ECe koeffitsiyenti (3.5) manbaning o'zida ishonchsiz deyilgan. Koeffitsiyent 2 bo'lsa xato 0.530 dan 0.075 ga tushadi. Cheklov (2026-12-23 da qo'shildi, natija qayta hisoblanmagan): 1:5 uchun nashr etilgan boshqa qiymatlar yuqoriroq (Shirokova va b. 2000: 5.6; Akramkhanov va b. 2010, Xorazm: 6.65). Ular qo'llansa ECe oshadi va J1 dagi farq kamaymaydi.

## Cheklovlar
- P1 va P2 da hosil eng yaxshi dalaga nisbatan olingan, unda sho'rlanishdan boshqa sabablar ham bor. Shuning uchun xato qiymatlari ikki shkalani solishtirishga yaraydi, mutlaq aniqlik bahosi emas.
- Tajriba ichida pH, harorat va ESP bir xil deb olindi. Shu sabab bu tekshiruv faqat EC omiliga tegishli.
- Ekinlar orasidagi tartib tekshirilmadi: bir joyda bir necha ekin sinalgan va ECe o'lchangan ish topilmadi.
- Oq jo'xori v2 da "ma'lumot to'liq emas" holatida, J1 da faqat EC omili ishlatildi.
- Rasm nuqtalari PDF dan olindi va manbaning o'z tenglamasi bilan tekshirildi (P1: R² 0.1867, manbada 0.1865; P2: 0.685, manbada 0.683). P2 da 2 nuqta qisman yopiq, ularsiz natija deyarli o'zgarmaydi (0.602).
- EC ikki marta o'lchangan bo'lsa, mavsum boshi va oxirining o'rtachasi olindi. Bu qoida bayonnomada yo'q edi, ball hisoblanishidan oldin ma'lumot fayliga yozildi.

## To'ldirish: Humoyun yuklagan 5 maqola (2026-12-22)
Ma'lumot ball hisoblanishidan oldin commit qilingan (`3580dc3`). **Asosiy xulosa o'zgarmadi: 5 tajriba, dalil yetarli emas.** Beshtadan bittasida dS/m raqami bor, u ham qat'iy shartga javob bermaydi.

**BG1, kuzgi bug'doy, Sirdaryo Xovos** ([10.1051/e3sconf/202340101004](https://doi.org/10.1051/e3sconf/202340101004), Fig. 3): shartli guruhga qo'yildi. EC qanday o'lchangani yozilmagan, o'qda yaxlit sonlar turadi, matn rasmga zid (matnda 2–12 dS/m da hosil 80–100 %, rasmda 12 dS/m da deyarli nol), eng chap nuqtalar esa sizot suvi rasmidagi qiymatlar bilan bir xil. Natija: 12 nuqta, E1 = 0.947, xato FAO 0.355, Duxovniy 0.184.

Asosiy va shartli birga: 8 tajriba, E1 = 0.744 (0.526–0.925). Son jihatdan bu mezondan o'tadi, lekin **"o'tdi" deb yozilmaydi**: 3 ta shartli tajribada o'lchangan ECe tasdiqlanmagan, B1 va B2 esa bitta ishdan va shudgorsiz ekish ta'siri bilan aralashgan.

### Sinf bo'yicha hosil (bayonnomadan tashqari, izlanish)
Qolgan ishlarda EC yo'q, faqat sho'rlanish sinfi berilgan. "O'rtacha sho'r" yerdagi hosilning "kuchsiz sho'r" yerdagiga nisbati shkalalar bilan solishtirildi. Shkalalar sinf o'rtasida olindi (6 va 3 dS/m, D04).

| Ekin, joy | Manba | Kuzatilgan | FAO | Duxovniy |
|---|---|---|---|---|
| paxta, Qashqadaryo | [10.1051/e3sconf/202125803015](https://doi.org/10.1051/e3sconf/202125803015) | 0.74 | 1.00 | 0.75 |
| paxta, Maktaral | [10.51886/1999-740X_2025_2_35](https://doi.org/10.51886/1999-740X_2025_2_35) | 0.82 | 1.00 | 0.75 |
| kuzgi bug'doy, Guliston, Andijon-2 | [10.1051/bioconf/20236504004](https://doi.org/10.1051/bioconf/20236504004) | 0.62 | 1.00 | 0.63 |
| kuzgi bug'doy, Guliston, Andijon-4 | shu manba | 0.62 | 1.00 | 0.63 |
| beda, Oqoltin | [10.1051/e3sconf/202125803027](https://doi.org/10.1051/e3sconf/202125803027) | 0.74 | 0.76 | 0.76 |
| kungaboqar, Oqoltin | shu manba | 0.85 | 0.94 | — |
| oq jo'xori (silos), Oqoltin | shu manba | 0.87 | 1.00 | — |

Paxta va bug'doyda FAO o'rtacha sho'r yerda yo'qotish yo'q deydi, kuzatuvda esa hosil 18–38 % kam. Duxovniy shkalasi bunga yaqin. Cheklov: maqolalardagi sinf tuz foizi bilan belgilangan, uning 3 va 6 dS/m ga to'g'ri kelishi faraz; Qashqadaryoda sizot suvi chuqurligi ham farq qilgan.

## Matni olinmagan ishlar
| DOI | Nima | Sabab |
|---|---|---|
| 10.1007/s10795-007-9020-8 | oq jo'xori, Qoraqalpog'iston, 3 daraja | pullik |
| 10.1016/j.agee.2010.04.005 | paxta, Sirdaryo | pullik |

O'qib chiqarilgan 22 manba sababi bilan `data/t31_tajribalar.json` da.

## Qaror kerak (Humoyun)
Parametrlar o'zgartirilmadi. Paxta va kuzgi bug'doy uchun ECe shkalasi masalasi ochiq: P2, BG1 va sinf bo'yicha ma'lumot Duxovniyni qo'llaydi, P1 (WUFMAS) paxta bo'yicha aniq javob bermaydi. Shkala almashtirilsa, bu T31 natijasini ko'rib qilingan o'zgarish bo'ladi: yangi versiya (v2.2) deb yoziladi, T31 uni tasdiqlovchi dalil sifatida ishlatilmaydi va T27 qayta hisoblanadi.
