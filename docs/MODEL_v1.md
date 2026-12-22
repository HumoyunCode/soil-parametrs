# Gibrid model spetsifikatsiyasi (v1, 2026-11-25)

Model "Veto + Libix + WGM" tuzilishida bo'lib, dala ma'lumoti bilan kalibrlanadi. Tuzilishni ekspert bilimi beradi, γ va vaznlarni esa Remelgado dala ma'lumoti sozlaydi.

## 1. A'zolik funksiyalari (har bir ekin uchun alohida)
Trapetsiya (a ≤ b ≤ c ≤ d):
```
μ = 0,             x ≤ a yoki x ≥ d
μ = (x−a)/(b−a),   a < x < b
μ = 1,             b ≤ x ≤ c
μ = (d−x)/(d−c),   c < x < d
```
O'suvchi funksiya (masalan, gumus uchun): x ≤ a da μ = 0, x ≥ b da μ = 1, oraliqda chiziqli.

EC uchun (v1.3) mintaqaviy jadval ishlatiladi: Duxovniy V.A. (tahr.) (2004), 9.26-jadval, 306-bet (manba D04, faqat "без промывки" ustunlari). Sinflar o'rtasi 3, 6, 12 dS/m, har bir ekin uchun k = [k2_4, k4_8, k8_16], k ≤ 1.0 bilan cheklanadi:
```
EC ≤ 2         μ = 1
2 < EC < 3     1 dan k[0] gacha chiziqli
3 ≤ EC < 6     k[0] dan k[1] gacha chiziqli
6 ≤ EC < 12    k[1] dan k[2] gacha chiziqli
EC ≥ 12        μ = k[2];  EC > 16: μ = k[2] va ogohlantirish "ec_jadvaldan_tashqari"
```
`umumiy.ec_usul = "fao"` bo'lsa eski Maas–Hoffman (FAO 56, 23-jadval) ishlaydi: μ = 1 (EC ≤ t), μ = max(0, 1 − b·(EC−t)/100) (EC > t). FAO qiymatlari (`t`, `b`) v1.2 bilan solishtirish uchun JSON'da saqlanadi.

**Eslatma:** v1.3 da μ_EC ≥ 0.34, shuning uchun EC amalda veto bo'lmaydi, faqat ballni pasaytiradi. Mintaqa ma'lumotiga ko'ra 16 dS/m gacha ekinlar 34–100% hosil beradi.

**Issiqlik stressi (v1.4).** **Holat (v1.3.1): tajriba sifatida saqlanadi, asosiy modelda o'chirilgan** (`umumiy.issiqlik_yoqilgan = false`; kalit yo'q bo'lsa ham false). Sabab: ERA5-Land sug'oriladigan yerlarda Tmax ni oshiradi; hosil-harorat bog'liqligi manbasi yo'q. O'chirilganda omil hisoblanmaydi: μ_issiqlik None, `yoq_omillar` ham, `parametr_yoq` ham to'ldirilmaydi, ball v1.3 bilan bir xil. Yoqish uchun `issiqlik_yoqilgan` ni `true` qilish kifoya. Quyidagi tavsif omil yoqilgandagi hisobni bildiradi.

 Mavsumiy o'rtacha harorat (EcoCrop) O'zbekistonda ekinlarni ajratmaydi, shuning uchun ekinning muhim rivojlanish davrida Tmax zararli chegaradan oshgan kunlar ulushi alohida omil sifatida olinadi:
```
f = (muhim oylarda Tmax > T_krit bo'lgan kunlar soni) / (shu oylardagi kunlar soni)
μ_issiqlik = 1 − f
```
Qo'shimcha parametr yo'q, omil veto emas (μ < ε bo'lsa ε qo'llanadi). Kabisa yili hisobga olinadi (mavsum yili: oktyabr–dekabr oldingi kalendar yiliga tegishli; me'yorda oddiy yil). Oylik qatorlar `build_climatology.py` da `ISSIQ_CHEGARALAR = (29, 36, 37, 40)` bo'yicha qurilgan (Tmax chegaradan qat'iy katta). Biror oy yoki qator yo'q bo'lsa (eski fayl) omil hisobdan chiqadi.

| Ekin | T_krit, °C | Muhim oylar | Manba (T_krit; oylar) | Oylar holati |
|---|---|---|---|---|
| g'o'za | 37 | 7, 8 | AB15; MA23 | manba |
| kuzgi bug'doy | 40 | 5 | IS18; XA26 | manba |
| makkajo'xori (asosiy) | 36 | 6, 7 | AX20; SA23, AL23 | manba |
| makkajo'xori (takroriy) | 36 | 8 | AX20; OX26 | manba |
| sholi | 40 | 8 | AX20; TU21 | manba |
| kartoshka | 29 | 5 | OS10; AB23, YU22 | manba |
| beda | manbada chegara yo'q → `null`, omil chiqariladi (`parametr_yoq`) | — | — | — |

Manbalar: AB15 Abdullayev, Arg'inboyev, Abdullayev (2015), Agrometeorologiya, 143-bet; AX20 Atabayeva, Xudayqulov (2020), O'simlikshunoslik, 98, 115-betlar; OS10 Ostonaqulov va boshq. (2010), Sabzavotchilik, 183-bet; IS18 Ishonqulova (2018), Donni saqlash va dastlabki ishlash texnologiyasi, 36-bet; MA23 Mamatkulov va boshq. (2023), Biofizika va agrometeorologiya fanidan amaliy va laboratoriya mashg'ulotlari, 113-bet; XA26 Xayonboyev va boshq. (2026), Yumshoq bug'doy ko'rgazmali nav sinash ko'chatzori, 1-jadval, 29-bet; SA23 Sanayev, Usmonov (2023), makkajo'xori nav va duragaylari, 10-11-betlar; AL23 Aleksandrov (1923), Regulirovaniye stoka reki Syr-Daryi, 89-bet; OX26 Oxunov (2026), Takroriy makkajo'xori va kungaboqarning fenologik rivojlanishi, 1-jadval; TU21 Tursunov va boshq. (2021), rice sowing by the seedling method, 3-jadval, 5523-bet; AB23 Abduraximov, Maxmudova (2023), Kartoshka o'sishi, rivojlanishi va hosildorligiga haroratning ta'siri, 138-139-betlar; YU22 Yusupova va boshq. (2022), Oziq-ovqat uchun sifatli kartoshka yetishtirish texnologiyasi, 1-jadval, 16-bet.

## 2. Omillar
| Omil | Manba | Funksiya | Veto |
|---|---|---|---|
| pH | SoilGrids, 0–30 sm | trapetsiya | ha |
| gumus | SoilGrids SOC, 0–30 sm → gumus % = SOC·1.724/10 | Talipov (1994) koeffitsiyent jadvali, 0.4–1.0 | yo'q |
| tekstura | SoilGrids → USDA sinf → milliy sinf | Talipov (1994) bonitet bali/100 (qum, qumloq: manba yo'q → chiqariladi) | yo'q |
| EC | HWSD v2.0 | Duxovniy (2004) jadvali, bo'lakli chiziqli (v1.3; v1.2 gacha Maas–Hoffman) | ha (amalda yo'q, μ_EC ≥ 0.34) |
| mavsum harorati | ERA5-Land, ekin oylari (`oylar`; takroriy ekinda `oylar_takroriy`) | trapetsiya (EcoCrop) | ha |
| issiqlik stressi | ERA5-Land kunlik Tmax (oylik `h29/h36/h37/h40`), ekinning muhim oylari | 1 − f (quyida) | yo'q |
| sovuqsiz davr | ERA5-Land | o'suvchi (faqat sovuqqa sezgir ekinlarda) | yo'q |
| suv | ERA5-Land yog'in | trapetsiya, faqat lalmi yerda | yo'q |

GDD va eng issiq oy Tmax v1 ga kirmaydi: ularga manba yo'q va harorat omilini takrorlaydi.

## 3. Agregatsiya
```
K   = 0, agar veto omillaridan birida μ = 0;  aks holda K = 1
μ'ᵢ = max(μᵢ, ε)  veto bo'lmagan omillar uchun  (ε = 0.05, kalibrlashda tekshiriladi)
WGM = Π μ'ᵢ^wᵢ      (Σwᵢ = 1, faqat mavjud omillar bo'yicha qayta normallanadi)
S   = 100 · K · min(μ')^γ · WGM^(1−γ)
```
- γ ∈ [0, 1]: γ = 1 bo'lsa sof Libix, γ = 0 bo'lsa sof WGM.
- Minimal omilning samarali vazni γ + (1−γ)·w ga teng. Bu xato emas, γ shu orqali vaznni cheklovchi omil tomonga suradi.

**Teng ballar.** S farqi 0.5 dan kichik bo'lsa, ikkinchi bosqich ishlaydi. Unda D = o'rtacha |x − m| / (c − b) hisoblanadi, bu yerda m = (b + c)/2 va faqat trapetsiya omillari olinadi. D kichik bo'lsa ekin yuqori turadi.

**Ma'lumot yo'q bo'lsa.** Omil chiqariladi va natijada "omil yo'q: EC" kabi belgi beriladi.

## 4. Parametrlar
`data/ekin_parametrlari.json` (v1.3.1, 2026-12-02), har bir qiymatda manba bor.
- **Ekinlar (faqat dala ekinlari):** g'o'za, kuzgi bug'doy, makkajo'xori (+ takroriy makkajo'xori), sholi, kartoshka, beda. Olma modeldan chiqarildi (v1.1): u ko'p yillik daraxt, EC parametri yo'q, bir yillik o'rinbosar uchun validatsiya ma'lumoti yetarli emas.
- **pH qoidasi:** c = max(c_EcoCrop, c_FAO33, yaxshi hosil olingan mahalliy pH), d = max(d_EcoCrop, c + 0.5). a va b EcoCrop'dan olinadi.
- **Sholi:** pH faqat veto (a, d), suv bostirilgan tuproq pH i neytral tomonga siljiydi (Ponnamperuma 1972); mahalliy dalil K22, ST.
- **Gumus va tekstura:** Talipov va boshq. (1994). Shkala ekinga xos emas.
- **Kuzgi bug'doy:** harorat oktabr–noyabr va mart–iyun oylari bo'yicha olinadi (GAEZ, tinimdan oldin va keyin). Qishlash (kunlik Tmin < −18 °C) faqat ogohlantirish beradi.

## 5. Kalibrlash va validatsiya
- **Ma'lumot:** Remelgado va boshq. (2020), Farg'ona vodiysi, taxminan 310 nuqta. Ekinlar bo'yicha stratifikatsiya qilinadi.
- **Ajratish:** fazoviy bloklar (10 km), 50% kalibrlash va 50% test.
- **Kalibrlanadigan parametr:** γ (vaznlar teng, w_i = 1/|A|). Maqsad: kalibrlash qismida `nuqta_ichi` maksimumi; teng bo'lsa (farq < 0.005) `yaroqli_ulush` kattasi, u ham teng bo'lsa kichik γ.
- **Validatsiya natijasi uch qatlamdan iborat:**
  1. **yaroqlilik:** `yaroqli_ulush`, ya'ni kuzatilgan ekin uchun S ≥ 50 bo'lgan nuqtalar ulushi;
  2. **farqlash (asosiy):** `nuqta_ichi`, ya'ni nuqta ichidagi solishtirish (pastda);
  3. **qo'shimcha:** nuqtalar aro `auc_makro`, Top-1, Top-3.
  Nuqtalar aro AUC yer sifatiga bog'liq bo'lib chalg'itadi: gumus va tekstura ekinga xos emas, paxta va bug'doy esa ko'pincha sifati pastroq yerlarga ekiladi. Nuqta ichida bu ta'sir yo'qoladi.
- **Nuqta ichidagi metrika.** Har bir nuqta i uchun (faqat `takroriy = 0` qatorlari):
  ```
  o  = kuzatilgan ekin, S_o = uning balli (None bo'lsa nuqta chiqariladi)
  J  = shu nuqtadagi boshqa ekinlar, S_j ≠ None
  c_i = ( #{j: S_o − S_j ≥ 0.5} + 0.5 · #{j: |S_o − S_j| < 0.5} ) / |J|     (|J| = 0 bo'lsa nuqta chiqariladi)
  nuqta_ichi = c_i larning o'rtachasi
  ```
  Teng ball chegarasi 0.5 `tartiblash` dagi bilan bir xil (kodda `TENG_FARQ`). Qiymatlar: 0.5 = tasodif, 1.0 = kuzatilgan ekin har doim eng yuqori, 0.0 = har doim eng past. `nuqta_ichi_gozasiz` kuzatilgan ekini g'o'za bo'lgan nuqtalarsiz hisoblanadi. Kosinus bilan solishtirishda (umumiy to'plam) J faqat 4 ta umumiy ekindan olinadi.
- **Boshqa metrikalar:** Top-1, Top-3, har bir ekin uchun AUC.
- Bazaviy model `chastota`: ekinlar kalibrlash qismidagi uchrash ulushi bo'yicha tartiblanadi (S = 100·p(ekin), tuproq va iqlim ishlatilmaydi).
- **Solishtiriladigan modellar:** kosinus (portal), sof Libix, WGM, SAW, Storie, gibrid.
- **Sezgirlik tahlili:** vaznlar ±20%, γ, trapetsiya chekkalari ±10%.
- **Cheklovlar:** g'o'za davlat buyurtmasi bilan ekiladi; hosildorlik ma'lumoti yo'q, o'rniga tuman statistikasi ishlatiladi; kartoshka Nanay va G'ova misolida alohida tekshiriladi.
