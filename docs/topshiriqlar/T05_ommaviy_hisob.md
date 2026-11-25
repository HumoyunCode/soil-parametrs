# T05: ommaviy hisob skripti (`scripts/ommaviy_hisob.py`)

## Maqsad
CSV'dagi har bir nuqta uchun tuproq, EC va kuzatilgan yil iqlimini olish. Keyin shu nuqtada:
- 7 ekin uchun yangi model omillarining μ qiymatlarini;
- eski portal modeli (kosinus) ballarini

hisoblab, natijani CSV fayllarga yozish. Kalibrlash va metrikalarni (T06) Claude shu fayllardan hisoblaydi, shuning uchun skript yakuniy S ni HISOBLAMAYDI, faqat μ qiymatlari va kirish ma'lumotlarini yozadi.

Bu topshiriqda quyidagilarga TEGILMAYDI: `ekin_tavsiya.py`, `main.py`, `iqlim_model.py`, `weather_service.py`, `soil_service.py`, `gibrid_model.py`, `ekin_parametrlari.py`, JSON fayl. Ular faqat import qilinadi.

## Yaratiladigan fayllar
- `scripts/ommaviy_hisob.py`
- `tests/test_ommaviy_hisob.py`

## Ishga tushirish
```
python scripts/ommaviy_hisob.py --kirish validatsiya/nuqtalar_fargona.csv --chiqish validatsiya/natija [--limit N] [--qayta]
```
- `--limit N`: faqat dastlabki N nuqta.
- `--qayta`: keshni e'tiborsiz qoldirib, qaytadan hisoblash.

## Kirish CSV
Ustunlar: `id, lon, lat, ekin, ekinlar, label_1, label_2, yil, sana, maydon_ga, blok, qism, fid` (T03 fayli). Kerakli ustunlar: `id, lat, lon, yil, label_1`.

## Bitta nuqta uchun hisob (`nuqta_hisobla`)
Funksiyalar maqola_hisob.py dagidek argument sifatida uzatiladi (testlarda soxta funksiyalar berish uchun):
```python
nuqta_hisobla(nuqta: dict,
              tuproq_olish=tuproq_standart,   # (lat, lon) -> profile; soil_service.get_cached_soil_profile
              iqlim_olish=iqlim_standart)     # (lat, lon, yil) -> IqlimProfil
```

**1. Tuproq.**
```python
profile = tuproq_olish(lat, lon)
p = ekin_tavsiya.profil_tayyorla(profile["layers"], 0, 30)
```
- `NoSoilDataError`, `SoilGridsUnavailable`, `ValueError` yoki boshqa istisno bo'lsa: `holat = "ma'lumot yo'q (<sabab>)"`, μ qatorlari yozilmaydi va skript keyingi nuqtaga o'tadi.
- Qiymatlar: `ph = p.ph`, `gumus = p.gumus`, `soc_g_kg = p.gumus * 10 / 1.724`, `milliy_sinf = p.milliy_sinf`, `usda = p.usda`, `gil/qum/chang`.
- `ec = soil_service.ec_from_salinity(profile.get("salinity"))`, `esp = soil_service.esp_from_salinity(...)`. Xato yoki None bo'lsa None.

**2. Iqlim.**
```python
agro = weather_service.get_agro_year(weather_service._cell(lat, lon), today=date(yil, 6, 1))
profil = iqlim_model.profil_kuzatuv(agro, "sugoriladigan")
```
- Bu yerdagi `yil` CSV'dagi `yil` ustunidan olinadi. Mavsum yili (yil−1)-oktyabrdan yil-sentyabrgacha.
- `WeatherUnavailable` yoki `IqlimYetarliEmas` bo'lsa: `iqlim_holat = "<sabab>"`, `profil = None`. Tuproq omillari baribir hisoblanadi.

**3. Yangi model μ qiymatlari.** `ekin_parametrlari.yukla()["ekinlar"]` dagi 7 ekinning har biri uchun:
```python
oylar = ekin_parametrlari.harorat_oylari(ekin, takroriy=False)
t_mavsum = iqlim_model.mavsum_harorati(profil, oylar) if profil else None
q = {"ph", "soc_g_kg", "milliy_sinf", "ec", "t_mavsum": t_mavsum,
     "sovuqsiz_kun": profil.sovuqsiz_kun if profil else None}
mu = ekin_parametrlari.ekin_mu(ekin, q)
```
`label_1` qiymati `wheat-maize` yoki `potato-maize` bo'lsa, makkajo'xori uchun qo'shimcha qator yoziladi: `takroriy=True`, oylar `harorat_oylari("makkajo'xori", True)` dan olinadi.

**4. Portal modeli (taqqoslash uchun).**
```python
res = ekin_tavsiya.tavsiya_ber(profile["layers"], iqlim=profil_portal, ec=ec, esp=esp)
```
- `profil_portal` 2-qadamdagi `profil` bilan bir xil.
- Har bir `res["natijalar_list"]` elementidan quyidagilar yoziladi: ekin nomi, `S_final`, o'rni (1, 2, ...), `iqlim_ishlatildi`.
- `tavsiya_ber` xato bersa: portal qatorlari yozilmaydi va `portal_holat` ga sabab yoziladi.

**Kesh.** Har bir nuqta natijasi `<chiqish>/kesh/<id>.json` ga yoziladi. Qayta ishga tushirilganda (agar `--qayta` berilmagan bo'lsa) keshdan o'qiladi va tuproq so'ralmaydi. `holat` "ma'lumot yo'q" bo'lgan nuqtalar keshlanmaydi, keyingi safar qayta urinadi.

## Chiqish fayllari (`<chiqish>/`)
1. **`kirish.csv`** — har nuqta uchun bitta qator:
   `id, lat, lon, yil, label_1, qism, blok, holat, ph, gumus, soc_g_kg, milliy_sinf, usda, gil, qum, chang, ec, esp, tuproq_manba, iqlim_holat, sovuqsiz_kun, t01..t12, ogohlantirishlar`
   - `t01..t12`: `profil.oy_t` qiymatlari.
   - `ogohlantirishlar`: `;` bilan ajratilgan.
2. **`mu.csv`** — har nuqta × ekin × takroriy uchun bitta qator:
   `id, ekin, takroriy, t_mavsum, mu_ph, mu_gumus, mu_tekstura, mu_ec, mu_harorat, mu_sovuqsiz`
3. **`portal.csv`**:
   `id, ekin, S_final, orin, iqlim_ishlatildi`
4. **`meta.json`** — quyidagi maydonlar:
   - `sana`;
   - `git_commit` (`git rev-parse --short HEAD`, bo'lmasa null);
   - `nuqtalar_soni`, `ok_soni`;
   - `holatlar` (sabab bo'yicha sanoq);
   - `iqlim_bor_soni`;
   - `parametrlar_versiya` (JSON dagi "versiya");
   - `soil_backend`.

**Format qoidalari:**
- None qiymat CSV'da bo'sh katak bo'ladi, `"None"` matni yozilmaydi.
- Sonlar 4 xonagacha yaxlitlanadi.
- Kodlash UTF-8.

## Testlar (`tests/test_ommaviy_hisob.py`)
Haqiqiy tarmoq va iqlim fayllari ishlatilmaydi. `tuproq_olish` va `iqlim_olish` soxta funksiyalar bilan almashtiriladi. Soxta tuproq: 0-5, 5-15, 15-30 sm qatlamlari, pH 7.8, soc 8.0, clay 25, sand 30, silt 45.

| № | Holat | Kutilgan natija |
|---|---|---|
| 1 | oddiy nuqta, iqlim bor | `mu.csv` da 7 qator; g'o'za uchun mu_ph 1.0, mu_gumus 1.0 (gumus 1.379 %), `mu_tekstura` = `ekin_parametrlari.mu_tekstura(<milliy sinf>)` |
| 2 | soxta iqlim: hamma oylar 24 °C | g'o'za t_mavsum 24.0 va mu_harorat 1.0; kuzgi bug'doy t_mavsum 24.0 va mu_harorat 0.75 ((27−24)/(27−23)) |
| 3 | `wheat-maize` nuqta | makkajo'xori uchun 2 qator (takroriy 0 va 1) |
| 4 | tuproq xatosi (`NoSoilDataError`) | `holat` "ma'lumot yo'q" bilan boshlanadi; `mu.csv` da bu nuqtaning qatori yo'q; keyingi nuqta hisoblanadi |
| 5 | iqlim xatosi (`WeatherUnavailable`) | `holat` "ok", `iqlim_holat` to'ldirilgan, mu_harorat bo'sh, mu_ph to'ldirilgan |
| 6 | yil uzatilishi | `iqlim_olish` CSV'dagi `yil` (masalan 2016) bilan chaqirilgan |
| 7 | kesh | ikkinchi ishga tushirishda `tuproq_olish` chaqirilmaydi; `--qayta` berilsa chaqiriladi |
| 8 | None formati | CSV'da `None` matni yo'q |
| 9 | meta.json | `nuqtalar_soni` va `ok_soni` to'g'ri; `parametrlar_versiya` = "v1" |
| 10 | portal | `portal.csv` da g'o'za uchun qator bor, `S_final` son |

## Haqiqiy ishga tushirish (testlardan keyin)
```
python scripts/ommaviy_hisob.py --kirish validatsiya/nuqtalar_fargona.csv --chiqish validatsiya/natija --limit 5
```
Natijada quyidagilar tekshiriladi: `kirish.csv` ning 5 qatori, holatlar, ph va gumus qiymatlari, `iqlim_holat`. ERA5 fayllari (T04) hali yo'q bo'lsa, `iqlim_holat` to'ldirilgan bo'lishi kutiladi. Bu XATO EMAS.

Hisobotda quyidagilar bo'lsin:
- 5 nuqta uchun `kirish.csv` dan `id, holat, ph, gumus, milliy_sinf, ec, iqlim_holat` ustunlari;
- bitta nuqtaning `mu.csv` qatorlari.

## Qabul mezoni
- `python -m pytest tests/test_ommaviy_hisob.py -q` va `python -m pytest -q`: hamma testlar o'tadi.
- `validatsiya/natija/` git'ga QO'SHILMAYDI: `.gitignore` ga `validatsiya/natija/` qatori qo'shilsin.
- `docs/YOL_XARITASI.md` da T05 holati yangilanadi.
- Commit: `T05: ommaviy hisob skripti`.
