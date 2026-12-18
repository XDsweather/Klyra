# Klyra Business v0.0.1 — Frontend Notes (`NOTES_FRONTEND.md`)

## 1. Open-Source Dependencies & Skills
- **Vendored libraries (zero runtime CDN):** See [THIRD_PARTY.md](THIRD_PARTY.md) (`lucide-static@0.468.0` ISC, `qrcode-generator@1.4.4` MIT, `@fontsource/manrope@5.2.5` OFL-1.1, `@fontsource/jetbrains-mono@5.2.5` OFL-1.1).
- **Global skills installed in `%USERPROFILE%\.gemini\config\skills\`:** `frontend-design`, `web-design-guidelines`, `xlsx`, `docx`.

## 2. Round 2 Features & Minimalist Cleanup
- **Zero Emojis (verified = 0):** Replaced all emojis across `static/` and `pitch/` with 60 local Lucide SVG symbols (`static/vendor/icons.svg`, `pitch/vendor/icons.svg`, `pitch/vendor/icons-inline.js`, `static/js/icons.js`).
  - Agent circle badges with distinct subtle tints per agent: `manager=crown` (violet), `sales=message-circle` (blue), `marketing=megaphone` (pink), `vision=cctv` (teal), `warehouse=package` (amber), `archive=library` (indigo), `reporter=bar-chart-3` (green), `guard=shield` (red).
  - Status icons: `done=check-circle` (green), `verifying=loader` (spinning amber), `failed=x-circle` (red), `blocked=shield-alert` (red), `needs_approval=clock` (violet), `fallback=zap-off` (amber).
- **Swiss International Black & White Style:**
  - Pure white `#ffffff` paper base, `#f7f7f5` architectural surfaces, `#0a0a0a` ink & inverted monochrome accents, crisp `1px solid #dfdfd9` grid hairlines, sharp `2px–4px` corner geometry, and high-contrast semantic ink (`#14532d`/`#92400e`/`#991b1b`) across both `static/` and `pitch/`.
- **Honest Demo vs. Live Separation:**
  - **Mock mode (`static/js/mock-data.js`):** Minimal dev fallback (`3` feed rows, `1` approval, `1` alert, `2` orders with fictional `"Mijoz A"` / `"Mijoz B"` and masked phones `+998 •• ••• •• 12`); displays persistent amber banner `"Demo rejim — ma'lumotlar namunaviy"` (`RU`: `"Демо-режим — пример данных"`) on every page. All invented numbers (`18`, `6,84 mln`, `96%`, `759ms`, `RTX 5060 Ti`, `192.168.1.42`) removed.
  - **Live mode (`/?live`):** KPIs, `"Jonli ko'rsatkichlar"` (`GET /api/demo/metrics`), feed, alerts, and orders come strictly from the backend API; unknown fields render `"—"`; `"Tejalgan vaqt (taxminiy)"` explicitly marks the backend 3 min/task estimate; empty panels show icon + localized empty message (e.g. `"Hali buyurtma yo'q"`).
  - **Tariffs (`static/tariffs.html`):** Replaced `{NARX}` with `"Narx: pilotdan keyin"`.
- **Dashboard (`static/index.html`, `dashboard.js`):**
  - Title `"Boshqaruv paneli"` (no subtitle), 4 KPI cards (`Buyurtmalar`, `Tushum` compact `"6,84 mln so'm"`, `Tekshirilgan`, `Bloklangan hujumlar`) + mini stats (`Ogohlantirishlar`, `Tejalgan vaqt`).
  - **`GET /api/demo/metrics`:** Renders compact `"Jonli ko'rsatkichlar"` card (`avg_response_ms`, `verified_pct`, `retries`, `model` / `host`, amber `zap-off` badge on fallback).
  - **`POST /api/demo/simulate`:** Hidden simulator panel toggled with key **`D`** (works in both live and mock modes) for `no_helmet`, `no_vest`, `restricted_zone`, `injection`, `order`, `low_stock`.
  - **Approvals:** Uzbek action labels (`publish_post="Post joylash"`, `discount="Chegirma"`, `refund="Pul qaytarish"`, `change_price="Narx o'zgartirish"`, `draft_document="Hujjat loyihasi"`, `bulk_message="Ommaviy xabar"`), human sentence + 2–3 key facts, collapsed `<details>` `"Tafsilot"` toggle for raw JSON.
  - **Feed:** No `#id` tags, 2-line clamp (click to expand), `ms` on hover only, `Hammasi` / `Muammolar` filters.
  - **Orders:** Uzbek status labels (`Yangi`, `Tasdiqlangan`, `Bajarildi`, `Bekor qilingan`).
  - **Alerts:** Real snapshot images (`assets/mock-snapshots/*.jpg` in mock, `/snapshots/<file>.jpg` in live) with `camera-off` fallback.
- **Header & Shell (`shell.js`, `base.css`, `chat-widget.js`):**
  - Full-height sticky `100vh` sidebar; non-truncating single-line header at `1366px` and `1440px`; single combined health dot with tooltip (`LLM model @ host · Kamera source · Bot`); amber `"Zaxira AI"` status pill when `/api/health` returns `llm: "fallback"`; toast stack below header; compact `52×52px` round Web-Chat button with `116px` bottom workspace padding.
  - Demo password in mock mode: `klyra2026`.
- **Settings (`static/settings.html`, `settings.js`):**
  - Per-agent model override grid (`agent_models` map sent inside `POST /api/settings`) + immediate cloud warning when any agent or global provider uses cloud. `"API Kalit (BYOK)"` field is hidden when Ollama is active. Ollama presets mark `qwen2.5:14b · GPU` (Mac Start Box runs `<=8B`).
  - Renders LAN URL (`health.lan_url`) + locally generated QR SVG (`static/vendor/qrcode.min.js`) + copy button when `/api/health` provides `lan_url`.
- **Pitch Site (`pitch/`):**
  - 14 slides by default (`0` emojis, `<= 25 words/slide`); `"Bozor"` keeps only sourced numbers (`1 236 126` stat.uz, `45,6%` UzDaily) with `{NAVOIY_SON}` removed.
  - Slide 5 `"Klyra Box"` labels both GPU PC and Mac as `"Demo jihozi"` (no unverified `"14B model"` claim); `"Enterprise — korxona ichidagi multi-GPU server"` noted underneath.
  - `"Jonli ko'rsatkichlar"` pitch slide (`liveOnly: true`) appears ONLY when `/api/demo/metrics` responds from a live backend; hidden otherwise.
  - `"Biznes model"` shows `"Narx: pilotdan keyin"` instead of `{NARX}`; `"Yo'l xaritasi"` clearly frames future plans without implying existing customers/pilots.
  - `"Xavfsizlik"` & `"Raqobat"` include `"Ochiq kodli komponentlar, litsenziyalar nazoratda"`.

## 3. Merge Deliverable (`klyra_frontend.zip`)
- Built `c:\klyra\klyra_frontend.zip` containing **ONLY** `static/`, `pitch/`, `data/` (`store_clothes.xlsx`, `cafe_menu.xlsx`, `archive/*.docx`, `README.md`).
- Reminder: team must still record `data/demo_camera.mp4` before live demo.

## 4. Verification Summary
- Automated audits: `FINAL EMOJI COUNT: 0`, `0` runtime CDN URLs, `0` `"Mira"` strings, all API endpoints & `klyra_frontend.zip` integrity verified.
- Browser QA: verified at `1440×900`, `1366×768` (all 6 `static/*.html` pages, `UZ` + `RU`, `D` simulator, `settings.html` per-agent overrides & LAN QR), and `1920×1080` (all 14 pitch slides).
