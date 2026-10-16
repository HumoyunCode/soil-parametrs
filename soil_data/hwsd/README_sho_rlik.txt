O'zbekiston sho'rlanish bazasi (HWSD v2.0 asosida)
Manba: FAO/IIASA Harmonized World Soil Database v2.0 (HWSD2.bil raster va HWSD2.mdb jadvali), 30 arc-sekund (~1 km).

Fayllar:
1) uzb_hwsd_smu.npy  - uint16 massiv (1080 qator x 2160 ustun). Har bir piksel = tuproq birligi ID (smu_id). 65535 = ma'lumot yo'q (suv, ko'l, chet).
   Hudud: lat 37.0-46.0, lon 55.5-73.5.
2) uzb_hwsd_smu.json - georeference: ulx_center, uly_center (yuqori-chap piksel markazi), dx, dy.
   Indeks: row = round((uly_center - lat)/dy), col = round((lon - ulx_center)/dx)
3) hwsd_sho_rlik_smu.csv - har bir smu_id uchun:
   ec_d1_0_20, ec_d2_20_40 : elektr o'tkazuvchanlik, dS/m (komponent ulushi SHARE bo'yicha vaznlangan, manfiy = ma'lumot yo'q chiqarib tashlangan)
   esp_d1, esp_d2          : almashinuvchi natriy foizi, %
   ec_0_30, esp_0_30       : 0-30 sm uchun (0-20 sm og'irligi 20, 20-40 sm dan 10 sm)
   valid_share_pct         : EC ma'lum komponentlar ulushi, %
   nodata_share_pct        : EC ma'lum bo'lmagan komponentlar ulushi, %
   saline_share_pct_ec_ge_4: EC >= 4 dS/m bo'lgan komponentlar ulushi (sho'rlangan qism), %
   max_component_ec        : eng yuqori komponent EC si
Eslatma:
 - 16 ta smu_id uchun ec_0_30 bo'sh (masalan shahar, smu 7001): eng yaqin ma'lumotli katakka o'tish kerak, masofani (km) ko'rsating.
 - Qiymatlar xarita birligi o'rtachasi, laboratoriya o'lchovi emas. EC sinf darajasida (0,1,2,3,14,16,32 dS/m).
 - Havola: FAO & IIASA (2023). Harmonized World Soil Database version 2.0. Rome and Laxenburg.
