# Agentic coding: kam token, yuqori sifat (tahlil)

## 1. Token qayerga ketadi
1. **Har so'rovda qayta yuboriladigan kontekst.** CLAUDE.md, import qilingan fayllar, skill tavsiflari va butun suhbat tarixi har navbatda modelga qayta beriladi. Uzun sessiya eng qimmat.
2. **Fayl o'qish.** Katta faylni to'liq o'qish (masalan `app.js` 58 KB, `.nc`, `.gz`).
3. **Uzun buyruq chiqishi.** To'liq pytest logi, `pip install` yoki `ls -R`.
4. **Subagentning "sovuq start"i.** Har yangi agent kontekstni noldan yig'adi. Yomon topshiriq = qayta qidiruv.
5. **Aylanib qolish.** Bir xatoni 5 marta tuzatishga urinish.
6. **Model almashish.** Har modelning o'z kesh-xotirasi (prompt cache) bor. Asosiy sessiyada modelni almashtirish butun tarixni keshsiz qayta o'qitadi.

## 2. Bu loyihada qilingan choralar
| Chora | Qayerda | Natija |
|---|---|---|
| Opus faqat fikrlaydi, Sonnet kod yozadi | `AGENTS.md`, `.claude/agents/` | Qimmat model mexanik ishga sarflanmaydi |
| Model frontmatterda qotirilgan | `.claude/agents/*.md` | Asosiy sessiyada model almashmaydi, kesh saqlanadi |
| Katta papkalarni o'qish taqiqlangan | `.claude/settings.json` → `permissions.deny` | `climate_raw`, `*.nc`, `*.gz`, `vrt` tasodifan o'qilmaydi |
| Bosqich fayllari | `docs/bosqichlar/` | Holat chatda emas, faylda. `/clear` dan keyin ham davom etadi |
| Skill = kerak bo'lganda yuklanadi | `.claude/skills/` | Model qoidalari har sessiyada emas, kerak bo'lganda |
| CLAUDE.md qisqa | ~60 qator (+ AGENTS.md ~40) | Har navbatdagi doimiy narx kichik |
| Javob formati qat'iy | agent fayllari | `dasturchi` ≤ 10 qator, `rejalovchi` ≤ 40 qator |

## 3. Ish qoidalari (Humoyun uchun)
1. **Bitta sessiya = bitta bosqich.** Bosqich tugagach `/clear`. Davom ettirish uchun bosqich fayli yetarli.
2. **Avval reja, keyin kod.** Boshqaruvchi rejani 3–7 qatorda ko'rsatadi, siz tasdiqlaysiz. Noto'g'ri yo'nalishdagi kod eng qimmat xato.
3. **Topshiriq aniq bo'lsin:** fayl, funksiya, qator, kutilgan natija, test. "Yaxshila" yoki "tekshir" kabi umumiy so'zlar qidiruvni qimmatlashtiradi.
4. **Chiqishni qisqartiring:** `pytest -q 2>&1 | tail -5`. Avval bitta test fayli, oxirida hammasi.
5. **Grep birinchi, Read ikkinchi.** Faylning kerakli qismini `offset`/`limit` bilan o'qing.
6. **2 urinish qoidasi.** Bir xato ikki marta tuzalmasa, to'xtang va boshqaruvchi yo'nalishni qayta ko'rsin.
7. **Effort medium.** "high" faqat murakkab xato uchun va faqat sizning ruxsatingiz bilan (`/effort`).
8. **CLAUDE.md ni tez-tez o'zgartirmang.** Har o'zgarish keshni yangidan boshlatadi. Vaqtinchalik eslatmalar bosqich fayliga yoziladi.
9. **Parallel agentlar faqat mustaqil ishda.** Bir faylga ikki agent tegmaydi.
10. **`/compact` bilan maqsadni ayting.** Masalan `/compact 02-bosqich: qolgan qadamlar 4-5`, aks holda muhim tafsilot yo'qolishi mumkin.

## 4. Sifatni ushlab turish
- Har yangi xatti-harakat uchun test: oddiy, chegaraviy, xato.
- Muhim o'zgarishdan keyin 1–2 mutatsiya qiling (kodni ataylab buzing). Test yiqilmasa, test yetarli emas.
- `tekshiruvchi` (Opus) diffni rejaga solishtiradi. Kod yozgan model o'zini o'zi baholamaydi.
- To'qima ma'lumot taqiqi barcha agentlarda yozilgan.

## 5. Ixtiyoriy kuchaytirish
- **Hook:** `PreToolUse` hook bilan asosiy sessiyada `.py` fayllarni tahrirlashni bloklash mumkin. CLAUDE.md qoidasi faqat ko'rsatma, hook esa majburiy.
- **Git:** loyihada git papkasi ko'rinmadi. `git init` va har bosqichdan keyin commit qilish xatoni qaytarishni arzonlashtiradi (diff kichik, tekshiruv tez).
