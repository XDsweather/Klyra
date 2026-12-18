# Klyra Business v0.0.1

Navoiy AI Challenge uchun FastAPI backend. Savdo, ombor, marketing, arxiv, hisobot va kamera agentlari bitta menejer orqali ishlaydi. Veb-chat va Telegram bir xil biznes, SQLite bazasi va tekshiruv jarayonidan foydalanadi.

## Mac’da ishga tushirish

1. Yangi kompyuterga Python 3.11 va Ollama o‘rnating. Birinchi tayyorgarlikda Python paketlari va modellar uchun internet kerak. YOLO modellari repository ichida.
2. `start.command` faylini ikki marta bosing yoki loyiha papkasida `./start.sh` ni ishga tushiring. Windows uchun `start.bat` bor.
3. Standart manzil [localhost:8000/?live](http://localhost:8000/?live). Band bo‘lsa terminalda chiqqan manzil ochiladi. Taqdimot shu serverning [pitch](http://localhost:8000/pitch) yo‘lida. Dastur faqat shu kompyuterda tinglaydi.
4. Demo paroli **klyra2026**. Haqiqiy biznes uchun `backend/.env.example` dan `backend/.env` yarating va boshqa `DASHBOARD_PASSWORD` belgilang. `DEMO_MODE=false` dagi ishga tushirish parol talab qiladi.
5. Terminalni ochiq qoldiring. To‘xtatish uchun Ctrl+C bosing.

Skript virtual muhit tayyorlaydi, talablar o‘zgarganda paketlarni o‘rnatadi, yetishmaydigan Ollama modellarini tortadi, boshlang‘ich bazani yaratadi va modelni oldindan yuklaydi. Mavjud Ollama xizmati qayta ishga tushirilmaydi.

**Frontend birlashguncha** bosh sahifa va taqdimot manzilida qisqa holat xabari chiqadi. Birlashtirishdan so‘ng serverni qayta ishga tushiring. `static/`, `pitch/` va `data/` papkalarini Antigravity yetkazadi.

## Oflayn repetitsiya

Kerakli paketlar va modellar saqlanganidan keyin loyiha papkasida bajariladi.

```sh
KLYRA_OFFLINE=1 ./start.sh
```

Bu rejimda Telegram, bulutli generatsiya, RTSP va model yuklab olish o‘chadi. Mahalliy Ollama, veb-chat, fayl importi, tasdiqlash va video tahlili ishlaydi. Ollama ishlamasa katalog, hisob, qoida tekshiruvlari va kalit so‘zli arxiv qidiruvi qoladi. `/api/health` modelni `down` sifatida ko‘rsatadi. Tekshiruv turini SQLite’dagi `tasks.verify_reason` maydonida ko‘rish mumkin.

## Sozlamalar

| O‘zgaruvchi | Standart | Vazifasi |
| --- | --- | --- |
| `PORT` | `8000` | Band bo‘lsa keyingi bo‘sh port tanlanadi |
| `DEMO_MODE` | `true` | Video manbasi `data/demo_camera.mp4`. Fayl bo‘lmasa kamera o‘chadi |
| `CAMERA_SOURCE` | `0` | Demo o‘chiq bo‘lsa veb-kamera, mahalliy video, RTSP yoki `off` |
| `DASHBOARD_PASSWORD` | `klyra2026` | Faqat demo uchun standart parol |
| `TG_TOKEN`, `OWNER_CHAT_ID` | bo‘sh | Bot tokeni va egasining shaxsiy Telegram chat ID raqami |
| `LLM_MODEL` | `qwen2.5:7b` | Lokal model. 14B va undan katta o‘lchamlarni ishlatmang |
| `OLLAMA_URL` | `http://127.0.0.1:11434` | Mahalliy Ollama xizmati |
| `KLYRA_OFFLINE` | `0` | `1` tashqi integratsiyalarni o‘chiradi |
| `KLYRA_NO_LLM` | `0` | `1` model va embedding chaqiruvlarini o‘chiradi |
| `KLYRA_NO_BROWSER` | `0` | `1` brauzerni avtomatik ochmaydi |
| `KLYRA_STATE` | `backend/runtime` | Sinov uchun dastur ishga tushishidan oldin tashqi muhitda alohida katalog bering. Alohida `.env`, suratlar va baza shu yerda bo‘ladi |
| `KLYRA_DATA` | `data` | Boshlang‘ich fayllar uchun faqat o‘qiladigan katalog |

Bir paytda bitta matn modeli ishlatiladi. Embedding modeli `nomic-embed-text` so‘rovdan keyin bo‘shatiladi. Provayderlar `ollama`, `openai`, `gemini`, `deepseek`, `claude`, `compatible`. Maxsus endpoint uchun `OPENAI_COMPATIBLE_URL` ni belgilang. API kalitlari `backend/.env` da `OPENAI_API_KEY`, `GEMINI_API_KEY`, `DEEPSEEK_API_KEY`, `CLAUDE_API_KEY` yoki `COMPATIBLE_API_KEY` nomi bilan saqlanadi. Bulut tanlansa so‘rov va tekshiriladigan ma’lumotlar shu xizmatga chiqishi mumkin. Xato yuz bersa lokal modelga qaytiladi.

## Suhbat va tasdiqlar

| Xabar | Natija |
| --- | --- |
| `Qora kurtka bormi? narxi?` → `2 ta olaman` → `Aziza +998900000001` | Narx, qoldiq, buyurtma va ombor harakati |
| `Сколько стоит чёрная куртка?` | Rus tilidagi katalog javobi |
| `/post kurtka` | Ikki tildagi post va egasi uchun tasdiq |
| `/leads` | Xarid qilmagan qiziquvchilar uchun xabar loyihasi |
| `/stock`, `/stock Qora kurtka` | Joriy qoldiq |
| `/stock Qora kurtka = 15` | Egasi kiritgan yangi qoldiq. To‘liq nom kerak |
| `/ask Mehnat ta'tili necha kun?` | Ruxsatli matndan iqtibos, fayl va sahifa |
| `/draft Mehnat ta'tili` | Arxiv namunasi bo‘yicha DOCX loyihasini tasdiqqa yuborish |
| `/report` | Bugungi buyurtmalar, tushum, ommabop mahsulotlar, ogohlantirishlar va tekshiruvlar |

Veb-panel paroli egaga tegishli. Veb-chatda `/` bilan boshlangan buyruqlar egaga tegishli deb olinadi. Telegramda faqat `OWNER_CHAT_ID` bilan mos kelgan shaxsiy chat bu vakolatga ega. Marketing tasdiqlanganda demo jurnaliga yoziladi. Tashqi ijtimoiy tarmoqqa post chiqarilmaydi va ommaviy xabar jo‘natilmaydi.

## Ma’lumotlar va kamera

- Birinchi ishga tushishda `data/store_clothes.xlsx` va `data/archive/` ichidagi DOCX yoki matnli PDF o‘qiladi. Fayllar yo‘q bo‘lsa minimal katalog, demo rejimida esa namunaviy mehnat nizomi SQLite’ga yoziladi. Mavjud baza ishga tushganda almashtirilmaydi.
- `POST /api/onboard` birinchi Excel varag‘ida `name | category | price | stock | description` ustunlarini kutadi. Ismlar takrorlanmasin, narx va qoldiq manfiy bo‘lmagan butun son bo‘lsin. Ko‘pi bilan 5 000 ta mahsulot. Fayl chegarasi 12 MiB. Import yangi biznes yaratadi. Eski buyurtmalar, suhbatlar va arxiv avvalgi biznesga bog‘langan holda saqlanadi.
- Arxivda `owner,manager,warehouse,staff` rollari ishlaydi. Qidiruvdan oldin biznes va rol bo‘yicha SQL filtri qo‘llanadi. Matn 800 belgilik, 100 belgi ustma-ust tushadigan bo‘laklarga ajratiladi. DOCX sahifalari aniq sahifa uzilishlari orqali hisoblanadi. Skanerlangan PDF uchun OCR yo‘q.
- `backend/runtime/klyra.sqlite` biznes bazasi, `backend/runtime/documents/` yuklangan fayllar, `backend/snapshots/` xiralashtirilgan suratlar. Maxfiy fayllarni Git’ga qo‘shmang.
- YOLOv8n va PPE modeli Apple MPS’da ishlaydi. Xatoda CPU’ga o‘tadi. Har qoida uchun 30 soniyalik oraliq bor. Hudud poligoni va qoidalar `backend/config.py` da. Kamera hodisasi ombor qoldig‘ini kirim-chiqim jurnali bilan taqqoslaydi. Tafovutni egasi qayta tekshiradi. [Model manbalari](backend/models/README.md).

## Loyiha strukturasi

```text
Klyra/
├── .gitignore
├── README.md
├── requirements.txt
├── start.bat / start.command / start.sh       # Asosiy ishga tushirish skriptlari
├── backend/                                   # FastAPI backend, agentlar, modellar, testlar
│   ├── api.py                                 # Asosiy FastAPI endpointlar
│   ├── bot.py                                 # Telegram bot integratsiyasi
│   ├── camera_worker.py                       # Kamera va YOLO/PPE kuzatuvchisi
│   ├── config.py                              # Sozlamalar va konfiguratsiya
│   ├── db.py                                  # SQLite ma'lumotlar bazasi
│   ├── demo.py                                # Demo ma'lumotlar va rejim
│   ├── eventbus.py                            # Hodisalar oqimi (event bus)
│   ├── launch.py                              # Serverni ishga tushirish
│   ├── llm.py                                 # Lokal (Ollama) va bulutli LLM integratsiyasi
│   ├── network.py                             # Tarmoq va port yordamchilari
│   ├── onboarding.py                          # Biznesni ro'yxatdan o'tkazish va import
│   ├── org_chart.yaml                         # Agentlar tuzilmasi
│   ├── schema.sql                             # Ma'lumotlar bazasi sxemasi
│   ├── security.py                            # Xavfsizlik va prompt injection himoyasi
│   ├── seed.py                                # Boshlang'ich ma'lumotlarni yuklash
│   ├── supabase_sync.py                       # Supabase sinxronizatsiyasi
│   ├── agents/                                # Savdo, ombor, marketing, arxiv, hisobot, kamera agentlari
│   ├── models/                                # Mahalliy YOLO modellari (yolov8n.pt, ppe.pt) va ollama-lock.json
│   ├── runtime/                               # Mahalliy SQLite baza va yuklangan hujjatlar (gitga kirmaydi)
│   ├── snapshots/                             # Kamera suratlari (gitga kirmaydi)
│   ├── tests/                                 # Avtomatlashtirilgan va smoke testlar
│   └── tools/                                 # Yordamchi CLI, GPU va benchmark vositalari
├── static/                                    # Boshqaruv paneli (frontend)
│   ├── index.html                             # Asosiy dashboard
│   ├── welcome.html                           # Kirish / tanishuv sahifasi
│   ├── onboarding.html                        # Biznesni ulash sahifasi
│   ├── agents.html                            # Agentlar sahifasi
│   ├── archive.html                           # Hujjatlar arxivi
│   ├── qr-tables.html / table.html            # QR stollar boshqaruvi va menyu
│   ├── settings.html                          # Sozlamalar
│   ├── tariffs.html                           # Tariflar
│   ├── assets/                                # Rasmlar va logotip
│   ├── css/                                   # Uslublar (base, pages, tokens, welcome)
│   ├── js/                                    # Frontend mantiq (api, dashboard, i18n, shell va b.)
│   └── vendor/                                # Lokal shriftlar, ikonkalar va QR kutubxonasi
├── pitch/                                     # Taqdimot sahifasi (offline tayyor)
│   ├── index.html / app.js / content.js / style.css
│   └── vendor/                                # Lokal shriftlar, ikonkalar va QR kutubxonasi
├── data/                                      # Demo ma'lumotlar (Excel) va arxiv DOCX fayllar
│   └── archive/                               # Namunaviy buyruq, shartnoma va qoidalar
├── docs/                                      # Texnik qaydlar, litsenziyalar va test hisobotlari
└── scripts/                                   # Yordamchi skriptlar (offline, reset, GPU, Telegram)
```

## Tekshirish

```sh
.venv/bin/python backend/tests/smoke_test.py
.venv/bin/python backend/tests/smoke_test.py --ollama
.venv/bin/python -m unittest discover -s backend/tests -v
.venv/bin/python backend/tests/vision_test.py
```

Birinchi buyruq internet va Telegram talab qilmaydi. Ikkinchisi haqiqiy Qwen tekshiruvini va embedding yozilishini talab qiladi. Oxirgi sinov Ultralytics bilan kelgan sinov kadridan vaqtinchalik video yaratadi. Barcha sinovlar alohida vaqtinchalik bazada bajariladi. Haqiqiy mijoz ma’lumotlari o‘zgarmaydi.

Ulash jarayonidagi tafsilotlar va API kengaytmalari [docs/NOTES_BACKEND.md](docs/NOTES_BACKEND.md) faylida.
