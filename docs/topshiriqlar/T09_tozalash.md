# T09: tozalash va README

## Maqsad
Eski maqola skriptini olib tashlash va README'ni yangi tuzilishga moslash. Model kodiga TEGILMAYDI: `ekin_tavsiya.py`, `gibrid_model.py`, `ekin_parametrlari.py`, `scripts/ommaviy_hisob.py`, `main.py`.

## Qadamlar
1. Ikki faylni o'chirish (`git rm`): `scripts/maqola_hisob.py` va `tests/test_maqola_hisob.py`.
2. `grep -rn "maqola_hisob" --include=*.py --include=*.js --include=*.md .` buyrug'ini ishga tushirish (`.venv` dan tashqari). Havola topilsa: `.md` faylda o'chiriladi, `.py` yoki `.js` faylda topilsa to'xtab, savol beriladi.
3. `docs/maqola/` papkasidan faqat `nuqtalar.csv` qoladi. Qolgan fayllar (docx, md, png) git'dan o'chiriladi (`git rm`). Bu fayllarning nusxasi Humoyunda bor.
4. `README.md` ni qayta yozish (o'zbekcha, 60–100 qator). Bo'limlar:
   - **Loyiha:** 2–3 gap.
   - **Ishga tushirish:** venv, `pip install -r requirements.txt`, `uvicorn main:app --reload`.
   - **Modellar:**
     - eski kosinus modeli (`ekin_tavsiya.py`, portal hozir shuni ishlatadi);
     - yangi gibrid model (`gibrid_model.py`, `docs/MODEL.md`), portalga hali ulanmagan.
   - **Ma'lumotlar:** SoilGrids, HWSD, ERA5-Land, Remelgado (2020). Har biriga bir qator. Iqlim fayllarini qurish buyrug'i `docs/YOL_XARITASI.md` dan olinadi.
   - **Validatsiya:** `validatsiya/nuqtalar_fargona.csv` va `python scripts/ommaviy_hisob.py ...` buyrug'i.
   - **Testlar:** `python -m pytest -q`.
   - **Hujjatlar:** `CLAUDE.md`, `AGENTS.md`, `docs/MODEL.md`, `docs/YOL_XARITASI.md`.
   
   README'ga natija raqamlari yozilmaydi (ular hali yo'q).

## Qabul mezoni
- `python -m pytest -q`: hamma testlar o'tadi. Testlar soni `test_maqola_hisob.py` dagi testlar soniga kamayadi, hisobotda shu farq ko'rsatiladi.
- `docs/YOL_XARITASI.md` da T09 holati yangilanadi.
- Commit: `T09: eski maqola skripti olib tashlandi, README yangilandi`.
