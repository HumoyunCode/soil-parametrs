# T21 (T22 bilan birga): "Dalam" sahifasi, laboratoriya raqamlari va dalani chizish

Dizayn Humoyun bilan maketda kelishilgan (2026-12-22). Hozirgi portal (`/`) o'zgarmaydi, yangi sahifa `/dala`.

## Qoidalar
1. Hisob faqat v2 (`gibrid_v2`), formula va parametrlar o'zgarmaydi. Laboratoriya faqat kirish qiymatini almashtiradi.
2. Tahlilda yo'q raqam to'ldirilmaydi: xaritadan ham olinmaydi, "hisobga olinmadi" deb ko'rsatiladi.
3. EC faqat ECe bo'lsa to'g'ridan-to'g'ri olinadi. 1:1 va 1:5 uchun bitta ishonchli koeffitsiyent yo'q (gips miqdoriga qarab o'zgaradi), shuning uchun nashr etilgan ikki qiymat oraliq bo'ladi: 1:1 da 2.06–3.6, 1:5 da 3.5–6.65 (`data/laboratoriya.json`, Humoyun qarori 2026-12-23). Ekin ikkala chegarada hisoblanadi, ball va sinf oraliq bilan ko'rsatiladi. Quruq qoldiq (%) va noma'lum tur o'girilmaydi, sho'rlanish hisobdan chiqadi.
4. Ob-havo: tanlangan joydagi ERA5-Land kuzatilgan mavsumi, `/api/recommend` dagidek.
5. Foydalanuvchi raqamlari serverda saqlanmaydi (yig'ish alohida topshiriq, rozilik bilan).

## Server
- `laboratoriya.py`: `tekshir`, `hisobla`, `shablon`, `excel_oqi`.
- `gibrid_v2_tavsiya.py`: ekinlar hisobi `ekinlar_hisobi` ga ajratiladi, natija o'zgarmaydi; yangi maydon `sabab` (oddiy so'z bilan).
- `POST /api/lab`, `GET /api/lab/shablon.xlsx`, `POST /api/lab/excel` (1 MB, 200 qatorgacha), `GET /dala`.

## Sahifa (`static/dala.html`, `static/js/dala.js`, `static/css/dala.css`)
1. Dala: qidirish, "Men turgan joy", burchaklarni bosib chizish, burchakni surish, orqaga, boshidan, gektar.
2. Raqamlar: pH va sho'rlanish, jonli shkala, Excel.
3. Natija: hamma ekin bitta shkalada (mos emas, kam mos, mos, juda mos), sababi bilan.
Och va qora fon. Harakatlar `prefers-reduced-motion` da o'chadi.

## Testlar
Kirish tekshiruvi, EC o'girish, v2 natijasi bilan tenglik, Excel aylanma o'qish, xato fayl, JS: maydon, kesishish, raqam o'qish.
