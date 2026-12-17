/**
 * Klyra Business v0.0.1 — Pitch Presentation Content (Uzbek)
 * Jamoa barcha matn va havolalarni faqat shu fayldan tahrirlashi mumkin.
 */
window.PITCH_CONTENT = {
  brand: 'Klyra Business',
  version: 'v0.0.1',
  telegramBotUsername: '{BOT_USERNAME}',
  telegramBotUrl: 'https://t.me/{BOT_USERNAME}',

  slides: [
    {
      id: 'hero',
      title: 'Klyra Business',
      tagline: "Biznesingiz uchun AI xodim — sotadi, kuzatadi, o'zini tekshiradi",
      teamPlaceholder: '{JAMOA NOMI · Navoiy AI Challenge}',
    },
    {
      id: 'muammo',
      title: 'Muammo',
      cards: [
        {
          icon: 'store',
          heading: 'Kichik biznes',
          text: "Tadbirkor 5 kishining ishini yolg'iz qiladi: sotuv, mijozlar, ombor va hisob.",
        },
        {
          icon: 'factory',
          heading: 'Katta korxona',
          text: "Zavodlar hujjat izlash va qo'lbola nazoratga har kuni soatlab vaqt yo'qotadi.",
        },
      ],
    },
    {
      id: 'bozor',
      title: 'Bozor hajmi',
      stats: [
        {
          number: '1 236 126',
          label: 'Kichik tadbirkorlik subyekti',
          source: 'Manba: stat.uz, 01.07.2026',
        },
        {
          number: '45,6%',
          label: 'Kichik biznesning YaIMdagi ulushi',
          source: 'Manba: UzDaily, 2026',
        },
      ],
    },
    {
      id: 'yechim',
      title: 'Yechim: 1 ta AI Xodim',
      subtitle: 'Menejer orkestratori va 6 ixtisoslashgan agent',
      agents: [
        { icon: 'message-circle', name: 'Sotuvchi', role: '24/7 savdo va buyurtma' },
        { icon: 'cctv', name: 'Kamera', role: 'Kaska, jilet va zona nazorati' },
        { icon: 'library', name: 'Arxiv', role: "Rolga ko'ra hujjatdan javob" },
        { icon: 'package', name: 'Ombor', role: 'Zaxira va kam qoldiq' },
        { icon: 'megaphone', name: 'Marketing', role: 'UZ/RU post va qayta aloqa' },
        { icon: 'bar-chart-3', name: 'Hisobot', role: 'Kunlik buyurtma va holat hisoboti' },
      ],
    },
    {
      id: 'klyra-box',
      title: 'Klyra Box',
      gpuBox: {
        badge: 'Medium Box · Demo jihozi',
        title: 'Demo GPU kompyuter',
        photoPath: 'assets/klyra-box.jpg',
        photoPlaceholder: 'DEMO JIHOZI · GPU PC FOTO',
        specs: 'RTX 5060 Ti · i9-12900K · 32 GB · lokal AI demo',
      },
      startBox: {
        badge: 'Start Box · Demo jihozi',
        title: 'Mac (M-seriya)',
        specs: '16 GB · lokal AI · ixcham demo muhiti',
      },
      enterpriseNote: 'Maqsadli Enterprise: korxona ichidagi multi-GPU server',
    },
    {
      id: 'qanday',
      title: 'Qanday ishlaydi?',
      steps: [
        { icon: 'message-circle', label: 'Xabar' },
        { icon: 'shield', label: "Qo'riqchi" },
        { icon: 'crown', label: 'Menejer' },
        { icon: 'bot', label: 'Agent' },
        { icon: 'check-circle', label: 'Tekshiruv' },
        { icon: 'user', label: 'Tasdiq' },
        { icon: 'bar-chart-3', label: 'Dashboard' },
      ],
    },
    {
      id: 'demo',
      title: 'Jonli Demo',
      subtitle: "Telegram botga yozing — AI o'zini qanday tekshirishini ko'ring.",
      ctaText: "Demo'ni ochish",
      qrLabel: 'Telegram bot: @{BOT_USERNAME}',
    },
    {
      id: 'live-metrics',
      title: "Jonli ko'rsatkichlar",
      subtitle: 'Joriy demo sessiyasidan real backend ko‘rsatkichlari',
      liveOnly: true,
    },
    {
      id: 'xavfsizlik',
      title: '5 qatlamli xavfsizlik',
      badge: "Ma'lumot korxonada qoladi · Offline",
      layers: [
        { num: '01', text: "Prompt-injection hujumlarini darhol bloklaydi (Qo'riqchi)" },
        { num: '02', text: "Narx va qoldiq faqat bazadan olinadi — AI to'qimaydi" },
        { num: '03', text: 'Ikki bosqichli tekshiruv: kod qoidalari va LLM tanqidchisi' },
        { num: '04', text: "Xavfli amallar faqat rahbar tasdig'i bilan bajariladi" },
        { num: '05', text: 'Kamera yuzlarni xiralashtiradi, foto tashqariga chiqmaydi' },
      ],
      licenseNote: 'Ochiq kodli komponentlar, litsenziyalar nazoratda',
    },
    {
      id: 'universal',
      title: 'Bitta platforma — har qanday biznes',
      flow: ["Do'kon", 'Kafe', 'Zavod'],
      subtitle: 'Excel yuklang — 60 soniyada yangi sohaga moslashadi.',
      treeRoot: 'Bosh Menejer',
      treeBranches: ["Sotuv bo'limi", 'Ishlab chiqarish / Sex', 'Ombor va Logistika'],
    },
    {
      id: 'biznes-model',
      title: 'Biznes model',
      tiers: [
        {
          name: 'Start',
          price: 'Narx: pilotdan keyin',
          desc: 'Start Box + 3 oylik/yillik obuna yoki bir martalik xarid.',
        },
        {
          name: 'Medium',
          price: 'Narx: pilotdan keyin',
          desc: 'Medium Box + Vision kamera + barcha agentlar.',
          featured: true,
        },
        {
          name: 'Enterprise',
          price: 'Narx: pilotdan keyin',
          desc: 'On-prem server va servis shartnomasi (6 oy / 1–5 yil).',
        },
      ],
      streams: 'Daromad: jihoz · obuna · litsenziya · yangilanish · xizmat',
      quote: "Kichik biznes AI'ni obunaga oladi, katta korxona AI'ga egalik qiladi.",
    },
    {
      id: 'raqobat',
      title: 'Raqobatchilardan ustunlik',
      headers: ['Mezon', 'amoCRM / Bitrix24', 'ChatGPT', 'Klyra'],
      rows: [
        ['Tabiat', "Oddiy jadval, AI yo'q", 'Biznesingizni bilmaydi', 'Biznesga mos AI agentlar'],
        ["Ma'lumot joyi", 'Bulutda', 'Bulutda (xavf)', '100% Lokal · Offline'],
        ["O'zbek tili", 'Qisman', 'Umumiy', "O'zbekcha + Ruscha"],
        ['Nazorat', "Qo'lda", 'Tekshiruvsiz', "O'zini 2 bosqichda tekshiradi"],
      ],
      licenseNote: 'Ochiq kodli komponentlar, litsenziyalar nazoratda',
    },
    {
      id: 'roadmap',
      title: "Yo'l xaritasi",
      milestones: [
        { phase: 'Hozir', title: 'v0.0.1 Hakaton MVP', desc: 'Ishlaydigan prototip: offline AI, kamera va RAG.' },
        { phase: 'Keyingi', title: 'Ilk sinov (reja)', desc: 'Mahalliy savdo va ishlab chiqarishda sinab ko‘rish.' },
        { phase: 'Reja', title: 'Enterprise + 1C', desc: "1C/ERP integratsiya va bo'limlar daraxti." },
        { phase: 'Reja', title: 'Federativ tarmoq', desc: "O'zbekcha maxsus fine-tune model." },
      ],
    },
    {
      id: 'jamoa',
      title: 'Jamoa',
      members: [
        { initials: '01', name: '{ISM FAMILIYA 1}', role: 'Team Lead · Backend & AI' },
        { initials: '02', name: '{ISM FAMILIYA 2}', role: 'Frontend & UX' },
        { initials: '03', name: '{ISM FAMILIYA 3}', role: 'Computer Vision · ML' },
        { initials: '04', name: '{ISM FAMILIYA 4}', role: 'Product & Pitch' },
      ],
    },
    {
      id: 'rahmat',
      title: 'Rahmat!',
      tagline: "Savollaringizga tayyormiz — hoziroq jonli sinab ko'ring.",
      contacts: [
        { icon: 'phone', text: 'Telefon: {TELEFON}' },
        { icon: 'send', text: 'Telegram: @{BOT_USERNAME}' },
        { icon: 'globe', text: 'Manzil: {SHAHAR · NAVOIY}' },
      ],
    },
  ],
};
