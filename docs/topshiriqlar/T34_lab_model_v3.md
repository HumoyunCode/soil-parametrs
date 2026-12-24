# T34: laboratoriya modeli v3 (karbonat, gips, unumdorlik balli)

Humoyun qarori (2026-12-24): laboratoriyada kamida 6 tuproq omili hisobga kirsin; ochiq manba, laboratoriya va datchik alohida bo'limlar bo'lsin.

- Spetsifikatsiya: `docs/MODEL.md`, 10-bo'lim. v2 va ochiq xaritalar bo'limi o'zgarmaydi.
- Hisobga kiradigan 6 tuproq omili: pH, ECe, ESP, karbonat, gips (moslik balli), gumus (unumdorlik balli). Mexanik tarkib: ogohlantirish.
- Server: `gibrid_v3.py`; `POST /api/lab` ga `karbonat`, `gips`; javobda har ekinga `unumdorlik`. Excel shabloniga 2 ustun, oldingi ikki shablon ham o'qiladi.
- Sahifa: 2 yangi maydon, "Yer unumdorligi" qismi, ilmiy jadvalda yangi qatorlar, "v3 hali tekshirilmagan" izohi.
- Testlar: `tests/test_gibrid_v3.py` va JS. Karbonat va gips kiritilmasa natija v2 bilan aynan bir xil.
- Qoldi: azot, fosfor, kaliy (rasmiy ta'minlanganlik jadvali), mustaqil tekshiruv, datchik bo'limi.
