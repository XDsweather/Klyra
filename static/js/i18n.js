(function () {
  const AGENTS = {
    manager:   { icon: 'crown',          uz: 'Menejer',   ru: 'Менеджер' },
    sales:     { icon: 'message-circle', uz: 'Sotuvchi',  ru: 'Продавец' },
    marketing: { icon: 'megaphone',      uz: 'Marketing', ru: 'Маркетинг' },
    vision:    { icon: 'cctv',           uz: 'Kamera',    ru: 'Видение' },
    warehouse: { icon: 'package',        uz: 'Ombor',     ru: 'Склад' },
    archive:   { icon: 'library',        uz: 'Arxiv',     ru: 'Архив' },
    reporter:  { icon: 'bar-chart-3',    uz: 'Hisobot',   ru: 'Отчёты' },
    guard:     { icon: 'shield',         uz: "Qo'riqchi", ru: 'Страж' },
  };

  const DICT = {
    uz: {
      brand_sub: 'AI Xodim',
      skip_to_main: "Asosiy kontentga o'tish",
      nav_dashboard: 'Boshqaruv paneli',
      nav_onboarding: 'Katalog va Ombor',
      nav_qr_tables: 'Stol QR',
      nav_archive: 'Hujjat arxivi',
      nav_agents: 'Agentlar daraxti',
      nav_settings: 'AI sozlamalari',
      nav_tariffs: 'Tariflar',
      nav_pitch: 'Taqdimot',
      lock_session: 'Chiqish',
      mode_mock: 'DEMO',
      mode_live: 'JONLI',
      mock_banner: "Demo rejim — ma'lumotlar namunaviy",
      status_offline: 'Offline · Lokal AI',
      status_cloud: 'Cloud: {provider}',
      status_fallback_pill: 'Zaxira AI: {model}',
      cloud_warning: "Diqqat: Ma'lumot qurilmadan chiqmoqda ({provider} bulutli AI faol)",
      health_llm: 'LLM',
      health_camera: 'Kamera',
      health_bot: 'Bot',

      login_title: 'Klyra Business tizimiga kirish',
      login_desc: "Boshqaruv panelini ochish uchun parolni kiriting (demo: klyra2026).",
      login_label: 'Parol',
      login_placeholder: 'Parolni kiriting…',
      login_submit: 'Kirish',
      login_ok: 'Tizimga kirildi',
      login_err: "Parol noto'g'ri yoki bo'sh. Qayta urinib ko'ring.",

      dash_title: 'Boshqaruv paneli',
      kpi_orders: 'Buyurtmalar',
      kpi_revenue: 'Tushum',
      kpi_verified: 'Tekshirilgan',
      kpi_blocked: 'Bloklangan hujumlar',
      mini_alerts: 'Ogohlantirishlar',
      mini_hours: 'Tejalgan vaqt (taxminiy)',
      mini_hours_tip: 'Har bir vazifa uchun taxminan 3 daqiqa hisobida',
      hours_unit: 'soat',

      metrics_title: "Jonli ko'rsatkichlar",
      metrics_avg_resp: "O'rtacha javob",
      metrics_verified: 'Tekshirilgan',
      metrics_retries: 'Qayta urinish',
      metrics_model_host: 'Model / Host',

      feed_title: 'Jonli Agent Oqimi',
      feed_streaming: 'Jonli · 2s',
      feed_paused: "To'xtatilgan",
      feed_pause_btn: "To'xtatish",
      feed_resume_btn: 'Davom ettirish',
      feed_filter_all: 'Hammasi',
      feed_filter_issues: 'Muammolar',
      feed_empty: 'Hali agent vazifasi yo‘q',

      status_pending: 'Kutilmoqda',
      status_running: 'Bajarilmoqda…',
      status_verifying: 'Tekshirilmoqda…',
      status_done: 'Tasdiqlandi',
      status_failed: 'Xato / Qayta urinish',
      status_needs_approval: 'Tasdiq kerak',
      status_blocked: 'Hujum bloklandi',
      status_fallback: 'Zaxira AI',

      action_publish_post: 'Post joylash',
      action_discount: 'Chegirma',
      action_refund: 'Pul qaytarish',
      action_change_price: "Narx o'zgartirish",
      action_draft_document: 'Hujjat loyihasi',
      action_bulk_message: 'Ommaviy xabar',

      order_new: 'Yangi',
      order_confirmed: 'Tasdiqlangan',
      order_done: 'Bajarildi',
      order_cancelled: 'Bekor qilingan',

      approvals_title: 'Tasdiq kutilmoqda',
      approvals_empty: "Tasdiq kutayotgan amal yo'q",
      details_toggle: 'Tafsilot',
      approve_btn: 'Tasdiqlash',
      reject_btn: 'Rad etish',
      approval_approved: 'Amal tasdiqlandi.',
      approval_rejected: 'Amal rad etildi.',

      alerts_title: 'Kamera va xavfsizlik',
      alerts_empty: "Ogohlantirishlar yo'q",
      alert_no_helmet: 'Kaskasiz xodim',
      alert_no_vest: 'Jiletsiz xodim',
      alert_restricted_zone: 'Cheklangan hudud',
      alert_after_hours: 'Ish vaqtidan tashqari',
      alert_injection_blocked: 'Hujum bloklandi',
      alert_stock_mismatch: 'Ombor tafovuti',
      alert_low_stock: 'Kam qoldiq',
      lightbox_privacy: 'Yuzlar maxfiylik uchun avtomatik xiralashtirilgan',
      close_btn: 'Yopish',

      orders_title: "So'nggi buyurtmalar",
      orders_empty: "Hali buyurtma yo'q",
      col_id: 'ID',
      col_time: 'Vaqt',
      col_customer: 'Mijoz',
      col_items: 'Mahsulotlar',
      col_total: 'Jami',
      col_status: 'Holat',

      mock_bar_label: 'Demo simulyatori (D):',
      sim_no_helmet: 'Kaskasiz',
      sim_no_vest: 'Jiletsiz',
      sim_restricted_zone: 'Taqiqlangan zona',
      sim_injection: 'Hujum',
      sim_order: 'Buyurtma',
      sim_low_stock: 'Kam qoldiq',
      sim_done: 'Simulyatsiya bajarildi',

      chat_fab: 'Mijoz chati',
      chat_title: 'Klyra AI Chati',
      chat_subtitle: "Telegram zaxira kanali",
      chat_placeholder: "Xabar yozing (masalan: Qora kurtka bormi?)…",
      chat_send: 'Yuborish',
      chat_welcome: "Assalomu alaykum! Mahsulot, narx yoki buyurtma bo'yicha yozishingiz mumkin.",

      onboard_title: 'Biznesni ulash',
      onboard_subtitle: "Excel katalog yuklang — barcha AI agentlar avtomatik sozlanadi.",
      onboard_drop_title: "Excel (.xlsx) faylni shu yerga tashlang yoki tanlang",
      onboard_drop_hint: "1-varaq ustunlari: name | category | price | stock | description",
      onboard_name: 'Biznes nomi',
      onboard_type: 'Biznes turi',
      onboard_tone: 'Muloqot uslubi',
      onboard_hours: 'Ish vaqti',
      onboard_submit: 'AI xodimni yaratish',
      onboard_demo_cafe: "Demo: cafe_menu.xlsx (Kafe) ga o'tish",
      onboard_ready: 'AI xodim tayyor',
      onboard_go_dash: "Boshqaruv paneliga o'tish",

      archive_title: 'Hujjat arxivi (RAG)',
      archive_subtitle: "Rolga asoslangan kirish nazorati: har bir javob ruxsat etilgan hujjat sahifasiga tayanadi.",
      archive_upload_title: 'Hujjat yuklash (.docx / .pdf)',
      archive_roles_label: "Kirish rollari:",
      archive_upload_btn: 'Arxivga yuklash',
      archive_ask_title: "Arxivdan so'rash",
      archive_role_label: 'Foydalanuvchi roli',
      archive_question_label: 'Savolingiz',
      archive_ask_btn: "Javob olish",
      archive_sources_label: 'Manbalar:',

      settings_title: 'AI Sozlamalari',
      settings_subtitle: "Sukut bo'yicha 100% lokal Ollama ishlaydi. Bulutli provayderlar faqat o'z API kalitingiz bilan (BYOK).",
      settings_provider: 'AI Provayder',
      settings_model: 'Model nomi',
      settings_apikey: 'API Kalit (BYOK)',
      settings_apikey_set: 'Kalit saqlangan',
      settings_agent_models: 'Har bir agent uchun model (ixtiyoriy)',
      settings_agent_models_desc: "Kerakli agentga alohida provayder va model biriktirishingiz mumkin.",
      settings_default_provider: 'Standart',
      settings_lan_title: 'Lokal tarmoq (LAN) havolasi',
      settings_lan_desc: "Hakamlar va telefonlar bir xil Wi-Fi orqali skanerlab kirishi mumkin:",
      settings_lan_copy: 'Nusxalash',
      settings_lan_copied: 'Havola nusxalandi',
      settings_save: 'Sozlamalarni saqlash',
      settings_saved: 'Sozlamalar saqlandi',
      settings_local_ok: "100% Lokal va Offline rejim faol. Ma'lumotlar qurilmadan tashqariga chiqmaydi.",

      tariffs_title: 'Klyra Business Tariflari',
      tariffs_subtitle: "Kichik biznes AI'ni obunaga oladi, katta korxona AI'ga egalik qiladi.",
      price_after_pilot: 'Narx: pilotdan keyin',

      agents_title: 'Agentlar Daraxti',
      agents_subtitle: "Menejer orkestratori va ixtisoslashgan sub-agentlar iyerarxiyasi.",
      agents_inspector: 'Agent tafsilotlari',
      agents_select_hint: "Tafsilotlarni ko'rish uchun daraxtdagi agentni bosing.",

      qa_chat: '+ Mijoz chati',
      qa_report: 'Kunlik hisobot',
      qa_post: 'Post yaratish',
      sb_label: 'Boshlash uchun 3 qadam:',
      sb_step_chat: 'Chatda sinab ko‘ring',
      sb_step_demo: 'Demo hodisa yuboring',
      sb_step_approve: 'Tasdiq kartasini bosing',
      kpi_hours: 'Tejalgan vaqt (soat)',
      demo_label: 'Sinab ko‘rish:',
      demo_order: 'Buyurtma',
      demo_no_helmet: 'Kaskasiz',
      demo_injection: 'Hujum',
      demo_low_stock: 'Kam qoldiq',
      coming_soon: 'Tez kunda',
      camera_soon_desc: 'Kaska, jilet va zona nazorati keyingi bosqichda yoqiladi.',
      feed_filter_final: 'Natijalar',
      tab_orders: 'So‘nggi buyurtmalar',
      tab_products: 'Mahsulotlar va qoldiqlar',
      col_action: 'Amal',
      col_product: 'Mahsulot',
      col_category: 'Kategoriya',
      col_price: 'Narx',
      col_stock: 'Qoldiq',
      tech_verified: 'Tekshirilgan:',
      tech_avg_resp: 'O‘rtacha javob:',
      tech_retries: 'Qayta urinish:',
      tech_model: 'Model:',

      gpu_title: 'GPU / Ollama ulanishi',
      gpu_server_url: 'Server manzili',
      gpu_test: 'Tekshirish',
      gpu_connect: 'Ulash',
      gpu_hint: 'Lokal kompyuter yoki tarmoqdagi GPU / MacBook Ollama server manzilini kiriting.',

      qr_title: 'Stol QR kodlari',
      qr_subtitle: 'Har bir stol uchun QR kod yarating — mijoz skanerlab menyudan buyurtma beradi, stol band qiladi yoki ofitsant chaqiradi.',
      qr_print: 'Chop etish',
      qr_count: 'Stollar soni',
      qr_base_url: 'Asosiy manzil (telefonlar uchun)',
      qr_generate: 'QR kodlarni yaratish',

      hp_title: 'Tizim holati',
      hp_llm: 'LLM',
      hp_model: 'Model',
      hp_camera: 'Kamera',
      hp_bot: 'Telegram bot',
      hp_db: 'Baza',
      hp_lan: 'LAN URL',
      status_lan: 'LAN · Lokal AI',
    },
    ru: {
      brand_sub: 'ИИ-сотрудник',
      skip_to_main: 'Перейти к основному содержимому',
      nav_dashboard: 'Панель управления',
      nav_onboarding: 'Каталог и склад',
      nav_qr_tables: 'QR столов',
      nav_archive: 'Архив документов',
      nav_agents: 'Дерево агентов',
      nav_settings: 'Настройки ИИ',
      nav_tariffs: 'Тарифы',
      nav_pitch: 'Презентация',
      lock_session: 'Выйти',
      mode_mock: 'ДЕМО',
      mode_live: 'LIVE',
      mock_banner: 'Демо-режим — пример данных',
      status_offline: 'Offline · Локальный ИИ',
      status_cloud: 'Cloud: {provider}',
      status_fallback_pill: 'Резервный ИИ: {model}',
      cloud_warning: 'Внимание: данные покидают устройство (активен облачный ИИ: {provider})',
      health_llm: 'LLM',
      health_camera: 'Камера',
      health_bot: 'Бот',

      login_title: 'Вход в Klyra Business',
      login_desc: 'Введите пароль для доступа к панели (демо: klyra2026).',
      login_label: 'Пароль',
      login_placeholder: 'Введите пароль…',
      login_submit: 'Войти',
      login_ok: 'Вход выполнен',
      login_err: 'Неверный или пустой пароль.',

      dash_title: 'Панель управления',
      kpi_orders: 'Заказы',
      kpi_revenue: 'Выручка',
      kpi_verified: 'Проверено',
      kpi_blocked: 'Отражено атак',
      mini_alerts: 'Оповещения',
      mini_hours: 'Сэкономлено (примерно)',
      mini_hours_tip: 'Оценка около 3 мин на задачу',
      hours_unit: 'ч',

      metrics_title: 'Живые метрики',
      metrics_avg_resp: 'Средний ответ',
      metrics_verified: 'Проверено',
      metrics_retries: 'Повторы',
      metrics_model_host: 'Модель / Хост',

      feed_title: 'Живая лента агентов',
      feed_streaming: 'Поток · 2с',
      feed_paused: 'Пауза',
      feed_pause_btn: 'Пауза',
      feed_resume_btn: 'Продолжить',
      feed_filter_all: 'Все',
      feed_filter_issues: 'Проблемы',
      feed_empty: 'Задач агентов пока нет',

      status_pending: 'Ожидает',
      status_running: 'Выполняется…',
      status_verifying: 'Проверка…',
      status_done: 'Подтверждено',
      status_failed: 'Ошибка / Повтор',
      status_needs_approval: 'Ждёт одобрения',
      status_blocked: 'Атака отражена',
      status_fallback: 'Резервный ИИ',

      action_publish_post: 'Публикация поста',
      action_discount: 'Скидка',
      action_refund: 'Возврат средств',
      action_change_price: 'Изменение цены',
      action_draft_document: 'Проект документа',
      action_bulk_message: 'Массовая рассылка',

      order_new: 'Новый',
      order_confirmed: 'Подтверждён',
      order_done: 'Выполнен',
      order_cancelled: 'Отменён',

      approvals_title: 'Ожидают одобрения',
      approvals_empty: 'Нет действий на одобрение',
      details_toggle: 'Детали',
      approve_btn: 'Одобрить',
      reject_btn: 'Отклонить',
      approval_approved: 'Действие одобрено.',
      approval_rejected: 'Действие отклонено.',

      alerts_title: 'Камеры и безопасность',
      alerts_empty: 'Оповещений пока нет',
      alert_no_helmet: 'Без каски',
      alert_no_vest: 'Без жилета',
      alert_restricted_zone: 'Запретная зона',
      alert_after_hours: 'После рабочего времени',
      alert_injection_blocked: 'Атака отражена',
      alert_stock_mismatch: 'Расхождение склада',
      alert_low_stock: 'Низкий остаток',
      lightbox_privacy: 'Лица автоматически размыты для приватности',
      close_btn: 'Закрыть',

      orders_title: 'Последние заказы',
      orders_empty: 'Заказов пока нет',
      col_id: 'ID',
      col_time: 'Время',
      col_customer: 'Клиент',
      col_items: 'Товары',
      col_total: 'Сумма',
      col_status: 'Статус',

      mock_bar_label: 'Демо-симулятор (D):',
      sim_no_helmet: 'Без каски',
      sim_no_vest: 'Без жилета',
      sim_restricted_zone: 'Запретная зона',
      sim_injection: 'Атака',
      sim_order: 'Заказ',
      sim_low_stock: 'Мало на складе',
      sim_done: 'Симуляция выполнена',

      chat_fab: 'Веб-чат',
      chat_title: 'Klyra AI Чат',
      chat_subtitle: 'Резервный канал Telegram',
      chat_placeholder: 'Напишите сообщение…',
      chat_send: 'Отправить',
      chat_welcome: 'Здравствуйте! Спросите о товарах, ценах или оформите заказ.',

      onboard_title: 'Подключить бизнес',
      onboard_subtitle: 'Загрузите Excel-каталог — все агенты настроятся автоматически.',
      onboard_drop_title: 'Перетащите файл .xlsx сюда или выберите',
      onboard_drop_hint: 'Колонки листа 1: name | category | price | stock | description',
      onboard_name: 'Название бизнеса',
      onboard_type: 'Тип бизнеса',
      onboard_tone: 'Стиль общения',
      onboard_hours: 'Часы работы',
      onboard_submit: 'Создать ИИ-сотрудника',
      onboard_demo_cafe: 'Демо: переключить на cafe_menu.xlsx',
      onboard_ready: 'ИИ-сотрудник готов',
      onboard_go_dash: 'Перейти в панель управления',

      archive_title: 'Архив документов (RAG)',
      archive_subtitle: 'Контроль доступа по ролям: ответ опирается только на разрешённые документы.',
      archive_upload_title: 'Загрузить документ (.docx / .pdf)',
      archive_roles_label: 'Доступные роли:',
      archive_upload_btn: 'Загрузить в архив',
      archive_ask_title: 'Задать вопрос архиву',
      archive_role_label: 'Роль пользователя',
      archive_question_label: 'Ваш вопрос',
      archive_ask_btn: 'Получить ответ',
      archive_sources_label: 'Источники:',

      settings_title: 'Настройки ИИ',
      settings_subtitle: 'По умолчанию работает 100% локальная Ollama. Облачные провайдеры — только через ваш API-ключ.',
      settings_provider: 'Провайдер ИИ',
      settings_model: 'Модель',
      settings_apikey: 'API-ключ (BYOK)',
      settings_apikey_set: 'Ключ сохранён',
      settings_agent_models: 'Модель для каждого агента (опционально)',
      settings_agent_models_desc: 'Назначьте отдельного провайдера и модель конкретным агентам.',
      settings_default_provider: 'По умолчанию',
      settings_lan_title: 'Адрес в локальной сети (LAN)',
      settings_lan_desc: 'Жюри и телефоны в том же Wi-Fi могут отсканировать QR-код:',
      settings_lan_copy: 'Копировать',
      settings_lan_copied: 'Ссылка скопирована',
      settings_save: 'Сохранить настройки',
      settings_saved: 'Настройки сохранены',
      settings_local_ok: 'Активен 100% локальный режим. Данные не покидают устройство.',

      tariffs_title: 'Тарифы Klyra Business',
      tariffs_subtitle: 'Малый бизнес берёт ИИ по подписке, крупное предприятие владеет ИИ.',
      price_after_pilot: 'Цена: после пилота',

      agents_title: 'Дерево агентов',
      agents_subtitle: 'Иерархия оркестратора и специализированных субагентов.',
      agents_inspector: 'Детали агента',
      agents_select_hint: 'Нажмите на любого агента в дереве для просмотра деталей.',

      qa_chat: '+ Чат клиента',
      qa_report: 'Дневной отчёт',
      qa_post: 'Создать пост',
      sb_label: '3 шага для старта:',
      sb_step_chat: 'Проверьте в чате',
      sb_step_demo: 'Отправьте демо-событие',
      sb_step_approve: 'Нажмите карточку подтверждения',
      kpi_hours: 'Сэкономлено (ч)',
      demo_label: 'Попробовать:',
      demo_order: 'Заказ',
      demo_no_helmet: 'Без каски',
      demo_injection: 'Атака',
      demo_low_stock: 'Малый остаток',
      coming_soon: 'Скоро',
      camera_soon_desc: 'Контроль касок, жилетов и зон будет включён на следующем этапе.',
      feed_filter_final: 'Результаты',
      tab_orders: 'Последние заказы',
      tab_products: 'Товары и остатки',
      col_action: 'Действие',
      col_product: 'Товар',
      col_category: 'Категория',
      col_price: 'Цена',
      col_stock: 'Остаток',
      tech_verified: 'Проверено:',
      tech_avg_resp: 'Средний ответ:',
      tech_retries: 'Повторы:',
      tech_model: 'Модель:',

      gpu_title: 'Подключение GPU / Ollama',
      gpu_server_url: 'Адрес сервера',
      gpu_test: 'Проверить',
      gpu_connect: 'Подключить',
      gpu_hint: 'Укажите адрес локального или сетевого сервера GPU / MacBook Ollama.',

      qr_title: 'QR-коды столов',
      qr_subtitle: 'Создайте QR-код для каждого стола — гость сможет заказать меню, забронировать стол или позвать официанта.',
      qr_print: 'Печать',
      qr_count: 'Количество столов',
      qr_base_url: 'Базовый адрес (для телефонов)',
      qr_generate: 'Создать QR-коды',

      hp_title: 'Состояние системы',
      hp_llm: 'LLM',
      hp_model: 'Модель',
      hp_camera: 'Камера',
      hp_bot: 'Telegram бот',
      hp_db: 'База',
      hp_lan: 'LAN URL',
      status_lan: 'LAN · Локальный ИИ',
    },
  };

  let currentLang = localStorage.getItem('klyra_lang') || 'uz';
  if (!DICT[currentLang]) currentLang = 'uz';

  function t(key, params) {
    const table = DICT[currentLang] || DICT.uz;
    let str = table[key] || DICT.uz[key] || key;
    if (params) {
      Object.keys(params).forEach((k) => {
        str = str.replaceAll(`{${k}}`, String(params[k]));
      });
    }
    return str;
  }

  function getAgentMeta(id) {
    const key = String(id || '').toLowerCase().trim();
    const info = AGENTS[key];
    if (!info) return { id: key || 'system', icon: 'bot', label: id || 'Agent' };
    return { id: key, icon: info.icon, label: info[currentLang] || info.uz };
  }

  function formatUZS(value) {
    const num = Number(value || 0);
    const formatted = new Intl.NumberFormat('ru-RU').format(Math.round(num));
    return currentLang === 'ru' ? `${formatted} сум` : `${formatted} so'm`;
  }

  function formatUZSCompact(value) {
    const num = Number(value || 0);
    const unit = currentLang === 'ru' ? 'сум' : "so'm";
    const mlrd = currentLang === 'ru' ? 'млрд' : 'mlrd';
    const mln = currentLang === 'ru' ? 'млн' : 'mln';
    if (num >= 1_000_000_000) {
      const v = (num / 1_000_000_000).toFixed(2).replace(/\.00$/, '').replace('.', ',');
      return `${v} ${mlrd} ${unit}`;
    }
    if (num >= 1_000_000) {
      const v = (num / 1_000_000).toFixed(2).replace(/\.00$/, '').replace('.', ',');
      return `${v} ${mln} ${unit}`;
    }
    return formatUZS(num);
  }

  function formatTime(ts) {
    if (!ts) return '--:--';
    const d = new Date(ts);
    if (Number.isNaN(d.getTime())) {
      const m = String(ts).match(/(\d{2}:\d{2}(?::\d{2})?)/);
      return m ? m[1] : String(ts);
    }
    return new Intl.DateTimeFormat('uz-UZ', {
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
      hour12: false,
    }).format(d);
  }

  function formatMs(ms) {
    const n = Number(ms);
    if (!Number.isFinite(n) || n <= 0) return '';
    return n >= 1000 ? `${(n / 1000).toFixed(1)}s` : `${Math.round(n)}ms`;
  }

  function applyI18n(root) {
    const scope = root || document;
    scope.querySelectorAll('[data-i18n]').forEach((el) => {
      el.textContent = t(el.getAttribute('data-i18n'));
    });
    scope.querySelectorAll('[data-i18n-placeholder]').forEach((el) => {
      el.setAttribute('placeholder', t(el.getAttribute('data-i18n-placeholder')));
    });
    document.documentElement.lang = currentLang === 'ru' ? 'ru' : 'uz';
  }

  function setLang(lang) {
    if (!DICT[lang]) return;
    currentLang = lang;
    localStorage.setItem('klyra_lang', lang);
    applyI18n();
    window.dispatchEvent(new CustomEvent('klyra:lang-changed', { detail: { lang } }));
  }

  window.KlyraI18n = {
    AGENTS,
    getLang: () => currentLang,
    setLang,
    t,
    getAgentMeta,
    formatUZS,
    formatUZSCompact,
    formatTime,
    formatMs,
    applyI18n,
  };
})();
