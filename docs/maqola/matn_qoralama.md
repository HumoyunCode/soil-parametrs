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

> To'qqiz omil ekin talabiga nisbatan faziy a'zolik funksiyalari yordamida [0; 1] oraliqqa keltirildi: yettita ekinga xos omil (tuproq reaksiyasi pH, gumus, mexanik tarkib, sho'rlanish EC, mavsum harorati, sovuqsiz davr, suv ta'minoti) va ikkita umumiy unumdorlik omili (tuproq zichligi, umumiy azot). Almashinuvchan natriy ulushi (ESP) qat'iy to'siq sifatida tekshirildi. Tuproq ko'rsatkichlari SoilGrids 2.0 (250 m) rasterlaridan, sho'rlanish HWSD v2.0 bazasidan, iqlim ERA5-Land reanalizidan olindi. Moslik indeksi ideal vektor bilan vaznli kosinus o'xshashlik, Libix minimum qonuni va qat'iy to'siq qoidasini birlashtirgan S_final ko'rsatkichi orqali hisoblandi.

**[ALMASHTIRILADI]** natija gapi (qizil):

> O'zbekistonning 16 ta sug'oriladigan uchastkasida 10 ta ekin uchun oddiy kosinus o'xshashlik 0,896–0,997 tor oraliqda bo'lib, ekinlarni yomon ajratdi, S_final esa 0,000–0,999 oraliqni egalladi. Birinchi o'rinda 11 uchastkada kuzgi bug'doy, 3 tasida takroriy mosh, 2 tasida g'o'za turdi (Top-1 S_final 0,848–0,999). Kartoshka barcha uchastkalarda ishqoriy pH (7,55–7,90) sababli rad etildi. EC 8 dS/m gacha oshirilganda reytinglarning Spirmen korrelyatsiyasi 0,43 gacha tushdi va 3 uchastkada birinchi o'rindagi ekin almashdi; γ va vaznlarni ±20% o'zgartirish Top-1 ni o'zgartirmadi.

<!-- Manba: results/jadval_reyting.csv, jadval_nuqtalar.csv, jadval_sezgirlik.csv, meta.json (2026-10-16, commit 1e2eace). -->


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

> Tahlil uchun omillar uch guruhga ajratildi (1-jadval):
> - A — ekinga xos cheklovchi omillar (pH, gumus, mexanik tarkib, EC, harorat, sovuqsiz davr, suv): Sim_w, Λ va K ga kiradi;
> - B — umumiy unumdorlik omillari (tuproq zichligi, umumiy azot): ekinga xos chegarasi yo'q, shuning uchun faqat Sim_w ga kichik vazn (0,05) bilan kiradi;
> - ESP — vaznsiz, faqat qat'iy to'siq.
>
> Vaznlar yig'indisi 1,00. Iqlim ma'lumoti mavjud bo'lmagan holda faqat tuproq omillari ishlatiladi va vaznlar shu omillar bo'yicha qayta normallanadi. Vaznlar ekspert bahosiga asoslangan bo'lib, real hosildorlik ma'lumotlarida kalibrlanishi lozim. Bundan tashqari faol harorat yig'indisi (GDD10), ET0, suv balansi (P − ET0) va issiq kunlar soni natijada ko'rsatiladi, lekin ballga kirmaydi.

1-jadval. Omillar, manbalar va vaznlar

| Omil | Guruh | Manba | Ekin talabi manbasi | Vazn (faqat tuproq) | Vazn (tuproq + iqlim) |
|---|---|---|---|---|---|
| Tuproq reaksiyasi, pH | A | SoilGrids 2.0, 250 m | O'simlikshunoslik kitobi | 0,270 | 0,162 |
| Gumus, % | A | SoilGrids 2.0 (SOC × 1,724) | O'simlikshunoslik kitobi | 0,225 | 0,135 |
| Mexanik tarkib (milliy sinf) | A | SoilGrids 2.0 (gil, qum, chang) | O'simlikshunoslik kitobi | 0,225 | 0,135 |
| Sho'rlanish EC, dS/m | A | HWSD v2.0, ~1 km | FAO 29, FAO 61 | 0,180 | 0,108 |
| Mavsum harorati, °C | A | ERA5-Land | FAO EcoCrop | — | 0,180 |
| Sovuqsiz davr, kun | A | ERA5-Land | FAO EcoCrop (eng qisqa o'suv davri) | — | 0,072 |
| Suv ta'minoti | A | sug'oriladigan: 1; lalmi: mavsum yog'ini | FAO EcoCrop | — | 0,108 |
| Tuproq zichligi, g/sm³ | B | SoilGrids 2.0 (bdod) | USDA NRCS (2008) | 0,050 | 0,050 |
| Umumiy azot, g/kg | B | SoilGrids 2.0 (nitrogen) | model farazi (0,45–0,9 g/kg) | 0,050 | 0,050 |
| ESP, % | to'siq | HWSD v2.0 | FAO 29, 15-jadval | — | — |
| P2O5, K2O, yer osti suvi | — | ma'lumot yo'q | — | — | — |

**[ALMASHTIRILADI]** "Ekin talabi vektori r…" abzatsi:

> Ekinlar ro'yxati: kuzgi bug'doy, g'o'za, makkajo'xori (don), mosh (takroriy), yeryong'oq, loviya, soya, kungaboqar, sabzi va kartoshka.
>
> Ekinlarning pH, gumus va mexanik tarkibga talablari o'simlikshunoslik kitobidagi "O'zbekistonda asosiy ekiladigan ekinlarning tuproq agrokimyoviy va fizik ehtiyojlari" jadvalidan olindi (2-jadval).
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

2-jadval. Ekinlarning tuproqqa talablari (o'simlikshunoslik kitobidagi jadval asosida)

| Ekin | pH optimal [b; c] | pH yaroqlilik [a; d] = [b − 1; c + 1] | Gumus x_opt, % | Gumus μ = 0 chegarasi (0,5·x_opt), % | Mexanik tarkib (milliy sinf) | Jadvaldagi tavsif |
|---|---|---|---|---|---|---|
| Kuzgi bug'doy | 6,5–7,5 | 5,5–8,5 | 1,2 | 0,60 | 5, 6 | O'rta va og'ir qumoq |
| G'o'za | 6,8–8,0 | 5,8–9,0 | 1,0 | 0,50 | 5 | O'rta qumoq, o'tloqi-bo'z |
| Makkajo'xori (don) | 6,5–7,5 | 5,5–8,5 | 1,5 | 0,75 | 5 | Unumdor o'rta qumoq |
| Mosh (takroriy) | 6,5–7,8 | 5,5–8,8 | 0,8 | 0,40 | 4, 5 | Yengil va o'rta qumoq |
| Yeryong'oq | 6,0–7,0 | 5,0–8,0 | 1,0 | 0,50 | 2, 3, 4 | Yengil qumloq, qumoq |
| Loviya | 6,2–7,2 | 5,2–8,2 | 1,2 | 0,60 | 5 | Chirindili o'rta qumoq |
| Soya | 6,5–7,5 | 5,5–8,5 | 1,5 | 0,75 | 5 | O'rta qumoq |
| Kungaboqar | 6,5–8,0 | 5,5–9,0 | 1,0 | 0,50 | 4, 5 | Qumoq |
| Sabzi | 6,0–7,0 | 5,0–8,0 | 1,2 | 0,60 | 3, 4 | Yengil qumoq, qumloq |
| Kartoshka | 5,5–6,5 | 4,5–7,5 | 1,5 | 0,75 | 4, 5 | Yengil va o'rta qumoq |

> pH, gumus va mexanik tarkib optimal qiymatlari kitob jadvalidan olingan. Yaroqlilik chegaralari (pH uchun ±1, gumus uchun 0,5·x_opt) model farazi.
>
> Hisob namunasi (1-nuqta, Farg'ona vodiysi: pH 7,78, gumus 1,50%, 6-sinf):
> - g'o'za: pH 7,78 ∈ [6,8; 8,0] → μ_pH = 1; gumus 1,50 ≥ 1,0 → μ = 1; 6-sinf optimal 5-sinfdan bir sinf uzoq → μ_tekstura = 0,6;
> - kuzgi bug'doy: μ_pH = (8,5 − 7,78)/(8,5 − 7,5) ≈ 0,72; gumus 1,50 ≥ 1,2 → μ = 1; 6-sinf optimal → μ_tekstura = 1;
> - kartoshka: pH 7,78 > 7,5 → μ_pH = 0, demak K = 0 va ekin rad etiladi.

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
> - **Tuproq zichligi** (kam bo'lishi yaxshi): zichlik ideal qiymatdan past yoki teng bo'lsa μ = 1, ildizni cheklovchi chegaradan yuqori bo'lsa μ = 0, oraliqda chiziqli. Chegaralar milliy sinf guruhi bo'yicha: qumli (1–3-sinflar) 1,60 / 1,80; qumoq (4–6) 1,40 / 1,65; gil (7) 1,10 / 1,47 g/sm³.
> - **Umumiy azot** (ko'p bo'lishi yaxshi): 0,45 g/kg va undan past bo'lsa μ = 0, 0,45 dan 0,9 g/kg gacha chiziqli o'sadi, 0,9 g/kg dan yuqorida μ = 1. Bu chegara model farazi. Azot o'g'it bilan boshqarilgani uchun u faqat kichik vaznli B omili.
> - **ESP:** a'zolik funksiyasi yo'q. ESP ekin chegarasidan oshsa ekin rad etiladi: sezgir ekinlar (makkajo'xori, mosh, yeryong'oq, loviya) uchun 15%, yarim chidamli (bug'doy, sabzi) uchun 40%. G'o'za chidamli, soya, kungaboqar va kartoshka uchun manbada qiymat yo'q, shuning uchun tekshirilmaydi.

### 2.3. Moslik ko'rsatkichi

**[ALMASHTIRILADI]** 2.3 dagi (3) va (4) formulalar va ularning izohlari. (2) oddiy kosinus formulasi baza usul sifatida qoladi.

> a'zolik vektori μ = (μ₁, …, μₙ) va ideal vektor r* = (1, …, 1) orasidagi vaznli kosinus o'xshashlik:

    Sim_w = Σ wⱼ·μⱼ / ( √(Σ wⱼ·μⱼ²) · √(Σ wⱼ) )                    (2a)

> Kosinus faqat profil shaklini baholaydi: barcha μⱼ bir xil past bo'lsa ham Sim_w = 1 bo'ladi. Shuning uchun u eng cheklovchi omil Λ = min(μⱼ) bilan to'ldiriladi (Libix minimum qonuni):

    S_final = K · Sim_w · Λ^γ,   K = 0, agar μ_pH, μ_harorat, μ_sovuqsiz yoki μ_EC = 0 yoki ESP > chegara; aks holda K = 1      (3)

> Sim_w barcha omillar (A va B) bo'yicha, Λ esa faqat A guruhi omillari bo'yicha hisoblanadi. γ = 0,3 ko'rsatkichi cheklovchi omil ta'sirining kuchini belgilaydi (sezgirlik tahlilida 0,2 va 0,5 ham tekshirildi). K — qat'iy to'siq: ekin uchun yaroqsiz pH, harorat, sovuqsiz davr, sho'rlanish yoki natriylanishda ekin rad etiladi.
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

## 3. Natijalar

Manba: `results/` (meta.json: 2026-10-16, mavsum 2025-10 – 2026-09, tuproq SoilGrids raster, 16/16 nuqtada iqlim bor).

### 3.1. Uchastkalar

**[ALMASHTIRILADI]** 3.1 namunaviy uchastka va jadvali o'rniga:

> Tadqiqot uchun 16 ta sug'oriladigan uchastka tanlandi: 10 tasi Farg'ona vodiysida, qolganlari Buxoro, Navoiy, Qarshi, Termiz, Urganch va Nukus atrofidagi ekin maydonlarida (2-jadval, 5-rasm). Barcha uchastkalarda tuproq kuchsiz ishqoriy (pH 7,55–7,90). Gumus 0,90–2,02%. Mexanik tarkib 14 uchastkada og'ir qumoq (shu jumladan Urganchda changli og'ir qumoq), 2 tasida o'rta qumoq. EC 1,0–4,95 dS/m: eng yuqori qiymat Urganch va Nukusda (4,95), Navoiyda 3,57. ESP 2,0–14,9%, ya'ni hech bir uchastkada sezgir ekinlar chegarasidan (15%) oshmadi. Tuproq zichligi 1,43–1,51 g/sm³, umumiy azot 0,75–1,22 g/kg.

2-jadval — `results/jadval_nuqtalar.csv` dan: №, hudud, koordinata, pH, gumus, mexanik tarkib, EC, ESP (`results/xom/<id>.json`), Top-1 ekin.

### 3.2. Ekinlar reytingi

**[ALMASHTIRILADI]** 3.2 kirish gapi, 3.2-jadval va izohi o'rniga:

> 3-jadvalda har bir uchastka uchun dastlabki uchta ekin keltirilgan, 6-rasmda esa 16 × 10 S_final matritsasi issiqlik xaritasi ko'rinishida berilgan. 160 ta juftlikdan 86 tasi optimal (S_final ≥ 0,80), 55 tasi o'rtacha mos, 3 tasi kam mos, 16 tasi rad etilgan. Birinchi o'rinda 11 uchastkada kuzgi bug'doy, 3 tasida (Buxoro, Qarshi, Termiz) takroriy mosh, 2 tasida (Farg'ona vodiysining o'rta qumoqli uchastkalari) g'o'za turdi. Top-1 S_final 0,848–0,999, o'rtacha 0,908. Kartoshka barcha uchastkalarda pH bo'yicha rad etildi (μ_pH = 0).
>
> **1-misol (Farg'ona vodiysi, 1-uchastka; pH 7,78, gumus 1,50%, og'ir qumoq, EC 1,0).** Kuzgi bug'doy S_final = 0,898 (Sim_w = 0,992, Λ = 0,717, cheklovchi omil — pH). G'o'za va mosh 0,848 (Λ = 0,60, cheklovchi omil — mexanik tarkib). Yeryong'oq va sabzi o'rtacha mos (0,557 va 0,553): pH (μ = 0,22) va mexanik tarkib (μ = 0,2) ikkalasi ham past. Bu misolda Sim_w barcha ekinlarda 0,895–0,992 oraliqda, ya'ni reytingni asosan Λ belgilaydi.
>
> **2-misol (Nukus, 16-uchastka; EC 4,95 dS/m).** Kuzgi bug'doy S_final = 0,965 (Λ = 0,90). Sho'rlanish sezgir ekinlarni pastga tushirdi: mosh 0,703 (μ_EC = 0,348), loviya 0,623 (μ_EC = 0,25), makkajo'xori μ_EC = 0,61. G'o'za va kungaboqarda μ_EC ≈ 1. Farg'ona vodiysida birinchi uchlikda turgan mosh bu yerda 6-o'ringa tushdi.

3-jadval — `results/jadval_reyting.csv` (orin ≤ 3): uchastka, 1–3-o'rindagi ekin va S_final, rad etilganlar soni.

### 3.3. Sho'rlanishga sezgirlik

**[ALMASHTIRILADI]** 3.3-jadval (EC 3,1 → 6,0) va oxirgi paragraf o'rniga:

> Har bir uchastkada EC sun'iy ravishda 1, 2, 4 va 8 dS/m ga teng qilib, boshqa omillar o'zgarmagan holda reyting qayta hisoblandi (4-jadval). Asl reyting bilan Spirmen korrelyatsiyasining o'rtachasi mos ravishda 0,984; 0,967; 0,913 va 0,646 (eng kichigi 0,909; 0,818; 0,818; 0,427). EC 4 va 8 dS/m da Buxoro, Qarshi va Termiz uchastkalarida birinchi o'rindagi mosh g'o'za bilan almashdi. Bu natija Maas–Hoffman funksiyasi sho'rga sezgir ekinlarni kerakli tartibda pastga tushirishini ko'rsatadi.

4-jadval — `results/jadval_sezgirlik.csv` (ssenariy = EC), EC qiymati bo'yicha: ρ o'rtacha, ρ min, Top-1 o'zgargan uchastkalar soni.

### 3.4. Usullar solishtiruvi va barqarorlik

**[QO'SHILADI]**

> S_final reytingi uchta baza usul bilan solishtirildi (5-jadval). Spirmen korrelyatsiyasining o'rtachasi (eng kichigi): oddiy kosinus bilan 0,967 (0,903), vaznli yig'indi bilan 0,881 (0,770), sof Libix minimumi bilan 0,942 (0,886). Birinchi o'rindagi ekin oddiy kosinus bilan 15 uchastkada, vaznli yig'indi bilan 12 tasida, sof Libix bilan 16 tasida mos keldi. Ikki uchastkada (5 va 6) birinchi o'rinda teng ball qayd etildi.
>
> Ballar oralig'i usullarni yaxshiroq farqlaydi: oddiy kosinus 0,896–0,997, vaznli yig'indi 0,614–0,989, sof Libix 0–0,773, S_final 0–0,999. Oddiy kosinus pH bo'yicha yaroqsiz kartoshkaga ham 0,896–0,940 ball beradi, ya'ni rad etish qobiliyatiga ega emas. Sof Libix minimumi esa bir xil cheklovchi omilga ega ekinlarni ajrata olmaydi (masalan 1-uchastkada beshta ekin Λ = 0,60). S_final ikkala kamchilikni bartaraf etadi: Λ va K yaroqsiz ekinni kesadi, Sim_w esa teng Λ li ekinlarni profil shakli bo'yicha ajratadi.
>
> γ (0,2; 0,3; 0,5) o'zgarganda reyting tartibi o'zgarmadi (ρ = 1,000). Har bir vaznni ±20% o'zgartirish ham Top-1 ni o'zgartirmadi (ρ ≥ 0,988).

5-jadval — `results/meta.json` ("umumiy") dan.

---

## 4. Muhokama

**[ALMASHTIRILADI]** 1–2-abzatslar (eski 0,83; 0,780; 0,908; 0,799 raqamlari bilan):

> Natijalar shuni ko'rsatdiki, a'zolik darajalariga qo'llangan oddiy kosinus o'xshashlik o'z-o'zidan yetarli emas: 160 juftlikda uning qiymati 0,896–0,997 oraliqda bo'lib, pH bo'yicha yaroqsiz ekin ham yuqori ball oladi. Sababi kosinus vektor yo'nalishini baholaydi: deyarli barcha a'zolik darajalari 1 ga yaqin bo'lsa, bitta nol komponent burchakni kam o'zgartiradi. Libix minimumi Λ va to'siq koeffitsiyenti K bu kamchilikni yo'qotadi: S_final oralig'i 0–0,999 gacha kengaydi, 16 juftlik rad etildi.
>
> Shu bilan birga S_final reytingi oddiy kosinus va sof Libix reytinglari bilan yuqori darajada mos (ρ o'rtacha 0,967 va 0,942). Demak, model mavjud tartibni buzmaydi, balki uni aniqlashtiradi: Sim_w teng cheklovchi omilli ekinlarni farqlaydi, Λ esa eng zaif omilni birinchi o'ringa chiqaradi. Vaznli yig'indi bilan moslik pastroq (ρ = 0,881, Top-1 12/16), chunki yig'indi past omilni boshqa omillar hisobiga qoplaydi. Reyting γ va vaznlarning ±20% o'zgarishiga barqaror, EC ga esa kutilganidek sezgir.

**[ALMASHTIRILADI]** "Usulning asosiy afzalligi…" abzatsi (qizil):

> Usulning asosiy afzalligi shundaki, har bir ekin uchun natijani cheklagan omil (Λ ga mos kelgan μⱼ) va qat'iy to'siq sababi aniq ko'rsatiladi. Bu agronomga "nega aynan shu ekin tavsiya etildi yoki rad etildi" degan savolga javob beradi. Mashinaviy o'qitish modellarida, ayniqsa chuqur neyron to'rlarda, bunday tushuntirish uchun qo'shimcha usullar talab qilinadi. Shuningdek, usul o'quv tanlanmasiz ishlaydi, shuning uchun yangi ekin yoki kuzatuvlari yetarli bo'lmagan hudud uchun boshlang'ich baho berishi mumkin.

**[ALMASHTIRILADI]** "Cheklovlar" ro'yxati:

> - Mexanik tarkib balli diskret (1,0 / 0,6 / 0,2), shuning uchun yaqin uchastkalarda teng ballar uchraydi.
> - Sho'rlanish HWSD v2.0 xarita birligi o'rtachasi (~1 km, sinf darajasida). U laboratoriya o'lchovi o'rnini bosmaydi va mahalliy sho'rlangan dog'larni ko'rsatmasligi mumkin.
> - Tuproq ko'rsatkichlari SoilGrids raqamli tuproq xaritalash modelining bahosi (250 m), iqlim ERA5-Land reanalizi (0,1°). Ular dala o'lchovi emas.
> - Tavsiya bitta mavsum yilining kuzatilgan ob-havosiga tayanadi. O'sha yil odatdagidan farq qilsa, reyting siljishi mumkin.
> - Vaznlar, γ va ekin mavsumi oylari ekspert bahosiga asoslangan va real hosildorlik ma'lumotlarida kalibrlanishi kerak.
> - Umumiy azotning 0,9 g/kg chegarasi model farazi. Tuproq zichligi chegaralari (USDA NRCS) ekinga xos emas. Shuning uchun ikkalasi faqat kichik vazn bilan Sim_w ga kiradi.
> - ESP to'sig'i HWSD sinf darajasidagi qiymatga tayanadi. 16 uchastkada u ishga tushmadi (ESP ≤ 14,9%).
> - Barcha 16 uchastka kuchsiz ishqoriy (pH 7,55–7,90) va asosan og'ir qumoqli. Shu sababli reytinglar o'xshash, bir necha ekinning S_final qiymati bir-biriga yaqin (masalan 0,847–0,849).
> - P2O5, K2O, yer osti suvi chuqurligi va issiqlik stressi hozircha modelga kirmagan.
> - Natijalar hosildorlik yoki mutaxassis tavsiyasi bilan hali tasdiqlanmagan.

**[ALMASHTIRILADI]** "Amaliy ahamiyati va keyingi qadamlar":

> Usul veb-platformada amalga oshirilgan: O'zbekistonning istalgan nuqtasi uchun natija xaritadan bir necha soniyada olinadi. Keyingi bosqichlar:
> - natijalarni dala hosildorligi va mutaxassis tavsiyalari bilan solishtirish;
> - vaznlar va γ ni kalibrlash;
> - S_final ni gradient busting yoki neyron to'r modellari uchun qo'shimcha belgi (feature) va baseline sifatida sinash.

---

## 5. Xulosa

**[ALMASHTIRILADI]** 1–4-bandlar (5-band deyarli o'zgarmaydi):

> 1. Ekin talabi va uchastka sharoitining mosligi to'qqiz omilli faziy a'zolik fazosida, ESP bo'yicha qat'iy to'siq bilan baholandi. Ma'lumotlar SoilGrids 2.0, HWSD v2.0 va ERA5-Land manbalaridan avtomatik olinadi.
> 2. A'zolik darajalariga qo'llangan oddiy kosinus o'xshashlik ekinlarni yomon farqlaydi (0,896–0,997) va yaroqsiz ekinni rad eta olmaydi. S_final oralig'i 0–0,999.
> 3. Vaznli kosinus Sim_w, Libix minimumi Λ va to'siq K birgalikda ishlaydi. Sim_w profil shaklini, Λ eng zaif omilni, K yaroqsizlikni hisobga oladi. S_final reytingi baza usullar bilan mos (ρ = 0,88–0,97) va γ hamda vaznlarga barqaror.
> 4. EC 1 dan 8 dS/m gacha oshganda reyting korrelyatsiyasi 0,984 dan 0,646 gacha pasaydi va 3 uchastkada birinchi o'rindagi ekin sho'rga chidamli g'o'zaga almashdi.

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
- Ayers R.S., Westcot D.W. Water quality for agriculture. FAO Irrigation and Drainage Paper 29 Rev. 1. Rome: FAO, 1985. (EC va ESP chegaralari)
- USDA NRCS. Soil Quality Indicators: Bulk Density. 2008. (zichlik chegaralari)
- Hargreaves G.H., Samani Z.A. Reference crop evapotranspiration from temperature // Applied Engineering in Agriculture. 1985. Vol. 1, No. 2. P. 96–99. (ET0, faqat ko'rsatkich)
