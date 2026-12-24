# Yo'l xaritasi: gibrid model va validatsiya

Holatni dasturchi va Claude yangilaydi. Maqola raqamlari faqat T06 dan keyin olinadi.

| № | Topshiriq | Kim | Bog'liq | Holat | Sana |
|---|---|---|---|---|---|
| T00 | Boshlang'ich holat: testlarni ishga tushirish, o'chirilgan fayllar sabab bo'lgan xatolarni yozib qo'yish | dasturchi | — | bajarildi: pytest 422 passed, 0 failed; JS 74/74 o'tdi; o'chirilgan fayllarga havola yo'q | 2026-11-25 |
| T01 | `gibrid_model.py`: a'zolik, veto, agregatsiya, teng ballar (sof funksiyalar, testlar bilan) | dasturchi | T00 | bajarildi (tuzatildi: tartiblash guruh boshiga nisbatan, yo'q omil): yangi 31 test, jami 453 passed | 2026-11-25 |
| T02 | `data/ekin_parametrlari.json` (Claude, tayyor) + `ekin_parametrlari.py` yuklovchi va a'zolik funksiyalari | dasturchi | T01 | bajarildi: yangi 25 test, jami 478 passed | 2026-11-25 |
| T03 | Validatsiya nuqtalari: Farg'ona, 285 nuqta (g'o'za 80, bug'doy 70, makkajo'xori 40, sholi 40, bog' 40, beda 15), 64 ta 10 km blok, `validatsiya/nuqtalar_fargona.csv`, skript `validatsiya/tanlash.py` (seed 42) | Claude | — | bajarildi. Bog' turi aniq emas (olma proksi sifatida); sabzavot (25) olinmadi, chunki modelda ekin turi yo'q | 2026-11-25 |
| T04 | ERA5-Land fayllari: 2010, 2011, 2014–2018 yillar (mavsum yili oktyabr–sentyabr) | Humoyun (CDS da ishga tushiradi) | — | qisman bajarildi: recent_2011, 2015, 2016, 2017, 2018 bor; 2010 (10–12) va 2014 (10–12) 2026-12-21 da yuklanmoqda | 2026-12-21 |
| T05 | Ommaviy rejim `scripts/ommaviy_hisob.py`: CSV → tuproq + EC + iqlim (kuzatilgan yil) → `kirish.csv`, `mu.csv`, `portal.csv` | dasturchi | T01, T02 (T04 bo'lmasa iqlimsiz ishlaydi) | bajarildi: yangi 12 test, jami 490 passed; `--limit 5` haqiqiy ishga tushirildi (5/5 ok, iqlim fayllari yo'q, T04 kutilmoqda) | 2026-11-25 |
| T06 | Kalibrlash (γ, w) va metrikalar: Top-1, Top-3, AUC; modellarni solishtirish | Claude | T03, T05 | kod tayyor, ERA5 dan keyin qayta ishga tushiriladi; yangi 17 test, jami 479 passed; qo'shimcha: umumiy to'plamda (4 ekin) solishtirish, `modellar_umumiy.csv`; `--bootstrap 200` bilan tuproq va EC bo'yicha ishga tushirildi (γ = 0.2, iqlim_bor_soni = 0) | 2026-11-26 |
| T07 | Sezgirlik tahlili | Claude | T06 | kutilmoqda | |
| T08 | Portalga ulash: `/api/recommend?model=gibrid|kosinus`, frontendda model tanlovi | dasturchi | T06 | bajarildi; γ vaqtinchalik (0.5), T06 dan keyin JSON da yangilanadi. Yangi: 24 Python + 9 JS test; `gibrid_tavsiya.py` | 2026-11-30 (tuzatish: yo'q omil va parametr yo'qligi ajratildi; 507 pytest, 84 JS test) |
| T09 | Tozalash: `scripts/maqola_hisob.py` va `tests/test_maqola_hisob.py` ni o'chirish, `README.md` ni yangilash | dasturchi | T05 | bajarildi: testlar 492 -> 462 (−27 test_maqola_hisob, −3 test_ekin_talablari); 6 ta maqola fayli `D:\PhD-ishi\yozilgan-maqolalar\kosinus-jamris\` ga ko'chirildi | 2026-11-25 |
| T10 | Olmani chiqarish (`ekin_parametrlari.json` v1.1, 6 ta dala ekini) va nuqta ichidagi metrika (`nuqta_ichi`, γ shu bo'yicha tanlanadi) | dasturchi | T06, T08 | bajarildi: pytest 520 passed (+11 T10 testi, qolganlari JSON dagi ekinlar soniga moslandi), JS 84/84 va 22/22 | 2026-12-01 |
| T11 | Bazaviy model `chastota` (`kalibrlash.py`): S = 100·p(ekin), p = kalib qismidagi uchrash ulushi; farqlar: gibrid−chastota, kosinus−chastota | dasturchi | T10 | bajarildi: pytest 524 passed (+4 T11 testi) | 2026-12-01 |
| T12 | Sholida pH faqat veto (`ekin_parametrlari.json` v1.2, `faqat_veto`); v1.1 natijalari `t06_2016_v11` va `mu_v11.csv` da saqlandi | dasturchi | T11 | bajarildi: pytest 530 passed (+6 T12 testi, test_kalibrlash versiya tekshiruvi v1.2 ga moslandi), JS 84/84 | 2026-12-02 |
| T13 | EC omili Duxovniy (2004) 9.26-jadvali bo'yicha (`ekin_parametrlari.json` v1.3, `ec_usul`); `ec_jadvaldan_tashqari` ogohlantirishi (EC > 16); v1.2 natijalari `mu_v12.csv`, `t06_2016_v12` | dasturchi | T12 | bajarildi: pytest 551 passed (+21 T13 testi, +1 T12 portal testi), JS 84/84 | 2026-12-02 |
| T14 | Issiqlik stressi omili (`ekin_parametrlari.json` v1.4): `build_climatology.py` da `h29/h36/h37/h40`, `iqlim_model.issiqlik_ulushi`, `mu_issiqlik`/`f_issiqlik`; `kalibrlash.py`: `--yil` ko'p qiymat, `--mu` | dasturchi | T13 | bajarildi: pytest 581 passed (+31 T14 testi, 4 eski test issiqlik omiliga moslandi), JS 84/84 va 22/22 | 2026-12-02 |
| T15 | `kalibrlash.py`: issiqlik omili faqat `issiqlik_yoqilgan` yoki `--issiqlik` bilan (`faol_omillar`), ogohlantirishlar (eski mu fayli, versiya), meta `issiqlik_hisobda`; `_tekshir`: `issiqlik_yoqilgan: null` xato; v1.3.1 qayta hisob `t06_v131_3yil`, eski v1.4 natijasi `*_v14.*` | dasturchi | T14 | bajarildi: pytest 598 passed (+7 T15 testi), JS 84/84 va 22/22; v1.3.1 = v1.3 (farq 0) | 2026-12-02 |
| T16 | Hududlar kontrasti: `tanlash.py` (`--hudud/--yil/--prefiks/--kenglik`, regressiya bayt-bayt), `nuqtalar_xorazm.csv` (2015), `nuqtalar_samarqand.csv` (2016), `scripts/hudud_solishtirish.py` (5 jadval); kalibrlash o'zgarmadi (kuzatilmagan ekin allaqachon metrikadan chiqadi, test bilan yopildi) | dasturchi | T15 | bajarildi: pytest 605 passed (+7 T16 testi), JS 84/84 va 22/22; `pyshp`, `shapely` requirements-dev.txt ga | 2026-12-02 |
| T17 | ERA5-Land ehtiyoj tahlili: `MODEL.md` va `gibrid_model.py` qaysi ob-havo omillarini (oylik o'rtacha, Tmax, issiq kunlar h29–h40, yog'in, ET0) ishlatishini aniqlash. Shunga qarab iqlim normasi uchun yillar oralig'ini va yetishmayotgan CDS so'rovlari ro'yxatini tuzish | — | — | bajarildi: validatsiya kuzatilgan mavsum fayllarini ishlatadi (ommaviy_hisob.py, get_agro_year); 1991–2020 me'yori maqolaga kerak emas | 2026-12-21 |
| T18 | Muammo tahlili: gibrid model ekinlarni ajratmaydi. Barcha hududlarda nuqta_ichi ≈ 0.5, chastota 0.62–0.73 (natija_hududlar/metrikalar.csv); sababi: tekstura va gumus ekinga xos emas | — | — | bajarildi: Farg'ona 85% va Samarqand 78% nuqtada ekinlar ballari farqi < 2 (model ekinlarni ajratmaydi); sababi: tekstura va gumus hamma ekinga bir xil μ beradi; Xorazmda ekinlar tartibi 100% bir xil (EC belgilaydi). GAEZ v5 tuproq talablari jadvali ochiq emas, xat yuborilmaydi | 2026-12-21 |
| T19 | Ekinga xos tuproq parametrlari (tekstura, gumus/OC, pH, ECe, ESP) ochiq manbalardan yig'ilgan jadval asosida (Sys 1993, FAO 29 va boshqalar; har qiymat manbasi va beti bilan; 6 ekin; g'o'za, sholi, kartoshka, beda tekstura sinflari bo'sh, bo'sh qiymat to'ldirilmaydi, eski qiymat qoladi). MODEL.md o'zgarmaydi: avval "agar shunday bo'lsa" sinovi | — | T18 | sinov bajarildi, MODEL.md o'zgarmagan, Humoyun qarori kutilmoqda: `scripts/t19_sinov.py`, `validatsiya/t19_sinov/talablar.json` (manba va bet bilan); nuqta_ichi eski 0.47–0.54 → 0.64–0.72 (chastota 0.62–0.73, farq 0 ni qamraydi); yaxshilanish asosan sholi/kartoshka/bedani pasaytirishdan, OC qatori tanloviga sezgir; hisobot `docs/T19_T20_natija.md`; pytest 616 passed (+11 T19/T20 testi), JS 84/84 | 2026-12-21 |
| T20 | GAEZ v5 moslik qatlami (~1 km, irrigated high input) bilan validatsiya nuqtalarida solishtirish | — | T19 | sinov bajarildi (`scripts/t20_gaez.py`, GAEZ v5 SXX30AS va YCX30AS, HILM): Farg'onada SI g'o'za/bug'doy/makkajo'xori/beda uchun 93–97% nuqtada bir xil; A va GAEZ SI nuqta_ichi farqi 0 ni qamraydi (Samarqand chegarada); eski model GAEZ SI dan 3 hududda past; GAEZ ham chastotadan yuqori emas; qatlam ta'rifi hujjatdan tasdiqlanmagan | 2026-12-22 |
| T21 | Laboratoriya ma'lumotlarini qo'lda va Excel shablon orqali kiritish (usul farqlari: pH suv/KCl, EC 1:5/ECe, Tyurin gumusi, Kachinskiy teksturasi; o'tkazish formulalari manbali) | Claude Code | T19 | asosiy qismi tugadi: `/dala` sahifasi, pH, EC (ECe, 1:1, 1:5) va ESP, Excel shabloni (`laboratoriya.py`); qolgani: pH KCl, Tyurin gumusi, Kachinskiy teksturasi; EC 1:1 va 1:5 ECe ga oraliq bilan o'giriladi (bitta son emas); jami 712 Python + 87 va 7 JS test | 2026-12-23 |
| T22 | Xaritada dala chegarasini chizish: maydon bo'yicha tuproq/EC hisobi, ekin bo'yicha mos maydon ulushi | Claude Code | T19 | qisman: chizish, surish va gektar tayyor (`static/js/dala.js`), hisob dala markazi bo'yicha; maydon bo'yicha o'rtacha va mos maydon ulushi qoldi | 2026-12-23 |
| T23 | Tuproq datchiklari bo'limi (datchik modeli va formati Humoyundan) | — | T21 | keyinga qoldirildi: Humoyun datchiklarni o'rganyapti; faqat tuproqni o'lchaydi, tayyor bo'lguncha saytda ko'rsatilmaydi | 2026-12-23 |
| T24 | 8 yangi ekin (kungaboqar, soya, mosh, sabzi, piyoz, pomidor, arpa, oq jo'xori) uchun manbali jadval: `scripts/t24_yangi_ekinlar.py`, `data/yangi_ekinlar_t24.json`, hisobot `docs/T24_yangi_ekinlar.md` | Claude Code | T19 | tugadi, Humoyun tasdiqladi (2026-12-22); ekish oylari 7 ekinda bor (`data/mahalliy_talablar.json`), kungaboqarda yo'q (`null`); 13 test | 2026-12-22 |
| T25 | `MODEL.md` v2: γ = 1 (oldindan belgilangan), ekinga xos μ, GAEZ ballari 90/70/50, ECe FAO Maas–Hoffman, 14 ekin | Claude Code | T24 tasdig'i | tugadi (v2.1, agronomik tuzatishlar bilan), Humoyun tasdiqladi (2026-12-22); v1 matni `docs/MODEL_v1.md` da | 2026-12-22 |
| T26 | v2 kodi va testlari (`gibrid_v2.py`, `gibrid_v2_tavsiya.py`, `data/ekin_parametrlari_v2.json`, `model=gibrid_v2`, portalda "Gibrid v2"); γ = 0, 0.5, kosinus, Khiddir, Storie taqqoslash uchun qoladi | Claude Code | T25 | tugadi; 669 Python + 87 JS test | 2026-12-22 |
| T27 | Validatsiya: hali ko'rilmagan Remelgado nuqtalari va GAEZ v5 (14 ekin) | Claude Code | T26 | hisoblandi: 5 mezondan 3 tasi o'tdi (`docs/T27_natija.md`); sezgirlik tahlilining bir qismi qoldi | 2026-12-22 |
| T28 | Agronomlarning ko'r-ko'rona bahosi (5+ agronom, 30–40 nuqta) | Humoyun (agronomlar) | T26 | keyinga qoldirildi: hozircha agronom yo'q | 2026-12-22 |
| T29 | Kartoshka: Nanay va G'ova nuqtalari | — | T26 | rejada | 2026-12-22 |
| T30 | Maqola: JAMRIS ning 4 rad sababi bo'yicha | — | T27–T29 | rejada | 2026-12-22 |
| T31 | Nashr etilgan dala tajribalari bilan tekshirish (o'lchangan ECe va hosil) | Claude Code | T26 | hisoblandi: dalil yetarli emas, 8 o'rniga 5 mustaqil tajriba, E1 = 0.601 (0.348–0.848) (`docs/T31_natija.md`); 693 Python + 87 JS test o'tdi. To'ldirish: yana 5 maqola o'qildi, asosiy guruh 5 taligicha qoldi, 1 tasi shartli (BG1), qolganida EC yo'q; 695 Python + 87 JS test o'tdi | 2026-12-22 |
| T32 | Yangi sayt ko'rinishi, TypeScript (`docs/topshiriqlar/T32_yangi_sayt.md`) | Claude Code | T21 | 1-bosqich tugadi: `/dala` yangi ko'rinishda (ochiq xaritalar va laboratoriya, Oddiy va Ilmiy), manba `frontend/src`; xarita: asosiy Mapbox, zaxira Esri; 714 Python + 87 portal JS + 17 sahifa JS test o'tdi. nomi "Mos ekin". 2-bosqich: `/` endi "Mos ekin", eski portal `/portal` da, Vercel'ga joylandi (https://mosekin.vercel.app); 715 Python + 126 JS test o'tdi. Qolgani: ingliz tili, domen | 2026-12-24 |
| T33 | Suv va tog'ni aniqlash, laboratoriyaga natriy, gumus va mexanik tarkib (`docs/topshiriqlar/T33_yer_va_xossalar.md`) | Claude Code | T32 | tugadi; ball formulasi o'zgarmadi; 726 Python + 128 JS test o'tdi. Qolgani: azot, fosfor, kaliy (manbali chegara kerak) | 2026-12-24 |
| T34 | Laboratoriya modeli v3: karbonat va gips ballga, gumus alohida unumdorlik balliga (`docs/topshiriqlar/T34_lab_model_v3.md`) | Claude Code | T33 | tugadi; v2 o'zgarmadi; 732 Python + 129 JS test o'tdi. Qolgani: N, P, K jadvali, mustaqil tekshiruv | 2026-12-24 |

## T04 uchun buyruqlar (Humoyun ishga tushiradi, bittadan)
```
python scripts/build_climatology.py --target recent --year 2010 --from 2010-10 --through 2010-12 --workers 1
python scripts/build_climatology.py --target recent --year 2011 --chunk year --workers 1
python scripts/build_climatology.py --target recent --year 2014 --from 2014-10 --through 2014-12 --workers 1
python scripts/build_climatology.py --target recent --year 2015 --chunk year --workers 1
python scripts/build_climatology.py --target recent --year 2016 --chunk year --workers 1
python scripts/build_climatology.py --target recent --year 2017 --chunk year --workers 1
python scripts/build_climatology.py --target recent --year 2018 --through 2018-09 --chunk year --workers 1
```
Farg'ona poligonlari yillar bo'yicha: 2011 yil 213 ta, 2015 yil 311 ta, 2016 yil 1250 ta, 2017 yil 340 ta, 2018 yil 305 ta.

## Umumiy qabul mezoni
- `python -m pytest -q 2>&1 | tail -5`: hamma testlar o'tadi.
- Har topshiriq oxirida shu jadval yangilanadi.

## Qarorlar

### 2026-12-21: Ob-havo manbasi
- Qaror: ob-havo manbasi Copernicus ERA5-Land bo'lib qoladi. AgERA5, WorldClim, CHELSA, TerraClimate yoki NASA POWER ga o'tilmaydi.
- Sabab: ERA5-Land ishonchli va pipeline tayyor. Boshqa manbaga o'tish yangi kod, qayta hisob va metodikani qayta yozishni talab qiladi. AgERA5 ham CDS navbatiga bog'liq, vaqt tejalmaydi. WorldClim/CHELSA da aniq yillar yo'q.
- Vaqtni tejash usuli: faqat model ishlatadigan o'zgaruvchilar, yillar va hudud yuklanadi. Model oylik o'rtacha bilan ishlasa, kunlik o'rniga oylik ERA5-Land olinadi.
- Hozirgi holat (2026-12-21 dagi disk tekshiruvi):
  - `climate_data/recent_*.json.gz`: 2011, 2015, 2016, 2017, 2018 (01–09), 2025 (10–12), 2026 (01–09).
  - `climate_raw/daily`: 1991–1993 (qisman), 2010 (10–11), 2011, 2015–2017, 2018 (01–09), 2025–2026.
  - Maqola (Remelgado yillari 2011, 2015–2018) uchun faqat 2010 va 2014 oktabr–dekabr yetishmaydi. 2012–2014, 2019–2024 yillar maqolaga kerak emas (faqat portal me'yori uchun, keyinga qoldirildi).
- Fazali veto piloti (`Pilot_skript/`) to'xtatildi: asosiy maqsad tuproq + iqlim bo'yicha ekinga moslikdan chetda. Natijalari dastlabki, maqolaga kiritilmaydi.

### 2026-12-21: Ish tartibi
- Tartib: model (T18–T19) → GAEZ bilan solishtirish (T20) → laboratoriya (T21) → dala chizish (T22) → datchiklar (T23).
- Model bitta, uchta kirish rejimi (ochiq manba, datchik, laboratoriya) bir xil hisobni ishlatadi; natijada har omil manbasi va aniqligi ko'rsatiladi.
- Ilmiy yangilik GAEZ ga nisbatan: dala darajasi, kuzatilgan mavsum ob-havosi, mahalliy parametrlar, uchta kirish rejimi, foydalanuvchi chizgan dala.

### 2026-12-22: Model v2 yo'nalishi (Humoyun tasdiqladi)
- Formula o'zgarmaydi: S = 100·K·min(μ)^γ·WGM^(1−γ). γ = 1 oldindan belgilanadi, kalibrlanmaydi; γ = 0 va 0.5 taqqoslash uchun ko'rsatiladi.
- Sabab: kalibrlash 4 guruhdan 3 tasida γ = 0 ni tanlagan, bunda model sho'rlanishni deyarli sezmaydi (EC = 16 da g'o'za 86, bug'doy 79).
- 8 yangi ekin qo'shiladi (T24). Model tavsiya beradi, ekilgan ekinni yoki hosilni bashorat qilmaydi.
- T24 jadvali tasdiqlandi. Asosiy muddat: arpa kuzgi; sabzi, piyoz, pomidor bahorgi. Kungaboqarning ekish oyi topilguncha `null`.
- Agronomik tuzatishlar tasdiqlandi (v2.1): organik uglerod balldan "yaxshilash mumkin" qismiga o'tdi; tekstura, suv va sho'r yuvish ogohlantirish bo'ldi; kuzgi arpa oylari bug'doynikidek (ekspert qarori).
- `MODEL.md` v2 yozildi (T25). Kod T26 da yozildi; portalda standart model hali kosinus.
