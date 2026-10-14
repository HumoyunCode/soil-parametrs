# Test qo'llanmasi (Claude uchun, faqat testlar bilan ishlaganda o'qing)

Ishga tushirish (natijani qisqa saqlash uchun oxirgi qatorlarni ko'ring):
- Hammasi: `python -m pytest -q 2>&1 | tail -5`  (hozir 238 o'tadi; Node frontend testlari ham ichida)
- Faqat frontend: `node tests/js/run_app_tests.js | tail -3`  (59 test)
- Faqat bitta fayl: `python -m pytest -q tests/test_iqlim_model.py`

Qoidalar:
- Faqat berilgan o'zgarishni tekshir; butun loyihani o'qima.
- Xato topsang: fayl, qator, sabab, tuzatish yo'li - 1 qatorda. Hech narsani o'zing qayta yozma, so'ralmasa.
- Har yangi holat uchun test: oddiy, chegaraviy, xato (kirish va kutilgan natija).
- Tarmoq yo'q: CDS `tests/fake_cds.py`, ISRIC `tests/fake_isric.py` bilan soxtalashtirilgan.
- Muhim o'zgarishdan keyin 1-2 ta mutatsiya sinab ko'r (kodni ataylab buz): test yiqilmasa, test yetarli emas.

Fayllar: `test_iqlim_model.py` (model), `test_recommend_api.py` (/api/recommend), `test_weather.py` (xizmat va fayl o'qish),
`test_climatology_build.py` (qurish skripti), `tests/js/run_app_tests.js` (frontend), `test_soil_gis.py` va `test_backend_*.py` (tuproq/GIS), `test_soil_raster.py` (raster yo'li), `test_forecast.py` (C3S prognozi).
