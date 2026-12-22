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
5. **J1 da yo'nalish to'g'ri, miqdor noto'g'ri:** kuzatilgan yo'qotish 15–26 %, model ancha kattasini beradi. Sababi noaniq: EC1:5 → ECe koeffitsiyenti (3.5) manbaning o'zida ishonchsiz deyilgan. Koeffitsiyent 2 bo'lsa xato 0.530 dan 0.075 ga tushadi.

## Cheklovlar
- P1 va P2 da hosil eng yaxshi dalaga nisbatan olingan, unda sho'rlanishdan boshqa sabablar ham bor. Shuning uchun xato qiymatlari ikki shkalani solishtirishga yaraydi, mutlaq aniqlik bahosi emas.
- Tajriba ichida pH, harorat va ESP bir xil deb olindi. Shu sabab bu tekshiruv faqat EC omiliga tegishli.
- Ekinlar orasidagi tartib tekshirilmadi: bir joyda bir necha ekin sinalgan va ECe o'lchangan ish topilmadi.
- Oq jo'xori v2 da "ma'lumot to'liq emas" holatida, J1 da faqat EC omili ishlatildi.
- Rasm nuqtalari PDF dan olindi va manbaning o'z tenglamasi bilan tekshirildi (P1: R² 0.1867, manbada 0.1865; P2: 0.685, manbada 0.683). P2 da 2 nuqta qisman yopiq, ularsiz natija deyarli o'zgarmaydi (0.602).
- EC ikki marta o'lchangan bo'lsa, mavsum boshi va oxirining o'rtachasi olindi. Bu qoida bayonnomada yo'q edi, ball hisoblanishidan oldin ma'lumot fayliga yozildi.

## Matni olinmagan, lekin mos bo'lishi mumkin bo'lgan ishlar
| DOI | Nima | Sabab |
|---|---|---|
| 10.1051/bioconf/20236504004 | kuzgi bug'doy, Sirdaryo, 3 sho'rlanish darajasi | sayt CAPTCHA |
| 10.1051/e3sconf/202340101004 | kuzgi bug'doy, Sirdaryo, 3 daraja | sayt CAPTCHA |
| 10.1051/e3sconf/202447700101 | beda, kungaboqar, oq jo'xori, tariq, 3 daraja | sayt CAPTCHA |
| 10.1051/e3sconf/202125803027 | beda, kungaboqar, oq jo'xori, 3 daraja | sayt CAPTCHA |
| 10.1051/e3sconf/202125803015 | paxta "Buxoro-102", Qashqadaryo | sayt CAPTCHA |
| 10.1007/s10795-007-9020-8 | oq jo'xori, Qoraqalpog'iston, 3 daraja | pullik |
| 10.1016/j.agee.2010.04.005 | paxta, Sirdaryo | pullik |

Birinchi beshtasi ochiq maqola, brauzerda qo'lda yuklab olish mumkin. Ularda ECe raqami borligi hali noma'lum. O'qib chiqarilgan 18 manba sababi bilan `data/t31_tajribalar.json` da.

## Qaror kerak (Humoyun)
Parametrlar o'zgartirilmadi. Paxta ECe chegarasini mintaqaviy (Duxovniy) shkalaga almashtirish masalasi ochiq: P2 buni qo'llaydi, P1 esa bu fikrni aniq qo'llab-quvvatlamaydi.
