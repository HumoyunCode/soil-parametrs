# T32: Yangi sayt ko'rinishi, TypeScript (1-bosqich: `/dala`)

Humoyun bilan maketda kelishilgan (2026-12-23). Foydalanuvchi uchun sodda bo'lishi asosiy talab.

## Qarorlar
1. Bitta repo, backend FastAPI bo'lib qoladi. Frontend `frontend/` da TypeScript, `static/js/dala.js` ga yig'iladi (yig'ilgan fayl gitda turadi, serverga Node kerak emas).
2. Tuproq ma'lumoti manbai uchta: ochiq xaritalar, laboratoriya, datchik. Model va natija ko'rinishi bir xil. Datchik hali tayyor emas, tayyor bo'lguncha sahifada ko'rsatilmaydi (T23; faqat tuproqni o'lchaydi, qurilma boshqarilmaydi).
3. Natija ikki ko'rinishda: "Oddiy" (sinflar bo'yicha guruh, sabab, maslahat) va "Ilmiy" (omillar, uch model taqqoslashi, manbalar, CSV). Formula ko'rsatilmaydi. Ilmiy ko'rinish havolasi: `/dala?korinish=ilmiy`.
4. Ochiq xarita natijasida doim "Taxminiy" belgisi turadi.
5. Sun'iy yo'ldosh rasmi 17-darajadan yaqinda so'ralmaydi (6 viloyatdan 4 tasida 18-daraja yo'q), bori kattalashtiriladi.

## Qoidalar
- Hisob faqat serverda, model va parametrlar o'zgarmaydi.
- `/` dagi portal bu bosqichda o'zgarmaydi.
- EC oralig'i bo'lsa ekin yomonroq sinfga qo'yiladi va yaxshiroq sinf ham mumkinligi yoziladi.
- Server bergan shart (masalan, sholi: "faqat suv yetarli bo'lsa") oddiy ko'rinishda ham chiqadi.

## Buyruqlar (`frontend/` ichida)
`npm install`, `npm run tekshir` (turlar), `npm run yig` (yig'ish).

## Keyingi bosqichlar
Ingliz tili, `/` ni yangi sahifaga o'tkazish va `app.js` ni ko'chirish, joylash.

## Nom (2026-12-23, Humoyun qarori)
Sayt nomi "Mos ekin", domen `mosekin.uz` (Humoyun band qiladi). Eski portal (`/`) nomi yangi sahifaga o'tkazilganda almashadi.

## Xarita (2026-12-23, Humoyun qarori)
- Asosiy xarita Mapbox (`satellite-streets-v12`), zaxira Esri. 6 viloyatda bittadan joyda solishtirildi: z17 da ikkalasi ham bor, z18 da Esri 2/6, Mapbox 6/6.
- Kalit repoda turmaydi: `GET /api/xarita` uni `MAPBOX_TOKEN` yoki repodan tashqaridagi `xarita_kalitlari.txt` dan o'qiydi, faqat `pk.` kalitni beradi.
- Ketma-ket 3 plitka kelmasa sahifa o'zi Esri'ga o'tadi. Kalit bo'lmasa darhol Esri.
- Karta qo'shilmagan Mapbox hisobida oyiga 20 000 plitka. Brauzer sinovida bir kirishga 12-15 plitka ketdi.
- Joylashdan oldin: domen bilan cheklangan alohida kalit ochish va Esri'dan kalitsiz foydalanish shartini aniqlash.
