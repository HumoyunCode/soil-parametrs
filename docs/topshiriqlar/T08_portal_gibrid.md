# T08: gibrid modelni portalga ulash

## Maqsad
Portalda foydalanuvchi ikki modeldan birini tanlay olsin:
- **kosinus** — eski model, hozirgidek ishlaydi;
- **gibrid** — yangi model (Veto + Libix + WGM, `docs/MODEL.md`).

T06 yakuniy natijasi (γ) ERA5 dan keyin chiqadi. Shuning uchun γ va ε hozircha JSON'da vaqtinchalik qiymat bilan turadi va keyin faqat shu raqamlar yangilanadi.

Bu topshiriqda quyidagilarga TEGILMAYDI: `ekin_tavsiya.py`, `gibrid_model.py`, `ekin_parametrlari.py` (faqat import), `scripts/ommaviy_hisob.py`, `scripts/kalibrlash.py`. Kosinus modelining javobi va xatti-harakati o'zgarmaydi, mavjud testlar o'zgartirilmasdan o'tishi kerak.

## 1. Parametrlar (`data/ekin_parametrlari.json`)
Ildizga quyidagi blok qo'shiladi (boshqa qiymatlarga tegilmaydi):
```json
"agregatsiya": {
  "gamma": 0.5,
  "eps": 0.05,
  "vaznlar": "teng",
  "holat": "vaqtinchalik: T06 ERA5 bilan qayta ishga tushirilgach yangilanadi"
}
```
`ekin_parametrlari._tekshir` ga tegilmaydi; blokni yangi modul o'qiydi va tekshiradi (gamma ∈ [0, 1], eps ∈ (0, 1)).

## 2. Yangi modul `gibrid_tavsiya.py` (loyiha ildizida)
```python
gibrid_tavsiya(layers, salinity, iqlim, yer_turi, lang="uz") -> dict
```
- `layers` — `profile["layers"]`, `salinity` — `profile.get("salinity")`, `iqlim` — `IqlimProfil` yoki None.
- Tuproq: `p = ekin_tavsiya.profil_tayyorla(layers, 0, 30)`; `soc = p.gumus * 10 / 1.724`.
- EC: `soil_service.ec_from_salinity(salinity)`; xato bo'lsa None.
- Har ekin uchun μ T05 dagidek hisoblanadi:
  ```python
  oylar = ekin_parametrlari.harorat_oylari(ekin, takroriy)
  t_mavsum = iqlim_model.mavsum_harorati(iqlim, oylar) if iqlim else None
  q = {"ph": p.ph, "soc_g_kg": soc, "milliy_sinf": p.milliy_sinf, "ec": ec,
       "t_mavsum": t_mavsum, "sovuqsiz_kun": iqlim.sovuqsiz_kun if iqlim else None}
  mu = ekin_parametrlari.ekin_mu(ekin, q)
  ```
  7 ekin (`takroriy=False`) va qo'shimcha "makkajo'xori (takroriy)" qatori (`takroriy=True`).
- Vaznlar: teng, mavjud omillar bo'yicha (wᵢ = 1/|A|).
- S: `gibrid_model.agregat(mu, w, gamma, ekin_parametrlari.VETO, eps)`.
- Tartib: `gibrid_model.tartiblash`, D = `gibrid_model.teng_ball_kaliti({"ph": p.ph, "harorat": t_mavsum}, chegaralar)`.
- **Lalmi yer:** v1 da suv omili yo'q. `yer_turi == "lalmi"` bo'lsa ekinlar hisoblanmaydi: `{"mavjud": False, "sabab": tr("gib_no_rainfed")}` qaytadi.

Har ekin uchun natija:
```
ekin, ekin_nom (lang bo'yicha), takroriy, S (1 xona), orin, holat, veto_sababi, min_omil,
yoq_omillar (ro'yxat), mu (omil -> qiymat, 3 xona yoki null), t_mavsum, D
```
`holat`: `S` None → `"hisoblanmadi"`; K = 0 → `"yaroqsiz"`; S ≥ 50 → `"yaroqli"`; aks holda `"cheklangan"`.

Qaytadigan dict: `{"mavjud": True, "gamma", "eps", "holat_parametr": <JSON dagi "holat">, "ekinlar": [...], "ogohlantirishlar": [...]}`. Ogohlantirishlarga tuproq profili ogohlantirishlari va iqlim ogohlantirishlari qo'shiladi. Tekstura sinfi 1–3 bo'lsa: "tekstura uchun manbada ball yo'q".

Kuzgi bug'doy qishlash ogohlantirishi (kunlik Tmin < −18 °C) bu topshiriqqa KIRMAYDI: portal faylida kunlik Tmin yo'q.

## 3. API (`main.py`)
`/api/recommend` ga parametr qo'shiladi:
```
model: str = Query("kosinus", pattern="^(kosinus|gibrid)$")
```
- `model=kosinus`: javob hozirgisi bilan aynan bir xil, faqat `"model": "kosinus"` maydoni qo'shiladi.
- `model=gibrid`: tuproq va iqlimni olish qismi (davr, xatolar, `iqlim_message`) o'zgarmaydi va qayta ishlatiladi. Keyin `ekin_tavsiya.tavsiya_ber` o'rniga `gibrid_tavsiya` chaqiriladi. Javob:
  ```
  status, lat, lon, yer_turi, davr, model: "gibrid", iqlim (hozirgidek), profile (res profil_dict o'rniga p.to_dict(lang)),
  salinity, gibrid: <gibrid_tavsiya natijasi>, warnings
  ```
  `crop_suitability` maydoni gibrid javobda bo'lmaydi.
- Kosinusdagi "hech bir ekin iqlim bilan baholanmadi → faqat tuproq" bloki gibridda yo'q: gibridda harorat omili yo'q ekinlar `yoq_omillar` da "harorat" bilan ko'rinadi.

## 4. Frontend (`static/index.html`, `static/js/app.js`, CSS)
- "Ob-havo" tugmalari yonida yangi qator: **Model:** `Kosinus` | `Gibrid (yangi)`. Uslub va xatti-harakat `davr-btn` bilan bir xil. Standart tanlov: kosinus.
- `currentModel` o'zgaruvchisi; `/api/recommend` so'roviga `&model=` qo'shiladi; model almashsa faqat tavsiya qayta so'raladi (`setLandType` dagidek).
- `model=gibrid` javobi uchun alohida `renderGibridCrops(gibrid)`:
  - har ekin: nomi, S (0–100) bar, holat belgisi (yaroqli / cheklangan / yaroqsiz / hisoblanmadi);
  - izoh qatori:
    - yaroqsiz: "Yaroqsiz: {veto_sababi} chegaradan tashqarida";
    - aks holda: "Cheklovchi omil: {min_omil} (μ = …)";
    - `yoq_omillar` bo'lsa: "Ma'lumot yo'q: EC, harorat";
  - ro'yxat ustida banner: "Gibrid model: γ = {gamma}, vaqtinchalik, kalibrlanmagan" (`holat_parametr` bo'sh bo'lmasa ko'rsatiladi);
  - `gibrid.mavjud == false` bo'lsa ro'yxat o'rniga `sabab` matni.
- Omil nomlari foydalanuvchiga tushunarli matn bilan: pH, gumus, tekstura, sho'rlanish (EC), mavsum harorati, sovuqsiz davr.
- Gibrid faqat 0–30 sm uchun ko'rsatiladi (kosinusdagi `climateActiveFor` mantiqi kabi); boshqa qatlam tanlansa: "Gibrid model faqat 0–30 sm qatlam uchun".
- Barcha yangi matnlar mavjud i18n tizimiga uz va en kalitlari bilan qo'shiladi (server matnlari `i18n_server.py`, frontend matnlari app.js dagi tarjimalar).
- Matnlar `textContent` yoki `escapeHtml` orqali qo'yiladi.

## 5. Testlar
**Python (`tests/test_gibrid_tavsiya.py`, API uchun mavjud API test faylidagi uslubda):**

| № | Holat | Kirish | Kutilgan natija |
|---|---|---|---|
| 1 | oddiy | pH 7.8, soc 8.0, gil 25/qum 30/chang 45, EC 1.0, hamma oylar 24 °C | 8 qator (7 + takroriy makkajo'xori); g'o'za `holat` = "yaroqli" |
| 2 | T05 bilan moslik | 1-holat kirishi | har ekin μ lari `ommaviy_hisob.nuqta_hisobla` (soxta tuproq va iqlim bilan) natijasidagi μ larga teng |
| 3 | agregat bilan moslik | 1-holat | har S = `gibrid_model.agregat(..., gamma=0.5, eps=0.05)["S"]` (1e-9) |
| 4 | veto | pH 9.5 | `holat` "yaroqsiz", `veto_sababi` "ph", S 0 |
| 5 | iqlim yo'q | `iqlim=None` | `yoq_omillar` da "harorat"; xato yo'q |
| 6 | EC yo'q | `salinity` = `{"available": false}` | `yoq_omillar` da "ec" |
| 7 | lalmi | `yer_turi="lalmi"` | `mavjud` False, `sabab` bo'sh emas |
| 8 | JSON gamma noto'g'ri | gamma 1.5 | `ValueError` |
| 9 | API kosinus | `model` berilmagan | javob `model` maydonidan tashqari T08 dan oldingisi bilan bir xil |
| 10 | API gibrid | `model=gibrid` | `gibrid.ekinlar` bor, `crop_suitability` yo'q |
| 11 | API noto'g'ri model | `model=abc` | 422 |
| 12 | en tili | `lang=en`, `model=gibrid` | `ekin_nom` va ogohlantirishlar inglizcha |

**JS:** mavjud JS test tizimida `renderGibridCrops` uchun: (a) yaroqsiz ekin izohida veto sababi bor; (b) `yoq_omillar` matni chiqadi; (c) `mavjud: false` da sabab ko'rsatiladi; (d) HTML maxsus belgilar escape qilinadi.

## 6. Qo'lda tekshirish (hisobotga)
`uvicorn main:app` → Farg'ona vodiysidagi bitta nuqta (masalan 40.59, 72.33):
- kosinus va gibrid natijalarining skrinshoti;
- `/api/recommend?...&model=gibrid` javobidan `gibrid` qismining JSON matni.

## Qabul mezoni
- `python -m pytest -q` va JS testlar: hammasi o'tadi, mavjud testlar o'zgartirilmagan.
- `docs/YOL_XARITASI.md` da T08: "bajarildi; γ vaqtinchalik (0.5), T06 dan keyin JSON da yangilanadi".
- Commit: `T08: gibrid modelni portalga ulash`.
