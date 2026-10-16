# AGENTS.md — agentlar va rollar (qat'iy)

Bu fayl `CLAUDE.md` ichidan import qilinadi va har sessiyada yuklanadi. Qisqa saqlang.

## Rollar va modellar (o'zgarmaydi)

| Rol | Kim | Model | Effort | Ruxsat etilgan ish | Taqiqlangan ish |
|---|---|---|---|---|---|
| Boshqaruvchi | asosiy sessiya | `claude-opus-5-5` | medium | fikrlash, reja, qaror, maqola matni, natijani qabul qilish | `.py/.js/.css/.html` faylni tahrirlash |
| `rejalovchi` | subagent | `claude-opus-5-5` | medium | katta qidiruv va reja (faqat o'qiydi) | har qanday fayl yozish, buyruq bajarish |
| `dasturchi` | subagent | `claude-sonnet-5-5` | medium | kod, test, skript, docx mexanikasi, test ishga tushirish | reja yoki talabni o'zgartirish, qaror qabul qilish |
| `tekshiruvchi` | subagent | `claude-opus-5-5` | medium | diffni reja bilan solishtirish, xato topish (faqat o'qiydi) | kod yozish yoki tuzatish |

Modellar `.claude/agents/*.md` frontmatter va `.claude/settings.json` da qotirilgan.

## Qat'iy qoidalar
1. Kod faqat `dasturchi` orqali yoziladi. Boshqaruvchi kod yozmaydi, faqat topshiriq beradi.
2. `Agent` chaqirganda `model` va `effort` parametrlarini **bermang** (frontmatterdagi qiymat ishlasin).
   `CLAUDE_CODE_SUBAGENT_MODEL` va `CLAUDE_CODE_EFFORT_LEVEL` muhit o'zgaruvchilarini o'rnatmang.
3. `dasturchi` faqat topshiriqdagi fayl va funksiyalarga tegadi. Reja noaniq yoki noto'g'ri bo'lsa, to'xtaydi va savol qaytaradi.
4. `rejalovchi` va `tekshiruvchi` hech narsa yozmaydi, faqat matn qaytaradi.
5. Bir xil xato 2 marta takrorlansa, to'xtash va Humoyunga yozish (aylanib qolmaslik).
6. Hech qachon to'qima ma'lumot (tuproq, ob-havo, EC, natija raqami) qo'shilmaydi. Ma'lumot yo'q bo'lsa, "ma'lumot yo'q" deyiladi.

## Ish oqimi (bitta bosqich)
1. Boshqaruvchi `docs/bosqichlar/00_YOL_XARITASI.md` dan bosqichni oladi va uning faylini o'qiydi.
2. Reja: 3–7 qadam, har qadamda fayl, funksiya, qabul mezoni. Humoyun tasdiqlaydi.
3. Har qadam -> `dasturchi` ga **o'zi yetarli** topshiriq:
   - fayl yo'llari va qator oralig'i;
   - nima qilish kerakligi;
   - kutilgan test holatlari (oddiy, chegaraviy, xato);
   - qaysi buyruq bilan tekshiriladi.
4. `dasturchi` javobi: o'zgargan fayllar va test natijasining oxirgi 5 qatori. Jami 10 qatordan oshmaydi.
5. Muhim o'zgarishda `tekshiruvchi` diffni ko'radi. Xato bo'lsa: fayl, qator, sabab, tuzatish (1 qatorda).
6. Boshqaruvchi `00_YOL_XARITASI.md` dagi holatni yangilaydi va Humoyunga 3–4 qatorda yozadi.

## Javob uslubi
O'zbekcha (lotin), qisqa. Batafsil izoh faqat so'ralsa.
