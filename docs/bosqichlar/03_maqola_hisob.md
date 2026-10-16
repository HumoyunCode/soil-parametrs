# 03. Maqola uchun nuqtalar va hisob skripti

## Muhim
`D:\PhD-ishi\tuproq-namunalari` dagi 10 ta namuna `/api/soil` dan olingan, ya'ni **iqlimsiz** va **EC siz**. Ular maqolaga kirmaydi, faqat koordinatalari olinadi. Hisob 01–02 bosqichdan keyin qayta qilinadi.

Hozirgi 10 nuqta (hammasi Farg'ona vodiysida, reyting deyarli bir xil):
1 (40.34091, 71.24877); 2 (40.3613, 71.2512); 3 (40.41103, 71.54507); 4 (40.41286, 71.56763); 5 (40.35167, 71.85732);
6 (40.25988, 71.77804); 7 (40.54016, 71.59889); 8 (40.52006, 71.54946); 9 (40.5725, 71.50588); 10 (40.64704, 71.46641).
Ularga Humoyun yana 6 ta nuqta qo'shadi: Navoiy, Buxoro, Qarshi, Termiz, Urganch va Nukus atrofidagi ekin maydonlari.

## Qadamlar
1. `docs/maqola/nuqtalar.csv`, ustunlari: `id, lat, lon, hudud, yer_turi, izoh`.
2. `scripts/maqola_hisob.py`:
   - HTTP emas, modul funksiyalarini to'g'ridan-to'g'ri chaqiradi: `get_cached_soil_profile`, iqlim (`main.get_recommendation` dagi kabi, `davr=kuzatuv`) va `get_salinity`.
   - Har nuqta uchun xom natija: `results/xom/<id>.json`.
   - Platforma natijasi: S_final, mu_i, K_hard, Λ, holat.
   - Maqola ko'rsatkichi H, `moslik-modeli` skillidagi formulalar bo'yicha.
     - Diapazonlar maqolaning 1-jadvalidan: pH 4,5–9,5; gumus 0,3–4,0; EC 0–12; harorat 10–32; yog'in 100–1200.
     - Tekstura: milliy sinf 1–7, z = (sinf − 4)/3.
     - Ekin vektori r_j: optimal oraliq o'rtasi. **Boshqaruvchi Humoyun bilan tasdiqlaydi.**
   - Baza usullar: oddiy kosinus [0;1], vaznli yig'indi, sof Libix.
   - Moslik: har nuqtada H va S_final orasida Spirmen ρ, Top-1 mosligi, teng ballar soni.
   - Sezgirlik:
     - EC sinflari 1 / 2 / 4 / 8 dS/m (qolgan omillar o'zgarmaydi);
     - γ 0,2 / 0,3 / 0,5;
     - vaznlar ±20%.
   - Chiqish: `results/jadval_reyting.csv`, `results/jadval_sezgirlik.csv`, `results/jadval_nuqtalar.csv`, `results/meta.json`.
3. Rasmlar (`results/rasm/`, PNG, 300 dpi):
   - nuqtalar xaritasi;
   - H va S_final reytinglari issiqlik xaritasi (heatmap);
   - 1–2 nuqta uchun radar diagramma (uchastka profili va ekin talabi).

## Testlar (`tests/test_maqola_hisob.py`, tarmoqsiz, soxta profil bilan)
- Oddiy: maqoladagi namunaviy uchastka (pH 7,8; gumus 1,4; …) → z qiymatlari maqoladagi 2-jadval bilan mos keladi (0,32; −0,41; −0,48; 0,18; −0,49; −0,38; −0,09; −0,38).
- Chegaraviy: p = r bo'lsa C_w = 1, S = 1, H = 1. Vektor nol bo'lsa C_w = 0 (bo'linish xatosi yo'q).
- Xato: nuqtada tuproq yo'q (NoSoilDataError) → nuqta "ma'lumot yo'q" deb yoziladi, skript to'xtamaydi.

## Ochiq savollar
1. 6 ta yangi nuqta koordinatalari va yer turi (sug'oriladigan yoki lalmi).
2. Tekshiruv mezoni: har nuqtada hozir ekilgan ekin yoki agronom tavsiyasi bormi?
3. Ekin vektori r uchun optimal oraliq o'rtasini olamizmi?
