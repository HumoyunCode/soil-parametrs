---
name: moslik-modeli
description: Ekin moslik modeli (S_final, a'zolik funksiyalari, vaznlar, K_hard, Libix) va uning o'zgarmas qoidalari. ekin_tavsiya.py, iqlim_model.py yoki yangi omil (masalan EC) bilan ishlaganda, yoki natija raqamlarini tushuntirishda ishlat.
---

# Moslik modeli: qisqa ma'lumotnoma

## Formula (platforma)
- mu_i ∈ [0,1] — har omil uchun a'zolik darajasi.
- Sim_w = Σ(w_i·mu_i) / ( sqrt(Σ w_i·mu_i²) · sqrt(Σ w_i) ). Bu ideal vektor [1,…,1] bilan vaznli kosinus.
- Λ = min(mu_i) — Libix minimumi.
- S_final = K_hard · Sim_w · Λ^γ, bunda γ = `GAMMA` = 0,3.

## Omillar va konstantalar (manba: kod, o'zgartirish faqat Humoyun tasdig'i bilan)
| Omil | Funksiya | Joyi |
|---|---|---|
| pH | trapesiya (b, c) ± `PH_CHEKKA`=1,0 | `ekin_tavsiya.trapesiya`, `EKINLAR[..]["ph"]` |
| Gumus | o'suvchi: x_krit = 0,5·x_opt | `ekin_tavsiya.osuvchi`, `GUMUS_KRIT_NISBAT` |
| Tekstura | USDA → milliy sinf → masofa balli 1,0 / 0,6 / 0,2 | `usda_sinf`, `TEKSTURA_BALL` |
| Harorat, sovuqsiz davr, suv | FAO EcoCrop trapesiyasi | `iqlim_model.iqlim_mulari`, `EKIN_IQLIM` |

- Vaznlar faqat tuproq bo'yicha: `VAZNLAR` (pH 0,4 / gumus 0,3 / tekstura 0,3).
- Vaznlar iqlim bilan: `IQLIM_VAZNLAR`. Mavjud omillar bo'yicha qayta normallanadi.
- K_hard = 0 bo'ladi, agar mu_pH = 0, yoki mu_harorat = 0, yoki sezgir ekinda mu_sovuqsiz = 0 bo'lsa.
- Holat chegaralari: S ≥ 0,80 optimal, ≥ 0,50 o'rtacha, < 0,50 kam, K_hard = 0 bo'lsa rad.
- Profil: 0–30 sm, qatlam qalinligi bo'yicha vaznli o'rtacha. SOC → gumus: soc/10·1,724.

## O'zgarmas qoidalar
1. To'qima qiymat yo'q. Ob-havo yoki EC bo'lmasa, o'sha omil tushirib qoldiriladi va aniq xabar beriladi.
2. Sug'oriladigan yerda suv omili 1,0, lalmida yog'in bo'yicha.
3. Yangi omil qo'shilsa, bir vaqtda yangilanadi:
   - vaznlar (ikkala lug'at);
   - K_hard ro'yxati (kerak bo'lsa);
   - `EkinNatija.to_dict`;
   - frontend (`static/js/app.js`) va uning testlari;
   - `README.md`, `CLAUDE.md` (1 qator);
   - `docs/AGRONOM.md` (tasdiq kerak qiymatlar).
4. Raqamli o'zgarish (vazn, chegara, γ) maqola natijalarini o'zgartiradi. `docs/bosqichlar/00_YOL_XARITASI.md` ga yozing.

## Maqoladagi muqobil ko'rsatkich (platformada hozircha yo'q)
- z_j = (x_j − m_j)/h_j, bunda m_j — diapazon o'rtasi, h_j — yarim kengligi. Natija [-1;1] oralig'ida.
- C_w — vaznli kosinus.
- S = 1 − ½·Σ w_j·|p_j − r_j|.
- H = 0,5·C_w + 0,5·(2S − 1).
- Bu faqat `scripts/maqola_hisob.py` da hisoblanadi (3-bosqich), veb-ilovaga qo'shilmaydi.
