---
name: bosqich
description: docs/bosqichlar dagi bitta bosqichni boshidan oxirigacha bajarish tartibi (reja -> dasturchi -> tekshiruvchi -> holat). "/bosqich 02" yoki "keyingi bosqich" deyilganda ishlat.
disable-model-invocation: false
---

# Bosqichni bajarish: $ARGUMENTS

1. `docs/bosqichlar/00_YOL_XARITASI.md` ni o'qi. Argument berilmagan bo'lsa, holati "kutilmoqda" va bog'liqligi bajarilgan birinchi bosqichni ol.
2. Faqat o'sha bosqich faylini o'qi (boshqa bosqich fayllarini o'qima).
3. "Ochiq savollar" ichida javobsizi bo'lsa, ishni boshlama. Savollarni Humoyunga ber va to'xta.
4. Rejani 3–7 qadamda Humoyunga ko'rsat (har qadam 1 qator) va tasdiqni kut.
   Ko'p fayl qidiruvi kerak bo'lsa, `rejalovchi` agentidan foydalan.
5. Har qadamni `dasturchi` ga ber (`model`/`effort` parametrisiz). Topshiriq o'zi yetarli bo'lsin:
   - fayl:funksiya, qator oralig'i;
   - kutilgan xatti-harakat;
   - test holatlari: oddiy, chegaraviy, xato;
   - tekshirish buyrug'i.
6. Model, API javobi yoki ma'lumot o'zgargan bo'lsa, `tekshiruvchi` ga diffdagi fayllar va qabul mezonlarini ber.
7. Oxirida: `python -m pytest -q 2>&1 | tail -5` natijasi `dasturchi` orqali.
8. `00_YOL_XARITASI.md` da holatni "bajarildi" qil va sanani yoz. Humoyunga 3–4 qator: nima qilindi, test natijasi, ochiq savollar.
9. Kontekst katta bo'lsa, keyingi bosqichdan oldin `/clear` qilishni tavsiya et.
