# Gibrid model spetsifikatsiyasi (v2.1, 2026-12-22; laboratoriya uchun v3.0, 2026-12-24)

**Uch bo'lim (Humoyun qarori, 2026-12-24):** ochiq manbalar v2.1 bilan, laboratoriya v3.0 bilan (10-bo'lim), datchik keyin. Har biri o'z ma'lumotidan alohida tavsiya beradi, natijalar o'rtacha qilinmaydi.

**Kod:** `gibrid_v2.py`, `gibrid_v2_tavsiya.py`, `data/ekin_parametrlari_v2.json` (T26). v1 (`gibrid_model.py`, `docs/MODEL_v1.md`) taqqoslash uchun qoladi.

## 1. Maqsad
Model sug'oriladigan yer uchun tuproq va iqlim bo'yicha **qaysi ekin mos kelishini tavsiya qiladi**. U hosilni ham, fermer nima ekishini ham bashorat qilmaydi.

## 2. Formula
```
S = 100 · K · min(μ')^γ · WGM^(1−γ),   WGM = Π μ'ᵢ^wᵢ,   wᵢ = 1/n
K = 0, agar veto omilida μ = 0; aks holda K = 1
μ' = max(μ, ε), ε = 0.05 (veto bo'lmagan omillarda)
```
**γ = 1**, ya'ni `S = 100 · K · min(μ')`: ballni eng cheklovchi omil belgilaydi (Libix). γ oldindan belgilangan, ma'lumotga qarab **kalibrlanmaydi**.

Sabab: v1 da kalibrlash 4 guruhdan 3 tasida γ = 0 ni tanladi, natijada EC = 16 dS/m da g'o'za 86, bug'doy 79 ball oldi. Bunday model sho'rlanishni deyarli sezmaydi.

γ = 0 va 0.5, kosinus, Khiddir, Storie faqat taqqoslash uchun hisoblanadi.

**Sinflar** (GAEZ v4 reyting nuqtalari): S1 juda mos ≥ 90; S2 mos 70–90; S3 cheklangan mos 50–70; N mos emas < 50.

**Teng ballar.** Farq 0.5 dan kichik bo'lsa WGM kattasi yuqori turadi. (v1 dagi D ko'rsatkichi faqat trapetsiya uchun edi.)

**Natija uch qismdan iborat:**
1. **Ball va cheklovchi omil:** sho'rlanish, natriy, pH, harorat (qiyin o'zgaradigan sharoit).
2. **Yaxshilash mumkin:** organik uglerod (dehqon o'zgartira oladigan omil), ballga kirmaydi.
3. **Ogohlantirish:** tekstura, suv, sho'r yuvish, ballga kirmaydi.

## 3. Omillar
| Omil | Kirish | μ manbasi | Veto |
|---|---|---|---|
| pH | SoilGrids 0–30 sm | Sys (1993) sinf chegaralari, ekinga xos | yo'q |
| ECe, dS/m | HWSD v2.0 | Maas–Hoffman, FAO | ha |
| ESP, % | HWSD v2.0 | Sys (1993), ekinga xos | yo'q |
| mavsum harorati, °C | ERA5-Land | EcoCrop trapetsiyasi | ha |
| sovuqsiz davr, kun | ERA5-Land | v1 dagidek, `gmin` bor ekinlarda | yo'q |

Balldan chiqarilganlar:
- **Organik uglerod (OC):** o'g'it va almashlab ekish bilan yaxshilanadi, sho'rlanish yoki harorat kabi to'siq emas. Minimum usulida esa u yolg'iz o'zi ballni belgilab qo'yardi. "Yaxshilash mumkin" qismiga o'tdi (3.1).
- **Tekstura:** ekinga xos ball faqat bug'doy va makkajo'xorida bor, Talipov (1994) shkalasi ekinga xos emas. Ogohlantirish bo'ldi (3.1).
- **Talipov gumus koeffitsiyenti:** ekinga xos emas.
- **Issiqlik stressi (v1.4):** v1.3.1 da ham o'chirilgan edi.
- **Lalmi suv omili:** v2 faqat sug'oriladigan yer uchun.

### 3.1. Tavsiya va ogohlantirishlar (ballni o'zgartirmaydi)
| Shart | Ekin | Matn | Manba |
|---|---|---|---|
| OC < 90 ball nuqtasi (5-bo'lim) | OC chegarasi bor ekinlar | "Yaxshilash mumkin: organik modda kam" | Sys (1993) |
| tekstura og'ir (milliy sinf 6–7) | kartoshka, sabzi, piyoz, pomidor | "Tuproq og'ir, bu ekinga yengil yoki o'rta qumoq ma'qul" | OS10: 104; kartoshka yana AX18: 270 |
| tekstura yengil (milliy sinf 1–3) | sholi | "Sholiga og'irroq tarkibli tuproq yaxshi" (talabchan emas, faqat eslatma) | AX18: 155 |
| har doim | sholi | "Faqat suv yetarli bo'lsa" (bostirib sug'oriladi) | AX18: 155 |
| ECe > 8 dS/m | hamma ekin | "Kuchli sho'rlangan: ekishdan oldin sho'r yuvish masalasini ko'ring" | chegara: D04, 8–16 dS/m sinfi |
| ECe > 2 dS/m | v1 dagi 6 ekin | Duxovniy (2004) qiymati FAO qiymati yonida ko'rsatiladi | D04, 9.26-jadval |

Boshqa ekinlar uchun teksturaga oid aniq talab kitoblardan olinmagan, ogohlantirish berilmaydi. Duxovniy va FAO kuchli sho'rda keskin farq qiladi: ECe = 12 da g'o'za 45 % va 78 %. FAO qiymati unib chiqish davridagi sezgirlikni to'liq aks ettirmaydi, shuning uchun g'o'za balli yuqori bo'lishi mumkin.

## 4. A'zolik funksiyalari
Sys chegaralari GAEZ v4 ballariga o'tkaziladi, nuqtalar orasi chiziqli (μ = ball/100):

| Omil | 100 | 90 | 70 | 50 | 10 |
|---|---|---|---|---|---|
| pH, yuqori tomon | 7.0 * | S1\|S2 | S2\|S3 | S3\|N | S3\|N + 0.1 |
| pH, past tomon | (S2\|S1 + S1\|S2)/2, ko'pi bilan yuqori 100 nuqtasi | S2\|S1 | S3\|S2 | N\|S3 | N\|S3 − 0.1 |
| ESP | 0.5 · S1\|S2 | S1\|S2 | S2\|S3 | S3\|N | 100 % |

\* S1|S2 ≤ 7.0 bo'lsa (kartoshka, sabzi) 100 nuqtasi (S2|S1 + S1|S2)/2.

**Bu o'tkazish qayerdan.** GAEZ v4 da (6-6, 6-7-jadvallar) faqat makkajo'xori va sholi bor. 90/70/50 nuqtalari shu ikki ekinda ESP va pH yuqori tomonida Sys chegaralariga mos (istisno: sholi S3|N Sys da 8.8, GAEZ da 9.0). Boshqa 12 ekinga ko'chirish **farazdir**. Yana faraz: 100 va 10 nuqtalari (makkajo'xorida ESP uchun 0.53) va pH past tomoni (makkajo'xorida GAEZ yumshoqroq). Farazlar sezgirlik tahlilida tekshiriladi.

**ECe (Maas–Hoffman):** `μ = 1 (ECe ≤ t)`; `μ = max(0, 1 − b·(ECe − t)/100)`. μ = 0 bo'lsa veto. Duxovniy (2004) jadvali faqat taqqoslash uchun qoladi. Kitoblardagi tuz foizi ECe ga o'girilmaydi.

**Harorat:** EcoCrop trapetsiyasi (a, b, c, d); a dan past yoki d dan yuqorida μ = 0, veto.

**Soya va mosh pH si:** Sys da qator yo'q. v1 qoidasi qo'llanadi: trapetsiya, a va b EcoCrop dan, c = mahalliy maqbul pH yuqorisi 7.5 (AX18: 24; mosh uchun loviya turkumi qiymati), d = max(d_EcoCrop, c + 0.5). Veto emas.

## 5. Ekin parametrlari (14 ekin)
"—" = manba yo'q, omil chiqariladi. pH ustuni: past 50/70/90 · yuqori 90/70/50. OC (faqat tavsiya uchun): 90/70. ESP: 90/70/50.

| Ekin | pH | OC, % | ECe t; b | ESP, % | Harorat a/b/c/d | Oylar |
|---|---|---|---|---|---|---|
| g'o'za | 5.2/5.6/6.0 · 7.6/8.0/8.5 | 0.8/0.7 | 7.7; 5.2 | — | 15/22/36/42 | 4–9 |
| kuzgi bug'doy | 5.2/5.6/6.0 · 8.2/8.3/8.5 | 1.0/0.5 | 6.0; 7.1 | 20/35/45 | 5/15/23/27 | 10, 11, 3–6 |
| makkajo'xori | 5.2/5.5/5.8 · 7.8/8.2/8.5 | 0.8/0.5 | 1.7; 12 | 15/20/25 | 10/18/33/47 | 4–9; takroriy 7–10 |
| sholi | 4.5/5.0/5.5 · 8.2/8.5/8.8 | 1.5/0.8 | 3.0; 12 | 20/30/40 | 10/20/30/36 | 5–9 |
| kartoshka | 4.8/5.2/5.6 · 7.0/8.0/8.2 | 1.2/0.8 | 1.7; 12 | 25/35/45 | 7/15/25/30 | 3–6; takroriy 7–10 |
| beda | 5.2/5.5/6.0 · 8.0/8.2/8.5 | 1.2/0.8 | 2.0; 7.3 | 20/35/50 | 5/21/27/45 | 3–10 |
| kungaboqar | 5.0/5.5/6.0 · 7.5/8.0/8.5 | 1.2/0.8 | 4.8; 5 | 15/20/25 | 5/17/34/45 | — |
| soya | EcoCrop + AX18: 4.5/5.5/7.5/8.4 | 1.2/0.8 | 5.0; 20 | 15/20/25 | 10/20/33/38 | 5–9 (hisoblangan) |
| mosh | EcoCrop + AX18: 4.3/5.5/7.5/8.3 | — | 1.8; 20.7 | — | 8/21/36/40 | 5–8 (hisoblangan) |
| sabzi | 5.2/5.7/6.0 · 7.0/7.6/8.2 | 1.2/0.8 | 1.0; 14 | 20/35/50 | 3/15/24/30 | bahorgi 3–6 |
| piyoz | 5.5/5.8/6.0 · 7.8/8.0/8.2 | 1.2/0.8 | 1.2; 16 | 20/35/50 | 4/12/25/30 | bahorgi 3–10 |
| pomidor | 5.0/5.5/6.0 · 7.5/8.0/8.2 | 1.2/0.8 | 2.5; 9.9 | 15/25/35 | 7/20/27/35 | bahorgi 4–10 |
| arpa (kuzgi) | 5.5/5.8/6.2 · 8.0/8.2/8.5 | 0.8/0.4 | 8.0; 5 | 25/35/45 | 2/15/20/40 | 10, 11, 3–6 (ekspert qarori) |
| oq jo'xori | 5.2/5.3/5.5 · 8.2/8.3/8.5 | 0.4/0.3 | 6.8; 16 | 20/28/35 | 8/22/35/40 | — |

**Manbalar.** pH, OC, ESP: Sys va boshq. (1993), ALUES raqamli nusxasi (asl kitob beti tekshirilmagan). ECe: mavjud 6 ekin FAO 56, yangi 8 ekin FAO 61. Harorat: EcoCrop. Oylar: `data/ekin_parametrlari.json`, `data/mahalliy_talablar.json`. Har qiymat manbasi: `validatsiya/t19_sinov/talablar.json`, `data/yangi_ekinlar_t24.json`.

**OC qatori:** karbonatsiz tuproq qatori (OC7), chunki GAEZ makkajo'xori qiymatlari shunga mos; bo'lmasa umumiy OC. O'zbekiston tuproqlari ko'pincha karbonatli, shuning uchun karbonatli qator (g'o'za, bug'doy, makkajo'xori: 0.4/0.3) bilan "organik modda kam" belgisi kamroq chiqadi.

**Oylar qoidasi (yangi ekinlar).** Oxirgi ekish oyidan oxirgi yig'im oyigacha. Yig'im oyi manbada bo'lmasa: oxirgi ekish oyining 1-kuni + o'suv davri oralig'ining o'rtasi (soya 80–170, mosh 75–120 kun). Pomidorda ertagi ko'chat, sabzida markaziy mintaqa olingan. Oq jo'xorida o'suv davri, kungaboqarda ekish oyi yo'q: bu ikki ekinda harorat omili hisoblanmaydi.

**Kuzgi arpa oylari ekspert qarori** (Humoyun, 2026-12-22), kitobdan olinmagan: kuzgi bug'doy oylari qo'llanadi, chunki ikkalasi ham kuzda ekiladi (arpa sentyabr oxiri–oktyabr boshi, AX18: 111). Agronom tasdiqlashi kerak (T28).

## 6. Ma'lumot to'liq bo'lmaganda
- Omil qiymati yoki parametri yo'q bo'lsa omil chiqariladi, natijada nomi yoziladi. Standart qiymat qo'yilmaydi.
- Asosiy omillar: pH, ECe, harorat. Bittasi yo'q bo'lsa ekin **"ma'lumot to'liq emas"** belgisini oladi. Minimum kam omildan olingani uchun bunday ball yuqori chiqishi mumkin.
- Hozir belgi oladiganlar: kungaboqar va oq jo'xori (harorat).
- Sovuqsiz davr parametri 8 yangi ekinda hali yo'q.

## 7. Validatsiya
Kalibrlash yo'q. Parametrlar natijaga qarab o'zgartirilmaydi.
1. **Dala (T27):** Remelgado va boshq. (2020) ning modelni tuzishda ko'rilmagan nuqtalari. Farg'ona 2015, 2016, Xorazm 2015, Samarqand 2016 T19 da ko'rilgan, ular mustaqil dalil emas. Ko'rsatkichlar: `yaroqli_ulush` (ekilgan ekinda S ≥ 50), `nuqta_ichi`, `chastota` bazasi, blok-bootstrap oraliqlari (ta'riflar: `docs/MODEL_v1.md`, 5-bo'lim). Ekilgan ekin eng mos ekin degani emas, shuning uchun `nuqta_ichi` yordamchi ko'rsatkich.
2. **GAEZ v5 (T27):** ekinlar tartibi bo'yicha moslik (moshda GAEZ kodi yo'q).
3. **Agronomlar (T28):** kamida 5 agronom, 30–40 nuqta, model natijasini ko'rmasdan baho beradi. Tavsiyaning asosiy tekshiruvi shu.
4. **Kartoshka (T29):** Nanay va G'ova.

Ko'rsatkichlar ikki marta beriladi: hamma ekin bilan va "to'liq emas" ekinlarsiz.

**Sezgirlik:** γ = 0, 0.5, 1; 100 va 10 nuqtalari; chegaralar ±10%; OC ballga kiritilgan holat; ECe Sys va Duxovniy bilan; sabzi mintaqasi.

## 8. Cheklovlar
- pH, ESP balli va ECe nisbiy hosili bir xil shkala emas, ular 0–1 ga keltirib solishtiriladi.
- HWSD EC va ESP dala darajasida emas, joyidagi sho'rlanish farq qilishi mumkin.
- O'rtacha mavsum harorati gullash yoki tugunak hosil bo'lish davridagi issiqni ko'rsatmaydi.
- Sizot suvi chuqurligi, suv bilan ta'minlanganlik, bozor, almashlab ekish va davlat buyurtmasi hisobga olinmaydi.
- Mahalliy kitobdagi pH maqbul oraliqni bildiradi, yaroqsizlik chegarasini emas: undan veto qilinmaydi.

## 9. Ochiq joylar
1. Kungaboqar ekish oyi; oq jo'xori yig'im oyi; kuzgi arpa yig'im oyi (hozir ekspert qarori).
2. Mosh va g'o'za uchun ESP, mosh uchun OC chegaralari.
3. 8 yangi ekin uchun sovuqqa sezgirlik va `gmin`.
4. Sys (1993) asl kitobi betlari.

## 10. Laboratoriya modeli v3.0 (Humoyun tasdig'i: 2026-12-24)
Kod: `gibrid_v3.py`, `laboratoriya.py`; chegaralar `data/lab_omillari_v3.json` (`scripts/t34_lab_omillari.py`). Faqat laboratoriya raqamlari uchun, v2 o'zgarmaydi.

**1. Moslik balli.** `S = 100 · K · min(μ')`, omillar: v2 dagilar (pH, ECe, ESP, harorat, sovuqsiz davr) + **karbonat (CaCO₃)** + **gips**. Ikkala yangi omil "kam yaxshi", ESP bilan bir xil o'tkaziladi: 100 (0.5 · S1|S2), 90, 70, 50, 10 (100 %). Veto emas. Kiritilmasa omil chiqadi va natija v2 bilan bir xil.

**2. Unumdorlik balli.** Gumusdan: OC = gumus / 1.724; 10 (0 %), 50 (S3|N), 70 (S2|S3), 90 (S1|S2), 100 (2 · S1|S2). Moslik balliga qo'shilmaydi. Sabab: shartli namunada (pH 7.9, ECe 2, ESP 6, gumus 0.95 %) gumus minimumga qo'shilsa, mos ekinlar 11 tadan 4 taga tushdi, g'o'za 75 dan 38 ga. Gumusni dehqon o'zgartira oladi.

**3. Ogohlantirish.** Mexanik tarkib (3.1).

Azot, fosfor va kaliy: manbali chegara topilmaguncha hisobga kirmaydi.

| Ekin | CaCO₃, % 90/70/50 | Gips, % 90/70/50 | OC, % 90/70/50 |
|---|---|---|---|
| g'o'za | 20/30/40 | 6/10/15 | 0.8/0.7/0.7 |
| kuzgi bug'doy | 30/40/60 | 5/10/20 | 1/0.5/0.4 |
| makkajo'xori | 15/25/35 | 4/10/20 | 0.8/0.5/0.4 |
| sholi | 6/15/25 | 3/10/25 | 1.5/0.8/0.7 |
| kartoshka | 10/15/30 | — | 1.2/0.8/0.7 |
| beda | 15/25/35 | 4/10/20 | 1.2/0.8/0.7 |
| kungaboqar | 15/25/35 | 4/10/20 | 1.2/0.8/0.7 |
| soya | 15/20/25 | 0.2/1/2 | 1.2/0.8/0.7 |
| mosh | — | — | — |
| sabzi | 5/10/20 | 2/3/5 | 1.2/0.8/0.7 |
| piyoz | 5/10/20 | 2/3/5 | 1.2/0.8/0.7 |
| pomidor | 5/10/25 | 2/3/5 | 1.2/0.8/0.7 |
| arpa | 30/40/60 | 5/10/20 | 0.8/0.4/0.3 |
| oq jo'xori | 30/45/75 | 5/10/20 | 0.4/0.3/0.3 |

Manba: Sys (1993), ALUES v0.2.1 raqamli nusxasi, asl betlar tekshirilmagan. "—" = manbada qator yo'q. Sholi: RICEIW qatori.

**Farazlar:** 90/70/50 ballari (4-bo'lim), 100 va 10 nuqtalari. S3|N = S2|S3 bo'lgan OC qatorlarida pog'ona 0.01 %.

**Holati:** v3 mustaqil ma'lumotda tekshirilmagan, T27 natijasi unga dalil emas. Tekshirish uchun karbonat, gips, joy va ekin yoki hosil ma'lumoti bor laboratoriya to'plami kerak.
