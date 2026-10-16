# 00. Testlar holatini aniqlash

## Maqsad
Yangi ish boshlashdan oldin testlar yashil ekanini bilish.

## Kontekst
`.pytest_cache/v/cache/lastfailed` da 7 ta test "yiqilgan" deb turibdi (eskirgan bo'lishi mumkin):
- `tests/test_backend_regression.py`: `test_a1_qizilqum_and_region_nearest_neighbour`, `test_a2_isric_phh2o_null_at_60_100cm`,
  `test_a3_isric_soc_null_at_0_5cm_no_invented_numbers`, `test_a4_cache_ttl_degraded_recovers_to_live`,
  `test_a4_cache_shallow_copy_coordinates`, `test_a4_cache_capacity_cap_at_1000`
- `tests/test_forecast.py::test_api_prognoz_oktyabr_hech_bir_ekin_toliq_emas`

## Qadamlar (dasturchi)
1. `python -m pytest -q 2>&1 | tail -5`.
2. Yiqilgan bo'lsa: `python -m pytest -q --lf 2>&1 | tail -30`. Har biri uchun sabab 1 qatorda. **Tuzatma**, faqat hisobot ber.
3. Boshqaruvchi qaror qiladi: kod xatosimi (tuzatish rejasi) yoki test eskirganmi (testni yangilash).

## Qabul mezoni
Hamma testlar o'tadi yoki har bir yiqilish sababi bilan hujjatlangan va Humoyun tasdiqlagan.
