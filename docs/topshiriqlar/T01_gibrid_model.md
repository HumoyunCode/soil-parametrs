# T01: `gibrid_model.py` (yangi model yadrosi)

## Maqsad
`docs/MODEL.md` dagi formulalarni sof funksiyalar ko'rinishida yozish. Funksiyalarda I/O, tarmoq yoki global holat bo'lmaydi. Bu topshiriqda boshqa fayllarga TEGILMAYDI: `ekin_tavsiya.py`, `main.py`, `iqlim_model.py`, frontend.

## Yaratiladigan fayllar
- `gibrid_model.py`
- `tests/test_gibrid_model.py`

## Funksiyalar
```python
trapetsiya(x, a, b, c, d) -> float | None        # x None bo'lsa None; avval b<=x<=c tekshiriladi (μ=1), keyin chekkalar
osuvchi(x, a, b) -> float | None                 # x<=a: 0, x>=b: 1, oraliqda chiziqli
maas_hoffman(ec, t, b) -> float | None           # ec<=t: 1; aks holda max(0, 1-b*(ec-t)/100); t yoki b None bo'lsa None

agregat(mu: dict[str, float|None],
        w: dict[str, float],
        gamma: float,
        veto: set[str],
        eps: float = 0.05) -> dict
```

`agregat` qaytaradi:
```python
{
  "S": float,                     # 0..100, 2 xona aniqlikda yaxlitlanmasin
  "K": 0 | 1,
  "veto_sababi": str | None,      # μ=0 bo'lgan birinchi veto omili nomi
  "min_omil": str | None,
  "wgm": float | None,
  "vaznlar": dict,                # qayta normallangan, faqat mavjud omillar
  "yoq_omillar": list[str],       # μ None bo'lganlar
}
```

**Qoidalar:**
1. μ None bo'lgan omillar chiqariladi, qolgan vaznlar Σ = 1 bo'ladigan qilib normallanadi.
2. Veto omillaridan birida μ = 0 bo'lsa: K = 0, S = 0, `veto_sababi` to'ldiriladi.
3. Veto bo'lmagan omillarda μ' = max(μ, eps). Veto omillari o'zgartirilmaydi.
4. `WGM = Π μ'^w`, hisob `exp(Σ w·ln μ')` orqali bajariladi.
5. `S = 100 · K · min(μ')^gamma · WGM^(1−gamma)`.
6. Hamma omil None bo'lsa: S = None, K = None, xato ko'tarilmaydi.
7. `gamma` [0, 1] oralig'idan tashqarida bo'lsa yoki vazn manfiy bo'lsa: `ValueError`.

```python
teng_ball_kaliti(qiymatlar: dict[str, float|None],
                 chegaralar: dict[str, tuple[a, b, c, d]]) -> float | None
# D = o'rtacha(|x - m| / (c - b)),  m = (b + c)/2;  faqat x bor va c > b bo'lgan omillar bo'yicha
# hech bir omil mos kelmasa None

tartiblash(natijalar: list[dict]) -> list[dict]
# har bir element: {"ekin", "S", "D"}
# S kamayish tartibida; S farqi < 0.5 bo'lgan qo'shni ekinlar D o'sish tartibida
# S None bo'lganlar oxirida turadi
```

## Testlar (`tests/test_gibrid_model.py`)
| № | Holat | Kirish | Kutilgan natija |
|---|---|---|---|
| 1 | trapetsiya, oddiy | x = 7.8, (4.5, 5.5, 7.0, 8.5) | 0.4667 (±1e-4) |
| 2 | trapetsiya, chegara | x = a, x = b, x = c, x = d | 0, 1, 1, 0 |
| 3 | trapetsiya, b = a | x = a, (5, 5, 7, 8) | 1 (nolga bo'linish yo'q) |
| 4 | maas_hoffman | ec = 10, t = 7.7, b = 5.2 | 0.8804 |
| 5 | maas_hoffman, nol | ec = 20, t = 1.7, b = 12 | 0.0 |
| 6 | maas_hoffman, t None | — | None |
| 7 | 9-namuna, makkajo'xori | μ = {pH 0.667, gumus 0.876, tekstura 0.6}, w = {0.4, 0.3, 0.3}, veto = {pH} | γ = 0 → 70.12; γ = 0.3 → 66.92; γ = 0.5 → 64.86; γ = 1 → 60.00 (±0.01) |
| 8 | 9-namuna, g'o'za | μ = {1, 1, 0.6} | γ = 0 → 85.79; γ = 0.3 → 77.065; γ = 0.5 → 71.75; γ = 1 → 60.00 |
| 9 | veto | μ_pH = 0 | S = 0, K = 0, veto_sababi = "pH" |
| 10 | veto bo'lmagan nol | μ_gumus = 0, qolganlari 1, γ = 0, w = 0.4/0.3/0.3 | S = 100·0.05^0.3 = 40.71 |
| 11 | omil yo'q | μ_EC = None, w = {pH .3, gumus .25, tekstura .25, EC .2} | vaznlar 0.375 / 0.3125 / 0.3125, "EC" `yoq_omillar` ichida |
| 12 | hammasi None | — | S = None, xato ko'tarilmaydi |
| 13 | ideal yer | hamma μ = 1 | S = 100 (har qanday γ da) |
| 14 | monotonlik | 200 ta tasodifiy μ (seed = 1), bitta μ ni oshirish | S kamaymaydi |
| 15 | xato kirish | γ = 1.2 yoki w < 0 | `ValueError` |
| 16 | teng ballar | S = 100 va 99.8; D = 0.4 va 0.1 | ikkinchi ekin birinchi o'ringa chiqadi |

## Qabul mezoni
- `python -m pytest tests/test_gibrid_model.py -q`: hamma testlar o'tadi.
- `python -m pytest -q`: eski testlar soni kamaymaydi.
- `docs/YOL_XARITASI.md` da T01 holati yangilanadi.
- Commit: `T01: gibrid_model yadrosi`.
