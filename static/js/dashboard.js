(function () {
  const { t, getAgentMeta, formatUZS, formatUZSCompact, formatTime, formatMs } = window.KlyraI18n;
  const { icon, agentBadge } = window.KlyraIcons;
  const { escapeHtml, showToast } = window.KlyraShell;
  const api = window.KlyraAPI;

  const BANNER_KEY = 'klyra_start_banner_dismissed';

  let feedMap = new Map();
  let lastAfterId = 0;
  let paused = false;
  let currentFilter = 'final';
  let cachedProducts = [];

  function statusMeta(status) {
    switch (status) {
      case 'done':           return { cls: 'is-done', ic: 'check-circle', spin: false };
      case 'verifying':      return { cls: 'is-verifying', ic: 'loader', spin: true };
      case 'fallback':       return { cls: 'is-verifying', ic: 'zap-off', spin: false };
      case 'needs_approval': return { cls: 'is-needs_approval', ic: 'clock', spin: false };
      case 'running':        return { cls: 'is-running', ic: 'loader', spin: true };
      case 'blocked':        return { cls: 'is-blocked', ic: 'shield-alert', spin: false };
      case 'failed':         return { cls: 'is-failed', ic: 'x-circle', spin: false };
      default:               return { cls: 'is-pending', ic: 'clock', spin: false };
    }
  }

  function alertBadgeClass(type) {
    if (type === 'no_helmet' || type === 'restricted_zone' || type === 'injection_blocked') return 'badge-danger';
    if (type === 'no_vest' || type === 'after_hours' || type === 'stock_mismatch' || type === 'low_stock') return 'badge-warn';
    return 'badge-accent';
  }

  function computeChainDepth(row, map) {
    let depth = 0;
    let cur = row;
    const seen = new Set([row.id]);
    while (cur && cur.parent_id && map.has(cur.parent_id) && !seen.has(cur.parent_id) && depth < 3) {
      depth += 1;
      seen.add(cur.parent_id);
      cur = map.get(cur.parent_id);
    }
    return depth;
  }

  function renderStats(stats) {
    if (!stats) return;
    const ordersEl = document.getElementById('kpi-orders');
    const revEl = document.getElementById('kpi-revenue');
    const blockedEl = document.getElementById('kpi-blocked');
    const hoursEl = document.getElementById('mini-hours');

    if (ordersEl) ordersEl.textContent = stats.orders_today != null ? String(stats.orders_today) : '—';
    if (revEl) {
      if (stats.revenue_today != null) {
        revEl.textContent = formatUZSCompact(stats.revenue_today);
        revEl.setAttribute('title', formatUZS(stats.revenue_today));
      } else {
        revEl.textContent = '—';
        revEl.removeAttribute('title');
      }
    }
    if (blockedEl) blockedEl.textContent = stats.injections_blocked != null ? String(stats.injections_blocked) : '—';
    if (hoursEl) hoursEl.textContent = stats.hours_saved != null ? `${Number(stats.hours_saved).toFixed(1)}` : '—';
  }

  function renderFeed(newIds = new Set()) {
    const listEl = document.getElementById('feed-list');
    if (!listEl) return;

    const allRows = Array.from(feedMap.values()).sort((a, b) => a.id - b.id);
    const filtered = allRows.filter((row) => {
      if (currentFilter === 'issues') return row.status === 'failed' || row.status === 'blocked';
      if (currentFilter === 'final') {
        return row.status === 'done' || row.status === 'blocked' || row.status === 'needs_approval' || row.status === 'failed';
      }
      return true;
    });

    if (filtered.length === 0) {
      listEl.innerHTML = `<div class="empty-state">${icon('activity', 22)}<span>${escapeHtml(t('feed_empty'))}</span></div>`;
      return;
    }

    const displayRows = [...filtered].reverse();

    listEl.innerHTML = displayRows.map((row) => {
      const from = getAgentMeta(row.from_agent);
      const to = getAgentMeta(row.to_agent);
      const depth = computeChainDepth(row, feedMap);
      const sm = statusMeta(row.status);
      const statusText = t(`status_${row.status}`);
      const msStr = formatMs(row.ms);
      const timeStr = formatTime(row.ts);
      const isNew = newIds.has(row.id) ? ' is-new' : '';
      const isChild = depth > 0 ? ' is-child' : '';
      const styleAttr = depth > 0 ? ` style="--depth:${depth}"` : '';

      return `
        <article class="feed-row status-${escapeHtml(row.status)}${isChild}${isNew}"${styleAttr}>
          <div style="min-width:0;">
            <div class="feed-route">
              ${agentBadge(row.from_agent, 14)}
              <span>${escapeHtml(from.label)}</span>
              <span class="feed-arrow" aria-hidden="true">${icon('arrow-right', 14)}</span>
              ${agentBadge(row.to_agent, 14)}
              <span>${escapeHtml(to.label)}</span>
            </div>
            <p class="feed-text" title="${escapeHtml(row.text)}">${escapeHtml(row.text)}</p>
          </div>
          <div class="feed-meta">
            <span class="feed-status-pill ${sm.cls}">
              ${icon(sm.ic, 14, sm.spin ? 'ic-spin' : '')}
              <span>${escapeHtml(statusText)}</span>
            </span>
            <span class="feed-time-line">
              ${msStr ? `<span class="feed-ms">${escapeHtml(msStr)}</span>` : ''}
              <span>${escapeHtml(timeStr)}</span>
            </span>
          </div>
        </article>
      `;
    }).join('');

    listEl.querySelectorAll('.feed-text').forEach((p) => {
      p.addEventListener('click', () => p.classList.toggle('is-expanded'));
    });
  }

  function formatApprovalFacts(ap) {
    const p = typeof ap.payload === 'object' && ap.payload ? ap.payload : {};
    const parts = [];
    if (p.discount_pct) parts.push(`Chegirma ${p.discount_pct}%`);
    if (p.customer) parts.push(String(p.customer));
    if (p.original_total && p.proposed_total) {
      parts.push(`${Number(p.original_total).toLocaleString('ru-RU')} → ${Number(p.proposed_total).toLocaleString('ru-RU')} so'm`);
    }
    if (p.product) parts.push(String(p.product));
    if (p.price) parts.push(formatUZS(p.price));
    if (p.channel) parts.push(String(p.channel));
    if (parts.length > 0) return parts.slice(0, 3).join(' · ');

    return Object.entries(p)
      .filter(([, v]) => typeof v !== 'object')
      .slice(0, 3)
      .map(([k, v]) => `${k}: ${v}`)
      .join(' · ');
  }

  function renderApprovals(items) {
    const listEl = document.getElementById('approvals-list');
    const countEl = document.getElementById('approvals-count');
    if (!listEl) return;
    const rows = Array.isArray(items) ? items : [];
    if (countEl) countEl.textContent = String(rows.length);

    if (rows.length === 0) {
      listEl.innerHTML = `<div class="empty-state">${icon('check-circle', 22)}<span>${escapeHtml(t('approvals_empty'))}</span></div>`;
      return;
    }

    listEl.innerHTML = rows.map((ap) => {
      const actionKey = `action_${ap.action}`;
      const actionLabel = t(actionKey) === actionKey ? ap.action : t(actionKey);
      const facts = formatApprovalFacts(ap);
      const payloadStr = typeof ap.payload === 'string' ? ap.payload : JSON.stringify(ap.payload || {}, null, 2);

      return `
        <article class="approval-card" data-approval-id="${escapeHtml(ap.id)}">
          <div class="approval-top">
            <span class="badge badge-warn">${escapeHtml(actionLabel)}</span>
            <span class="mono" style="font-size:0.8rem;color:var(--text-muted);">${escapeHtml(formatTime(ap.ts))}</span>
          </div>
          <p class="approval-summary">${escapeHtml(ap.summary)}</p>
          ${facts ? `<p class="approval-facts">${escapeHtml(facts)}</p>` : ''}
          <details class="approval-details">
            <summary>${icon('chevron-right', 14)}<span>${escapeHtml(t('details_toggle'))}</span></summary>
            <pre class="approval-payload">${escapeHtml(payloadStr)}</pre>
          </details>
          <div class="approval-actions">
            <button type="button" class="btn btn-sm btn-ok js-approve" data-id="${escapeHtml(ap.id)}">
              ${icon('check', 15)}<span>${escapeHtml(t('approve_btn'))}</span>
            </button>
            <button type="button" class="btn btn-sm btn-danger js-reject" data-id="${escapeHtml(ap.id)}">
              ${icon('x', 15)}<span>${escapeHtml(t('reject_btn'))}</span>
            </button>
          </div>
        </article>
      `;
    }).join('');

    listEl.querySelectorAll('.js-approve, .js-reject').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const id = btn.getAttribute('data-id');
        const decision = btn.classList.contains('js-approve') ? 'approve' : 'reject';
        btn.disabled = true;
        try {
          const res = await api.decideApproval(id, decision);
          if (res && res.ok === false) {
            showToast("Bu so‘rov endi faol emas (ma’lumot o‘zgargan yoki hal qilingan).", 'warn');
          } else {
            showToast(decision === 'approve' ? t('approval_approved') : t('approval_rejected'), decision === 'approve' ? 'ok' : 'warn');
          }
          await Promise.all([pollFeed(), loadSidePanels()]);
        } catch (err) {
          showToast(err.message, 'danger');
          btn.disabled = false;
        }
      });
    });
  }

  function renderAlerts(items) {
    const listEl = document.getElementById('alerts-list');
    const countEl = document.getElementById('alerts-count');
    if (!listEl) return;
    const rows = Array.isArray(items) ? items : [];
    if (countEl) countEl.textContent = String(rows.length);

    if (rows.length === 0) {
      listEl.innerHTML = `<div class="empty-state">${icon('shield', 22)}<span>${escapeHtml(t('alerts_empty'))}</span></div>`;
      return;
    }

    listEl.innerHTML = rows.slice(0, 6).map((al) => {
      const label = t(`alert_${al.type}`);
      const snapHtml = al.snapshot_url
        ? `<button type="button" class="alert-thumb-btn js-open-snap" data-url="${escapeHtml(al.snapshot_url)}" data-title="${escapeHtml(label + ' — ' + al.text)}" aria-label="${escapeHtml(label)}">
             <img class="alert-thumb" src="${escapeHtml(al.snapshot_url)}" alt="" width="76" height="48" />
           </button>`
        : `<div class="alert-thumb-btn" aria-hidden="true">${icon(al.type === 'injection_blocked' ? 'shield-alert' : 'camera-off', 16)}</div>`;

      return `
        <article class="alert-card">
          <div style="min-width:0;">
            <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;margin-bottom:3px;">
              <span class="badge ${alertBadgeClass(al.type)}">${escapeHtml(label)}</span>
              <span class="mono" style="font-size:0.74rem;color:var(--text-muted);">${escapeHtml(formatTime(al.ts))}</span>
            </div>
            <div style="font-size:0.84rem;color:var(--text-secondary);overflow-wrap:break-word;">${escapeHtml(al.text)}</div>
          </div>
          ${snapHtml}
        </article>
      `;
    }).join('');

    listEl.querySelectorAll('.alert-thumb').forEach((img) => {
      img.addEventListener('error', () => {
        const parent = img.parentElement;
        if (parent) parent.innerHTML = `<span class="snap-fallback">${icon('camera-off', 16)}</span>`;
      });
    });

    listEl.querySelectorAll('.js-open-snap').forEach((btn) => {
      btn.addEventListener('click', () => {
        openLightbox(btn.getAttribute('data-url'), btn.getAttribute('data-title'));
      });
    });
  }

  function renderOrders(items) {
    const tbody = document.getElementById('orders-tbody');
    const countEl = document.getElementById('orders-count');
    if (!tbody) return;
    const rows = Array.isArray(items) ? items : [];
    if (countEl) countEl.textContent = String(rows.length);

    if (rows.length === 0) {
      tbody.innerHTML = `<tr><td colspan="7"><div class="empty-state">${icon('shopping-bag', 22)}<span>${escapeHtml(t('orders_empty'))}</span></div></td></tr>`;
      return;
    }

    tbody.innerHTML = rows.map((ord) => {
      const itemsHtml = (ord.items || []).map((it) =>
        `<span class="item-chip">${escapeHtml(it.name)} ×${escapeHtml(it.qty)}</span>`
      ).join('');
      const stKey = `order_${ord.status}`;
      const stLabel = t(stKey) === stKey ? ord.status : t(stKey);
      const badgeCls = ord.status === 'done' || ord.status === 'confirmed'
        ? 'badge-ok'
        : (ord.status === 'cancelled' ? 'badge-danger' : 'badge-accent');

      let actionHtml = '<span class="mono" style="color:var(--text-muted);font-size:0.78rem;">—</span>';
      if (ord.status === 'new') {
        actionHtml = `<button type="button" class="btn btn-sm btn-ok js-order-act" data-id="${escapeHtml(ord.id)}" data-status="confirmed">Tasdiqlash</button>`;
      } else if (ord.status === 'confirmed') {
        actionHtml = `<button type="button" class="btn btn-sm btn-primary js-order-act" data-id="${escapeHtml(ord.id)}" data-status="done">Bajarildi</button>`;
      }

      return `
        <tr>
          <td class="mono">#${escapeHtml(ord.id)}</td>
          <td class="mono">${escapeHtml(formatTime(ord.ts))}</td>
          <td>${escapeHtml(ord.customer)}</td>
          <td><div class="item-chips">${itemsHtml}</div></td>
          <td class="mono">${escapeHtml(formatUZS(ord.total))}</td>
          <td><span class="badge ${badgeCls}">${escapeHtml(stLabel)}</span></td>
          <td>${actionHtml}</td>
        </tr>
      `;
    }).join('');

    tbody.querySelectorAll('.js-order-act').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const id = btn.getAttribute('data-id');
        const nextStatus = btn.getAttribute('data-status');
        btn.disabled = true;
        try {
          const res = await api.updateOrderStatus(id, nextStatus);
          if (res && res.ok) {
            showToast(nextStatus === 'confirmed' ? `Buyurtma #${id} tasdiqlandi` : `Buyurtma #${id} bajarildi`, 'ok');
            await loadSidePanels();
          } else {
            showToast('Buyurtma holatini yangilab bo‘lmadi.', 'warn');
            btn.disabled = false;
          }
        } catch (err) {
          showToast(err.message, 'danger');
          btn.disabled = false;
        }
      });
    });
  }

  function renderProducts(items) {
    const tbody = document.getElementById('products-tbody');
    const countEl = document.getElementById('products-count');
    cachedProducts = Array.isArray(items) ? items : [];
    if (countEl) countEl.textContent = String(cachedProducts.length);
    if (!tbody) return;

    if (cachedProducts.length === 0) {
      tbody.innerHTML = `<tr><td colspan="5"><div class="empty-state">${icon('package', 22)}<span>Katalogda mahsulot yo‘q</span></div></td></tr>`;
      return;
    }

    tbody.innerHTML = cachedProducts.map((p) => {
      const thr = Number(p.low_stock_threshold ?? 3);
      const isOut = Number(p.stock) <= 0;
      const isLow = !isOut && Number(p.stock) <= thr;
      const stBadge = isOut
        ? '<span class="badge badge-danger">Tugagan</span>'
        : isLow
          ? '<span class="badge badge-warn">Kam qoldiq</span>'
          : '<span class="badge badge-ok">Mavjud</span>';

      return `
        <tr>
          <td><strong>${escapeHtml(p.name)}</strong></td>
          <td>${escapeHtml(p.category)}</td>
          <td class="mono">${escapeHtml(formatUZS(p.price))}</td>
          <td class="mono">${escapeHtml(p.stock)} dona</td>
          <td>${stBadge}</td>
        </tr>
      `;
    }).join('');
  }

  function openLightbox(url, title) {
    const modal = document.getElementById('snapshot-lightbox');
    const mediaEl = document.getElementById('lightbox-media');
    const titleEl = document.getElementById('lightbox-title');
    if (!modal || !mediaEl) return;

    mediaEl.innerHTML = `<img class="lightbox-img" src="${escapeHtml(url)}" alt="Kamera surati" width="840" height="472" />`;
    const img = mediaEl.querySelector('img');
    img.addEventListener('error', () => {
      mediaEl.innerHTML = `<div class="lightbox-fallback">${icon('camera-off', 36)}<span>Surat yuklanmadi</span></div>`;
    });
    titleEl.textContent = title || '';
    modal.hidden = false;
  }

  function setupLightbox() {
    const modal = document.getElementById('snapshot-lightbox');
    const closeBtn = document.getElementById('lightbox-close');
    if (!modal) return;
    closeBtn.addEventListener('click', () => { modal.hidden = true; });
    modal.addEventListener('click', (e) => {
      if (e.target === modal) modal.hidden = true;
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !modal.hidden) modal.hidden = true;
    });
  }

  async function pollFeed() {
    if (paused) return;
    try {
      const rows = await api.getFeed(lastAfterId);
      if (Array.isArray(rows) && rows.length > 0) {
        const newIds = new Set();
        rows.forEach((r) => {
          feedMap.set(r.id, r);
          newIds.add(r.id);
          if (r.id > lastAfterId) lastAfterId = r.id;
        });
        if (feedMap.size > 120) {
          const keys = Array.from(feedMap.keys()).sort((a, b) => a - b);
          keys.slice(0, feedMap.size - 120).forEach((k) => feedMap.delete(k));
        }
        renderFeed(newIds);
      } else if (feedMap.size === 0) {
        renderFeed();
      }
    } catch (_) {}
  }

  function renderMetrics(m, health) {
    const avgEl = document.getElementById('m-avg-resp');
    const verEl = document.getElementById('m-verified');
    const retEl = document.getElementById('m-retries');
    const modCell = document.getElementById('m-model-cell');
    const modEl = document.getElementById('m-model-host');

    const src = m || {};
    let rawAvg = src.avg_response_ms ?? src.avg_ms ?? (src.avg_response_s != null ? Number(src.avg_response_s) * 1000 : null);
    if (rawAvg && typeof rawAvg === 'object') {
      const vals = Object.values(rawAvg).map(Number).filter((v) => Number.isFinite(v) && v >= 0);
      rawAvg = vals.length > 0 ? vals.reduce((a, b) => a + b, 0) / vals.length : null;
    }
    const avgMs = rawAvg != null && Number.isFinite(Number(rawAvg)) ? Number(rawAvg) : null;
    if (avgEl) avgEl.textContent = avgMs != null ? (formatMs(avgMs) || `${Math.round(avgMs)}ms`) : '—';
    if (verEl) verEl.textContent = src.verified_pct != null ? `${src.verified_pct}%` : '—';
    if (retEl) retEl.textContent = (src.retries ?? src.retry_count) != null ? String(src.retries ?? src.retry_count) : '—';

    if (modEl && modCell) {
      const model = src.model || src.current_model || (health && health.model) || '';
      const host = src.host || src.llm_host || (health && health.host) || '';
      const isFb = Boolean(src.fallback_active || src.fallback || (health && (health.llm === 'fallback' || health.fallback)));
      modCell.classList.toggle('is-fallback', isFb);
      const label = [model, host].filter(Boolean).join(' · ');
      modEl.textContent = label || '—';
    }
  }

  async function loadSidePanels() {
    try {
      const [stats, approvals, alerts, orders, products, metrics, health] = await Promise.all([
        api.getStats(),
        api.getApprovals(),
        api.getAlerts(20),
        api.getOrders(20),
        api.getProducts().catch(() => []),
        api.getDemoMetrics().catch(() => null),
        api.getHealth().catch(() => null),
      ]);
      renderStats(stats);
      renderApprovals(approvals);
      renderAlerts(alerts);
      renderOrders(orders);
      renderProducts(products);
      renderMetrics(metrics, health);
    } catch (_) {}
  }

  function setupStartBanner() {
    const banner = document.getElementById('dash-start-banner');
    if (!banner) return;
    if (localStorage.getItem(BANNER_KEY) !== '1') {
      banner.hidden = false;
    }
    const dismiss = document.getElementById('sb-dismiss-btn');
    if (dismiss) {
      dismiss.addEventListener('click', () => {
        banner.hidden = true;
        localStorage.setItem(BANNER_KEY, '1');
      });
    }
    document.getElementById('sb-step-chat')?.addEventListener('click', () => window.KlyraChatWidget.open());
    document.getElementById('sb-step-demo')?.addEventListener('click', () => {
      document.getElementById('mock-demo-bar')?.scrollIntoView({ behavior: 'smooth', block: 'center' });
    });
    document.getElementById('sb-step-approve')?.addEventListener('click', () => {
      document.getElementById('approvals-panel')?.scrollIntoView({ behavior: 'smooth', block: 'center' });
    });
  }

  function setupTableTabs() {
    const btnOrders = document.getElementById('tab-btn-orders');
    const btnProducts = document.getElementById('tab-btn-products');
    const panelOrders = document.getElementById('tab-panel-orders');
    const panelProducts = document.getElementById('tab-panel-products');
    if (!btnOrders || !btnProducts || !panelOrders || !panelProducts) return;

    function activate(tab) {
      const isOrders = tab === 'orders';
      btnOrders.classList.toggle('is-active', isOrders);
      btnOrders.setAttribute('aria-selected', String(isOrders));
      btnProducts.classList.toggle('is-active', !isOrders);
      btnProducts.setAttribute('aria-selected', String(!isOrders));
      panelOrders.hidden = !isOrders;
      panelProducts.hidden = isOrders;
    }

    btnOrders.addEventListener('click', () => activate('orders'));
    btnProducts.addEventListener('click', () => activate('products'));
  }

  function bindControls() {
    setupStartBanner();
    setupTableTabs();

    document.getElementById('qa-chat-btn')?.addEventListener('click', () => {
      window.KlyraChatWidget.open('customer');
    });
    document.getElementById('qa-report-btn')?.addEventListener('click', () => {
      window.KlyraChatWidget.openAndSend('/report', 'owner');
    });
    document.getElementById('qa-post-btn')?.addEventListener('click', () => {
      const first = cachedProducts.find((p) => Number(p.stock) > 0) || cachedProducts[0];
      const cmd = first ? `/post ${first.name}` : '/post';
      window.KlyraChatWidget.openAndSend(cmd, 'owner');
    });

    document.querySelectorAll('.filter-chip').forEach((chip) => {
      chip.addEventListener('click', () => {
        currentFilter = chip.getAttribute('data-filter') || 'all';
        document.querySelectorAll('.filter-chip').forEach((c) => c.classList.toggle('is-active', c === chip));
        renderFeed();
      });
    });

    const pauseBtn = document.getElementById('feed-pause-btn');
    const streamPill = document.getElementById('feed-stream-pill');
    if (pauseBtn) {
      pauseBtn.addEventListener('click', () => {
        paused = !paused;
        pauseBtn.innerHTML = icon(paused ? 'play' : 'pause', 15);
        pauseBtn.setAttribute('aria-label', paused ? t('feed_resume_btn') : t('feed_pause_btn'));
        if (streamPill) {
          streamPill.querySelector('[data-i18n]').textContent = paused ? t('feed_paused') : t('feed_streaming');
        }
      });
    }

    document.querySelectorAll('.js-demo-sim').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const simType = btn.getAttribute('data-sim');
        btn.disabled = true;
        try {
          await api.demoSimulate(simType);
          showToast(t('sim_done'), 'ok');
          await Promise.all([pollFeed(), loadSidePanels()]);
        } catch (err) {
          showToast(err.message, 'danger');
        } finally {
          btn.disabled = false;
        }
      });
    });
  }

  async function init() {
    await window.KlyraShell.boot('dashboard');
    window.KlyraChatWidget.renderWidget();
    setupLightbox();
    bindControls();

    await Promise.all([pollFeed(), loadSidePanels()]);
    setInterval(pollFeed, 2000);
    setInterval(loadSidePanels, 4000);

    window.addEventListener('klyra:authenticated', () => {
      feedMap.clear();
      lastAfterId = 0;
      pollFeed();
      loadSidePanels();
      window.KlyraChatWidget.refreshChips();
    });
    window.addEventListener('klyra:refresh-dashboard', () => {
      pollFeed();
      loadSidePanels();
    });
    window.addEventListener('klyra:lang-changed', () => {
      renderFeed();
      loadSidePanels();
    });
  }

  init();
})();
