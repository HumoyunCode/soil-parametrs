# Maqola: yangi matn qoralamasi (metod, maqsad, cheklovlar, adabiyot)

Qarorlar (Humoyun, 2026-10-16):
- asosiy usul S_final (faziy-kosinus-Libix), H va markazlashtirish olib tashlanadi;
- ekinlar: platformadagi 10 ta;
- natijalar: 16 uchastka jadvali + har biri uchun Top-3 + 2 ta batafsil misol;
- 2–3 ta skrinshot kiradi.

Belgilar:
- **[ALMASHTIRILADI]** — eski abzats o'rniga.
- **[QO'SHILADI]** — yangi abzats.
- `[R: …]` — natija chiqqach `results/` dan qo'yiladigan raqam.
- `[?]` — Humoyun tasdiqlashi kerak.

Mavjud boshqa matn o'zgarmaydi. docx da yangi matn ko'k, almashtirilgan raqamlar sariq fonda.

---

## Annotatsiya

**[ALMASHTIRILADI]** 3-gap ("Sakkizta omil … gibrid ko'rsatkich orqali hisoblandi") o'rniga:

> Yetti omil (tuproq reaksiyasi pH, gumus, mexanik tarkib, sho'rlanish EC, mavsum harorati, sovuqsiz davr va suv ta'minoti) ekin talabiga nisbatan faziy a'zolik funksiyalari yordamida [0; 1] oraliqqa keltirildi. Tuproq ko'rsatkichlari SoilGrids 2.0 (250 m) rasterlaridan, sho'rlanish HWSD v2.0 bazasidan, iqlim ERA5-Land reanalizidan olindi. Moslik indeksi ideal vektor bilan vaznli kosinus o'xshashlik, Libix minimum qonuni va qat'iy to'siq qoidasini birlashtirgan S_final ko'rsatkichi orqali hisoblandi.

**[ALMASHTIRILADI]** natija gapi (qizil): `[R: 16 uchastka bo'yicha asosiy natijalar; oddiy kosinus va S_final oralig'i; EC sezgirligi]`.

**[ALMASHTIRILADI]** oxirgi abzatsning 1-gapi:

> Faziy-kosinus-Libix modeli tushunarli, tez hisoblanadigan va izohlanadigan bashorat vositasi bo'lib, katta o'quv tanlanmasi talab qilmaydi.

(2-gap o'zgarmaydi.)

**[QO'SHILADI]** kalit so'zlarga: SoilGrids, ERA5-Land, HWSD, faziy a'zolik funksiyasi, Libix minimum qonuni.

---

## 1. Kirish

- Matn o'zgarmaydi. Faqat [7] havolasi mashinaviy o'qitish bo'yicha sharhga almashtiriladi (Adabiyot bo'limiga qarang).
- "Ilmiy muammo" abzatsidan keyin **[QO'SHILADI]**:

> Bu muammoni hal qilishning ikki yo'li bor: omillarni markazlashtirish yoki har bir omilni ekin talabiga nisbatan a'zolik darajasiga aylantirib, kosinusni eng yomon omil bo'yicha cheklash. Ushbu ishda ikkinchi yo'l tanlandi, chunki a'zolik darajasi agronomik ma'noga ega (1 — optimal, 0 — yaroqsiz), Libix minimumi esa bir omilning yomonligini boshqalar hisobiga "yashirish"ga yo'l qo'ymaydi.

**[ALMASHTIRILADI]** "Tadqiqot maqsadi":

> Tadqiqot maqsadi: ekin talabi va tuproq-iqlim omillarining mosligini bashoratlashda vaznli kosinus o'xshashlikni faziy a'zolik funksiyalari, Libix minimum qonuni va qat'iy to'siq qoidasi bilan to'ldirib, real geofazoviy ma'lumotlar asosida ekinlarni reytinglash imkoniyatini ko'rsatish.

**[ALMASHTIRILADI]** vazifalar 2 va 3:

> 2. Faziy a'zolik funksiyalari, ideal vektor bilan vaznli kosinus o'xshashlik va Libix cheklovidan iborat S_final ko'rsatkichini shakllantirish.
>
> 3. O'zbekistonning turli hududlaridagi 16 ta sug'oriladigan uchastka uchun ekinlar reytingini tuzish, uni baza usullar bilan solishtirish va sho'rlanishga sezgirlikni tekshirish.

---

## 2. Materiallar va usullar

### 2.1. Omillar va ma'lumotlar

**[ALMASHTIRILADI]** 2.1 matni va 1-jadval:

> Tahlil uchun yettita omil tanlandi (1-jadval). Har bir omil uchun ekin talabi va vazn belgilandi (vaznlar yig'indisi 1,00). Iqlim ma'lumoti mavjud bo'lmagan holda faqat tuproq omillari ishlatiladi va vaznlar shu omillar bo'yicha qayta normallanadi. Vaznlar ekspert bahosiga asoslangan bo'lib, real hosildorlik ma'lumotlarida kalibrlanishi lozim.

1-jadval. Omillar, manbalar va vaznlar

| Omil | Manba | Ekin talabi manbasi | Vazn (faqat tuproq) | Vazn (tuproq + iqlim) |
|---|---|---|---|---|
| Tuproq reaksiyasi, pH | SoilGrids 2.0, 250 m | `[?]` | 0,30 | 0,18 |
| Gumus, % | SoilGrids 2.0 (SOC × 1,724) | `[?]` | 0,25 | 0,15 |
| Mexanik tarkib (milliy sinf) | SoilGrids 2.0 (gil, qum, chang) | `[?]` | 0,25 | 0,15 |
| Sho'rlanish EC, dS/m | HWSD v2.0, ~1 km | FAO 29 [5], FAO 61 | 0,20 | 0,12 |
| Mavsum harorati, °C | ERA5-Land | FAO EcoCrop | — | 0,20 |
| Sovuqsiz davr, kun | ERA5-Land | FAO EcoCrop (eng qisqa o'suv davri) | — | 0,08 |
| Suv ta'minoti | sug'oriladigan: 1; lalmi: mavsum yog'ini | FAO EcoCrop | — | 0,12 |

**[ALMASHTIRILADI]** "Ekin talabi vektori r…" abzatsi:

> Ekinlar ro'yxati: kuzgi bug'doy, g'o'za, makkajo'xori (don), mosh (takroriy), yeryong'oq, loviya, soya, kungaboqar, sabzi va kartoshka.
>
> Har bir ekin uchun talablar quyidagicha berildi:
> - pH: optimal oraliq [b; c];
> - gumus: optimal minimal miqdor x_opt;
> - mexanik tarkib: optimal milliy sinflar to'plami;
> - sho'rlanish: Maas–Hoffman chegarasi t va qiyaligi b;
> - harorat va yog'in: EcoCrop trapesiyasi (TMIN, TOPMN, TOPMX, TMAX).
>
> Uchastka ko'rsatkichlari koordinata bo'yicha avtomatik olinadi:
> - tuproq qatlamlari (0–5, 5–15, 15–30 sm) haydalma qatlam (0–30 sm) uchun qalinlik bo'yicha vaznli o'rtachaga keltiriladi;
> - organik uglerod gumusga 1,724 koeffitsiyenti bilan o'tkaziladi;
> - mexanik tarkib USDA uchburchagi bo'yicha aniqlanib, 7 ta milliy sinfga o'tkaziladi.
>
> Sho'rlanish HWSD v2.0 xarita birligining komponentlari ulushi bo'yicha vaznlangan 0–30 sm EC qiymati sifatida olinadi. Ma'lumot bo'lmagan katakda (masalan shahar hududi) 5 km gacha radiusdagi eng yaqin katak ishlatiladi.
>
> Iqlim ko'rsatkichlari mavsum yili (oldingi yil oktyabridan joriy yil sentyabrigacha) uchun kuzatilgan ERA5-Land oylik qiymatlaridan hisoblanadi:
> - mavsum harorati — ekin o'suv oylari bo'yicha o'rtacha;
> - sovuqsiz davr — 10 yilning 9 tasida kafolatlangan uzunlik.
>
> Ma'lumot bo'lmasa omil to'qilmaydi: u modeldan chiqariladi va foydalanuvchiga xabar beriladi.

### 2.2. A'zolik funksiyalari

**[ALMASHTIRILADI]** 2.2 (normallashtirish) va (1) formula:

> Omillar turli birliklarda bo'lgani uchun har bir omil ekin talabiga nisbatan a'zolik darajasi μ ∈ [0; 1] ga aylantiriladi. Ikki tomondan chegaralangan omillar (pH, harorat, lalmida yog'in) uchun trapesiya funksiyasi ishlatiladi:

    μ(x) = 0,                 x ≤ a yoki x ≥ d
    μ(x) = (x − a)/(b − a),   a < x < b
    μ(x) = 1,                 b ≤ x ≤ c                         (1)
    μ(x) = (d − x)/(d − c),   c < x < d

> Bu yerda [b; c] — optimal oraliq, a va d — yaroqlilik chegaralari. pH uchun a = b − 1, d = c + 1. Harorat va yog'in uchun a, b, c, d EcoCrop qiymatlari.
>
> Bir tomonlama omillar:
> - **Gumus** (ko'p bo'lishi yaxshi): x ≤ 0,5·x_opt bo'lsa μ = 0, x ≥ x_opt bo'lsa μ = 1, oraliqda chiziqli.
> - **Sovuqsiz davr** (faqat issiqsevar ekinlar): xuddi shunday, eng qisqa o'suv davri bo'yicha.
> - **Sho'rlanish** (kam bo'lishi yaxshi, Maas–Hoffman modeli): EC ≤ t bo'lsa μ = 1; μ = 1 − b·(EC − t)/100; EC ≥ t + 100/b bo'lsa μ = 0.
> - **Mexanik tarkib:** sinf optimal to'plamda bo'lsa μ = 1,0; bir sinf uzoqda 0,6; ikki va undan ko'p sinf uzoqda 0,2.
> - **Suv:** sug'oriladigan yerda μ_suv = 1.

### 2.3. Moslik ko'rsatkichi

**[ALMASHTIRILADI]** 2.3 dagi (3) va (4) formulalar va ularning izohlari. (2) oddiy kosinus formulasi baza usul sifatida qoladi.

> a'zolik vektori μ = (μ₁, …, μₙ) va ideal vektor r* = (1, …, 1) orasidagi vaznli kosinus o'xshashlik:

    Sim_w = Σ wⱼ·μⱼ / ( √(Σ wⱼ·μⱼ²) · √(Σ wⱼ) )                    (2a)

> Kosinus faqat profil shaklini baholaydi: barcha μⱼ bir xil past bo'lsa ham Sim_w = 1 bo'ladi. Shuning uchun u eng cheklovchi omil Λ = min(μⱼ) bilan to'ldiriladi (Libix minimum qonuni):

    S_final = K · Sim_w · Λ^γ,   K = 0, agar μ_pH, μ_harorat, μ_sovuqsiz yoki μ_EC = 0; aks holda K = 1      (3)

> γ = 0,3 ko'rsatkichi cheklovchi omil ta'sirining kuchini belgilaydi (sezgirlik tahlilida 0,2 va 0,5 ham tekshirildi). K — qat'iy to'siq: ekin uchun yaroqsiz pH, harorat, sovuqsiz davr yoki sho'rlanishda ekin rad etiladi.
>
> Natijani izohlash uchun chegaralar:
> - S_final ≥ 0,80 — optimal;
> - 0,50 ≤ S_final < 0,80 — o'rtacha mos;
> - S_final < 0,50 — kam mos;
> - K = 0 — rad etilgan.
>
> Har bir ekin uchun Λ ga mos omil "cheklovchi omil" sifatida ko'rsatiladi.

### 2.4. Algoritm va baholash

**[ALMASHTIRILADI]** 2.4 qadamlari:

> 1. Uchastka koordinatasi bo'yicha tuproq, sho'rlanish va iqlim ma'lumotlarini olish.
> 2. Tuproq ko'rsatkichlarini 0–30 sm qatlamga keltirish.
> 3. Har bir ekin va omil uchun a'zolik darajasini (1) va 2.2-bo'lim qoidalari bo'yicha hisoblash.
> 4. K, Sim_w, Λ va S_final ni (2a)–(3) formulalar bo'yicha hisoblash.
> 5. Ekinlarni S_final bo'yicha kamayish tartibida reytinglash va cheklovchi omilni ko'rsatish.
> 6. Sezgirlik tahlili: EC (1, 2, 4, 8 dS/m), γ (0,2; 0,3; 0,5) va har bir vaznni ±20% o'zgartirib, reyting barqarorligini tekshirish.

**[ALMASHTIRILADI]** oxirgi abzats (qizil):

> Hisoblar Python dasturlash tilida ishlab chiqilgan veb-platformada bajarildi (NumPy [8]). S_final uchta baza usul bilan solishtirildi:
> - vaznsiz oddiy kosinus (2);
> - vaznli yig'indi Σ wⱼ·μⱼ;
> - sof Libix minimumi min(μⱼ).
>
> Solishtirish mezonlari:
> - har bir uchastkada reytinglar orasidagi Spirmen korrelyatsiyasi (teng qiymatlar o'rtacha rang bilan);
> - birinchi o'rindagi ekinning mos kelishi (Top-1);
> - teng ballar soni.
>
> Barcha hisoblar bitta mavsum yili (2025-yil oktyabr – 2026-yil sentyabr) uchun qotirilgan holda takrorlanadi.

### 2.5. Veb-platforma (yangi kichik bo'lim)

**[QO'SHILADI]**

> Usul FastAPI (server) va Leaflet (xarita) asosidagi veb-platformada amalga oshirildi.
>
> Foydalanuvchi xaritadan uchastkani tanlaydi (1-rasm). Platforma:
> - tuproq qatlamlarini SoilGrids rasterlaridan o'qiydi;
> - sho'rlanishni HWSD bazasidan, iqlimni oldindan tayyorlangan ERA5-Land fayllaridan oladi;
> - ekinlar reytingini S_final, holat va cheklovchi omil bilan ko'rsatadi (2–3-rasmlar).
>
> Natijalarni CSV formatida yuklab olish mumkin.

Rasmlar:
- 1-rasm — xarita va tanlangan uchastka;
- 2-rasm — qatlamlar bo'yicha tuproq ko'rsatkichlari;
- 3-rasm — ekinlar tavsiyasi;
- 4-rasm — algoritm blok-sxemasi.

---

## 3. Natijalar (natija chiqqach yoziladi)

- 3.1 — 16 uchastka jadvali: koordinata, hudud, pH, gumus, tekstura, EC, ESP, mavsum harorati. `[R]`
- 3.2 — har uchastka uchun Top-3 jadvali, 2 ta batafsil misol (Farg'ona vodiysi va Nukus) va issiqlik xaritasi. `[R]`
- 3.3 — EC 1/2/4/8 dS/m bo'yicha sezgirlik. `[R]`
- 3.4 — usullar solishtiruvi (Spirmen, Top-1, teng ballar), γ va vaznlar sezgirligi. `[R]`

---

## 4. Muhokama

- 1–2-abzatslar natija chiqqach yoziladi. Mazmuni: oddiy kosinus va S_final oralig'i, Λ va K ning roli. `[R]`

**[ALMASHTIRILADI]** "Usulning asosiy afzalligi…" abzatsi (qizil):

> Usulning asosiy afzalligi shundaki, har bir ekin uchun natijani cheklagan omil (Λ ga mos kelgan μⱼ) va qat'iy to'siq sababi aniq ko'rsatiladi. Bu agronomga "nega aynan shu ekin tavsiya etildi yoki rad etildi" degan savolga javob beradi. Mashinaviy o'qitish modellarida, ayniqsa chuqur neyron to'rlarda, bunday tushuntirish uchun qo'shimcha usullar talab qilinadi. Shuningdek, usul o'quv tanlanmasiz ishlaydi, shuning uchun yangi ekin yoki kuzatuvlari yetarli bo'lmagan hudud uchun boshlang'ich baho berishi mumkin.

**[ALMASHTIRILADI]** "Cheklovlar" ro'yxati:

> - Mexanik tarkib balli diskret (1,0 / 0,6 / 0,2), shuning uchun yaqin uchastkalarda teng ballar uchraydi.
> - Sho'rlanish HWSD v2.0 xarita birligi o'rtachasi (~1 km, sinf darajasida). U laboratoriya o'lchovi o'rnini bosmaydi va mahalliy sho'rlangan dog'larni ko'rsatmasligi mumkin.
> - Tuproq ko'rsatkichlari SoilGrids raqamli tuproq xaritalash modelining bahosi (250 m), iqlim ERA5-Land reanalizi (0,1°). Ular dala o'lchovi emas.
> - Tavsiya bitta mavsum yilining kuzatilgan ob-havosiga tayanadi. O'sha yil odatdagidan farq qilsa, reyting siljishi mumkin.
> - Vaznlar, γ va ekin mavsumi oylari ekspert bahosiga asoslangan va real hosildorlik ma'lumotlarida kalibrlanishi kerak.
> - P2O5, K2O, yer osti suvi chuqurligi va issiqlik stressi hozircha modelga kirmagan.
> - Natijalar hosildorlik yoki mutaxassis tavsiyasi bilan hali tasdiqlanmagan.

**[ALMASHTIRILADI]** "Amaliy ahamiyati va keyingi qadamlar":

> Usul veb-platformada amalga oshirilgan: O'zbekistonning istalgan nuqtasi uchun natija xaritadan bir necha soniyada olinadi. Keyingi bosqichlar:
> - natijalarni dala hosildorligi va mutaxassis tavsiyalari bilan solishtirish;
> - vaznlar va γ ni kalibrlash;
> - S_final ni gradient busting yoki neyron to'r modellari uchun qo'shimcha belgi (feature) va baseline sifatida sinash.

---

## 5. Xulosa (natija chiqqach yoziladi)

- 1-band: "sakkiz omilli normallashtirilgan…" → "yetti omilli faziy a'zolik fazosida…".
- 2-band (markazlashtirish shart) → oddiy kosinus va S_final farqi. `[R]`
- 3-band → Sim_w + Λ + K ning roli.
- 4-band → EC sezgirligi `[R]`.
- 5-band → kalibrlash va dala tekshiruvi (deyarli o'zgarmaydi).

---

## Adabiyotlar

Mavjud [1]–[6], [8]–[10] qoladi. [7] (scikit-learn) almashtiriladi. Qo'shiladi (Humoyun manbalarni tekshiradi; tartib paydo bo'lish bo'yicha qayta raqamlanadi):

- Liakos K.G., Busato P., Moshou D., Pearson S., Bochtis D. Machine learning in agriculture: a review // Sensors. 2018. Vol. 18, No. 8. 2674. ([7] o'rniga)
- Poggio L., de Sousa L.M., Batjes N.H. et al. SoilGrids 2.0: producing soil information for the globe with quantified spatial uncertainty // SOIL. 2021. Vol. 7. P. 217–240.
- FAO, IIASA. Harmonized World Soil Database version 2.0. Rome, Laxenburg, 2023.
- Muñoz-Sabater J. et al. ERA5-Land: a state-of-the-art global reanalysis dataset for land applications // Earth System Science Data. 2021. Vol. 13. P. 4349–4383.
- Zadeh L.A. Fuzzy sets // Information and Control. 1965. Vol. 8, No. 3. P. 338–353.
- Maas E.V., Hoffman G.J. Crop salt tolerance — current assessment // Journal of the Irrigation and Drainage Division, ASCE. 1977. Vol. 103, No. IR2. P. 115–134.
- Tanji K.K., Kielen N.C. Agricultural drainage water management in arid and semi-arid areas. FAO Irrigation and Drainage Paper 61. Rome: FAO, 2002.
- Ramirez-Villegas J., Jarvis A., Läderach P. Empirical approaches for assessing impacts of climate change on agriculture: The EcoCrop model and a case study with grain sorghum // Agricultural and Forest Meteorology. 2013. Vol. 170. P. 67–78.
- van der Ploeg R.R., Böhm W., Kirkham M.B. On the origin of the theory of mineral nutrition of plants and the Law of the Minimum // Soil Science Society of America Journal. 1999. Vol. 63. P. 1055–1062.
- Pribyl D.W. A critical review of the conventional SOC to SOM conversion factor // Geoderma. 2010. Vol. 156. P. 75–83.
- Soil Science Division Staff. Soil Survey Manual. USDA Handbook 18. Washington, D.C., 2017.
- Ekin pH, gumus va tekstura talablari manbasi: `[?]`.
