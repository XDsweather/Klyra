(function () {
  const { t, setLang, getLang, applyI18n } = window.KlyraI18n;
  const { icon } = window.KlyraIcons;
  const api = window.KlyraAPI;

  const NAV_ITEMS = [
    { id: 'dashboard',  href: 'index.html',      icon: 'layout-dashboard', key: 'nav_dashboard' },
    { id: 'onboarding', href: 'onboarding.html', icon: 'plug',             key: 'nav_onboarding' },
    { id: 'archive',    href: 'archive.html',    icon: 'folder-open',      key: 'nav_archive' },
    { id: 'agents',     href: 'agents.html',     icon: 'network',          key: 'nav_agents' },
    { id: 'settings',   href: 'settings.html',   icon: 'settings',         key: 'nav_settings' },
    { id: 'tariffs',    href: 'tariffs.html',    icon: 'badge-dollar-sign', key: 'nav_tariffs' },
  ];

  function escapeHtml(str) {
    return String(str ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function showToast(message, kind = 'ok') {
    let stack = document.getElementById('klyra-toast-stack');
    if (!stack) {
      stack = document.createElement('div');
      stack.id = 'klyra-toast-stack';
      stack.className = 'toast-stack';
      stack.setAttribute('aria-live', 'polite');
      document.body.appendChild(stack);
    }
    const toastIcon = kind === 'danger' ? 'x-circle' : (kind === 'warn' ? 'triangle-alert' : 'check-circle');
    const toast = document.createElement('div');
    toast.className = `toast is-${kind}`;
    toast.innerHTML = `${icon(toastIcon, 16)}<span>${escapeHtml(message)}</span>`;
    stack.appendChild(toast);
    setTimeout(() => toast.remove(), 3400);
  }

  function pitchHref() {
    if (location.protocol === 'file:') return '../pitch/index.html';
    return '/pitch';
  }

  function renderChrome(activePage) {
    const query = api.getModeQuery();
    const sidebar = document.getElementById('app-sidebar');
    const topbar = document.getElementById('app-topbar');

    if (sidebar) {
      const linksHtml = NAV_ITEMS.map((item) => {
        const activeClass = item.id === activePage ? ' is-active' : '';
        return `<a class="nav-link${activeClass}" href="./${item.href}${query}">
          ${icon(item.icon, 18)}
          <span data-i18n="${item.key}">${escapeHtml(t(item.key))}</span>
        </a>`;
      }).join('');

      sidebar.innerHTML = `
        <div class="brand">
          <div class="brand-mark" aria-hidden="true">
            <img src="./assets/logo.jpg" alt="Klyra" />
          </div>
          <div class="brand-text">
            <div class="brand-name" translate="no">Klyra Business</div>
            <div class="brand-sub" data-i18n="brand_sub">${escapeHtml(t('brand_sub'))}</div>
          </div>
        </div>
        <nav class="nav-list" aria-label="Asosiy menyu">
          ${linksHtml}
          <div class="nav-divider"></div>
          <a class="nav-link" href="${pitchHref()}" target="_blank" rel="noopener">
            ${icon('presentation', 18)}
            <span data-i18n="nav_pitch">${escapeHtml(t('nav_pitch'))}</span>
          </a>
        </nav>
        <div class="sidebar-footer">
          <div class="sidebar-controls">
            <div class="lang-switch" role="group" aria-label="Til">
              <button type="button" class="lang-btn${getLang() === 'uz' ? ' is-active' : ''}" data-lang="uz">UZ</button>
              <button type="button" class="lang-btn${getLang() === 'ru' ? ' is-active' : ''}" data-lang="ru">RU</button>
            </div>
            <span id="shell-mode-badge" class="mode-badge">...</span>
          </div>
          <div id="shell-user-line" class="mono" style="font-size:0.75rem;color:var(--text-muted);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;" hidden></div>
          <button type="button" id="shell-lock-btn" class="btn btn-sm btn-ghost">
            ${icon('lock', 15)}
            <span data-i18n="lock_session">${escapeHtml(t('lock_session'))}</span>
          </button>
        </div>
      `;

      sidebar.querySelectorAll('.lang-btn').forEach((btn) => {
        btn.addEventListener('click', () => {
          setLang(btn.getAttribute('data-lang'));
          sidebar.querySelectorAll('.lang-btn').forEach((b) => {
            b.classList.toggle('is-active', b.getAttribute('data-lang') === getLang());
          });
        });
      });

      const lockBtn = document.getElementById('shell-lock-btn');
      if (lockBtn) {
        lockBtn.addEventListener('click', async () => {
          try { await api.logout(); } catch (_) {}
          sessionStorage.removeItem('klyra_unlocked');
          location.replace(`./welcome.html${api.getModeQuery()}`);
        });
      }
    }

    if (topbar) {
      topbar.innerHTML = `
        <div class="topbar-left">
          <button type="button" id="mobile-menu-btn" class="mobile-menu-btn" aria-label="Menyuni ochish">${icon('menu', 18)}</button>
          <div class="biz-heading">
            <h1 id="hdr-biz-name" class="biz-name">Klyra Business</h1>
            <span id="hdr-biz-type" class="biz-type-pill"></span>
          </div>
        </div>
        <div class="topbar-right">
          <span id="hdr-ai-pill" class="ai-status-pill">Offline · Lokal AI</span>
          <div class="health-wrap">
            <button type="button" id="hdr-health-btn" class="health-dot-btn" title="Tizim holati" aria-label="Tizim holati" aria-expanded="false" aria-controls="hdr-health-popover">
              <span id="hdr-health-dot" class="health-dot"></span>
            </button>
            <div id="hdr-health-popover" class="health-popover" role="region" aria-label="Tizim holati" hidden>
              <div class="hp-title">Tizim holati</div>
              <div class="hp-row"><span>LLM</span><strong id="hp-llm">—</strong></div>
              <div class="hp-row"><span>Model</span><strong id="hp-model" class="mono">—</strong></div>
              <div class="hp-row"><span>Kamera</span><strong id="hp-camera">—</strong></div>
              <div class="hp-row"><span>Telegram bot</span><strong id="hp-bot">—</strong></div>
              <div class="hp-row"><span>Baza</span><strong id="hp-db" class="mono">—</strong></div>
              <div class="hp-row"><span>LAN URL</span><strong id="hp-lan" class="mono">—</strong></div>
            </div>
          </div>
        </div>
      `;

      const menuBtn = document.getElementById('mobile-menu-btn');
      const backdrop = document.getElementById('sidebar-backdrop');
      if (menuBtn && sidebar && backdrop) {
        menuBtn.addEventListener('click', () => {
          sidebar.classList.toggle('is-open');
          backdrop.classList.toggle('is-open');
        });
        backdrop.addEventListener('click', () => {
          sidebar.classList.remove('is-open');
          backdrop.classList.remove('is-open');
        });
      }

      const healthBtn = document.getElementById('hdr-health-btn');
      const healthPop = document.getElementById('hdr-health-popover');
      if (healthBtn && healthPop) {
        healthBtn.addEventListener('click', (e) => {
          e.stopPropagation();
          const willOpen = healthPop.hidden;
          healthPop.hidden = !willOpen;
          healthBtn.setAttribute('aria-expanded', String(willOpen));
        });
        document.addEventListener('click', (e) => {
          if (!healthPop.hidden && !healthPop.contains(e.target) && e.target !== healthBtn) {
            healthPop.hidden = true;
            healthBtn.setAttribute('aria-expanded', 'false');
          }
        });
        document.addEventListener('keydown', (e) => {
          if (e.key === 'Escape' && !healthPop.hidden) {
            healthPop.hidden = true;
            healthBtn.setAttribute('aria-expanded', 'false');
          }
        });
      }
    }

    if (!document.getElementById('mock-mode-banner')) {
      const mainCol = document.querySelector('.main-col');
      const bannerEl = document.createElement('div');
      bannerEl.id = 'mock-mode-banner';
      bannerEl.className = 'mock-banner';
      bannerEl.setAttribute('role', 'status');
      bannerEl.hidden = true;
      if (topbar && topbar.parentNode) {
        topbar.parentNode.insertBefore(bannerEl, topbar.nextSibling);
      } else if (mainCol) {
        mainCol.prepend(bannerEl);
      }
    }

    ensureLoginModal();
  }

  function ensureLoginModal() {
    if (document.getElementById('klyra-login-modal')) return;
    const modal = document.createElement('div');
    modal.id = 'klyra-login-modal';
    modal.className = 'modal-backdrop';
    modal.hidden = true;
    modal.setAttribute('role', 'dialog');
    modal.setAttribute('aria-modal', 'true');
    modal.setAttribute('aria-labelledby', 'login-modal-title');
    modal.innerHTML = `
      <div class="modal-card">
        <div style="display:flex;align-items:center;gap:12px;margin-bottom:14px;">
          <div class="brand-mark" aria-hidden="true">${icon('lock', 18)}</div>
          <div>
            <h2 id="login-modal-title" style="margin:0;font-size:1.15rem;" data-i18n="login_title">${escapeHtml(t('login_title'))}</h2>
            <p style="margin:3px 0 0;font-size:0.84rem;color:var(--text-secondary);" data-i18n="login_desc">${escapeHtml(t('login_desc'))}</p>
          </div>
        </div>
        <form id="klyra-login-form" class="form-field" style="gap:12px;">
          <div class="form-field">
            <label class="form-label" for="klyra-login-password" data-i18n="login_label">${escapeHtml(t('login_label'))}</label>
            <input id="klyra-login-password" name="password" type="password" autocomplete="current-password" class="form-input" data-i18n-placeholder="login_placeholder" placeholder="${escapeHtml(t('login_placeholder'))}" required />
          </div>
          <div id="klyra-login-err" style="color:var(--danger-text);font-size:0.85rem;font-weight:600;" hidden></div>
          <button type="submit" id="klyra-login-submit" class="btn btn-primary" data-i18n="login_submit">${escapeHtml(t('login_submit'))}</button>
        </form>
      </div>
    `;
    document.body.appendChild(modal);

    const form = document.getElementById('klyra-login-form');
    const errEl = document.getElementById('klyra-login-err');
    const pwdEl = document.getElementById('klyra-login-password');
    const btnEl = document.getElementById('klyra-login-submit');

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      errEl.hidden = true;
      btnEl.disabled = true;
      try {
        const res = await api.login(pwdEl.value);
        if (res && res.ok) {
          modal.hidden = true;
          pwdEl.value = '';
          sessionStorage.setItem('klyra_unlocked', '1');
          showToast(t('login_ok'), 'ok');
          await refreshHeader();
          window.dispatchEvent(new CustomEvent('klyra:authenticated'));
        } else {
          errEl.textContent = t('login_err');
          errEl.hidden = false;
          pwdEl.focus();
        }
      } catch (_) {
        errEl.textContent = t('login_err');
        errEl.hidden = false;
      } finally {
        btnEl.disabled = false;
      }
    });
  }

  function openLoginModal() {
    ensureLoginModal();
    const modal = document.getElementById('klyra-login-modal');
    modal.hidden = false;
    const pwd = document.getElementById('klyra-login-password');
    if (pwd) setTimeout(() => pwd.focus(), 40);
  }

  async function refreshHeader() {
    const isMock = api.isMock();
    const modeBadge = document.getElementById('shell-mode-badge');
    if (modeBadge) {
      modeBadge.textContent = isMock ? t('mode_mock') : t('mode_live');
      modeBadge.classList.toggle('is-live', !isMock);
    }

    const mockBanner = document.getElementById('mock-mode-banner');
    if (mockBanner) {
      mockBanner.hidden = !isMock;
      if (isMock) {
        mockBanner.innerHTML = `${icon('info', 15)}<span>${escapeHtml(t('mock_banner'))}</span>`;
      }
    }

    try {
      const [biz, settings, health, dbStatus] = await Promise.all([
        api.getBusiness().catch(() => null),
        api.getSettings().catch(() => null),
        api.getHealth().catch(() => null),
        api.getDbStatus().catch(() => null),
      ]);

      if (biz) {
        const nameEl = document.getElementById('hdr-biz-name');
        const typeEl = document.getElementById('hdr-biz-type');
        if (nameEl) nameEl.textContent = biz.name || 'Klyra Business';
        if (typeEl) typeEl.textContent = biz.type || '';
      }

      const isFallback = Boolean(health && (health.llm === 'fallback' || health.fallback === true));
      const isCloud = Boolean(settings && settings.cloud_active);
      let cloudProviderName = settings ? settings.provider : 'cloud';
      if (isCloud && cloudProviderName === 'ollama' && settings && settings.agent_models) {
        const found = Object.values(settings.agent_models).find((cfg) => {
          const p = typeof cfg === 'string' ? cfg.split(':')[0] : (cfg && cfg.provider);
          return p && p !== 'ollama';
        });
        if (found) {
          cloudProviderName = typeof found === 'string' ? found.split(':')[0] : found.provider;
        }
      }

      const pill = document.getElementById('hdr-ai-pill');
      const banner = document.getElementById('cloud-warning-banner');
      if (pill) {
        pill.classList.toggle('is-cloud', isCloud && !isFallback);
        pill.classList.toggle('is-fallback', isFallback);
        if (isFallback) {
          pill.innerHTML = `${icon('zap-off', 14)}<span>${escapeHtml(
            t('status_fallback_pill', { model: (health && health.model) || (settings && settings.model) || 'backup' })
          )}</span>`;
        } else if (isCloud) {
          pill.innerHTML = `${icon('cloud', 14)}<span>${escapeHtml(t('status_cloud', { provider: cloudProviderName }))}</span>`;
        } else {
          const host = String((health && health.host) || '');
          const isLan = /^https?:\/\//i.test(host) && !/127\.0\.0\.1|localhost/i.test(host);
          const label = isLan ? 'LAN · Lokal AI' : t('status_offline');
          pill.innerHTML = `${icon(isLan ? 'wifi' : 'cpu', 14)}<span>${escapeHtml(label)}</span>`;
        }
      }

      if (banner) {
        banner.hidden = !isCloud;
        if (settings) {
          banner.innerHTML = `${icon('triangle-alert', 16)}<span>${escapeHtml(t('cloud_warning', { provider: cloudProviderName }))}</span>`;
        }
      }

      if (health) {
        const btn = document.getElementById('hdr-health-btn');
        const dot = document.getElementById('hdr-health-dot');
        const llmModel = health.model || (settings && settings.model) || '';
        const llmHost = health.host || '';
        const llmDetail = llmModel ? `${llmModel}${llmHost ? ` @ ${llmHost}` : ''}` : '';
        const camSrc = health.camera_source || health.camera || 'off';
        const summary = `${t('health_llm')}: ${health.llm}${llmDetail ? ` (${llmDetail})` : ''} · ${t('health_camera')}: ${camSrc} · ${t('health_bot')}: ${health.bot}`;
        if (btn) {
          btn.setAttribute('title', summary);
          btn.setAttribute('aria-label', summary);
        }
        if (dot) {
          dot.classList.remove('is-ok', 'is-down', 'is-warn');
          if (health.llm === 'down') dot.classList.add('is-down');
          else if (isFallback) dot.classList.add('is-warn');
          else if (health.llm === 'ok') dot.classList.add('is-ok');
        }
        const setHp = (id, val) => {
          const el = document.getElementById(id);
          if (el) el.textContent = val;
        };
        setHp('hp-llm', health.llm === 'ok' ? 'Faol' : (isFallback ? 'Zaxira rejimi' : 'O‘chiq'));
        setHp('hp-model', llmDetail || '—');
        setHp('hp-camera', 'Tez kunda');
        setHp('hp-bot', health.bot === 'ok' ? 'Ulangan' : 'O‘chiq');
        if (dbStatus) {
          setHp('hp-db', dbStatus.db_mode === 'dual' ? 'SQLite + Supabase' : 'SQLite (lokal)');
        }
        setHp('hp-lan', health.lan_url || 'Faqat lokal');
      }
    } catch (_) {}
  }

  async function redirectToWelcome() {
    const query = api.getModeQuery();
    location.replace(`./welcome.html${query}`);
  }

  async function boot(activePage) {
    renderChrome(activePage);
    applyI18n();
    api.setUnauthorizedHandler(() => redirectToWelcome());
    await api.init();
    if (api.isMock() && !sessionStorage.getItem('klyra_unlocked')) {
      redirectToWelcome();
      return new Promise(() => {});
    }
    if (!api.isMock()) {
      try {
        const me = await api.me();
        const userLine = document.getElementById('shell-user-line');
        if (userLine && me && me.user && me.user.name) {
          userLine.textContent = me.user.name;
          userLine.hidden = false;
        }
      } catch (err) {
        if (err && err.status === 401) {
          return new Promise(() => {});
        }
      }
    } else {
      const me = await api.me().catch(() => null);
      const userLine = document.getElementById('shell-user-line');
      if (userLine && me && me.user && me.user.name) {
        userLine.textContent = me.user.name;
        userLine.hidden = false;
      }
    }
    await refreshHeader();
    setInterval(refreshHeader, 10000);
    window.addEventListener('klyra:lang-changed', () => {
      refreshHeader();
    });
  }

  window.KlyraShell = {
    boot,
    refreshHeader,
    showToast,
    escapeHtml,
    openLoginModal,
  };
})();
