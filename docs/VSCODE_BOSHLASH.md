# VS Code'da ishga tushirish

## Tayyorgarlik (bir marta)
0. Agent, skill va sozlama fayllari `claude-sozlamalar\` papkasida turibdi, ularni `.claude\` ga ko'chirish kerak. VS Code terminalida (PowerShell, loyiha papkasida):
   ```powershell
   New-Item -ItemType Directory -Force .claude | Out-Null
   Copy-Item -Recurse -Force claude-sozlamalar\* .claude\
   Get-ChildItem -Recurse .claude | Select-Object FullName
   ```
   7 ta fayl ko'rinsa, `claude-sozlamalar\` ni o'chirsangiz bo'ladi.
1. VS Code'da `D:\PhD-ishi\soil-parametrs` papkasini oching va Claude Code'ni ishga tushiring. Agar Claude Code ko'chirishdan oldin ochilgan bo'lsa, qayta ishga tushiring.
2. `/agents` buyrug'i bilan tekshiring: `rejalovchi`, `dasturchi`, `tekshiruvchi` ko'rinishi kerak.
3. `/model` buyrug'i bilan asosiy sessiya `claude-opus-5-5` ekanini tekshiring. Effort `medium` bo'lishi kerak.

## Birinchi prompt (nusxa oling)
```
AGENTS.md qoidalariga qat'iy amal qil. docs/bosqichlar/00_YOL_XARITASI.md ni o'qi va 00-bosqichdan boshla (/bosqich 00).
Rejani 5 qatorgacha ko'rsat va tasdig'imni kut. Kodni faqat dasturchi agenti yozadi.
```

## Keyingi bosqichlar uchun
```
/bosqich 01
```
Bosqich tugagach `/clear` qiling, so'ng keyingisini boshlang.

## Bosqich ochiq savolda to'xtasa
Javobni shu shaklda yozing:
```
02-bosqich javoblar: 1) EC chegaralari: ... 2) vaznlar: ... 3) ...
```
Boshqaruvchi javoblarni bosqich fayliga yozib, ishni davom ettiradi.
