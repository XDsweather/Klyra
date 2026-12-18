(function () {
  const params = new URLSearchParams(location.search);
  const forceLive = params.has('live') || (!params.has('mock') && location.protocol !== 'file:');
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
    async login(password) {
      await ensureInit();
      if (MOCK) return window.KlyraMock.login(password);
      const res = await fetch('/api/login', {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ password }),
      });
      if (!res.ok) return { ok: false };
      return res.json();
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
    async chat(sessionId, text) {
      await ensureInit();
      if (MOCK) return window.KlyraMock.chat(sessionId, text);
      return request('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId, text }),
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
