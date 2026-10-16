# Yo'l xaritasi (holatni boshqaruvchi yangilaydi)

Tartib muhim: maqola raqamlari faqat 3-bosqichda, dastur yangilangandan keyin olinadi. Shunda ular ikki marta o'zgarmaydi.

| № | Bosqich | Fayl | Bog'liq | Holat | Sana |
|---|---|---|---|---|---|
| 00 | Testlar holatini aniqlash | `00a_testlar.md` | — | bajarildi (239 passed, 0 failed) | 2026-10-15 |
| 01 | Tekstura nomuvofiqligini tuzatish | `01_tekstura.md` | 00 | bajarildi (245 passed, JS 61/61) | 2026-10-15 |
| 02 | Sho'rlanish (HWSD EC/ESP) ni qo'shish | `02_shorlanish.md` | 00 | bajarildi (284 passed, JS 67/67; vaznlar o'zgardi: pH .30/gumus .25/tekstura .25/ec .20) | 2026-10-15 |
| 03 | Maqola uchun nuqtalar va hisob skripti | `03_maqola_hisob.md` | 01, 02 | bajarildi to'liq: `--mavsum 2026`, 16/16 nuqta, hammasi iqlim bilan (recent_2025+2026), 05 omillari bilan; rasm nom_uz (bdod/azot) tuzatildi; 376 passed. meta.json: tuproq_manbalari {isric_raster: 16}, umumiy ρ/Top-1 va sezgirlik yig'indisi qo'shildi (380 passed) | 2026-10-16 |
| 04 | Maqolani (docx) yangilash | `04_maqola_tahrir.md` | 03 (to'liq: iqlim fayllari + 16 nuqta) | qisman: `docs/maqola/matn_qoralama.md` 05-bosqich va `results/` (16 nuqta) raqamlari bilan to'ldirildi (annotatsiya, 1-jadval, a'zolik B/ESP, 3-bo'lim, muhokama, xulosa). docx kutilmoqda | 2026-10-16 |
| 03b | Qo'shimcha (2026-10-15): 14 viloyat nuqtasi dalaga ko'chirildi, ma'lumotsiz nuqtada marker sakramaydi, qatlam EC (HWSD d1/d2), frontendda EC kartochka/ustun, 2 bo'lim olib tashlandi; 6 yangi nuqta (11-16) nuqtalar.csv da | — | — | bajarildi (pytest 329, JS 71/71). Qolgan: recent_2025 tayyor bo'lgach `maqola_hisob.py --mavsum 2026` (16 nuqta) | 2026-10-15 |
| 05 | Qo'shimcha omillar: ESP to'sig'i (FAO 29), B guruhi bdod (NRCS) + azot (model farazi 0→0.9 g/kg), vazn 0.05 har biri, A ×0.90; C ko'rsatkichlari (GDD10, ET0, P−ET0, issiq kunlar) ballga kirmaydi. CEC qo'shilmadi (manba yo'q) | `05_qoshimcha_omillar.md` | 02 | bajarildi (376 passed; brauzerda Humoyun tekshirdi 2026-10-16, xato yo'q). Keyin: `maqola_hisob.py` qayta ishga tushirilsin | 2026-10-16 |
| 06 | Ixtiyoriy: agronom javoblari, CSV ga EC/iqlim | `CLAUDE.md` "Ochiq vazifalar" | — | ixtiyoriy | |

## Umumiy qabul mezoni
- `python -m pytest -q 2>&1 | tail -5`: hammasi o'tadi.
- Har bosqich oxirida shu jadval yangilanadi.
- Humoyunga 3–4 qatorda hisobot beriladi.

## Humoyundan kutilayotganlar
1. FAO 29 bo'yicha 10 ekinning EC chegarasi (t) va qiyaligi (b) tasdig'i (02).
2. 6 ta yangi nuqta (`docs/maqola/nuqtalar.csv` ga qo'shiladi, keyin `python scripts/maqola_hisob.py --mavsum 2026`): Navoiy, Buxoro, Qarshi, Termiz, Urganch va Nukus atrofidagi **ekin maydonlari** koordinatalari (03). Shahar markazi bo'lmasin.
3. Tekshiruv mezoni: har nuqtada hozir ekilgan ekin yoki agronom tavsiyasi (03, ixtiyoriy, lekin maqolani kuchaytiradi).
4. Maqola docx faylini `docs/maqola/` ga qo'yish va jurnal talablari (04).
