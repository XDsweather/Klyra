(function () {
  const { AGENTS, t, getAgentMeta } = window.KlyraI18n;
  const { icon, agentBadge } = window.KlyraIcons;
  const { escapeHtml, showToast, refreshHeader } = window.KlyraShell;
  const api = window.KlyraAPI;

  const PRESETS = {
    ollama: [
      { model: 'qwen2.5:7b', label: 'qwen2.5:7b' },
      { model: 'llama3.1:8b', label: 'llama3.1:8b' },
      { model: 'gemma3:4b', label: 'gemma3:4b' },
      { model: 'qwen2.5:14b', label: 'qwen2.5:14b · GPU' },
    ],
    gemini: [
      { model: 'gemini-2.5-flash', label: 'gemini-2.5-flash' },
      { model: 'gemini-2.5-pro', label: 'gemini-2.5-pro' },
    ],
    deepseek: [
      { model: 'deepseek-chat', label: 'deepseek-chat' },
      { model: 'deepseek-reasoner', label: 'deepseek-reasoner' },
    ],
    claude: [
      { model: 'claude-sonnet-4-5', label: 'claude-sonnet-4-5' },
      { model: 'claude-haiku-4-5', label: 'claude-haiku-4-5' },
    ],
    openai: [
      { model: 'gpt-4o-mini', label: 'gpt-4o-mini' },
      { model: 'gpt-4.1', label: 'gpt-4.1' },
    ],
  };

  let selectedProvider = 'ollama';
  let currentOverrides = {};
  let installedOllamaModels = [];

  function anyCloudOverride() {
    return Object.values(currentOverrides).some((cfg) => cfg && cfg.provider && cfg.provider !== 'ollama');
  }

  function refreshCloudAlert() {
    const isCloud = selectedProvider !== 'ollama' || anyCloudOverride();
    const activeCloudName = selectedProvider !== 'ollama'
      ? selectedProvider
      : (Object.values(currentOverrides).find((c) => c && c.provider && c.provider !== 'ollama')?.provider || 'cloud');

    const alertEl = document.getElementById('settings-mode-alert');
    alertEl.className = `settings-alert ${isCloud ? 'is-cloud' : 'is-local'}`;
    alertEl.innerHTML = `${icon(isCloud ? 'triangle-alert' : 'check-circle', 16)}<span>${escapeHtml(
      isCloud ? t('cloud_warning', { provider: activeCloudName }) : t('settings_local_ok')
    )}</span>`;

    const keyGroup = document.getElementById('apikey-group');
    if (keyGroup) {
      keyGroup.hidden = !isCloud;
    }
  }

  function updateProviderUI(provider, keepModel) {
    selectedProvider = provider;
    document.querySelectorAll('.provider-card').forEach((card) => {
      card.classList.toggle('is-selected', card.getAttribute('data-provider') === provider);
    });

    refreshCloudAlert();

    const modelInput = document.getElementById('set-model');
    const presets = provider === 'ollama' && installedOllamaModels.length > 0
      ? installedOllamaModels.map((m) => ({ model: m, label: m }))
      : (PRESETS[provider] || []);
    if (!keepModel && presets.length > 0) {
      modelInput.value = presets[0].model;
    }

    const hwHint = document.getElementById('model-hw-hint');
    if (hwHint) {
      hwHint.hidden = provider !== 'ollama';
      if (provider === 'ollama' && installedOllamaModels.length > 0) {
        hwHint.textContent = `O‘rnatilgan modellar (${installedOllamaModels.length} ta) — bosib tanlang va "Sozlamalarni saqlash" ni bosing. 4B model tezroq ishlaydi.`;
      }
    }

    const currentModel = modelInput.value.trim();
    const presetsWrap = document.getElementById('model-presets');
    presetsWrap.innerHTML = presets.map((p) => {
      const active = p.model === currentModel || `${p.model}:latest` === currentModel;
      const cls = active ? 'btn btn-sm btn-primary js-preset-model' : 'chat-chip js-preset-model';
      return `<button type="button" class="${cls}" data-model="${escapeHtml(p.model)}">${escapeHtml(p.label)}</button>`;
    }).join('');
    presetsWrap.querySelectorAll('.js-preset-model').forEach((btn) => {
      btn.addEventListener('click', () => {
        modelInput.value = btn.getAttribute('data-model');
        updateProviderUI(provider, true);
      });
    });
  }

  function normalizeAgentModels(raw) {
    const out = {};
    if (!raw || typeof raw !== 'object') return out;
    Object.entries(raw).forEach(([agentId, val]) => {
      if (!val) return;
      if (typeof val === 'string') {
        const idx = val.indexOf(':');
        if (idx > 0) {
          out[agentId] = { provider: val.slice(0, idx), model: val.slice(idx + 1) };
        } else {
          out[agentId] = { provider: selectedProvider, model: val };
        }
      } else if (typeof val === 'object' && (val.provider || val.model)) {
        out[agentId] = {
          provider: String(val.provider || selectedProvider),
          model: String(val.model || ''),
        };
      }
    });
    return out;
  }

  function renderAgentOverrides() {
    const grid = document.getElementById('agent-overrides-grid');
    if (!grid) return;

    const agentIds = Object.keys(AGENTS);
    grid.innerHTML = agentIds.map((agentId) => {
      const meta = getAgentMeta(agentId);
      const ov = currentOverrides[agentId] || { provider: '', model: '' };
      return `
        <div class="agent-override-row" data-agent="${escapeHtml(agentId)}">
          <div class="agent-override-name">
            ${agentBadge(agentId, 14)}
            <span>${escapeHtml(meta.label)}</span>
          </div>
          <select class="form-select js-ov-provider" aria-label="${escapeHtml(meta.label)} provayder">
            <option value=""${ov.provider === '' ? ' selected' : ''}>${escapeHtml(t('settings_default_provider'))}</option>
            <option value="ollama"${ov.provider === 'ollama' ? ' selected' : ''}>Ollama</option>
            <option value="gemini"${ov.provider === 'gemini' ? ' selected' : ''}>Gemini</option>
            <option value="deepseek"${ov.provider === 'deepseek' ? ' selected' : ''}>DeepSeek</option>
            <option value="claude"${ov.provider === 'claude' ? ' selected' : ''}>Claude</option>
            <option value="openai"${ov.provider === 'openai' ? ' selected' : ''}>OpenAI</option>
          </select>
          <input type="text" class="form-input mono js-ov-model" autocomplete="off" spellcheck="false"
            aria-label="${escapeHtml(meta.label)} modeli"
            value="${escapeHtml(ov.model)}"
            placeholder="${ov.provider ? 'Model nomi…' : t('settings_default_provider')}"
            ${ov.provider ? '' : 'disabled'} />
        </div>
      `;
    }).join('');

    grid.querySelectorAll('.agent-override-row').forEach((row) => {
      const ag = row.getAttribute('data-agent');
      const sel = row.querySelector('.js-ov-provider');
      const inp = row.querySelector('.js-ov-model');

      function syncRow() {
        const prov = sel.value;
        if (!prov) {
          delete currentOverrides[ag];
          inp.value = '';
          inp.disabled = true;
          inp.placeholder = t('settings_default_provider');
        } else {
          inp.disabled = false;
          inp.placeholder = 'Model nomi…';
          if (!inp.value.trim() && PRESETS[prov] && PRESETS[prov][0]) {
            inp.value = PRESETS[prov][0].model;
          }
          currentOverrides[ag] = { provider: prov, model: inp.value.trim() };
        }
        refreshCloudAlert();
      }

      sel.addEventListener('change', syncRow);
      inp.addEventListener('input', () => {
        if (sel.value) {
          currentOverrides[ag] = { provider: sel.value, model: inp.value.trim() };
        }
      });
    });
  }

  function renderLanQr(health) {
    const lanUrl = health && (health.lan_url || health.network_url);
    const panel = document.getElementById('lan-qr-panel');
    if (!panel || !lanUrl) return;

    panel.hidden = false;
    const link = document.getElementById('lan-url-link');
    const qrBox = document.getElementById('lan-qr-box');
    const copyBtn = document.getElementById('lan-copy-btn');

    link.href = lanUrl;
    link.textContent = lanUrl;

    if (typeof window.qrcode === 'function') {
      const qr = window.qrcode(0, 'M');
      qr.addData(lanUrl);
      qr.make();
      qrBox.innerHTML = qr.createSvgTag({ cellSize: 5, margin: 2, scalable: true });
    }

    copyBtn.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(lanUrl);
        showToast(t('settings_lan_copied'), 'ok');
      } catch (_) {
        showToast(lanUrl, 'ok');
      }
    });
  }

  async function init() {
    await window.KlyraShell.boot('settings');
    window.KlyraChatWidget.renderWidget();

    const modelInput = document.getElementById('set-model');
    const keyInput = document.getElementById('set-apikey');
    const keyBadge = document.getElementById('key-set-badge');
    const toggleBtn = document.getElementById('toggle-key-btn');

    toggleBtn.addEventListener('click', () => {
      const showing = keyInput.type === 'text';
      keyInput.type = showing ? 'password' : 'text';
      toggleBtn.innerHTML = icon(showing ? 'eye' : 'eye-off', 16);
    });

    document.querySelectorAll('.provider-card').forEach((card) => {
      card.addEventListener('click', () => {
        updateProviderUI(card.getAttribute('data-provider'), false);
      });
    });

    try {
      const [current, health] = await Promise.all([
        api.getSettings().catch(() => null),
        api.getHealth().catch(() => null),
      ]);
      if (current) {
        selectedProvider = current.provider || 'ollama';
        modelInput.value = current.model || 'qwen2.5:14b';
        keyBadge.hidden = !current.key_set;
        currentOverrides = normalizeAgentModels(current.agent_models);
      }
      renderAgentOverrides();
      updateProviderUI(selectedProvider, true);
      if (health) renderLanQr(health);
    } catch (_) {
      renderAgentOverrides();
      updateProviderUI('ollama', false);
    }

    window.addEventListener('klyra:lang-changed', () => {
      renderAgentOverrides();
      refreshCloudAlert();
    });

    document.getElementById('settings-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const saveBtn = document.getElementById('settings-save-btn');
      saveBtn.disabled = true;

      const cleanOverrides = {};
      Object.entries(currentOverrides).forEach(([ag, cfg]) => {
        if (cfg && cfg.provider) {
          cleanOverrides[ag] = {
            provider: cfg.provider,
            model: cfg.model || (PRESETS[cfg.provider] && PRESETS[cfg.provider][0] && PRESETS[cfg.provider][0].model) || '',
          };
        }
      });

      const payload = {
        provider: selectedProvider,
        model: modelInput.value.trim(),
        agent_models: cleanOverrides,
      };
      if (keyInput.value.trim()) {
        payload.api_key = keyInput.value.trim();
      }

      try {
        const res = await api.saveSettings(payload);
        keyBadge.hidden = !res.key_set;
        keyInput.value = '';
        if (res.agent_models) {
          currentOverrides = normalizeAgentModels(res.agent_models);
          renderAgentOverrides();
        }
        updateProviderUI(res.provider || selectedProvider, true);
        await refreshHeader();
        showToast(t('settings_saved'), 'ok');
      } catch (err) {
        showToast(err.message, 'danger');
      } finally {
        saveBtn.disabled = false;
      }
    });
    async function loadIntegrations() {
      try {
        const info = await api.getIntegrations();
        if (!info || !info.ollama) return;

        const oBadge = document.getElementById('conn-ollama-badge');
        const oUrl = document.getElementById('conn-ollama-url');
        if (oUrl) oUrl.value = info.ollama.url || 'http://127.0.0.1:11434';
        if (oBadge) {
          const ok = info.ollama.status === 'ok';
          oBadge.textContent = ok ? 'Faol' : (info.ollama.status === 'fallback' ? 'Zaxira' : 'O‘chiq');
          oBadge.className = `badge ${ok ? 'badge-ok' : (info.ollama.status === 'fallback' ? 'badge-warn' : 'badge-danger')}`;
        }
        if (Array.isArray(info.ollama.models)) {
          installedOllamaModels = info.ollama.models;
          updateProviderUI(selectedProvider, true);
        }
      } catch (_) {}
    }

    document.getElementById('conn-ollama-local')?.addEventListener('click', () => {
      const input = document.getElementById('conn-ollama-url');
      if (!input) return;
      input.value = 'http://127.0.0.1:11434';
      input.focus();
    });

    document.getElementById('conn-ollama-test')?.addEventListener('click', async () => {
      const url = document.getElementById('conn-ollama-url').value.trim();
      const note = document.getElementById('conn-ollama-note');
      const btn = document.getElementById('conn-ollama-test');
      btn.disabled = true;
      note.hidden = false;
      note.className = 'conn-note';
      note.textContent = 'Tekshirilmoqda…';
      try {
        const res = await api.testOllama(url);
        if (res && res.ok) {
          note.textContent = `Ulandi! Modellar: ${(res.models || []).slice(0, 6).join(', ') || 'topildi'}`;
          note.className = 'conn-note is-ok';
        } else {
          note.textContent = 'Ulanib bo‘lmadi — Ollama ishlayotganini va manzilni tekshiring.';
          note.className = 'conn-note is-err';
        }
      } catch (err) {
        note.textContent = err.message;
        note.className = 'conn-note is-err';
      } finally {
        btn.disabled = false;
      }
    });

    document.getElementById('conn-ollama-form')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      const url = document.getElementById('conn-ollama-url').value.trim();
      const model = document.getElementById('set-model').value.trim();
      const btn = document.getElementById('conn-ollama-save');
      btn.disabled = true;
      try {
        const res = await api.saveOllama(url, selectedProvider === 'ollama' ? model : '');
        if (res && res.ok) {
          if (res.model) {
            const mInput = document.getElementById('set-model');
            if (mInput) mInput.value = res.model;
            updateProviderUI('ollama', true);
          }
          const msg = res.online
            ? (res.auto_switched
              ? `Ulandi! Mavjud model tanlandi: ${res.model}`
              : `Ollama ulandi (${res.model || ''})`)
            : 'Manzil saqlandi (Ollama hozircha o‘chiq)';
          showToast(msg, res.online ? 'ok' : 'warn');
          await Promise.all([loadIntegrations(), refreshHeader()]);
        }
      } catch (err) {
        showToast(err.message, 'danger');
      } finally {
        btn.disabled = false;
      }
    });

    loadIntegrations();
  }

  init();
})();
