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

EC uchun Maas–Hoffman formulasi ishlatiladi (FAO 56, 23-jadval):
```
μ_EC = 1,                         EC ≤ t
μ_EC = max(0, 1 − b·(EC−t)/100),  EC > t
```

## 2. Omillar
| Omil | Manba | Funksiya | Veto |
|---|---|---|---|
| pH | SoilGrids, 0–30 sm | trapetsiya | ha |
| gumus | SoilGrids SOC, 0–30 sm → gumus % = SOC·1.724/10 | Talipov (1994) koeffitsiyent jadvali, 0.4–1.0 | yo'q |
| tekstura | SoilGrids → USDA sinf → milliy sinf | Talipov (1994) bonitet bali/100 (qum, qumloq: manba yo'q → chiqariladi) | yo'q |
| EC | HWSD v2.0 | Maas–Hoffman | ha |
| mavsum harorati | ERA5-Land, ekin oylari (`oylar`; takroriy ekinda `oylar_takroriy`) | trapetsiya (EcoCrop) | ha |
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
`data/ekin_parametrlari.json` (v1, 2026-11-25), har bir qiymatda manba bor.
- **pH qoidasi:** c = max(c_EcoCrop, c_FAO33, yaxshi hosil olingan mahalliy pH), d = max(d_EcoCrop, c + 0.5). a va b EcoCrop'dan olinadi.
- **Gumus va tekstura:** Talipov va boshq. (1994). Shkala ekinga xos emas.
- **Kuzgi bug'doy:** harorat oktabr–noyabr va mart–iyun oylari bo'yicha olinadi (GAEZ, tinimdan oldin va keyin). Qishlash (kunlik Tmin < −18 °C) faqat ogohlantirish beradi.
- **Olma:** EC qiymati yo'q, harorat oylari va d = 8.5 farazi; bular kalibrlashda tekshiriladi.

## 5. Kalibrlash va validatsiya
- **Ma'lumot:** Remelgado va boshq. (2020), Farg'ona vodiysi, taxminan 310 nuqta. Ekinlar bo'yicha stratifikatsiya qilinadi.
- **Ajratish:** fazoviy bloklar (10 km), 50% kalibrlash va 50% test.
- **Kalibrlanadigan parametrlar:** γ va wᵢ. Vaznlar AHP qiymatidan ±30% doirasida o'zgaradi. Maqsad: kalibrlash qismida Top-3 aniqligi.
- **Metrikalar:** Top-1, Top-3, har bir ekin uchun AUC.
- **Solishtiriladigan modellar:** kosinus (portal), sof Libix, WGM, SAW, Storie, gibrid.
- **Sezgirlik tahlili:** vaznlar ±20%, γ, trapetsiya chekkalari ±10%.
- **Cheklovlar:** g'o'za davlat buyurtmasi bilan ekiladi; hosildorlik ma'lumoti yo'q, o'rniga tuman statistikasi ishlatiladi; kartoshka Nanay va G'ova misolida alohida tekshiriladi.
