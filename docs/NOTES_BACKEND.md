# Klyra Business v0.0.1 · Backend topshirig‘i

## Jamoa uchun

Backend alohida `backend` tarmog‘ida. Boshlang‘ich ish papkasida umumiy Git repository va alohida `CONTRACT.md` bo‘lmagan. Yangi lokal Git repository yaratildi. `KLYRA_MASTER_PROMPT.md`, `KLYRA_TASKS_SPLIT.md` va Codex topshirig‘idagi bir xil **SHARED CONTRACT** asos qilib olindi. `static/`, `pitch/` va `data/` yaratilmagan va tahrirlanmagan. Boshqa agent ishlari birlashtirilmagan.

- API’dagi 16 ta metod va yo‘l juftligi tayyor. `POST /api/login` muvaffaqiyatida 8 soatlik HttpOnly cookie beriladi. Xato parolda HTTP 401 va `{"ok":false}` qaytadi. Frontend login qilgandan keyin `/api/health` ni chaqirsin.
- `/?live` dan foydalaning. `/api/feed?after_id=N` yangi satrlarni o‘sish tartibida beradi. Bosqichlar alohida yozuv. Bir so‘rovda ko‘pi bilan 500 satr. `ts` mahalliy vaqt zonasi bilan ISO 8601 formatida. `parent_id` zanjirni bog‘laydi.
- `/api/settings` lokal provayderni `ollama` deb beradi. Kalit qiymati qaytmaydi. `cloud_active=true` bo‘lsa panel “Ma’lumot qurilmadan chiqmoqda” ogohlantirishini ko‘rsatsin. Bulut holati birinchi muvaffaqiyatli chaqiruvgacha `down` bo‘lishi mumkin.
- `/api/archive/ask` dagi `role` egaga ruxsatni sinash imkonini beradi. MVP bitta egali panel bo‘lib, mustaqil xodim loginlari yo‘q. Maxfiy ma’lumot bilan ochiq internetga chiqarmang.
- Standartdan tashqari bitta API yo‘li qo‘shildi. `GET /api/archive/drafts/{approval_id}` faqat tasdiqlangan `draft_document` uchun DOCX qaytaradi. Tasdiqdan oldin HTTP 404. Takroriy qaror `{"ok":false}` qaytaradi.
- Hisobda bekor qilinmagan buyurtmalar summasi tushum sifatida olinadi. Bu to‘lov provayderi hisoboti emas. Tekshiruv foizi yakunlangan hamda tasdiq kutayotgan tekshirilgan vazifalarni muvaffaqiyatsiz vazifalar bilan solishtiradi. Tejalgan vaqt har bir muvaffaqiyatli vazifa uchun 3 daqiqalik taxmin.
- Kamera kaska va jiletni odam joylashuviga qarab baholaydi. Suratdagi buyumlar sonini o‘lchamaydi. Tafovut ombor jurnalidan hisoblanadi. Qaror inson tekshiruvini talab qiladi.

## Sinov va cheklovlar

Mac’da `./start.command` ni ishga tushiring. Standart port band bo‘lsa terminaldagi URL’dan foydalaning. `python backend/tests/smoke_test.py` yetti bosqichni yangi vaqtinchalik bazada o‘tkazadi. `--ollama` haqiqiy modelni talab qiladi. Batafsil buyruqlar [README.md](../README.md) da.

Katalog, o‘zbekcha va ruscha savdo, injeksiyani bloklash, takroriy tekshiruv, buyurtma, tasdiqlar, ombor auditi, PDF/DOCX, Excel importi va hisobot lokal sinovdan o‘tdi. Telegram tugmalari soxta transportda tekshirildi. Jonli Telegram, pullik bulut provayderlari, real kamera/RTSP, Windows va frontend birlashmasi bu kompyuterda yakuniy sinovdan o‘tmagan. Jamoaning `data/demo_camera.mp4` fayli yo‘q bo‘lsa kamera o‘chgan holda qoladi.

## Yakuniy repetitsiya

Mac’da 14 ta unit va integratsiya testi o‘tdi. `qwen2.5:7b` va `nomic-embed-text` bilan yetti bosqichli ssenariy ketma-ket uch marta 21,63 s, 20,79 s va 19,20 s davom etdi. Bu o‘lchovga dastlabki yuklash kirmaydi. Kamera hodisasi shu ssenariyda sun’iy uzatiladi. Alohida video testi YOLO va PPE modellari, hodisa navbati va himoyalangan JPEG’ni tekshirdi. 8000-port band bo‘lgani uchun yakuniy lokal HTTP sinovi 8001-portda bajarildi.
