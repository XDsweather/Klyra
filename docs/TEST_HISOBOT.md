# Klyra — To‘liq QA Sinov Hisoboti (Windows / Atlas)

- **Sana:** 2026-12-18
- **Muhit:** Windows (Atlas), NVIDIA GeForce RTX 2050 (4 096 MiB VRAM), 15.7 GB RAM, Python 3.11.0 (tizimda Python 3.15 ham bor), Git 2.56.1, Ollama 0.40.21
- **Tekshirilgan repo:** `https://github.com/XDsweather/Klyra` → toza klon `D:\A.developer\projeckt\SSB\Klyra_qa`
- **Tekshirilgan branch/commit:** `feature/business-demos` (`b0317fb`). *Muhim:* GitHub’dagi standart branch (`origin/HEAD -> origin/main`, `00b37d8`) hali eski versiyada — sahna/hakamdan oldin merge qilinishi shart!

---

## 1. Umumiy Natijalar Jadvali

| # | Bosqich | Holat | Qisqa natija / o‘lchov |
|---|---------|-------|------------------------|
| 1 | Toza boshlash (`git clone`, vositalar, README) | **XATO (branch/README)** | `origin/main` eski kodda; yangi kod `feature/business-demos` branchda. README eskirgan. |
| 2 | O‘rnatish (`start.bat`, `.env`siz va `.env` bilan) | **OK** | `.venv` (Py 3.11) + `core-requirements.txt` xatosiz o‘rnatildi; `.env`siz va `.env` bilan 10.8s da ishga tushdi. |
| 3 | LLM (`qwen3:8b`, `qwen3:4b`, fallback, `NO_LLM`) | **QISMAN OK** | `qwen3:8b` va `qwen3:4b` yo‘q edi — yuklandi. RTX 2050 4GB da `8b` sekin (0.9–6.7 tok/s, demo 15.1s), `4b` tez (15–20 tok/s, demo 4.7–4.9s). Uzoq→lokal fallback **OK** (0.82s), bitta PC fallback **XATO**. `KLYRA_NO_LLM=1` **OK** (0.1s). |
| 4 | Baza (SQLite, PostgreSQL+pgvector, `reset_demo.bat`) | **QISMAN OK** | SQLite **OK** (3 biznes, 68 mahsulot, 169 arxiv fayl). PostgreSQL/Docker o‘rnatilmagan (**XATO — muhit**). `reset_demo.bat` **XATO (kod)**. |
| 5 | Avtomatik testlar (`pytest`, `smoke_test`) | **QISMAN OK** | `pytest` `.venv`da yo‘q edi; o‘rnatilgach: **40 passed, 2 skipped** (27.04s). `smoke_test.py`: **7/7 PASS** (1.17s). |
| 6 | API va 7 ta agent | **OK** | Barcha endpointlar 200 OK. Demo savol barcha raqam + manba bilan aniq javob berdi. 7 ta agent, kirill+lotin va xato yozilgan savollar tasdiqlandi. |
| 7 | Frontend (brauzer, 375px, ovoz) | **QISMAN OK** | 0 JS xato, 0 singan rasm/link, 0 tashqi CDN. 375px mobilda sidebar kontent ustiga tushadi; dark-mode’da modal matn kontrasti past; ovoz ONNX fayllari yuklanmagani uchun mikrofon tugmasi yashirin (qulash yo‘q). |
| 8 | Telegram va Do‘kon (`public/`) | **OK** | Tokensiz ilova qulamaydi. `public/` (`public_site.py` port 8787): `/`, `/shop/` (27 mahsulot), `/pitch/` 200 OK. |
| 9 | Oflayn sinov (`KLYRA_OFFLINE=1` + CDN auditi) | **OK** | `KLYRA_OFFLINE=1` bilan login + demo savol 4.8s. `static/` va `pitch/`da 0 ta tashqi CDN shrift/skript. *(Wi-Fi adapter agent aloqasini uzmaslik uchun jismonan o‘chirilmadi.)* |
| 10 | LAN (`ALLOW_LAN=1`) | **OK** | `http://192.168.1.38:8036/?live` chop etildi va LAN IP orqali HTTP 200 javob berdi. Windows Firewall profili o‘chiq. |
| 11 | Barqarorlik (10 savol + restart) | **OK** | 10/10 200 OK (o‘rtacha 2.00s, max 4.93s), RAM/VRAM sizib chiqishi 0 MB. Restartdan keyin hisob, biznes va 148 ta vazifa saqlanib qoldi (restart 1.4s). |

---

## 2. Bosqichma-Bosqich Batafsil Natijalar

### 1-bosqich. Toza boshlash
- **Buyruqlar:**
  ```powershell
  git clone https://github.com/XDsweather/Klyra Klyra_qa
  git checkout feature/business-demos
  python --version; py -0p; git --version; ollama --version; ollama list
  ```
- **Muhit tekshiruvi:**
  - Python: `Python 3.11.0` (`py -3.11` mavjud; `py` standarti 3.15 — `start.bat` avval `py -3.11` ni tanlaydi, OK).
  - Git: `2.56.1.windows.2` — **OK**.
  - Ollama: `0.40.21` — **OK**.
  - PostgreSQL / Docker: `docker` yo‘q, `psql`/`postgres` binarilari yo‘q (`postgresql-x64-19` xizmat yozuvi bor, lekin `C:\Program Files\PostgreSQL` papkasi mavjud emas) — **XATO (muhit)**.
- **Aniqlangan muhim muammolar:**
  1. **Branch muammosi (KRITIK):** `git clone` sukut bo‘yicha `origin/main` (`00b37d8`) ni yuklaydi. Unda 3 ta demo biznes, `schema_pg.sql`, `docker-compose.yml`, `public/`, `accounts.py`, `voice.py` va `reset_demo.bat` yo‘q. Hakam `git clone` qilib `start.bat` bossa eski loyiha ochiladi.
  2. **README.md noaniqliklari:**
     - Sarlavha faqat `## Mac’da ishga tushirish`; Windows qadamlari alohida ajratilmagan.
     - `LLM_MODEL` standarti `qwen2.5:7b` deb yozilgan (asl kodda `qwen3:8b`).
     - Hali ham `store_clothes.xlsx`, `Klyra Style` va *"Frontend birlashguncha..."* yozuvi turibdi; 3 ta demo biznes, `DATABASE_URL` (PostgreSQL) va `pytest` haqida ma’lumot yo‘q.
     - `README.md` demo parolini `Klyra2026` deb beradi, `backend/config.py`da esa `PASSWORD = "klyra2026"` va `DEMO_PASSWORD = "Klyra2026"` (ikkisi ham ishlaydi, lekin chalkashtirishi mumkin).

### 2-bosqich. O‘rnatish
- **Buyruq 1 (`.env` siz):**
  ```powershell
  $env:KLYRA_NO_BROWSER="1"; cmd /c start.bat
  ```
  - **Natija:** **OK**. `.venv` (Python 3.11) yaratildi, `backend/core-requirements.txt` xatosiz o‘rnatildi, 8000-port band bo‘lgani uchun avtomatik `8001` tanlandi (`Dashboard http://localhost:8001/`).
- **Buyruq 2 (`backend/.env.example` dan `.env`, token bo‘sh, izolyatsiyalangan `KLYRA_STATE`):**
  - **Natija:** **OK**. 10.8 soniyada ishga tushdi, `POST /api/demo/login` -> `200 OK`.

### 3-bosqich. LLM va Fallback
- **`ollama list` (boshlang‘ich):** Faqat `nomic-embed-text:latest` (274 MB), `qwen3:4b-instruct` (2.5 GB), `qwen3.5:4b` (3.3 GB) bor edi. `qwen3:8b` va `qwen3:4b` yo‘q edi. `desktop/Modellarni-yuklash.bat` fayli mavjud emas (modellarni tortish `prepare_offline.bat` orqali qilingan).
- **Yuklash:**
  - `ollama pull qwen3:4b` → **OK** (2 daq 30 son).
  - `ollama pull qwen3:8b` → **OK** (6 daq 42 son).
- **To‘g‘ridan-to‘g‘ri Ollama testi (`http://localhost:11434/api/tags` -> 200 OK, o‘zbekcha savol: *"O‘zbekiston poytaxti qaysi shahar?"*):**
  - `qwen3:4b-instruct`: 1-so‘rov **7.6s** (yuklash 6.0s, **15.6 tok/s**), 2-so‘rov **0.9s** (**20.1 tok/s**), CPU/GPU 34%/66%.
  - `qwen3:8b` (5.2 GB — RTX 2050 4 GB VRAM’ga sig‘maydi): 1-so‘rov **28.5s** (yuklash 9.2s, **0.9 tok/s**), 2-so‘rov **25.7s** (yuklash 22.4s, **6.7 tok/s**).
  - Klyra orqali `qwen3:8b` demo savoli: **15.08s** (qisqa JSON javoblar bo‘lgani uchun o‘tdi, lekin chegaraga yaqin). `qwen3:4b` bilan iliq holatda **4.7–4.9s**.
- **Fallback sinovi:**
  - **Uzoq asosiy server o‘chiq (`OLLAMA_URL=http://127.0.0.1:11439`) → lokal `qwen3:4b` (`OLLAMA_FALLBACK_URL=http://127.0.0.1:11434`):** **OK**. Ishga tushishdan ~12s o‘tgach (prewarm tugagach) `/api/health` -> `llm="fallback"`, `model="qwen3:4b"`, chat **0.82s**. *(Izoh: dastlabki ~10s warmup paytida `sales` 5s timeout sababli `code only`ga tushishi mumkin.)*
  - **Bitta kompyuterda fallback (`OLLAMA_URL == OLLAMA_FALLBACK_URL == 127.0.0.1:11434`, asosiy model yo‘q → `LLM_FALLBACK_MODEL=qwen3:4b`):** **XATO**. Sababi: `backend/llm.py` (162, 179, 264-qatorlar) faqat `cfg.has_remote()` (URL’lar har xil bo‘lsa) yoki `cfg.ROUTED` bo‘lganda fallback qo‘shadi; bitta kompyuterda `qwen3:4b`ga o‘tmay to‘g‘ridan-to‘g‘ri `database` (`code only`) ga tushadi.
- **`KLYRA_NO_LLM=1`:** **OK**. Ilova qulamaydi, `/api/health` -> `llm="down"`, demo savol **0.1s** da aniq javob beradi.
- **Ozod’ning Mac’i (`OLLAMA_URL=http://MAC_IP:11434`):** Tarmoqda ulanmagan / IP berilmagan — o‘tkazib yuborildi.

### 4-bosqich. Baza
- **SQLite rejimi:** **OK**. Birinchi ishga tushishda `data/demo/*.zip` dan avtomatik yuklandi:
  - `Demoplast Navoiy` — 10 mahsulot, 59 arxiv fayl
  - `Zarnur Industrial` — 31 mahsulot, 86 arxiv fayl
  - `Libosxona` — 27 mahsulot, 24 arxiv fayl
  - **Jami:** **68 mahsulot**, **169 arxiv fayl** (9 954 ta matn bo‘lagi). Kutilgan sonlar bilan 100% mos.
- **PostgreSQL + pgvector:** **XATO (muhit)**. Atlas kompyuterida Docker ham, PostgreSQL binarilari ham o‘rnatilmagan. Kod darajasida `backend/schema_pg.sql` (83 qator, `vector(768)` + HNSW indeks) va `docker-compose.yml` (`pgvector/pgvector:pg16`) mavjud va to‘g‘ri yozilgan.
- **`reset_demo.bat`:** **XATO (kod)**.
  - **Buyruq:** `cmd /c reset_demo.bat`
  - **Natija:** `Exit 1` — `Setup failed: Use an isolated KLYRA_STATE for reset. This database contains accounts or businesses.`
  - **Sababi:** `backend/db.py:91-94` `businesses` jadvalida yozuv bo‘lsa resetni bloklaydi (3 ta demo biznes esa aynan `businesses` jadvaliga yoziladi). Bundan tashqari, `backend/seed.py:28` `reset=True` bo‘lganda 3 ta demo biznesni emas, eski `store_clothes.xlsx` ni yuklaydi.

### 5-bosqich. Avtomatik testlar
- **Buyruq 1:** `.venv\Scripts\python -m pytest backend/tests -q`
  - **1-urinish:** **XATO** — `No module named pytest` (`pytest` `core-requirements.txt` ichida yo‘q).
  - **`.venv\Scripts\python -m pip install pytest` dan keyin:** **40 passed, 2 skipped** (27.04s, 42 ta test topildi).
  - **O‘tkazib yuborilgan 2 ta test (ikkalasi ham muhit sababli):**
    1. `backend/tests/test_workspace.py:175` — `Voice weights are optional` (ONNX ovoz vaznlari yuklanmagan).
    2. `backend/tests/test_workspace.py:189` — `Dedicated PostgreSQL URL required` (`KLYRA_TEST_PG_URL` berilmagan).
  - **Nega 48 emas 42 ta:** `backend/tests/` dagi 4 ta `test_*.py` faylda jami 42 ta test bor (`test_core`: 8, `test_integrations`: 6, `test_stage`: 16, `test_workspace`: 12). Qolgan `smoke_test.py` (7 ssenariy), `remote_test.py`, `vision_test.py` alohida skriptlar.
- **Buyruq 2:** `.venv\Scripts\python backend/tests/smoke_test.py`
  - **Natija:** **OK** — 7/7 PASS, 19 ta API juftligi, **1.17s** (internetsiz).

### 6-bosqich. API va Agentlar
- **Port:** 8000 band bo‘lganda `launch.py` avtomatik keyingi bo‘sh portni (8001, 8034 va h.k.) tanladi — **OK**.
- **Auth & CRUD:** `/api/start` (200), `/api/signup` (200, dublikat 409), `/api/login` (200, xato parol 401), `/api/demo/login` (200), `/api/me` (anon 401, auth 200), `/api/onboarding` (200), `/api/tutorial` (200), `/api/businesses/select` (200), `/api/health`, `/api/stats`, `/api/feed`, `/api/orders`, `/api/approvals`, `/api/alerts`, `/api/agents/tree`, `/api/settings`, `/api/demo/metrics` — hammasi **200 OK**.
- **Asosiy Demo savol:** *"Suv Tarmoq 500 metr quvur so'radi, 45 kunga nasiyaga beraylikmi?"*
  - **Javob:**
    > Nasiyaga bermang. Avval 100% toʻlovni oling. Omborda yetarli.
    > 15.12.2026 holatiga jami qarz 613 469 000 soʻm. Muddati oʻtgani 313 757 000 soʻm, limit 50 000 000 soʻm. [C02 · v_debitorlik]
    > PE100 quvur 110 mm SDR17 qoldigʻi 4 783 m. 500 m uchun QQSsiz 43 000 000 soʻm, 12% QQS bilan 48 160 000 soʻm. [P05]
    > Direktor 10-dekabrda faqat 100% oldindan toʻlovga ruxsat bergan. [5.2-band · 10 va 14-dekabrdagi xatlar]
  - **Tekshiruv:** Omborda 4 783 m (**OK**), muddati o‘tgan qarz 313 757 000 so‘m (**OK**), limit 50 000 000 so‘m (**OK**, 6 barobardan ko‘p), 10-dekabr direktor xati faqat 100% oldindan to‘lov (**OK**), manbalar (**OK**).
  - **Vaqt:** `KLYRA_NO_LLM=1` → **0.1s**; `qwen3:4b` (iliq) → **4.7–4.9s** (sovuq yuklash 14.5s); `qwen3:8b` → **15.08s**.
- **7 ta agent log tekshiruvi (`tasks` va `task_hosts` jadvalidan, `qwen3:4b`):**

| Agent | Sinov savoli | Log’dagi agent(lar) | Rejim / Model | Vaqt | Natija |
|-------|-------------|---------------------|---------------|------|--------|
| `sales` | `PE100 quvur 110 mm narxi qancha?` | `manager -> sales` | `code + critic` / `qwen3:4b` | 1.22s | **OK** (86 000 so‘m/m, qoldiq 4783 m) |
| `warehouse` | `/stock PE100` va `ombor qoldiq PE100` | `manager -> warehouse` | `code + critic` / `qwen3:4b` | 1.14–1.29s | **OK** *(Izoh: `"Omborda..."` so‘zi `-da` qo‘shimchasi sabab `manager.py:226` regex’iga tushmay `sales`ga ketadi)* |
| `archive` | `/ask Direktor 10-dekabr Suv Tarmoq` | `manager -> archive` | `code + critic` / `qwen3:4b` | 1.70s | **OK** (`[2026-12-10_Direktor_SuvTarmoq.eml, 1-bet]` iqtibosi bilan; `/ask` kerak) |
| `insights` | `Noyabr oyida savdo qancha bo'ldi?` (Demoplast), `Noyabr oyligi qancha?` (Zarnur), `Qora Arktika L qoldig'i` (Libosxona) | `manager -> reporter/warehouse/sales` | `model/review` / `qwen3:4b` | 1.97–4.38s | **OK** (3 580 640 056 so‘m / 683 xodim / Markaz 3, Zarafshon 1) |
| `reporter` | `/report` | `manager -> reporter` | `code + critic` / `qwen3:4b` | 1.10s | **OK** (kunlik hisobot) |
| `marketing` | `/post PE100` | `manager -> marketing` | `needs_approval` / `qwen3:4b` | 1.18s | **OK** (UZ+RU post + tasdiq navbati) |
| `finder` | `Noyabrdagi fakturalarni topib ber` / `Dekabrdagi xatlar faylini top` | `manager -> archive` | `SQL` | 0.03–0.04s | **OK** (2 faktura va 4 xat, `[#id]` yuklash havolalari) |
| Kirill+Lotin | `Омборда PE100 quvur 110 mm нархи қанча?` | `manager -> sales` | `code + critic` / `qwen3:4b` | 1.07s | **OK** (ruscha to‘g‘ri narx va qoldiq) |
| Xato yozilgan | `Suv Tarmoq 500 m qvur nasyaga beraylkmi` / `PE100 quvr narhi qancha` | `manager -> sales/warehouse/archive` | `review` / `qwen3:4b` | 5.14s / 1.06s | **OK** (asosiy demo xatoli matnda ham to‘liq ishladi) |

### 7-bosqich. Frontend (Brauzerda tekshiruv — `http://localhost:8001/`)
- **Landing, Boshlash, Demo kirish, Ro‘yxatdan o‘tish, Login, Onboarding (3 qadam), Tutorial (5 qadam), Chat, 3 biznes almashish, `/pitch`:** hammasi **OK**.
- **JS konsol xatolari:** **0 ta**. **Singan rasm/havolalar:** **0 ta**. **Tashqi CDN so‘rovlari:** **0 ta**.
- **Topilgan UI kamchiliklari:**
  1. **Mobil 375px (`static/css/base.css`):** Dashboard sahifasida chap `aside.sidebar` ochilganda/qolganda asosiy kontent va menyu tugmasini yopib qo‘yadi (landing va chat oynasi 375px da toza).
  2. **Kirish/ro‘yxatdan o‘tish modali (`static/css/landing.css:39`):** `.welcome dialog` uchun `background: white` berilmagan; tizim dark-mode bo‘lsa qora fon ustida to‘q matn chiqib kontrast pasayadi.
- **Ovoz (STT / TTS / `"Klyra, salom"`):**
  - `backend/models/voice/` da ONNX fayllar (`ctc.int8.onnx`, `features.onnx`, `ovoz-tts-v1.onnx`) yuklanmagan (`python -m backend.tools.voice_setup` alohida bajarilishi kerak). Shuning uchun `cfg.VOICE=False`, ovoz tugmasi chiqmaydi va xato ham bermaydi (**OK — qulash yo‘q**).
  - Matn orqali `"Klyra, salom"` → `Assalomu alaykum! Eshitaman. Nima topib beray?` (0.02s).
  - `static/js/voice.js:83` mikrofon ruxsati rad etilsa yoki mikrofon bo‘lmasa xatoni ushlab foydalanuvchiga tushunarli xabar beradi, ilova qulamaydi.

### 8-bosqich. Telegram va Do‘kon (`public/`)
- **Tokensiz rejim:** `TG_TOKEN` bo‘sh bo‘lganda Telegram bot xavfsiz o‘chiq qoladi, ilova qulamaydi — **OK**.
- **`setup_telegram.bat`:** Fayl mavjud; bog‘lash mantiqi `test_stage.py::test_pairing` da o‘tgan. (Atlas’da jonli `TG_TOKEN` sozlanmagani uchun jonli Telegram bot / Mini App sinovi o‘tkazilmadi.)
- **`public/` sayt sahifalari (`python -m backend.tools.public_site`, port 8787):**
  - `/` → `200 OK`
  - `/shop/` → `200 OK` (`shop.js`, `shop.css`, `catalog.json` — **27 ta Libosxona mahsuloti**, rang/o‘lcham/filial va qoldiq ma’lumotlari bilan)
  - `/pitch/` → `200 OK`
  - `/Klyra-Windows.zip` → `404` (Windows portativ arxivi hali yig‘ilmagan).
  - *Eslatma:* `start.bat` (port 8000/8001) `/shop/` ni bermaydi (404); do‘kon alohida `public_site.py` (yoki `clyra.zyronlab.org/shop/`) orqali ochiladi.

### 9-bosqich. Oflayn sinov
- **Buyruq:** `KLYRA_OFFLINE=1`, `LLM_MODEL=qwen3:4b` bilan ishga tushirish.
- **Natija:** **OK**. Boot **10.0s**, demo login `200`, `/api/health` -> `ok / qwen3:4b`, demo savol **4.8s** da to‘liq aniq javob qaytardi.
- **CDN auditi:** Brauzer Network tab va barcha `static/` + `pitch/` fayllarida `https://` shrift/skript **0 ta** (Manrope, JetBrains Mono, `icons.svg`, `qrcode.min.js`, `uz-frontend.mjs` hammasi lokal).

### 10-bosqich. LAN
- **Buyruq:** `ALLOW_LAN=1` bilan ishga tushirish.
- **Natija:** **OK**. Server `0.0.0.0:8036` ga bog‘landi, `LAN http://192.168.1.38:8036/?live` chop etdi va `http://192.168.1.38:8036/` HTTP **200 OK** qaytardi.
- **Firewall:** Atlas’da Windows Firewall (Domain/Private/Public) o‘chiq; `Klyra Ollama private LAN` qoidasi qo‘shilgan. *(Boshqa jismoniy kompyuter ulangan emas edi.)*

### 11-bosqich. Barqarorlik va Saqlanish
- **10 ta ketma-ket savol (`qwen3:4b`, Demoplast):**
  - **Natija:** **10/10 HTTP 200 OK**
  - **Javob vaqti:** min **0.03s**, o‘rtacha **2.00s**, max **4.93s**
  - **Xotira (RAM/VRAM) dinamikasi:**
    - Python RAM: `10.5 MB → 10.5 MB` (o‘sish 0 MB)
    - Ollama RAM: `121.6 MB → 121.7 MB` (+0.1 MB)
    - GPU VRAM: `3 545 MiB → 3 543 MiB` (barqaror, sizib chiqish yo‘q)
- **Serverni to‘xtatib qayta yoqish:**
  - **Natija:** **OK**. Qayta ishga tushish **1.4s**; ro‘yxatdan o‘tgan foydalanuvchi (`persist@qa.uz`), yaratilgan `Persist Biz` biznesi va 148 ta task yozuvi to‘liq saqlanib qoldi.

---

## 3. Tuzatilgan Xatolar

Ushbu QA jarayonida **kodga o‘zgartirish kiritilmadi** (0 ta fayl tahrirlandi), chunki `feature/business-demos` branchida `start.bat` orqali ishga tushishni to‘xtatadigan (crash) xato topilmadi. Faqat yetishmayotgan `qwen3:4b` va `qwen3:8b` Ollama modellari lokal kompyuterga yuklab qo‘yildi.

---

## 4. Tuzatilmagan Xatolar va Sahnada Ulardan Qochish

| Muammo | Joyi | Sahnada qanday qochish kerak |
|--------|------|------------------------------|
| 1. `origin/main` eski kodda | GitHub `main` (`00b37d8`) vs `feature/business-demos` (`b0317fb`) | **Kod muzlatishdan oldin** `feature/business-demos` ni `main` ga merge + push qiling, aks holda hakam eski kodni oladi. |
| 2. RTX 2050 4GB VRAM’da `qwen3:8b` sekin (15–28s) | `backend/config.py:92`, `.env.example` | Atlas’da demo paytida `backend/.env` da `LLM_MODEL=qwen3:4b` qo‘ying (javob 1–5s bo‘ladi) yoki 8GB+ GPU’li kompyuterni ulang. |
| 3. Bitta kompyuterda fallback `qwen3:4b`ga o‘tmaydi | `backend/llm.py:162,179,264` (`cfg.has_remote()`) | Asosiy `LLM_MODEL` (`qwen3:4b` yoki `qwen3:8b`) oldindan `ollama list` da borligiga ishonch hosil qiling. |
| 4. `reset_demo.bat` 3-biznesli bazada xato beradi | `backend/db.py:91-94`, `backend/seed.py:28` | Sahnadan oldin tozalash uchun `reset_demo.bat` ishlatmang — serverni to‘xtatib `backend\runtime\klyra.sqlite` ni o‘chiring va `start.bat` ni qayta oching (10s da yangi 3 biznes yaratiladi). |
| 5. `pytest` `.venv`da avtomatik o‘rnatilmaydi | `backend/core-requirements.txt` | Hakam test yurgizmoqchi bo‘lsa `.venv\Scripts\python backend/tests/smoke_test.py` ni ishlating yoki `pip install pytest` qiling. |
| 6. PostgreSQL/Docker Atlas’da o‘rnatilmagan | Muhit (Atlas) | Demo SQLite’da to‘liq ishlaydi (`DATABASE_URL` bo‘sh qolsin). Postgres kerak bo‘lsa Docker/PostgreSQL+pgvector oldindan o‘rnatilishi lozim. |
| 7. Ovoz tugmasi ko‘rinmaydi (ONNX vaznlar yo‘q) | `backend/models/voice/`, `backend/tools/voice_setup.py` | Sahnada ovoz ko‘rsatmoqchi bo‘lsangiz oldindan `.venv\Scripts\python -m backend.tools.voice_setup` ni bajaring (internet bilan, bir marta). |
| 8. Tabiiy tilda `"Omborda..."` va `/ask`siz arxiv savoli | `backend/agents/manager.py:226` | Ombor uchun `/stock` yoki `ombor qoldiq ...`, arxiv iqtibosi uchun `/ask ...`, fayl qidiruv uchun `"Noyabrdagi fakturalarni top"` deng. |
| 9. Mobil 375px sidebar va dark-mode modal kontrasti | `static/css/base.css`, `static/css/landing.css:39` | Sahnada desktop brauzerda (light rejimda) namoyish qiling. |

---

## 5. Hakam Uchun 5 Qadamli Qo‘llanma («Qanday ishga tushiriladi»)

1. **Talablarni tekshiring:** Kompyuterda **Python 3.11 (yoki 3.12)** va **Ollama** o‘rnatilgan bo‘lsin.
2. **Loyihani yuklang:**
   ```powershell
   git clone https://github.com/XDsweather/Klyra
   cd Klyra
   git checkout feature/business-demos   # (main’ga merge qilingach bu qator shart emas)
   ```
3. **Modellarni tayyorlang (bir marta, internet bilan):**
   ```powershell
   ollama pull qwen3:4b
   ollama pull nomic-embed-text
   ```
   *(8GB+ GPU bo‘lsa `ollama pull qwen3:8b`; 4GB GPU’da `backend/.env` ichiga `LLM_MODEL=qwen3:4b` yozish tavsiya etiladi.)*
4. **Ishga tushiring:** Loyiha papkasidagi **`start.bat`** faylini ikki marta bosing (Mac/Linux’da `./start.sh`). Skript `.venv` yaratadi, paketlarni o‘rnatadi, 3 ta demo biznesni (68 mahsulot, 169 hujjat) yuklaydi va brauzerni ochadi.
5. **Sinab ko‘ring:** Ochilgan sahifada **«Demo sifatida kirish»** tugmasini bosing, **Demoplast Navoiy** ni tanlang, **Bosh agent** chatini oching va so‘rang:
   > `Suv Tarmoq 500 metr quvur so'radi, 45 kunga nasiyaga beraylikmi?`
