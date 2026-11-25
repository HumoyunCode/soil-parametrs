# Rollar va ish oqimi

| Rol | Kim | Vazifa | Qilmaydi |
|---|---|---|---|
| Qaror | Humoyun | model, parametr va maqola bo'yicha yakuniy qaror | — |
| Rejalovchi va tekshiruvchi | Claude (claude.ai loyihasi) | topshiriq fayllarini yozadi, diffni va natijani tekshiradi | repoda kod yozmaydi |
| Dasturchi | VS Code dagi Claude Code (`claude-sonnet-5-5`) | topshiriq faylidagi kodni va testlarni yozadi, testlarni ishga tushiradi | modelni, parametrni yoki talabni o'zgartirmaydi |
| Mustaqil tekshiruv | boshqa AI (ChatGPT/Gemini) | manbalarni va hisoblarni qayta tekshiradi | — |

## Dasturchi uchun qoidalar
1. Topshiriq faylini (`docs/topshiriqlar/Txx_*.md`) to'liq o'qiydi va faqat unda ko'rsatilgan fayl va funksiyalarga tegadi.
2. Topshiriq noaniq yoki o'zaro zid bo'lsa, to'xtaydi va savol beradi. Taxmin qilmaydi.
3. Bir xil xato 2 marta takrorlansa, to'xtaydi va Humoyunga yozadi.
4. Ish oxirida quyidagilarni beradi (jami 10 qatordan oshmasin):
   - o'zgargan fayllar ro'yxati;
   - `pytest` natijasining oxirgi 5 qatori;
   - ochiq savollar.
5. `docs/YOL_XARITASI.md` da topshiriq holatini yangilaydi: holat, sana, testlar soni.
6. Git: har topshiriq uchun bitta commit, xabari `Txx: <qisqa izoh>`.

## Tekshiruvchi uchun qoidalar
Diffni topshiriq fayli bilan solishtiradi. Xato topsa, bir qatorda yozadi: fayl, qator, sabab, tuzatish yo'li.
