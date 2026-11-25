# T00: boshlang'ich holat

## Maqsad
Eski hujjatlar o'chirilgandan keyin testlar qanday holatda ekanini aniqlash. Bu topshiriqda kod O'ZGARTIRILMAYDI.

## Qadamlar
1. `python -m pytest -q 2>&1 | tail -15`
2. `node tests/js/run_app_tests.js 2>&1 | tail -5`
3. Yiqilgan har bir test uchun bitta qator yoziladi: test nomi va sababi. Sababi o'chirilgan faylmi yoki boshqa narsami, shu ko'rsatiladi.
4. `grep -rn "docs/bosqichlar\|TOKEN_TEJASH\|AGENTS.md\|results/" --include=*.py --include=*.js .` buyrug'i bilan o'chirilgan fayllarga havolalarni qidirish (`.venv` dan tashqari).

## Natija
- `docs/YOL_XARITASI.md` dagi T00 qatori to'ldiriladi: "N passed, M failed".
- Humoyunga 10 qatordan oshmaydigan hisobot beriladi.
- Hech narsa tuzatilmaydi.
