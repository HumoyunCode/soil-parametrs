# T31: nashr etilgan dala tajribalari bilan tekshirish (bayonnoma)

**Tajribalar yig'ilishidan va ball hisoblanishidan OLDIN yozildi (2026-12-22).** Laboratoriya ma'lumoti va agronomlar yo'q, shuning uchun T28 keyinga qoladi.

## Savol
O'lchangan tuproq ko'rsatkichida hisoblangan v2.1 balli o'sha joyda olingan hosil bilan bir yo'nalishda o'zgaradimi?

## Qabul qilish shartlari (hammasi bajarilishi kerak)
1. Dala tajribasi yoki dala kuzatuvi. O'zbekiston asosiy; Markaziy Osiyo qo'shnilari alohida guruh.
2. Ekin v2 dagi 14 ekindan biri.
3. Tuproq ECe (yoki aniq o'girish bilan berilgan EC) **o'lchangan** va shu variant yoki joy uchun hosil raqam bilan berilgan.
4. Bitta manbada bitta ekin uchun kamida 2 xil EC darajasi (hosilni solishtirish uchun).
5. Raqam maqolaning jadvali, matni yoki rasmidan o'qilgan; bet yoki jadval raqami yoziladi. Qidiruv natijasidagi parcha manba hisoblanmaydi.

Chiqariladi: laboratoriya idishidagi (pot) tajriba, modellashtirilgan hosil, faqat sug'orish suvi EC si berilgan ishlar, FAO chegaralarini qurishda ishlatilgan ishlar. Chiqarilganlar sababi bilan ro'yxatga olinadi.

## Yoziladigan maydonlar
manba (DOI), bet/jadval, joy, yil, ekin, nav, variant, EC (qiymat, usul, chuqurlik, vaqt), pH, ESP, hosil (t/ga), izoh. Yo'q maydon `null`. EC1:1 yoki EC1:5 faqat maqolaning o'zi yoki shu hudud uchun nashr etilgan koeffitsiyent bilan o'giriladi, koeffitsiyent manbasi yoziladi.

## Ko'rsatkichlar
- Har tajribada (manba × ekin × yil): eng yuqori hosil = 100 %, qolgani nisbiy hosil.
- **E1 (asosiy):** tajriba ichidagi juftliklar mosligi: EC farq qilgan juftlikda ball va hosil bir yo'nalishda bo'lgan ulush. Ballar teng bo'lsa 0.5. Tajribalar bo'yicha o'rtacha, bootstrap (tajribalar bo'yicha, 1000).
- **E2:** nisbiy hosil bilan FAO va Duxovniy μ_EC orasidagi o'rtacha mutlaq xato (tajribadagi eng yaxshi variantga nisbatan).

| Mezon | O'tdi |
|---|---|
| E1 | ulushning 95 % oralig'i 0.5 dan yuqori, kamida 8 mustaqil tajriba bo'lsa |
| E1, tajriba < 8 | "dalil yetarli emas" deb yoziladi, xulosa qilinmaydi |

**Ma'lum cheklov:** faqat EC o'zgargan tajribada v2 balli EC bo'yicha kamayuvchi bo'lgani uchun E1 aslida "sho'rlanish hosilni pasaytiradi"ni ham tekshiradi. Ekinlar orasidagi tartibni tekshirish uchun bir joyda bir necha ekin sinalgan ishlar alohida belgilanadi va E2 beriladi.
