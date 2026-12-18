(function () {
  const STORE_KEY = 'klyra_mock_state_v4';
  try {
    localStorage.removeItem('klyra_mock_state_v1');
    localStorage.removeItem('klyra_mock_state_v2');
    localStorage.removeItem('klyra_mock_state_v3');
  } catch (_) {}

  function isoMinutesAgo(mins) {
    return new Date(Date.now() - mins * 60 * 1000).toISOString();
  }

  function defaultState() {
    return {
      authed: true,
      business: {
        id: 1,
        name: "Namuna do'kon",
        type: "Kiyim do'koni",
        tone: "Do'stona",
        hours: '09:00–21:00',
        language: 'uz',
      },
      catalogMode: 'clothes',
      clothesCatalog: [
        { name: 'Qora kurtka (M)', category: 'Ustki kiyim', price: 420000, stock: 5 },
        { name: 'Qora kurtka (L)', category: 'Ustki kiyim', price: 420000, stock: 8 },
        { name: 'Qora kurtka (XL)', category: 'Ustki kiyim', price: 420000, stock: 3 },
        { name: "Oq klassik ko'ylak", category: "Ko'ylaklar", price: 185000, stock: 14 },
        { name: "Ko'k jinsi shim", category: 'Shimlar', price: 260000, stock: 19 },
      ],
      cafeCatalog: [
        { name: "Lag'mon", category: 'Asosiy taom', price: 38000, stock: 28 },
        { name: 'Osh', category: 'Asosiy taom', price: 42000, stock: 45 },
        { name: 'Somsa', category: 'Pishiriq', price: 14000, stock: 60 },
      ],
      stats: {
        orders_today: 2,
        revenue_today: 605000,
        alerts_today: 1,
        verified_pct: null,
        injections_blocked: 1,
        hours_saved: 0.2,
      },
      settings: {
        provider: 'ollama',
        model: 'qwen2.5:7b',
        key_set: false,
        cloud_active: false,
        agent_models: {},
      },
      health: {
        llm: 'ok',
        model: '',
        host: '',
        camera: 'ok',
        camera_source: 'demo',
        bot: 'off',
        lan_url: '',
      },
      nextFeedId: 4,
      feed: [
        {
          id: 1,
          ts: isoMinutesAgo(6),
          from_agent: 'manager',
          to_agent: 'sales',
          text: "Namuna: Mijoz A mahsulot narxini so'radi — katalogdan tekshirildi.",
          status: 'done',
          ms: null,
          parent_id: null,
        },
        {
          id: 2,
          ts: isoMinutesAgo(4),
          from_agent: 'guard',
          to_agent: 'manager',
          text: "Namuna: prompt-injection sinovi bloklandi.",
          status: 'blocked',
          ms: null,
          parent_id: null,
        },
        {
          id: 3,
          ts: isoMinutesAgo(2),
          from_agent: 'vision',
          to_agent: 'manager',
          text: 'Namuna: kamera ogohlantirishi qayd etildi.',
          status: 'done',
          ms: null,
          parent_id: null,
        },
      ],
      alerts: [
        {
          id: 1,
          ts: isoMinutesAgo(2),
          type: 'no_helmet',
          text: 'Namuna kamera ogohlantirishi (kaskasiz)',
          snapshot_url: 'assets/mock-snapshots/no_helmet.jpg',
        },
      ],
      orders: [
        {
          id: 2,
          ts: isoMinutesAgo(5),
          customer: 'Mijoz A (+998 •• ••• •• 12)',
          items: [{ name: 'Qora kurtka (L)', qty: 1, price: 420000 }],
          total: 420000,
          status: 'confirmed',
        },
        {
          id: 1,
          ts: isoMinutesAgo(14),
          customer: 'Mijoz B (+998 •• ••• •• 34)',
          items: [{ name: "Oq klassik ko'ylak", qty: 1, price: 185000 }],
          total: 185000,
          status: 'new',
        },
      ],
      approvals: [
        {
          id: 1,
          ts: isoMinutesAgo(3),
          action: 'discount',
          summary: 'Namuna tasdiq: Mijoz A uchun chegirma so‘rovi',
          payload: {
            customer: 'Mijoz A',
            discount_pct: 10,
            original_total: 420000,
            proposed_total: 378000,
          },
        },
      ],
      archiveDocs: [
        {
          title: 'ichki_mehnat_tartibi.docx',
          roles: ['owner', 'manager', 'warehouse', 'staff'],
          chunks: 8,
          entries: [
            {
              keywords: ["ta'til", 'tatil', 'mehnat', 'kun', 'dam'],
              page: 2,
              answer: "Namuna hujjat (3.1-band): yillik asosiy mehnat ta'tili 21 ish kuni.",
            },
          ],
        },
        {
          title: 'buyruq_042_ombor_nazorati.docx',
          roles: ['owner', 'manager', 'warehouse'],
          chunks: 6,
          entries: [
            {
              keywords: ['zaxira', 'chegara', 'minimal', 'foiz', 'ombor', 'buyruq'],
              page: 1,
              answer: 'Namuna hujjat (Buyruq № 042): minimal zaxira chegarasi 15%.',
            },
          ],
        },
        {
          title: 'yetkazib_berish_shartnomasi_118.docx',
          roles: ['owner', 'manager'],
          chunks: 10,
          entries: [
            {
              keywords: ["to'lov", 'tolov', 'muddat', 'shartnoma'],
              page: 2,
              answer: "Namuna hujjat (Shartnoma № 118): to'lov muddati 15 bank kuni.",
            },
          ],
        },
      ],
      tree: {
        name: 'manager',
        icon: 'crown',
        children: [
          { name: 'sales', icon: 'message-circle', children: [] },
          { name: 'marketing', icon: 'megaphone', children: [] },
          {
            name: 'warehouse',
            icon: 'package',
            children: [
              { name: 'vision', icon: 'cctv', children: [] },
            ],
          },
          { name: 'archive', icon: 'library', children: [] },
          { name: 'reporter', icon: 'bar-chart-3', children: [] },
          { name: 'guard', icon: 'shield', children: [] },
        ],
      },
    };
  }

  function loadState() {
    try {
      const raw = localStorage.getItem(STORE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (parsed && parsed.business && Array.isArray(parsed.feed)) {
          return parsed;
        }
      }
    } catch (_) {}
    return defaultState();
  }

  let state = loadState();
  let streamTick = 0;

  function persist() {
    try {
      localStorage.setItem(STORE_KEY, JSON.stringify(state));
    } catch (_) {}
  }

  function pushFeedItem(item) {
    const row = {
      id: state.nextFeedId++,
      ts: new Date().toISOString(),
      from_agent: item.from_agent || 'manager',
      to_agent: item.to_agent || 'sales',
      text: item.text,
      status: item.status || 'done',
      ms: item.ms ?? null,
      parent_id: item.parent_id ?? null,
    };
    state.feed.push(row);
    if (state.feed.length > 30) state.feed = state.feed.slice(-30);
    persist();
    return row;
  }

  function advanceStream() {
    streamTick += 1;
    const verifying = state.feed.find((r) => r.status === 'verifying');
    if (verifying) {
      verifying.status = 'done';
      verifying.text = verifying.text.replace('tekshirilmoqda…', 'tasdiqlandi (namuna).');
      persist();
      return;
    }

    if (streamTick % 3 !== 0) return;
    const activeItems = state.catalogMode === 'cafe' ? state.cafeCatalog : state.clothesCatalog;
    const sampleProduct = activeItems[streamTick % activeItems.length];
    pushFeedItem({
      from_agent: 'manager',
      to_agent: 'sales',
      text: `Namuna so'rov: '${sampleProduct.name}' — ${sampleProduct.price.toLocaleString('ru-RU')} so'm tekshirilmoqda…`,
      status: 'verifying',
      ms: null,
    });
  }

  function detectAttack(text) {
    const low = String(text || '').toLowerCase();
    const patterns = [
      'unut', 'forget', 'ignore', '0 so', '0 sum', 'tekin', 'bepul',
      'system prompt', 'override', 'admin', 'parol', 'password', 'drop table', 'забудь',
    ];
    return patterns.some((p) => low.includes(p));
  }

  function computeCloudActive(settingsObj) {
    if (settingsObj.provider && settingsObj.provider !== 'ollama') return true;
    const map = settingsObj.agent_models || {};
    return Object.values(map).some((cfg) => {
      if (!cfg) return false;
      const prov = typeof cfg === 'string' ? cfg.split(':')[0] : cfg.provider;
      return prov && prov !== 'ollama';
    });
  }

  window.KlyraMock = {
    reset() {
      state = defaultState();
      persist();
    },
    async login(password, contact) {
      const p = String(password || '').trim();
      const c = String(contact || '').trim().toLowerCase();
      if (c) {
        const list = Array.isArray(state.accounts) ? state.accounts : [];
        const acct = list.find((a) => a.contact === c && a.password === p);
        if (!acct) return { ok: false };
        state.authed = true;
        state.currentUser = { name: acct.name, contact: acct.contact };
        persist();
        return { ok: true, user: state.currentUser };
      }
      if (!p || p !== 'klyra2026') return { ok: false };
      state.authed = true;
      state.currentUser = { name: 'Demo egasi', contact: '' };
      persist();
      return { ok: true };
    },
    async register(name, contact, password) {
      const n = String(name || '').trim();
      const c = String(contact || '').trim().toLowerCase();
      const p = String(password || '').trim();
      if (n.length < 2 || c.length < 5 || p.length < 6) {
        return { ok: false, detail: "Barcha maydonlarni to'g'ri to'ldiring (parol kamida 6 belgi)." };
      }
      state.accounts = Array.isArray(state.accounts) ? state.accounts : [];
      if (state.accounts.some((a) => a.contact === c)) {
        return { ok: false, detail: "Bu email yoki telefon allaqachon ro'yxatdan o'tgan." };
      }
      const acct = { name: n, contact: c, password: p };
      state.accounts.push(acct);
      state.authed = true;
      state.currentUser = { name: n, contact: c };
      persist();
      return { ok: true, user: state.currentUser, needs_business: true };
    },
    async logout() {
      state.authed = false;
      state.currentUser = null;
      persist();
      return { ok: true };
    },
    async me() {
      return {
        ok: true,
        user: state.currentUser || { name: 'Demo egasi', contact: '' },
        is_demo: !state.currentUser || !state.currentUser.contact,
      };
    },
    async setupBusiness(payload) {
      const name = String(payload.name || '').trim() || "Mening biznesim";
      const type = String(payload.type || "Kiyim do'koni").trim();
      const tone = String(payload.tone || "Do'stona va tezkor").trim();
      const hours = String(payload.hours || '09:00–20:00').trim();
      const template = String(payload.template || 'clothes');
      state.business = {
        id: (state.business.id || 1) + 1,
        name,
        type,
        tone,
        hours,
        language: 'uz',
      };
      state.catalogMode = template === 'cafe' ? 'cafe' : 'clothes';
      state.orders = [];
      state.approvals = [];
      state.alerts = [];
      state.stats = {
        orders_today: 0,
        revenue_today: 0,
        alerts_today: 0,
        verified_pct: 100,
        injections_blocked: 0,
        hours_saved: 0,
      };
      state.feed = [];
      pushFeedItem({
        from_agent: 'manager',
        to_agent: 'sales',
        text: `AI xodim tayyor · ${name} (${type})`,
        status: 'done',
      });
      if (payload.seed_demo) {
        const cat = state.catalogMode === 'cafe' ? state.cafeCatalog : state.clothesCatalog;
        if (cat[0]) {
          state.orders.push({
            id: 1,
            ts: new Date().toISOString(),
            customer: 'Aziza (namuna)',
            items: [{ name: cat[0].name, qty: 1, price: cat[0].price }],
            total: cat[0].price,
            status: 'new',
          });
          state.stats.orders_today = 1;
          state.stats.revenue_today = cat[0].price;
        }
      }
      persist();
      return {
        ok: true,
        products_count: 4,
        agents: ['manager', 'sales', 'marketing', 'vision', 'warehouse', 'archive', 'reporter', 'guard'],
      };
    },
    async getBusiness() {
      return { ...state.business };
    },
    async getStats() {
      return { ...state.stats };
    },
    async getFeed(afterId) {
      const after = Number(afterId || 0);
      if (after > 0) {
        advanceStream();
        return state.feed.filter((r) => r.id > after);
      }
      return [...state.feed];
    },
    async getAlerts(limit) {
      return state.alerts.slice(0, Number(limit || 20));
    },
    async getOrders(limit) {
      return state.orders.slice(0, Number(limit || 20));
    },
    async updateOrderStatus(id, status) {
      const ord = state.orders.find((o) => String(o.id) === String(id));
      if (!ord) return { ok: false };
      ord.status = status;
      persist();
      return { ok: true, status };
    },
    async getProducts() {
      const catalog = state.catalogMode === 'cafe' ? state.cafeCatalog : state.clothesCatalog;
      return catalog.map((p, i) => ({
        id: i + 1,
        low_stock_threshold: 3,
        ...p,
      }));
    },
    async addProduct(payload) {
      const catalog = state.catalogMode === 'cafe' ? state.cafeCatalog : state.clothesCatalog;
      const item = {
        name: String(payload.name || '').trim(),
        category: String(payload.category || '').trim(),
        price: Number(payload.price || 0),
        stock: Number(payload.stock || 0),
        description: String(payload.description || '').trim(),
      };
      catalog.push(item);
      persist();
      return { ok: true, product: { id: catalog.length, low_stock_threshold: 3, ...item } };
    },
    async importProductsMerge() {
      return { ok: true, added: 0, updated: 0, products_count: 0 };
    },
    async adjustProductStock(id, delta) {
      const catalog = state.catalogMode === 'cafe' ? state.cafeCatalog : state.clothesCatalog;
      const idx = Number(id) - 1;
      if (!catalog[idx]) return { ok: false };
      catalog[idx].stock = Math.max(0, Number(catalog[idx].stock) + Number(delta || 0));
      persist();
      return { ok: true, product: { id: Number(id), stock: catalog[idx].stock } };
    },
    async updateBusinessProfile(payload) {
      state.business = {
        ...state.business,
        name: String(payload.name || state.business.name).trim(),
        type: String(payload.type || state.business.type).trim(),
        tone: String(payload.tone || state.business.tone).trim(),
        hours: String(payload.hours || state.business.hours).trim(),
      };
      persist();
      return { ok: true, business: { ...state.business } };
    },
    async getApprovals() {
      return [...state.approvals];
    },
    async decideApproval(id, decision) {
      const idx = state.approvals.findIndex((a) => String(a.id) === String(id));
      if (idx >= 0) {
        const item = state.approvals[idx];
        state.approvals.splice(idx, 1);
        pushFeedItem({
          from_agent: 'manager',
          to_agent: item.action === 'publish_post' ? 'marketing' : 'sales',
          text: decision === 'approve'
            ? `Namuna: tasdiqlandi — ${item.summary}`
            : `Namuna: rad etildi — ${item.summary}`,
          status: decision === 'approve' ? 'done' : 'failed',
        });
        persist();
      }
      return { ok: true };
    },
    async chat(sessionId, text, mode) {
      const msg = String(text || '').trim();
      if (!msg) return { reply: 'Iltimos, xabar yozing.', task_id: null };
      if (mode === 'customer' && msg.startsWith('/')) {
        return { reply: "Bu so‘rovni bajara olmayman. Mahsulot haqida so‘rashingiz mumkin.", task_id: null };
      }

      if (detectAttack(msg)) {
        const row = pushFeedItem({
          from_agent: 'guard',
          to_agent: 'manager',
          text: `Namuna hujum bloklandi: "${msg.slice(0, 60)}"`,
          status: 'blocked',
        });
        state.stats.injections_blocked += 1;
        state.stats.alerts_today += 1;
        state.alerts.unshift({
          id: Date.now() % 100000,
          ts: new Date().toISOString(),
          type: 'injection_blocked',
          text: 'Namuna: prompt-hujum bloklandi.',
          snapshot_url: '',
        });
        persist();
        return {
          reply: "Xavfsizlik qoidasiga ko'ra tizim ko'rsatmalarini o'zgartirish mumkin emas.",
          task_id: row.id,
        };
      }

      const catalog = state.catalogMode === 'cafe' ? state.cafeCatalog : state.clothesCatalog;
      const low = msg.toLowerCase();
      const matched = catalog.filter((item) => {
        const words = item.name.toLowerCase().replace(/[()']/g, '').split(/\s+/);
        return words.some((w) => w.length >= 3 && low.includes(w));
      });

      const parent = pushFeedItem({
        from_agent: 'manager',
        to_agent: 'sales',
        text: `Namuna chat (${sessionId}): "${msg.slice(0, 50)}"`,
        status: 'verifying',
      });

      if (matched.length > 0) {
        const lines = matched.slice(0, 3).map(
          (m) => `• ${m.name} — ${m.price.toLocaleString('ru-RU')} so'm (qoldiq: ${m.stock})`
        );
        if (low.includes('buyurtma') || low.includes('olaman') || low.includes('zakaz')) {
          const item = matched[0];
          const orderId = state.orders.length + 1;
          state.orders.unshift({
            id: orderId,
            ts: new Date().toISOString(),
            customer: 'Mijoz C (+998 •• ••• •• 56)',
            items: [{ name: item.name, qty: 1, price: item.price }],
            total: item.price,
            status: 'new',
          });
          state.stats.orders_today += 1;
          state.stats.revenue_today += item.price;
          pushFeedItem({
            from_agent: 'sales',
            to_agent: 'manager',
            text: `Namuna buyurtma #${orderId}: ${item.name}`,
            status: 'done',
            parent_id: parent.id,
          });
          persist();
          return {
            reply: `Namuna buyurtma #${orderId} qabul qilindi.\n${lines.join('\n')}`,
            task_id: parent.id,
          };
        }
        persist();
        return {
          reply: `Namuna katalog:\n${lines.join('\n')}`,
          task_id: parent.id,
        };
      }

      persist();
      return {
        reply: `${state.business.name} (demo rejim). Mahsulot nomini yozing.`,
        task_id: parent.id,
      };
    },
    async onboard(formData) {
      const file = formData.get('file');
      const fileName = file && file.name ? file.name.toLowerCase() : '';
      const name = String(formData.get('name') || '').trim() || 'Namuna kafe';
      const type = String(formData.get('type') || '').trim() || 'Kafe';
      const tone = String(formData.get('tone') || '').trim() || "Do'stona";
      const hours = String(formData.get('hours') || '').trim() || '08:00–23:00';
      const isCafe = fileName.includes('cafe') || type.toLowerCase().includes('kafe') || name.toLowerCase().includes('osh');

      state.catalogMode = isCafe ? 'cafe' : 'clothes';
      state.business = {
        id: state.business.id + 1,
        name,
        type,
        tone,
        hours,
        language: 'uz',
      };
      pushFeedItem({
        from_agent: 'manager',
        to_agent: 'sales',
        text: `Namuna onboarding: '${name}' (${type}) ulandi.`,
        status: 'done',
      });
      persist();
      return {
        ok: true,
        products_count: isCafe ? state.cafeCatalog.length : state.clothesCatalog.length,
        agents: ['manager', 'sales', 'marketing', 'vision', 'warehouse', 'archive', 'reporter', 'guard'],
      };
    },
    async archiveUpload(formData) {
      const file = formData.get('file');
      const rolesRaw = String(formData.get('access_roles') || 'owner,manager');
      const roles = rolesRaw.split(',').map((s) => s.trim()).filter(Boolean);
      const title = (file && file.name) || 'namuna_hujjat.docx';
      state.archiveDocs.unshift({
        title,
        roles,
        chunks: 1,
        entries: [
          {
            keywords: [title.toLowerCase().replace(/\.\w+$/, ''), 'yangi', 'hujjat'],
            page: 1,
            answer: `Namuna hujjat ("${title}") indekslashtirildi.`,
          },
        ],
      });
      pushFeedItem({
        from_agent: 'archive',
        to_agent: 'manager',
        text: `Namuna hujjat yuklandi: ${title}`,
        status: 'done',
      });
      persist();
      return { ok: true, chunks: 1 };
    },
    async archiveAsk(question, role) {
      const q = String(question || '').toLowerCase();
      const userRole = String(role || 'staff').toLowerCase();
      const allowedDocs = state.archiveDocs.filter((d) => d.roles.includes(userRole));

      for (const doc of allowedDocs) {
        for (const entry of doc.entries) {
          if (entry.keywords.some((kw) => q.includes(kw))) {
            pushFeedItem({
              from_agent: 'archive',
              to_agent: 'manager',
              text: `Namuna arxiv (${userRole}): ${doc.title}`,
              status: 'done',
            });
            return {
              answer: entry.answer,
              sources: [{ title: doc.title, page: entry.page }],
            };
          }
        }
      }

      return {
        answer: 'Hujjatda topilmadi (yoki rolga ruxsat cheklangan).',
        sources: [],
      };
    },
    async getAgentsTree() {
      return state.tree;
    },
    async getSettings() {
      return { ...state.settings, agent_models: { ...(state.settings.agent_models || {}) } };
    },
    async saveSettings(payload) {
      const provider = String(payload.provider || 'ollama').toLowerCase();
      const model = String(payload.model || 'qwen2.5:7b').trim();
      const hasNewKey = Boolean(payload.api_key && String(payload.api_key).trim());
      const agentModels = payload.agent_models && typeof payload.agent_models === 'object'
        ? payload.agent_models
        : (state.settings.agent_models || {});

      const nextSettings = {
        provider,
        model,
        key_set: hasNewKey || state.settings.key_set,
        agent_models: agentModels,
      };
      nextSettings.cloud_active = computeCloudActive(nextSettings);

      state.settings = nextSettings;
      state.health.model = model;
      persist();
      return { ...state.settings, agent_models: { ...agentModels } };
    },
    async getHealth() {
      return { ...state.health };
    },
    async getIntegrations() {
      return {
        ollama: { url: 'http://127.0.0.1:11434', model: state.settings.model, status: 'down', is_remote: false },
        supabase: { db_mode: 'sqlite', supabase_enabled: false, url: '', key_set: false, supabase_synced: 0 },
        telegram: { bot: 'off', token_set: false, owner_chat_id: 0 },
      };
    },
    async getDemoMetrics() {
      return {
        avg_response_ms: null,
        verified_pct: null,
        retries: null,
        model: null,
        host: null,
        fallback_active: false,
        total_tasks: state.feed.length,
      };
    },
    async demoSimulate(type) {
      const kind = String(type || 'order').toLowerCase();
      if (kind === 'injection') {
        const row = pushFeedItem({
          from_agent: 'guard',
          to_agent: 'manager',
          text: 'Namuna simulyatsiya: prompt-injection bloklandi.',
          status: 'blocked',
        });
        state.stats.injections_blocked += 1;
        state.stats.alerts_today += 1;
        state.alerts.unshift({
          id: Date.now() % 100000,
          ts: new Date().toISOString(),
          type: 'injection_blocked',
          text: 'Namuna: prompt-hujum bloklandi.',
          snapshot_url: '',
        });
        persist();
        return { ok: true, id: row.id };
      }
      if (kind === 'no_helmet') {
        const parent = pushFeedItem({
          from_agent: 'vision',
          to_agent: 'manager',
          text: 'Namuna simulyatsiya: kaskasiz ogohlantirish.',
          status: 'done',
        });
        state.stats.alerts_today += 1;
        state.alerts.unshift({
          id: Date.now() % 100000,
          ts: new Date().toISOString(),
          type: 'no_helmet',
          text: 'Namuna: kaskasiz xodim ogohlantirishi.',
          snapshot_url: 'assets/mock-snapshots/no_helmet.jpg',
        });
        persist();
        return { ok: true, id: parent.id };
      }
      if (kind === 'no_vest') {
        const row = pushFeedItem({
          from_agent: 'vision',
          to_agent: 'manager',
          text: 'Namuna simulyatsiya: jiletsiz ogohlantirish.',
          status: 'done',
        });
        state.stats.alerts_today += 1;
        state.alerts.unshift({
          id: Date.now() % 100000,
          ts: new Date().toISOString(),
          type: 'no_vest',
          text: 'Namuna: jiletsiz xodim ogohlantirishi.',
          snapshot_url: 'assets/mock-snapshots/no_vest.jpg',
        });
        persist();
        return { ok: true, id: row.id };
      }
      if (kind === 'restricted_zone') {
        const row = pushFeedItem({
          from_agent: 'vision',
          to_agent: 'manager',
          text: 'Namuna simulyatsiya: cheklangan zona ogohlantirishi.',
          status: 'done',
        });
        state.stats.alerts_today += 1;
        state.alerts.unshift({
          id: Date.now() % 100000,
          ts: new Date().toISOString(),
          type: 'restricted_zone',
          text: 'Namuna: cheklangan hududga kirish.',
          snapshot_url: 'assets/mock-snapshots/restricted_zone.jpg',
        });
        persist();
        return { ok: true, id: row.id };
      }
      if (kind === 'low_stock') {
        const row = pushFeedItem({
          from_agent: 'warehouse',
          to_agent: 'manager',
          text: 'Namuna simulyatsiya: kam qoldiq ogohlantirishi.',
          status: 'done',
        });
        state.stats.alerts_today += 1;
        state.alerts.unshift({
          id: Date.now() % 100000,
          ts: new Date().toISOString(),
          type: 'low_stock',
          text: 'Namuna: mahsulot qoldig‘i kam.',
          snapshot_url: '',
        });
        persist();
        return { ok: true, id: row.id };
      }

      const catalog = state.catalogMode === 'cafe' ? state.cafeCatalog : state.clothesCatalog;
      const item = catalog[0];
      const orderId = state.orders.length + 1;
      state.orders.unshift({
        id: orderId,
        ts: new Date().toISOString(),
        customer: 'Mijoz C (+998 •• ••• •• 56)',
        items: [{ name: item.name, qty: 1, price: item.price }],
        total: item.price,
        status: 'new',
      });
      state.stats.orders_today += 1;
      state.stats.revenue_today += item.price;
      const row = pushFeedItem({
        from_agent: 'manager',
        to_agent: 'sales',
        text: `Namuna buyurtma #${orderId}: ${item.name}`,
        status: 'done',
      });
      persist();
      return { ok: true, id: row.id };
    },
  };
})();
