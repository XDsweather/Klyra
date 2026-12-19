(function () {
  const params = new URLSearchParams(location.search);
  const forceLive = params.has('live');
  const forceMock = params.has('mock');

  let MOCK = !forceLive;
  let initialized = false;
  let initPromise = null;
  let unauthorizedHandler = null;

  async function probeBackend() {
    if (forceMock || location.protocol === 'file:') {
      MOCK = true;
      initialized = true;
      return;
    }

    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 1800);
    try {
      const res = await fetch('/api/health', {
        credentials: 'same-origin',
        signal: controller.signal,
      });
      if (res.status === 401 || res.status === 403) {
        MOCK = false;
      } else if (res.ok) {
        const data = await res.json();
        MOCK = !(data && typeof data === 'object' && 'llm' in data);
      } else {
        MOCK = !forceLive;
      }
    } catch (_) {
      MOCK = !forceLive;
    } finally {
      clearTimeout(timer);
      initialized = true;
    }
  }

  async function ensureInit() {
    if (initialized) return;
    if (!initPromise) initPromise = probeBackend();
    await initPromise;
  }

  async function request(path, options) {
    await ensureInit();
    if (MOCK) {
      throw new Error('MOCK_ACTIVE');
    }

    const opts = Object.assign({ credentials: 'same-origin' }, options || {});
    const res = await fetch(path, opts);
    if (res.status === 401) {
      if (typeof unauthorizedHandler === 'function') {
        unauthorizedHandler();
      }
      const err = new Error('UNAUTHORIZED');
      err.status = 401;
      throw err;
    }
    if (!res.ok) {
      let msg = `HTTP ${res.status}`;
      try {
        const body = await res.json();
        if (body && (body.detail || body.error)) {
          msg = body.detail || body.error;
        }
      } catch (_) {}
      const err = new Error(msg);
      err.status = res.status;
      throw err;
    }
    return res.json();
  }

  window.KlyraAPI = {
    async init() {
      await ensureInit();
      return { mock: MOCK };
    },
    isMock() {
      return MOCK;
    },
    setUnauthorizedHandler(fn) {
      unauthorizedHandler = fn;
    },
    getModeQuery() {
      if (forceLive) return '?live';
      if (forceMock) return '?mock';
      return '';
    },
    async login(password, contact = '') {
      await ensureInit();
      if (MOCK) return window.KlyraMock.login(password, contact);
      const body = contact ? { password, contact } : { password };
      const res = await fetch('/api/login', {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
      if (!res.ok) return { ok: false };
      return res.json();
    },
    async register(name, contact, password) {
      await ensureInit();
      if (MOCK) return window.KlyraMock.register(name, contact, password);
      const res = await fetch('/api/register', {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, contact, password }),
      });
      const data = await res.json().catch(() => ({ ok: false }));
      if (!res.ok) {
        let msg = data.detail || `HTTP ${res.status}`;
        if (res.status === 405 || res.status === 404) {
          msg = "Server eski versiyada ishlayapti — iltimos serverni qayta ishga tushiring.";
        }
        return { ok: false, detail: msg, status: res.status };
      }
      return data;
    },
    async logout() {
      await ensureInit();
      if (MOCK) return window.KlyraMock.logout();
      const res = await fetch('/api/logout', {
        method: 'POST',
        credentials: 'same-origin',
      });
      return res.json().catch(() => ({ ok: true }));
    },
    async me() {
      await ensureInit();
      if (MOCK) return window.KlyraMock.me();
      return request('/api/me');
    },
    async setupBusiness(payload) {
      await ensureInit();
      if (MOCK) return window.KlyraMock.setupBusiness(payload);
      return request('/api/business/setup', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
    },
    async getBusiness() {
      await ensureInit();
      if (MOCK) return window.KlyraMock.getBusiness();
      return request('/api/business');
    },
    async getStats() {
      await ensureInit();
      if (MOCK) return window.KlyraMock.getStats();
      return request('/api/stats');
    },
    async getFeed(afterId = 0) {
      await ensureInit();
      if (MOCK) return window.KlyraMock.getFeed(afterId);
      return request(`/api/feed?after_id=${encodeURIComponent(afterId)}`);
    },
    async getAlerts(limit = 20) {
      await ensureInit();
      if (MOCK) return window.KlyraMock.getAlerts(limit);
      return request(`/api/alerts?limit=${encodeURIComponent(limit)}`);
    },
    async getOrders(limit = 20) {
      await ensureInit();
      if (MOCK) return window.KlyraMock.getOrders(limit);
      return request(`/api/orders?limit=${encodeURIComponent(limit)}`);
    },
    async updateOrderStatus(id, status) {
      await ensureInit();
      if (MOCK) return window.KlyraMock.updateOrderStatus(id, status);
      return request(`/api/orders/${encodeURIComponent(id)}/status`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status }),
      });
    },
    async getProducts() {
      await ensureInit();
      if (MOCK) return window.KlyraMock.getProducts();
      return request('/api/products');
    },
    async addProduct(payload) {
      await ensureInit();
      if (MOCK) return window.KlyraMock.addProduct(payload);
      return request('/api/products', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
    },
    async importProductsMerge(formData) {
      await ensureInit();
      if (MOCK) return window.KlyraMock.importProductsMerge(formData);
      return request('/api/products/import', {
        method: 'POST',
        body: formData,
      });
    },
    async adjustProductStock(id, delta) {
      await ensureInit();
      if (MOCK) return window.KlyraMock.adjustProductStock(id, delta);
      return request(`/api/products/${encodeURIComponent(id)}/stock`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ delta }),
      });
    },
    async updateProduct(id, payload) {
      await ensureInit();
      if (MOCK) return { ok: true, product: Object.assign({ id }, payload) };
      return request(`/api/products/${encodeURIComponent(id)}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
    },
    async updateBusinessProfile(payload) {
      await ensureInit();
      if (MOCK) return window.KlyraMock.updateBusinessProfile(payload);
      return request('/api/business/profile', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
    },
    async getDbStatus() {
      await ensureInit();
      if (MOCK) return { db_mode: 'sqlite', supabase_enabled: false };
      return request('/api/db/status');
    },
    async getIntegrations() {
      await ensureInit();
      if (MOCK) return window.KlyraMock.getIntegrations();
      return request('/api/integrations');
    },
    async testOllama(url) {
      await ensureInit();
      if (MOCK) return { ok: false, url, models: [] };
      return request('/api/integrations/ollama/test', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url }),
      });
    },
    async saveOllama(url, model = '') {
      await ensureInit();
      if (MOCK) return { ok: true, url, online: false, models: [] };
      return request('/api/integrations/ollama', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url, model }),
      });
    },
    async saveSupabase(url, service_key = '') {
      await ensureInit();
      if (MOCK) return { ok: true, db_mode: 'sqlite', supabase_enabled: false };
      return request('/api/integrations/supabase', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url, service_key }),
      });
    },
    async saveTelegram(token = '', owner_chat_id = 0) {
      await ensureInit();
      if (MOCK) return { ok: true, token_set: Boolean(token), owner_chat_id };
      return request('/api/integrations/telegram', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ token, owner_chat_id }),
      });
    },
    async getApprovals() {
      await ensureInit();
      if (MOCK) return window.KlyraMock.getApprovals();
      return request('/api/approvals');
    },
    async decideApproval(id, decision) {
      await ensureInit();
      if (MOCK) return window.KlyraMock.decideApproval(id, decision);
      return request(`/api/approvals/${encodeURIComponent(id)}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ decision }),
      });
    },
    async chat(sessionId, text, mode = null) {
      await ensureInit();
      if (MOCK) return window.KlyraMock.chat(sessionId, text, mode);
      const body = mode ? { session_id: sessionId, text, mode } : { session_id: sessionId, text };
      return request('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
    },
    async onboard(formData) {
      await ensureInit();
      if (MOCK) return window.KlyraMock.onboard(formData);
      return request('/api/onboard', {
        method: 'POST',
        body: formData,
      });
    },
    async archiveUpload(formData) {
      await ensureInit();
      if (MOCK) return window.KlyraMock.archiveUpload(formData);
      return request('/api/archive/upload', {
        method: 'POST',
        body: formData,
      });
    },
    async archiveAsk(question, role) {
      await ensureInit();
      if (MOCK) return window.KlyraMock.archiveAsk(question, role);
      return request('/api/archive/ask', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question, role }),
      });
    },
    async getAgentsTree() {
      await ensureInit();
      if (MOCK) return window.KlyraMock.getAgentsTree();
      return request('/api/agents/tree');
    },
    async getSettings() {
      await ensureInit();
      if (MOCK) return window.KlyraMock.getSettings();
      return request('/api/settings');
    },
    async saveSettings(payload) {
      await ensureInit();
      if (MOCK) return window.KlyraMock.saveSettings(payload);
      return request('/api/settings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
    },
    async getHealth() {
      await ensureInit();
      if (MOCK) return window.KlyraMock.getHealth();
      return request('/api/health');
    },
    async getDemoMetrics() {
      await ensureInit();
      if (MOCK) return window.KlyraMock.getDemoMetrics();
      return request('/api/demo/metrics');
    },
    async demoSimulate(type) {
      await ensureInit();
      if (MOCK) return window.KlyraMock.demoSimulate(type);
      return request('/api/demo/simulate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ type }),
      });
    },
  };
})();
