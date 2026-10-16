# 05. Qo'shimcha omillarni modelga qo'shish (ESP, azot, CEC, zichlik; iqlim ko'rsatkichlari)

Humoyun qarori (2026-10-16): dastur oladigan barcha omillar hisobga olinsin; azot ham (dasturda bor).

## Qabul qilingan qarorlar (2026-10-16) — shu bo'lim quyidagi takliflardan ustun
1. **ESP:** faqat qat'iy to'siq. ESP > ekin chegarasi bo'lsa K = 0 (rad) va izoh "ESP=… > chegara (FAO 29, 15-jadval)".
   - ESP Sim_w va Λ ga kirmaydi, vazn kerak emas.
   - Chegaralar: sezgir 15, yarim chidamli 40, chidamli — to'siq yo'q.
   - Guruhlar: makkajo'xori, mosh, yeryong'oq, loviya — sezgir; bug'doy, sabzi — yarim chidamli; g'o'za — chidamli (asosiy qator).
   - Soya, kungaboqar, kartoshka uchun ESP tekshirilmaydi.
   - ESP yo'q yoki NaN bo'lsa tekshirilmaydi, to'qima qiymat yo'q.
2. **Zichlik (bdod), 0–30 sm vaznli o'rtacha:** milliy sinf bo'yicha guruh.
   - 1–3 (qum, yengil qumloq, qumloq) → qumli: 1,60 / 1,80.
   - 4–6 (yengil, o'rta, og'ir qumoq) → o'rta (NRCS "silty"): 1,40 / 1,65.
   - 7 (gil) → gilli: 1,10 / 1,47.
   - μ = 1 ideal yoki undan past; 0 cheklovchi chegaradan yuqori; oraliqda chiziqli.
   - B guruhi: faqat Sim_w, vazn 0,05.
3. **Azot va CEC:** ma'lumot SoilGrids dan keladi, lekin "yaxshi yoki yomon" chegarasi (gradatsiya) uchun manba hali yo'q.
   - Humoyun manba beradi (O'zbekiston agrokimyo gradatsiyasi yoki Landon, 1991).
   - Manba kelmaguncha bu ikki omil **modelga qo'shilmaydi**, sonlar to'qilmaydi.
   - Kelganda: o'suvchi funksiya, B guruhi, vazn 0,05 dan.
4. **Vaznlar:** B guruhidagi har omil 0,05. A guruhi vaznlari mutanosib kamaytiriladi, yig'indi 1. Iqlimsiz va iqlimli rejimlarning ikkalasida.
5. **C guruhi** (GDD, ET0, suv balansi, issiq kunlar): ballga kirmaydi, natijada ko'rsatiladi.

Bu bosqich 03-skript qayta ishga tushirilishidan **oldin** bajarilishi kerak, chunki vaznlar va S_final o'zgaradi.

## Omillar uch guruhga bo'linadi (taklif)

| Guruh | Omillar | Modelga qanday kiradi | Sababi |
|---|---|---|---|
| A. Ekinga xos cheklovchi | pH, gumus, tekstura, EC, harorat, sovuqsiz davr, suv, **ESP** | Sim_w, Λ va (kerak bo'lsa) K | Ekin bo'yicha manbali chegarasi bor |
| B. Umumiy unumdorlik | **azot (N), CEC, zichlik (bdod)** | faqat Sim_w (Λ va K ga kirmaydi) | Chegaralar ekinga xos emas, umumiy. Azot o'g'it bilan boshqariladi. Λ ga kirsa barcha ekinlarni bir xil kesadi yoki 0 ga tushiradi |
| C. Ko'rsatkich (ballga kirmaydi) | **GDD, ET0 va suv balansi, issiq kunlar (> 35 °C)** | natijada va maqolada ko'rsatiladi, ogohlantirish beriladi | GDD harorat va sovuqsiz davr omillarini takrorlaydi. ET0 faqat lalmi uchun (16 nuqta sug'oriladigan). Issiq kunlar soni bo'yicha ekin chegarasi manbasi yo'q (agronom kerak) |

## A. ESP — manba: FAO 29 (Ayers & Westcot, 1985), 15-jadval
- Guruhlar:
  - sezgir: ESP < 15;
  - yarim chidamli: 15–40;
  - chidamli: > 40.
- Ekinlarning guruhlari:
  - **sezgir:** makkajo'xori, mosh, yeryong'oq, loviya (yashil loviya);
  - **yarim chidamli:** bug'doy, sabzi;
  - **chidamli:** g'o'za (jadvalda "unib chiqishda sezgir" deb alohida ham berilgan) `[?]`;
  - jadvalda yo'q: soya, kungaboqar, kartoshka — omil tushiriladi.
- FAO izohi: ESP > 30 bo'lsa tuproq tuzilmasi odatda ekin uchun yomon bo'ladi.
- Funksiya varianti `[?]`:
  - **ESP-A (faqat manbadagi sonlar bilan):** ESP ≤ chegara bo'lsa μ = 1; ESP > chegara bo'lsa ogohlantirish va K = 0 (rad).
  - **ESP-A':** chegaradan oshsa faqat ogohlantirish, ballga ta'sir qilmaydi (HWSD sinf darajasida bo'lgani uchun ehtiyotkor variant).
  - **ESP-B:** chegaraning yarmidan chegaragacha chiziqli pasayish. Bu model farazi bo'ladi va maqolada shunday yoziladi.
- HWSD qiymatlari: Farg'ona ~2–6, Navoiy ~15, Nukus ~22. ESP-A da Nukusda sezgir ekinlar rad etiladi.

## B. Zichlik — manba: USDA NRCS (2008), Soil Quality Indicators: Bulk Density, 1-jadval

| Tekstura guruhi | Ideal, g/sm³ | Ildizni cheklaydi, g/sm³ |
|---|---|---|
| qumli | < 1,60 | > 1,80 |
| changli | < 1,40 | > 1,65 |
| gilli | < 1,10 | > 1,47 |

- Funksiya: ideal yoki undan past bo'lsa μ = 1, cheklovchi chegaradan oshsa μ = 0, oraliqda chiziqli.
- **USDA sinflarini guruhlarga ajratish kerak** `[?]`. Taklif:
  - qumli = sand, loamy sand, sandy loam;
  - gilli = sandy clay, silty clay, clay;
  - qolganlari changli.
- Bu tanlov natijani kuchli o'zgartiradi. 1-namunada (clay loam, 0–30 sm bdod ≈ 1,47) "gilli" guruhda μ ≈ 0, "changli" guruhda μ ≈ 0,73.
- SoilGrids bdod ham model bahosi. Shuning uchun B guruhida faqat Sim_w ga kiradi.

## B. Azot va CEC — gradatsiya manbasi kerak `[?]`
- Ekinga xos chegara topilmadi. Umumiy gradatsiya uchun variantlar:
  - O'zbekiston agrokimyo xizmati gradatsiyasi (ta'minlanganlik sinflari). Platformada hozir azot ≥ 0,9 g/kg "normal" deb olingan, uning manbasi qaysi?
  - Landon (1991), Booker Tropical Soil Manual. Sonlarni kitobdan olish kerak, internetdan tasdiqlay olmadim.
- Funksiya: o'suvchi (osuvchi), x_krit va x_opt gradatsiyadan olinadi.

## Vaznlar `[?]`
- Taklif: B guruhi kichik vazn bilan kiradi (masalan N 0,05, CEC 0,05, bdod 0,05). Qolgan vaznlar mutanosib kamaytiriladi.
- ESP vazni: EC bilan teng yoki kichikroq.

## C. Ko'rsatkichlar
- `results/` va API javobida qoladi: GDD10, ET0, suv balansi, issiq kunlar.
- Issiq kunlar ekin mavsumida ko'p bo'lsa, ogohlantirish chiqariladi. Chegarasi agronom bilan belgilanadi; agronom javobi kelsa, A guruhiga o'tkazish mumkin.

## Testlar (har omil uchun)
- **Oddiy:** chegara ichida μ = 1; misol: bug'doy, ESP 10 → 1.
- **Chegaraviy:** aynan chegarada; bdod = 1,47 (gilli guruh) → μ = 0.
- **Xato:** qiymat yo'q yoki NaN → omil tushiriladi, to'qima qiymat yo'q.
- B guruhi Λ ga ta'sir qilmasligi testi: bdod μ = 0 bo'lsa ham S_final > 0.

## Ochiq savollar
1. ESP varianti: A, A' yoki B? G'o'za qaysi guruhda?
2. Zichlik uchun tekstura guruhlari taklif bo'yicha bo'ladimi?
3. Azot va CEC uchun qaysi gradatsiya (O'zbekiston agrokimyo yoki Landon)? Sonlarni Humoyun beradi.
4. B guruhi vaznlari.
