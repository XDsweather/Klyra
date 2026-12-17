# Klyra Business v0.0.1 — Demo Data (`data/`)

Ushbu papka jonli demo va oflayn testlar uchun tayyor ma'lumotlar to'plamini saqlaydi.

## 1. Biznes kataloglari (`.xlsx`)

1-varaq (Sheet 1) ustunlari shartnomaga muvofiq qat'iy tartibda:
`name | category | price | stock | description` (`price` — so'mda butun son).

- **`store_clothes.xlsx`** — *"Navoiy Style"* kiyim do'koni uchun 15 ta mahsulot.
  - Demo savoli uchun `"Qora kurtka (M)"`, `"Qora kurtka (L)"`, `"Qora kurtka (XL)"` (420 000 so'm) kiritilgan.
- **`cafe_menu.xlsx`** — *"Navoiy Oshxonasi"* kafesi uchun 15 ta taom va ichimlik.
  - Universal onboarding almashinuvi (do'kondan kafega 60 soniyada o'tish) uchun `"Lag'mon"`, `"Osh"`, `"Somsa"` va boshqa milliy taomlar kiritilgan.

## 2. Korxona arxivi (`archive/`)

Rolga asoslangan RAG (Archive agent) testi uchun 3 ta **to'liq o'ylab topilgan (namuna)** korxona hujjati (barcha kompaniya va shaxs nomlari soxta):

| Fayl | Tavsiya etilgan `access_roles` | Namuna savollar |
|---|---|---|
| `archive/ichki_mehnat_tartibi.docx` | `owner,manager,warehouse,staff` | *"Mehnat ta'tili necha kun?"* → **21 ish kuni** (2-bet) |
| `archive/buyruq_042_ombor_nazorati.docx` | `owner,manager,warehouse` | *"Minimal zaxira chegarasi necha foiz?"* → **15%** (1-bet) |
| `archive/yetkazib_berish_shartnomasi_118.docx` | `owner,manager` | *"To'lov muddati necha bank kuni?"* → **15 bank kuni** (2-bet) |

## 3. Video demo fayli (`demo_camera.mp4`)

> **Eslatma (jamoa uchun):** `data/demo_camera.mp4` jamoa tomonidan alohida yozib olinishi kerak (repo ichiga qo'lda joylashtiriladi).
> `DEMO_MODE=true` rejimida `camera_worker.py` ushbu videodan foydalanadi.
> Tavsiya: 10–15 soniyalik 720p MP4 video (xodimning himoya kaskasi/jiletisiz kadrga kirishi sahnasi).
