# 04. Maqolani (docx) yangilash

Fayl: `Kosinus_oxshashlik_Universitet_OAK.docx`. Humoyun uni `docs/maqola/` ga qo'yadi.
Asl nusxa o'zgarmaydi. Natija: `docs/maqola/<nom>_v2.docx`.

## Qoidalar
- Mavjud matn o'zgartirilmaydi. Yangi matn ko'k rangda.
- Almashtirilgan raqamlar sariq fonda belgilanadi.
- Formulalar OMML ko'rinishida saqlanadi. Yangi formulalar 2–3 ta, oddiy ko'rinishda.
- Matn mazmunini boshqaruvchi (Opus) yozadi, docx ga qo'yishni `dasturchi` bajaradi (python-docx, uslub va raqamlashni saqlab).
- Har raqam `results/` dagi faylga bog'langan bo'ladi.

## Qizil (soxta) joylar — almashtiriladi
1. Annotatsiyadagi natija gapi (0,870 / 0,799 / 0,302; 0,83–0,98; 0,09–0,88; 0,900→0,673).
2. 3.2-jadval (6 ekin × 6 ustun) va undan keyingi izoh paragrafi.
3. 3.3-jadval (EC 3,1 → 6,0 bo'yicha sezgirlik). Real EC sinflari bo'yicha qayta tuziladi.
4. 2.4 oxiri: "Python/NumPy… Top-1, Top-3 va Spirmen rejalashtirilgan". Endi bajarilgan deb yoziladi.
5. 1-bo'lim: "ehtiyoj saqlanib qolmoqda" va "Ilmiy muammo…" gapi. 2.1: vaznlar haqidagi gap.
6. 4-bo'lim "asosiy afzallik" paragrafi: c_j formulasi tushib qolgan, "Bu… murakkabroq" gapi tugallanmagan. "Cheklovlar" sarlavhasi ham.

## Qizil emas, lekin eski raqamga bog'liq (faqat raqam yangilanadi)
- 3.1 namunaviy uchastka va uning jadvali.
- 3.2 kirish gapi.
- 3.3 oxirgi paragrafi.
- 4-bo'lim: 0,83; 0,780; 0,908; 0,799. "0,83 dan yuqori" iborasi jadvaldagi 0,826 bilan zid.
- Xulosa: 0,155 / 0,784 va "3,1→6,0".

## Qo'shimchalar (ko'k)
- 2.1-jadvalga "Manba" ustuni: SoilGrids / ERA5-Land / HWSD / ma'lumot yo'q (P2O5, K2O, yer osti suvi).
- 2.2.1 Ma'lumotlarni tayyorlash:
  - SoilGrids 250 m, birliklar;
  - SOC → gumus (×1,724);
  - 0–30 sm qalinlik bo'yicha o'rtacha;
  - ERA5-Land mavsum yili;
  - HWSD EC/ESP (sinf darajasida, ~1 km).
- 2.3.1 Fuzzy a'zolik va Libix cheklovi: trapesiya va o'suvchi funksiya, K_hard, S_final = K·Sim_w·Λ^γ, tekstura ballari.
- 2.4 ga abzats: H va S_final bitta muammoni ikki yo'l bilan yechadi. Ikkalasi bir xil nuqtalarda solishtiriladi.
- 3-bo'lim: nuqtalar jadvali, reyting jadvali (H, S_final, baza usullar), Spirmen va Top-1, sezgirlik (EC, γ, vaznlar).
- "Cheklovlar": to'siq qoidasi va optimal oraliq platformada bajarilgan deb yangilanadi. Moslik chegarasi (maqolada 0,75, platformada 0,80) birlashtiriladi.
- Rasmlar:
  - algoritm blok-sxemasi;
  - nuqtalar xaritasi;
  - platforma skrinshotlari (xarita, tuproq jadvali, grafik, ekin tavsiyasi, manba qatori);
  - issiqlik xaritasi (heatmap);
  - radar diagramma.

## Adabiyot (qo'shish yoki tuzatish; Humoyun tasdiqlaydi)
- Qo'shiladi:
  - SoilGrids 2.0 (Poggio va boshq., 2021);
  - HWSD v2.0 (FAO & IIASA, 2023);
  - Zadeh (1965) fuzzy sets;
  - FAO EcoCrop;
  - ERA5-Land (Muñoz-Sabater va boshq., 2021);
  - Hargreaves & Samani (1985);
  - Libix minimum qonuni manbasi;
  - so'nggi 5–7 yildagi ekin tavsiya tizimlari bo'yicha 8–12 ta maqola.
- [7] (scikit-learn) ML sharhi sifatida ishlatilgan. Mos manba bilan almashtiriladi.
- Havolalar paydo bo'lish tartibida raqamlanadi.

## Qabul mezoni
- v2 docx ochiladi.
- Barcha qizil joylar almashtirilgan.
- Raqamlar `results/` bilan mos.
- O'zgarishlar ro'yxati `docs/maqola/ozgarishlar.md` da.
