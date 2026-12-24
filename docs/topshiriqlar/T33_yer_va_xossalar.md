# T33: suv va tog'ni aniqlash, laboratoriyada qo'shimcha xossalar

Humoyun talabi (2026-12-24): suv yoki tog' belgilansa, shu aytilsin va laboratoriya tahliliga yo'naltirilsin; laboratoriyada faqat ikkita emas, tuproqning boshqa xossalari ham bo'lsin.

## Suv va tog'
- Suv: ESA WorldCover 2021 v200 (10 m, CC BY 4.0), sinf 80 "Permanent water bodies" (yilning 9 oyidan ko'p suv). ~90 m katakning kamida yarmi suv bo'lsa, katak suv.
- Tog': Copernicus DEM GLO-90 dan qiyalik > 20 %. Chegara: FAO Soils Bulletin 55 (1985), C.22, yomg'irlatib sug'oriladigan ekinlar uchun AQSh amaliyotidagi eng katta qiyalik (https://www.fao.org/4/x5648e/x5648e0g.htm).
- Copernicus DEM: © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA; all rights reserved.
- Dala ichidan 40 x 40 gacha nuqta olinadi. Suv + tik yer >= 50 %: "suv" yoki "tog", ochiq xaritadan tavsiya berilmaydi, laboratoriya ishlaydi. 10-50 %: faqat ulushi aytiladi. 50 % va 10 % ilmiy chegara emas, ko'rsatish qoidasi.
- Qatlam: `data/yer_qoplami.npz` (`scripts/build_yer_qoplami.py`, 82 bo'lak). Server uni internetsiz o'qiydi (`yer_qoplami.py`, `POST /api/yer`). Moslik balliga ta'sir qilmaydi.
- Cheklovi: suv xaritasi 2021-yilniki, qirg'oq o'zgargan bo'lishi mumkin. Cho'l, shahar va o'rmon aniqlanmaydi.

## Laboratoriya
- Natriy (ESP): ballga kiradi (v2 da bor edi, sahifada ko'rsatilmagan edi).
- Gumus (OC = gumus / 1.724) va mexanik tarkib (milliy 7 sinf): ballga kirmaydi, maslahat va ogohlantirish beradi (`docs/MODEL.md`).
- Azot, fosfor, kaliy so'ralmaydi: modelda ular uchun manbali chegara yo'q.
- Excel shabloniga 2 ustun qo'shildi, eski shablon ham o'qiladi.
