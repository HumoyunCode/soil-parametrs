# 01. Tekstura nomuvofiqligini tuzatish

## Muammo
Bitta javobda ikki xil tekstura chiqadi. Namuna 1 (40.34091, 71.24877):
- `assessment.texture.usda` = "Loam". Uni `soil_service.classify_texture` 0–5 sm qatlam bo'yicha hisoblaydi (`interpret_soil_parameters`, ~253-qator).
- `weighted_profile.usda` = "clay loam". Model `ekin_tavsiya.usda_sinf` orqali 0–30 sm vaznli profil bo'yicha hisoblaydi.

Bundan tashqari `classify_texture` USDA uchburchagidan farq qiladi. Masalan "sandy clay loam" uchun gil 27% dan boshlanadi, USDA da esa 20–35%.

## Maqsad
Ekranda ham, modelda ham bitta tekstura bo'lsin: 0–30 sm vaznli profil, `ekin_tavsiya.usda_sinf`.

## Qadamlar
1. `interpret_soil_parameters`: `texture_info` ni `ekin_tavsiya.profil_tayyorla` natijasidan (`usda`, `milliy_sinf`, `milliy_nom`) olish. Javob kalitlari (`usda`, `uz`, `category`) saqlansin, frontend buzilmasin.
2. `classify_texture`: o'chirmaslik (testlar yoki CSV ishlatishi mumkin). Ichini `usda_sinf` ga yo'naltirish yoki "eskirgan" deb belgilash. Qaysi biri: boshqaruvchi `Grep` natijasiga qarab tanlaydi.
3. pH va gumus bahosi ham 0–30 sm profildan olinsin. Hozir pH 15–30 sm qatlamdan, gumus 0–5 sm qatlamdan olinadi. **Bu o'zgarish ekrandagi baholarni o'zgartiradi, Humoyun tasdiqlaydi.**

## Testlar
- Oddiy: namuna 1 qatlamlari → `texture.usda` va `weighted_profile.usda` ikkalasi "clay loam".
- Chegaraviy: sinf chegarasidagi qiymat (gil = 27,0) ikki joyda bir xil sinf.
- Xato: 0–30 sm qatlam yetishmasa (raster `None`) → `texture` = `None`, istisno yo'q.

## Qabul mezoni
Barcha testlar o'tadi. `tests/js/run_app_tests.js` ham o'tadi.
