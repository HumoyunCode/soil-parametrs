# T26: gibrid model v2 kodi

Asos: `docs/MODEL.md` v2.1 (Humoyun tasdiqladi, 2026-12-22). Kosinus va v1 (`gibrid_model.py`, `ekin_parametrlari.py`, `gibrid_tavsiya.py`, v1.3.1 JSON) natijasi O'ZGARMAYDI: ular taqqoslash uchun qoladi.

| Fayl | Vazifa |
|---|---|
| `scripts/t26_v2_parametrlar.py` | manba fayllardan `data/ekin_parametrlari_v2.json` ni quradi (qo'lda raqam ko'chirilmaydi) |
| `gibrid_v2.py` | μ funksiyalari, ball (γ = 1), sinf, taqqoslash modellari (γ = 0, 0.5, Khiddir, Storie) |
| `gibrid_v2_tavsiya.py` | portal qatlami: ball, "yaxshilash mumkin", ogohlantirishlar |
| `main.py` | `/api/recommend?model=gibrid_v2` |
| `static/` | "Gibrid v2" tugmasi va izohlar (uz, en) |

Qabul mezoni: 14 ekin parametri `MODEL.md` jadvali bilan bir xil; eski testlar o'zgarmasdan o'tadi; hamma test o'tadi.
