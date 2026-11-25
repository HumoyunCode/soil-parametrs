# T02: parametrlar yuklovchisi va a'zolik funksiyalari

## Maqsad
`data/ekin_parametrlari.json` (tayyor, Claude yozgan) ni o'qish va har bir ekin uchun omillarning μ qiymatlarini hisoblash. Funksiyalar T01 dagi `gibrid_model.py` ga tayanadi.

Bu topshiriqda quyidagi fayllarga TEGILMAYDI: `ekin_tavsiya.py`, `main.py`, `iqlim_model.py`, frontend, JSON qiymatlari. JSON'dagi qiymat noto'g'ri ko'rinsa, o'zgartirmang, savol bering.

## Yaratiladigan fayllar
- `ekin_parametrlari.py`
- `tests/test_ekin_parametrlari.py`

## Funksiyalar
```python
yukla(path="data/ekin_parametrlari.json") -> dict
# Tekshiruvlar (buzilsa ValueError, xabarda ekin va maydon nomi):
#   - har bir ekinda ph, harorat, ec, gmin kalitlari bor
#   - ph va harorat: a <= b <= c <= d (None bo'lmasa)
#   - har bir ph/harorat/ec da "manba" bo'sh emas
#   - oylar 1..12 oralig'ida
# Natija keshlanadi (bir marta o'qiladi)

gumus_foiz(soc_g_kg) -> float | None          # soc * 1.724 / 10
mu_gumus(gumus_foiz) -> float | None           # umumiy.gumus jadvali: gumus <= chegara bo'lgan birinchi qator
mu_tekstura(milliy_sinf: int) -> float | None  # umumiy.tekstura.milliy_sinf_ball; 1-3 -> None

harorat_oylari(ekin, takroriy: bool = False) -> list[int]
# takroriy=True va "oylar_takroriy" bo'lsa o'shani qaytaradi, aks holda "oylar"

ekin_mu(ekin: str, q: dict, takroriy: bool = False) -> dict
# q = {"ph", "soc_g_kg", "milliy_sinf", "ec", "t_mavsum", "sovuqsiz_kun"} (har biri None bo'lishi mumkin)
# qaytaradi: {"ph", "gumus", "tekstura", "ec", "harorat", "sovuqsiz"} -> μ yoki None
#   ph       = gibrid_model.trapetsiya(q["ph"], a, b, c, d)
#   gumus    = mu_gumus(gumus_foiz(q["soc_g_kg"]))
#   tekstura = mu_tekstura(q["milliy_sinf"])
#   ec       = gibrid_model.maas_hoffman(q["ec"], t, b)   # t yoki b None -> None
#   harorat  = gibrid_model.trapetsiya(q["t_mavsum"], a, b, c, d)
#   sovuqsiz = sovuq_sezgir True bo'lsa osuvchi(q["sovuqsiz_kun"], 0.5*gmin, gmin), aks holda None
# Noma'lum ekin -> KeyError

VETO = {"ph", "ec", "harorat"}
```

## Testlar
| № | Holat | Kirish | Kutilgan natija |
|---|---|---|---|
| 1 | yuklash | haqiqiy JSON | 7 ta ekin, xato yo'q |
| 2 | buzilgan tartib | ph c < b bo'lgan vaqtinchalik JSON (`tmp_path`) | `ValueError`, xabarda ekin nomi bor |
| 3 | manba yo'q | ph.manba = "" | `ValueError` |
| 4 | gumus o'tkazish | soc = 5.8 | gumus_foiz = 1.0 (±0.001) |
| 5 | mu_gumus chegaralari | 0.3; 0.31; 0.7; 1.0; 1.05; 1.3; 1.31 | 0.4; 0.5; 0.6; 0.8; 0.9; 0.9; 1.0 |
| 6 | mu_gumus None | None | None |
| 7 | mu_tekstura | 2; 4; 5; 7 | None; 0.8; 1.0; 0.7 |
| 8 | pH, g'o'za | ph = 8.2 | 0.8667 |
| 9 | pH, sholi | ph = 7.8 | 0.75 |
| 10 | olma EC | ec = 3 | ec = None |
| 11 | takroriy oylar | makkajo'xori, takroriy=True | [7, 8, 9, 10] |
| 12 | takroriy bo'lmagan ekin | g'o'za, takroriy=True | [4, 5, 6, 7, 8, 9] |
| 13 | sovuqsiz | kartoshka, sovuqsiz_kun = 45 | 0.0 (0.5·90 = 45) |
| 14 | sovuq_sezgir None | sholi | sovuqsiz = None |
| 15 | integratsiya | 9-namuna turi: g'o'za, ph 7.8, soc 8.0, milliy_sinf 5, ec 1.0, t_mavsum 24 | ph, gumus, tekstura, ec, harorat μ = 1.0, sovuqsiz = None; `gibrid_model.agregat(..., gamma=0.3)` S = 100 |

## Qabul mezoni
- `python -m pytest tests/test_ekin_parametrlari.py -q`: hamma testlar o'tadi.
- `python -m pytest -q`: umumiy testlar soni kamaymaydi.
- `docs/YOL_XARITASI.md` da T02 holati yangilanadi.
- Commit: `T02: ekin parametrlari yuklovchisi`.
