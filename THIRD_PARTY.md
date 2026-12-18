# Klyra Business v0.0.1 · Uchinchi tomon komponentlari

Ushbu ro‘yxat backend, ishga tushirish skriptlari va model sinovlarini qamrab oladi. Python paketlari uchun [asosiy talablar](backend/core-requirements.txt), [kamera talablari](backend/vision-requirements.txt) va [versiya cheklovlari](backend/constraints.txt) ishlatiladi. Python kutubxonalarining manba kodidan parchalar ko‘chirilmadi. Loyiha bilan ikkita kamera vazni tarqatiladi. Ollama modellari oldindan o‘rnatiladi.

## Tijoriy tarqatishdan oldin

**Ultralytics YOLOv8 va unga bog‘liq qismlar AGPL-3.0 shartlariga ega.** Hakatonda ishlatishda ham [Ultralytics litsenziyasi](https://www.ultralytics.com/license) va [AGPL-3.0](https://www.gnu.org/licenses/agpl-3.0.html) talablariga, jumladan tegishli manba kodini taqdim etish majburiyatlariga rioya qiling. Hakaton uchun avtomatik istisno ko‘zda tutilmagan.

Yopiq kodli tijoriy **Klyra Box** uchun Ultralytics Enterprise litsenziyasini oling yoki Ultralytics kutubxonasi, model vaznlari va ularga bog‘liq aniqlash kodini almashtiring. Apache-2.0 kodli [YOLOX](https://github.com/Megvii-BaseDetection/YOLOX/blob/main/LICENSE) va [RT-DETR](https://github.com/lyuwenyu/RT-DETR) mumkin bo‘lgan muqobillar. Har bir yangi model vazni, o‘quv ma’lumotlari va unga qo‘shilgan komponentlarning tarqatish huquqlarini alohida tekshiring. PPE kartasidagi MIT belgisi butun tizimning litsenziyasini belgilamaydi.

## Model va xizmatlar

[Ollama manifestlarining SHA-256 qiymatlari](backend/models/ollama-lock.json) sinovdan o‘tgan teglarni aniqlaydi. Tayyorgarlik skripti ro‘yxatdagi modellar xeshini tekshiradi. [Kamera moduli](backend/camera_worker.py) ikkala `.pt` faylini ochishdan avval SHA-256 qiymatini tekshiradi. Quyidagi qisqa identifikatorlar to‘liq xeshlarning dastlabki 12 belgisidir.

| Komponent va manba | Versiya yoki reviziya | Litsenziya | Vazifasi |
|---|---|---|---|
| [CPython](https://docs.python.org/3.11/license.html) | 3.11.5, Mac sinovi | PSF-2.0 | Backend va skriptlar |
| [SQLite](https://sqlite.org/copyright.html) | 3.42.0, Python tarkibida | Public domain | Buyurtma, arxiv, agentlar jurnali va sozlamalar |
| [Ollama](https://github.com/ollama/ollama/blob/main/LICENSE) | 0.40.15, Mac sinovi | MIT | Lokal generatsiya va vektorlar serveri |
| [Qwen2.5-7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct) | qwen2.5:7b · 845dbda0ea48 | Apache-2.0 | Standart Mac modeli va GPU uzilgandagi zaxira |
| [Nomic Embed Text](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5) | v1.5 · nomic-embed-text:latest · 0a109f422b47 | Apache-2.0 | Arxiv vektorlari |
| [Qwen3 8B](https://ollama.com/library/qwen3:8b) | qwen3:8b · 500a1f067a9f | Apache-2.0 | 8 GB VRAM uchun nomzod |
| [Qwen3 14B](https://ollama.com/library/qwen3:14b) | qwen3:14b · bdbd181c33f2 | Apache-2.0 | 16 GB VRAM uchun nomzod |
| [Qwen2.5-14B-Instruct](https://huggingface.co/Qwen/Qwen2.5-14B-Instruct) | qwen2.5:14b · 7cdf5a0187d5 | Apache-2.0 | 16 GB VRAM uchun nomzod |
| [Qwen2.5-Coder-7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct) | qwen2.5-coder:7b · dae161e27b0e | Apache-2.0 | Mac’dagi qiyosiy sinov |
| [Gemma 3](https://ai.google.dev/gemma/terms) | gemma3:4b · 68ceab7e468a | Google Gemma Terms | Mac’dagi qiyosiy sinov |
| [Gemma 3 asosidagi lokal model](https://ai.google.dev/gemma/terms) | mira:latest · b43dfe8bf46f | Gemma shartlari, lokal qo‘shimchalar huquqi tekshirilmagan | Faqat shu Mac’dagi sinov, tarqatilmaydi |
| [Ultralytics YOLOv8n](https://github.com/ultralytics/assets/releases/download/v8.3.0/yolov8n.pt) | assets v8.3.0 · f59b3d833e2f | [AGPL-3.0 yoki Enterprise](https://www.ultralytics.com/license) | Odamni aniqlash |
| [Tanishjain9 YOLOv8n PPE](https://huggingface.co/Tanishjain9/yolov8n-ppe-detection-6classes/tree/a2c1a97646ade96e48adda74781dd455d0456c40) | a2c1a976 · 07172ef3ae9e | [Model kartasida MIT](https://huggingface.co/Tanishjain9/yolov8n-ppe-detection-6classes), YOLO shartlarini ham tekshiring | Kaska va himoya jiletini aniqlash |
| [FFmpeg](https://github.com/opencv/opencv-python/blob/4.x/README.md) | Mac OpenCV bilan, libavcodec 61.19.101 | LGPL-2.1, paketdagi `cv2/LICENSE-3RD-PARTY.txt` | Videoni o‘qish va yozish |
| [NVIDIA CUDA](https://docs.nvidia.com/cuda/eula/index.html) | 12.8, Windows GPU rejasi | NVIDIA CUDA EULA | PyTorch CUDA distributivi uchun |
| [NVIDIA System Management Interface](https://docs.nvidia.com/deploy/nvidia-smi/index.html) | Kompyuterdagi drayver bilan, versiya hali noma’lum | NVIDIA drayver shartlari | VRAM miqdorini aniqlash |

Llama oilasidagi model, LangChain, CrewAI, sqlite-vec va faster-whisper o‘rnatilmaydi. Arxiv SQLite va NumPy orqali ishlaydi. Telegram va ixtiyoriy bulut provayderlari tashqi xizmatlar. Kalitlar va shaxsiy `.env` Git’ga kirmaydi. Klyra’ni tarqatishda ushbu jadval bilan birga distributivdagi asl litsenziya, mualliflik va uchinchi tomon bildirishnomalarini saqlang. Bu jadval yakuniy yuridik ekspertiza o‘rnini bosmaydi.

## Python paketlari

Mac’dagi sinov muhiti metadata qiymatlari va Windows uchun alohida belgilangan versiyalar keltirilgan. Windows CUDA tanlovi [PyTorch nashrlari](https://pytorch.org/get-started/previous-versions/) bo‘yicha tuzilgan. Windows drayveri, PowerShell va tizim kutubxonalari o‘sha kompyuterda tekshiriladi.

| Paket va manba | Versiya | Litsenziya | Vazifasi |
|---|---|---|---|
| [aiofiles](https://pypi.org/project/aiofiles/24.1.0/) | 24.1.0 | Apache-2.0 | Telegram bot, filtrlar va asinxron fayllar |
| [aiogram](https://pypi.org/project/aiogram/3.22.0/) | 3.22.0 | MIT | Telegram bot, filtrlar va asinxron fayllar |
| [aiohappyeyeballs](https://pypi.org/project/aiohappyeyeballs/2.7.1/) | 2.7.1 | PSF-2.0 | Telegram uchun HTTP mijoz va ulanish navbati |
| [aiohttp](https://pypi.org/project/aiohttp/3.12.15/) | 3.12.15 | Apache-2.0 AND MIT | Telegram uchun HTTP mijoz va ulanish navbati |
| [aiosignal](https://pypi.org/project/aiosignal/1.4.0/) | 1.4.0 | Apache-2.0 | Telegram uchun HTTP mijoz va ulanish navbati |
| [annotated-doc](https://pypi.org/project/annotated-doc/0.0.7/) | 0.0.7 | MIT | FastAPI so‘rovlari, ASGI va fon vazifalari |
| [annotated-types](https://pypi.org/project/annotated-types/0.8.0/) | 0.8.0 | MIT | Validatsiya va tur annotatsiyalari |
| [anyio](https://pypi.org/project/anyio/4.16.0/) | 4.16.0 | MIT | FastAPI so‘rovlari, ASGI va fon vazifalari |
| [attrs](https://pypi.org/project/attrs/26.1.0/) | 26.1.0 | MIT | Validatsiya va tur annotatsiyalari |
| [certifi](https://pypi.org/project/certifi/2026.11.20/) | 2026.11.20 | MPL-2.0 | HTTP, TLS va matn kodlash |
| [charset-normalizer](https://pypi.org/project/charset-normalizer/3.5.3/) | 3.5.3 | MIT | HTTP, TLS va matn kodlash |
| [click](https://pypi.org/project/click/8.5.1/) | 8.5.1 | BSD-3-Clause | Buyruq qatori |
| [defusedxml](https://pypi.org/project/defusedxml/0.7.1/) | 0.7.1 | PSF-2.0 | XML o‘qish va xavfsiz tahlil |
| [et_xmlfile](https://pypi.org/project/et_xmlfile/2.0.0/) | 2.0.0 | MIT | Excel katalogi va XML yozuvi |
| [fastapi](https://pypi.org/project/fastapi/0.168.3/) | 0.168.3 | MIT | FastAPI so‘rovlari, ASGI va fon vazifalari |
| [filelock](https://pypi.org/project/filelock/4.6.2/) | 4.6.2 | MIT | PyTorch fayl boshqaruvi va shablonlari |
| [frozenlist](https://pypi.org/project/frozenlist/1.8.0/) | 1.8.0 | Apache-2.0 | Telegram uchun HTTP mijoz va ulanish navbati |
| [fsspec](https://pypi.org/project/fsspec/2026.9.0/) | 2026.9.0 | BSD-3-Clause | PyTorch fayl boshqaruvi va shablonlari |
| [h11](https://pypi.org/project/h11/0.16.0/) | 0.16.0 | MIT | HTTP, TLS va matn kodlash |
| [httpcore](https://pypi.org/project/httpcore/1.0.9/) | 1.0.9 | BSD-3-Clause | HTTP, TLS va matn kodlash |
| [httpcore2](https://pypi.org/project/httpcore2/2.18.1/) | 2.18.1 | BSD-3-Clause | HTTP, TLS va matn kodlash |
| [httpx](https://pypi.org/project/httpx/0.29.0/) | 0.29.0 | BSD-3-Clause | HTTP, TLS va matn kodlash |
| [httpx2](https://pypi.org/project/httpx2/2.18.1/) | 2.18.1 | BSD-3-Clause | HTTP, TLS va matn kodlash |
| [idna](https://pypi.org/project/idna/3.22/) | 3.22 | BSD-3-Clause | HTTP, TLS va matn kodlash |
| [Jinja2](https://pypi.org/project/Jinja2/3.1.6/) | 3.1.6 | BSD-3-Clause | PyTorch fayl boshqaruvi va shablonlari |
| [json_repair](https://pypi.org/project/json_repair/0.64.10/) | 0.64.10 | MIT | Model JSON javobini tiklash va sxemani tekshirish |
| [jsonschema](https://pypi.org/project/jsonschema/4.26.0/) | 4.26.0 | MIT | Model JSON javobini tiklash va sxemani tekshirish |
| [jsonschema-specifications](https://pypi.org/project/jsonschema-specifications/2025.9.1/) | 2025.9.1 | MIT | Model JSON javobini tiklash va sxemani tekshirish |
| [lxml](https://pypi.org/project/lxml/6.2.1/) | 6.2.1 | BSD-3-Clause | XML o‘qish va xavfsiz tahlil |
| [magic-filter](https://pypi.org/project/magic-filter/1.0.12/) | 1.0.12 | MIT | Telegram bot, filtrlar va asinxron fayllar |
| [MarkupSafe](https://pypi.org/project/MarkupSafe/3.0.4/) | 3.0.4 | BSD-3-Clause | PyTorch fayl boshqaruvi va shablonlari |
| [mpmath](https://pypi.org/project/mpmath/1.3.0/) | 1.3.0 | BSD-3-Clause | PyTorch hisoblash graflari va matematika |
| [multidict](https://pypi.org/project/multidict/6.9.1/) | 6.9.1 | Apache-2.0 | Telegram uchun HTTP mijoz va ulanish navbati |
| [networkx](https://pypi.org/project/networkx/3.6.1/) | 3.6.1 | BSD-3-Clause | PyTorch hisoblash graflari va matematika |
| [numpy](https://pypi.org/project/numpy/2.4.6/) | 2.4.6 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | Arxiv vektorlari va tasvir matritsalari |
| [opencv-python](https://pypi.org/project/opencv-python/4.14.0.94/) | 4.14.0.94 | Apache-2.0, MIT paketlash | Video, kamera va suratni xiralashtirish |
| [openpyxl](https://pypi.org/project/openpyxl/3.1.5/) | 3.1.5 | MIT | Excel katalogi va XML yozuvi |
| [opentelemetry-api](https://pypi.org/project/opentelemetry-api/1.46.2/) | 1.46.2 | Apache-2.0 | HTTP kutubxonasi telemetriya interfeysi |
| [pillow](https://pypi.org/project/pillow/13.0.0/) | 13.0.0 | MIT-CMU | Tasvir bilan ishlash |
| [pip](https://pypi.org/project/pip/23.2.1/) | 23.2.1 | MIT | Versiyalar va paketlarni o‘rnatish |
| [propcache](https://pypi.org/project/propcache/0.5.4/) | 0.5.4 | Apache-2.0 | Telegram uchun HTTP mijoz va ulanish navbati |
| [psutil](https://pypi.org/project/psutil/7.2.2/) | 7.2.2 | BSD-3-Clause | YOLO yordamchi tizimlari va model hisoblash xarajati |
| [pydantic](https://pypi.org/project/pydantic/2.11.10/) | 2.11.10 | MIT | Validatsiya va tur annotatsiyalari |
| [pydantic_core](https://pypi.org/project/pydantic_core/2.33.2/) | 2.33.2 | MIT | Validatsiya va tur annotatsiyalari |
| [pypdf](https://pypi.org/project/pypdf/7.4.1/) | 7.4.1 | BSD-3-Clause | PDF sahifalaridan matn olish |
| [python-docx](https://pypi.org/project/python-docx/1.2.0/) | 1.2.0 | MIT | DOCX hujjat va taklif loyihalari |
| [python-dotenv](https://pypi.org/project/python-dotenv/1.2.4/) | 1.2.4 | BSD-3-Clause | Mahalliy .env sozlamalari |
| [python-multipart](https://pypi.org/project/python-multipart/0.0.36/) | 0.0.36 | Apache-2.0 | Fayl yuklash so‘rovlari |
| [PyYAML](https://pypi.org/project/PyYAML/6.0.5/) | 6.0.5 | MIT | YOLO sozlamalari |
| [referencing](https://pypi.org/project/referencing/0.37.0/) | 0.37.0 | MIT | Model JSON javobini tiklash va sxemani tekshirish |
| [requests](https://pypi.org/project/requests/2.34.2/) | 2.34.2 | Apache-2.0 | HTTP, TLS va matn kodlash |
| [rpds-py](https://pypi.org/project/rpds-py/2026.9.1/) | 2026.9.1 | MIT | Model JSON javobini tiklash va sxemani tekshirish |
| [setuptools](https://pypi.org/project/setuptools/84.2.1/) | 84.2.1 | MIT | Versiyalar va paketlarni o‘rnatish |
| [starlette](https://pypi.org/project/starlette/1.10.0/) | 1.10.0 | BSD-3-Clause | FastAPI so‘rovlari, ASGI va fon vazifalari |
| [sympy](https://pypi.org/project/sympy/1.14.0/) | 1.14.0 | BSD-3-Clause | PyTorch hisoblash graflari va matematika |
| [torch](https://pypi.org/project/torch/2.16.0/) | 2.16.0 | Apache-2.0 AND Apache-2.0 WITH LLVM-exception AND BSD-2-Clause AND BSD-3-Clause AND BSL-1.0 AND ISC AND MIT AND Zlib | YOLO uchun tensorlar va hisoblash qurilmasi |
| [torchvision](https://pypi.org/project/torchvision/0.29.2/) | 0.29.2 | BSD-3-Clause | YOLO uchun tasvir operatorlari |
| [truststore](https://pypi.org/project/truststore/0.10.5/) | 0.10.5 | MIT | HTTP, TLS va matn kodlash |
| [typing-inspection](https://pypi.org/project/typing-inspection/0.4.5/) | 0.4.5 | MIT | Validatsiya va tur annotatsiyalari |
| [typing_extensions](https://pypi.org/project/typing_extensions/4.16.0/) | 4.16.0 | PSF-2.0 | Validatsiya va tur annotatsiyalari |
| [ultralytics](https://pypi.org/project/ultralytics/8.4.246/) | 8.4.246 | AGPL-3.0 | YOLO modellarini yuklash va ishga tushirish |
| [ultralytics-platform](https://pypi.org/project/ultralytics-platform/0.2.11/) | 0.2.11 | AGPL-3.0-only | YOLO yordamchi tizimlari va model hisoblash xarajati |
| [ultralytics-thop](https://pypi.org/project/ultralytics-thop/2.2.6/) | 2.2.6 | AGPL-3.0 | YOLO yordamchi tizimlari va model hisoblash xarajati |
| [urllib3](https://pypi.org/project/urllib3/2.8.1/) | 2.8.1 | MIT | HTTP, TLS va matn kodlash |
| [uvicorn](https://pypi.org/project/uvicorn/0.58.0/) | 0.58.0 | BSD-3-Clause | FastAPI so‘rovlari, ASGI va fon vazifalari |
| [yarl](https://pypi.org/project/yarl/1.25.1/) | 1.25.1 | Apache-2.0 | Telegram uchun HTTP mijoz va ulanish navbati |
| [colorama](https://pypi.org/project/colorama/0.4.6/) | 0.4.6 | BSD-3-Clause | Windows terminali |
| [torch Windows](https://pytorch.org/get-started/previous-versions/) | 2.11.0, CUDA build +cu128 | BSD-3-Clause va PyTorch bildirishnomalari | YOLO, Windows CUDA yoki CPU |
| [torchvision Windows](https://pytorch.org/get-started/previous-versions/) | 0.26.0, CUDA build +cu128 | BSD-3-Clause | Windows tasvir operatorlari |


## Windows demo va oʻzbekcha ovoz

* [OvozAI STT](https://huggingface.co/ali10x/ovoz-stt-v1-220m) va [OvozAI TTS](https://huggingface.co/ali10x/ovoz-tts-v1) · Apache-2.0. Model va frontend mualliflari huquqlari saqlanadi. GigaAM uchun MIT matni ham backend/models/voice papkasida. Aniq reviziyalar va SHA-256 qiymatlari backend/tools/voice_setup.py faylida.
* Windows nashrida CPython 3.12.10 x64 va ONNX Runtime bor. Kutubxonalar litsenziyalari Python tarqatmasi hamda paketlar yonida saqlanadi. Windows ZIP ichida Ollama, Qwen va kamera vaznlari yoʻq.
* Manrope va JetBrains Mono shriftlari mahalliy fayllardan yuklanadi. [Manrope](https://github.com/sharanda/manrope) va [JetBrains Mono](https://github.com/JetBrains/JetBrainsMono) · SIL Open Font License.
* Loyiha MIT litsenziyasi uchinchi tomon kodi, modellar va berilgan hakaton maʼlumotlari uchun alohida shartlarni almashtirmaydi.
