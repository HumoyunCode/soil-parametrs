# T19 va T20: ekinga xos tuproq talablari sinovi va GAEZ v5 bilan solishtirish (2026-12-22)

MODEL.md va `data/ekin_parametrlari.json` O'ZGARMAGAN. Bu "agar shunday bo'lsa" sinovi: qaror Humoyunniki.
Kod: `scripts/t19_sinov.py`, `scripts/t20_gaez.py`. Tanlangan qiymatlar manba va bet bilan: `validatsiya/t19_sinov/talablar.json`.
Natija CSV lari `validatsiya/natija_t19/`, `validatsiya/natija_t20/` da (gitignore, qayta ishlab chiqariladi).
Baza (eski v1.3.1) T16 `natija_hududlar/metrikalar.csv` ni raqamma-raqam takrorladi.

## Tuzatish (2026-12-22, keyin qo'shildi)
T19 dagi o'tkazish qoidasi (S3|N chegarasida μ = 0, Excel "Izoh" varag'i) juda qattiq. Shu Excelning o'zidagi GAEZ v4 qatorlari (makkajo'xori 6-6, sholi 6-7-jadval) ALUES chegaralariga 90 / 70 / 50 ball beradi: EC 4/6/8 va 2/4/6, ESP 15/20/25 va 20/30/40, pH yuqori tomon 7.8/8.2/8.5. OC = 0 da ham ball 50. Ya'ni S3|N nuqtasida ball 50, 0 emas.
Oqibati: A variantdagi past ballar (sholi, kartoshka, beda; Samarqandda karbonatsiz g'o'za 22) va "Sys chegaralari o'zbek sholizorlarini mos emas deydi" xulosasi qisman shu qoidaning natijasi, ularga tayanilmasin. Moslik faqat makkajo'xori va sholida tekshirilgan, boshqa ekinlarda GAEZ v4 jadvali yo'q.

## T19: sinov qoidalari
- Manba: `ekin_tuproq_talablari.xlsx` (Sys 1993/ALUES, Ayers-Westcot FAO 29, AbdelRahman 2025). Excel repoga kiritilmagan (`Pilot_skript/`).
- Almashtiriladigan omillar: pH, gumus (OC % = SOC g/kg / 10), ECe (HWSD `ec`), ESP (HWSD `esp`, yangi omil), tekstura.
- O'tkazish Excel "Izoh" varag'idagi qoida bo'yicha: pH trapetsiya (a=N|S3, b=S2|S1, c=S1|S2, d=S3|N); OC o'suvchi; ECe, ESP kamayuvchi (1 gacha S1|S2, 0 da S3|N).
- A variant: Sys/ALUES hamma joyda; OC uchun karbonatli tuproq qatori (g'o'za, bug'doy, makkajo'xori), sholi/kartoshka/bedada umumiy qator. `A_oc_karbonatsiz`: karbonatsiz qator. `B_ece_fao`: ECe Maas-Hoffman (FAO 29).
- Metrika: kalibrlash.py, test qismi, blok-bootstrap 200, teng 0.5, γ har variantda qayta tanlangan.

### Bo'sh qiymatlar (to'ldirilmadi)
| Omil | Ekin | Nima qoldi |
|---|---|---|
| tekstura | g'o'za, sholi, kartoshka, beda | eski μ (Talipov) qoldi, hamma nuqtada |
| tekstura | kuzgi bug'doy, `silty clay loam` (SiCL bug'doy sinflarida yo'q) | eski μ qoldi: 165 qator (Xorazm, Samarqand) |
| ESP | g'o'za (Sys da ESP qatori yo'q) | omil chiqarildi (eski qiymat yo'q) |
| tekstura | `clay`, `sand` (belgi noaniq) | kiritilmagan, uchramadi |

Tekstura: makkajo'xori va bug'doyda faqat S1 sinfi uchradi (μ=1), S2/S3/N uchun μ taxmini (2/3, 1/3, 0) natijaga ta'sir qilmadi.

### nuqta_ichi (gibrid, test qismi) va chastota
| Variant | Farg'ona 2015 | Farg'ona 2016 | Xorazm 2015 | Samarqand 2016 |
|---|---|---|---|---|
| eski v1.3.1 | 0.541 | 0.502 | 0.474 | 0.470 |
| A (Sys, OC karbonatli) | 0.715 | 0.631 | 0.637 | 0.682 |
| A, OC karbonatsiz | 0.704 | 0.635 | 0.632 | 0.614 |
| B (ECe FAO) | 0.696 | 0.662 | 0.671 | 0.711 |
| chastota (bazaviy) | 0.622 | 0.717 | 0.695 | 0.734 |
| A − chastota [95% oraliq] | +0.09 [−0.36, 0.37] | −0.09 [−0.20, 0.08] | −0.06 [−0.14, 0.00] | −0.05 [−0.21, 0.06] |

Eski modelda gibrid − chastota Farg'ona 2016, Xorazm, Samarqandda manfiy va oraliq 0 ni qamramagan edi (−0.22, −0.22, −0.26). A da oraliq hamma hududda 0 ni qamraydi (Xorazmda chegarada).

### Omil-omil ajratish (faqat bitta omil almashtirilgan)
| Almashtirilgan | Farg'ona 2015 | Farg'ona 2016 | Xorazm 2015 | Samarqand 2016 |
|---|---|---|---|---|
| faqat pH | 0.515 | 0.614 | 0.655 | 0.559 |
| faqat gumus (OC) | 0.763 | 0.519 | 0.663 | 0.668 |
| faqat ECe | 0.652 | 0.491 | 0.557 | 0.498 |
| faqat ESP | 0.526 | 0.481 | 0.474 | 0.468 |
| faqat tekstura | 0.615 | 0.612 | 0.474 | 0.509 |

Ekinlar ballari farqi (6 ekin S oralig'i < 2 bo'lgan nuqtalar ulushi, o'z ta'rifim; T18 dagi 85%/78% ta'rifi repoda yo'q va aynan takrorlanmadi): eski modelda Farg'ona 2015 0.71, 2016 0.91, Xorazm 0.00, Samarqand 0.55; A da hamma hududda 0.00.

### Ehtiyot qilinadigan joylar
1. Yaxshilanishning katta qismi sholi, kartoshka va bedaning ballari pasayishidan: A da sholi, kartoshka medianasi Farg'ona 2016 da 80–84 (g'o'za 95, bug'doy va makkajo'xori 100), Samarqandda 46–47 (g'o'za 97). Sababi: pH (kartoshka c=7.0, d=8.2) va OC (sholi 0.7–1.5, kartoshka/beda 0.7–1.2). Kuzatilgan sholi nuqtalarida nuqta_ichi pasaydi: Farg'ona 2016 da 0.60 → 0.10, Xorazmda 0.90 → 0.00. Ya'ni Sys chegaralari o'zbek sholizorlarini "mos emas" deydi.
2. OC qatori tanlovi natijani o'zgartiradi (Samarqandda g'o'za S medianasi karbonatli 97, karbonatsiz 22). Karbonatli qator g'o'za/bug'doy/makkajo'xorida bor, sholi/kartoshka/bedada yo'q: bu qatorlar bir xil emas. Tuproq karbonatliligi ma'lumotda yo'q.
3. ECe va ESP (HWSD) har hududda deyarli o'zgarmas (Farg'ona ec 2.481, Xorazm 4.95): ekinlar tartibi nuqtalar bo'yicha bir xil, faqat ekinlar orasida farq.
4. Sys va FAO ECe chegaralari keskin farq qiladi (Excel "Ziddiyatlar"), A va B natijalari yaqin, lekin ekinlar ballari boshqacha (bug'doy Xorazmda 81 va 100).

## T20: GAEZ v5 bilan solishtirish
GAEZ: `gs://fao-gismgr-gaez-v5-data`, RES05, 30 arc-sekund, 2001–2020, AgERA5, sug'oriladigan yuqori input (HILM). SI = `SXX30AS` (0–10000, /100), hosil = `YCX30AS` (kg/ha). Qatlam ta'rifi hujjatdan tasdiqlanmadi (qatlam nomi Humoyun ko'rsatmasi bo'yicha). Ekin kodlari: COT, WHE (bug'doy kuzgi/bahorgi ajratilmagan), MZE, RCW (suvli sholi), WPO, ALF. Nodata None.
Hosil ekinlar aro solishtirilmaydi: nisbiy hosil = 100·hosil / (ekin hosilining 95-persentili, 4 hududdagi barcha nuqtalar). Bu normallash mening tanlovim.

### nuqta_ichi (test qismi)
| Model | Farg'ona 2015 | Farg'ona 2016 | Xorazm 2015 | Samarqand 2016 |
|---|---|---|---|---|
| gibrid eski | 0.541 | 0.502 | 0.474 | 0.470 |
| gibrid A | 0.715 | 0.631 | 0.637 | 0.682 |
| GAEZ SI | 0.600 | 0.619 | 0.652 | 0.609 |
| GAEZ nisbiy hosil | 0.548 | 0.522 | 0.619 | 0.489 |
| chastota | 0.622 | 0.717 | 0.695 | 0.734 |
| eski − GAEZ SI [oraliq] | −0.06 [−0.22, 0.21] | −0.12 [−0.20, −0.06] | −0.18 [−0.28, −0.07] | −0.14 [−0.23, −0.03] |
| A − GAEZ SI [oraliq] | +0.12 [−0.17, 0.26] | +0.01 [−0.20, 0.18] | −0.01 [−0.09, 0.08] | +0.07 [0.00, 0.16] |
| A − GAEZ hosil [oraliq] | +0.17 [−0.25, 0.37] | +0.11 [−0.30, 0.43] | +0.02 [−0.08, 0.11] | +0.19 [0.11, 0.30] |

- GAEZ SI Farg'onada g'o'za, bug'doy, makkajo'xori va beda uchun (deyarli) bir xil: 4 ekin SI farqi < 0.5 bo'lgan nuqtalar 97% (2015) va 93% (2016). Xorazmda 3%, Samarqandda 56%. SI ning o'rtacha qiymati Farg'onada 71.8–73.1 (g'o'za, bug'doy, makkajo'xori, beda), sholi 70, kartoshka 52.
- Eski model GAEZ SI dan 3 hududda ishonchli past (oraliq 0 ni qamramaydi). A GAEZ SI dan statistik farq qilmaydi (Samarqandda chegarada, +0.07).
- GAEZ SI va hosil ham chastotadan yuqori emas (Samarqand hosil − chastota −0.25 [−0.49, −0.05]).
- Ekin ichida nuqtalar bo'yicha Spearman (model S va GAEZ): zaif va ishorasi turlicha (−0.4…+0.6). Farg'ona 2016 (n=154) da A bilan SI korrelyatsiyasi −0.24…+0.22: modellar nuqtalarni bir xil tartiblamaydi. Xorazmda eski modelda S nuqtalar bo'yicha o'zgarmas, korrelyatsiya aniqlanmaydi.

## Ochiq savollar (Humoyun qarori)
1. OC uchun karbonatli yoki karbonatsiz qator? Karbonatlilik ma'lumoti yo'q.
2. Sys (S1–S3 chegaralari) ECe uchun yoki FAO (Maas-Hoffman) yoki hozirgi Duxovniy jadvali?
3. Sholi uchun Sys pH va OC chegaralari kuzatuvga zid: sholini alohida (suv ostida) ko'rish kerakmi?
4. Tekstura sinflari uchun μ (S1=1, S2=2/3, S3=1/3, N=0) taxmin; hozir ta'sir qilmaydi, lekin kerak bo'lsa manba kerak.
5. ESP g'o'za uchun jadvalda yo'q: omil chiqarilsa vaznlar farq qiladi.
6. `ekin_tuproq_talablari.xlsx` ni repoga (masalan `docs/manbalar/`) kiritaymi?
