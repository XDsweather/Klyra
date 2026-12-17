(function () {
  const content = window.PITCH_CONTENT;
  const deck = document.getElementById('deck');
  const dotsNav = document.getElementById('progress-dots');
  const counterEl = document.getElementById('slide-counter');

  let activeSlides = content.slides.filter((s) => !s.liveOnly);
  let liveMetrics = null;
  let currentIndex = 0;
  let flowTimer = null;
  let flowStep = 0;
  let flowPaused = false;

  function esc(s) {
    return String(s ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function pitchIcon(name, size = 44, cls = '') {
    const safe = String(name || 'bot').replace(/[^a-z0-9-]/gi, '');
    const href = location.protocol === 'file:' ? `#${safe}` : `vendor/icons.svg#${safe}`;
    const c = cls ? `ic ${cls}` : 'ic';
    return `<svg class="${c}" width="${size}" height="${size}" aria-hidden="true"><use href="${href}"/></svg>`;
  }

  function demoTargetHref() {
    return location.protocol === 'file:' ? '../static/index.html' : '/';
  }

  function makeQrSvg(text) {
    if (typeof window.qrcode !== 'function') {
      return '<div style="padding:40px;font-weight:700;">QR</div>';
    }
    const qr = window.qrcode(0, 'M');
    qr.addData(text);
    qr.make();
    return qr.createSvgTag({ cellSize: 6, margin: 2, scalable: true });
  }

  function logoSvg() {
    return `<svg width="34" height="34" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <rect width="24" height="24" rx="4" fill="#0a0a0a"/>
      <path d="M6 5v14M6 12l7-7M9.5 11.5L17 19" stroke="#fff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>`;
  }

  function renderSlideBody(s) {
    switch (s.id) {
      case 'hero':
        return `
          <div class="hero-badge">${logoSvg()}<span>${esc(content.brand)} · ${esc(content.version)}</span></div>
          <h1 class="slide-title">${esc(s.title)}</h1>
          <p class="slide-lead">${esc(s.tagline)}</p>
          <div class="hero-team">${esc(s.teamPlaceholder)}</div>
        `;

      case 'muammo':
        return `
          <h2 class="slide-title">${esc(s.title)}</h2>
          <div class="grid-2">
            ${s.cards.map((c) => `
              <article class="p-card">
                <div class="p-card-icon">${pitchIcon(c.icon, 48)}</div>
                <h3 class="p-card-title">${esc(c.heading)}</h3>
                <p class="p-card-body">${esc(c.text)}</p>
              </article>
            `).join('')}
          </div>
        `;

      case 'bozor': {
        const gridCls = s.stats.length === 2 ? 'grid-2' : 'grid-3';
        return `
          <h2 class="slide-title">${esc(s.title)}</h2>
          <div class="${gridCls}">
            ${s.stats.map((st) => `
              <article class="p-card">
                <div class="stat-number">${esc(st.number)}</div>
                <p class="p-card-body">${esc(st.label)}</p>
                <div class="stat-source">${esc(st.source)}</div>
              </article>
            `).join('')}
          </div>
        `;
      }

      case 'yechim':
        return `
          <h2 class="slide-title">${esc(s.title)}</h2>
          <p class="slide-lead" style="margin-bottom:28px;display:flex;align-items:center;gap:12px;">
            <span class="p-icon-accent">${pitchIcon('crown', 32)}</span>
            <span>${esc(s.subtitle)}</span>
          </p>
          <div class="grid-3">
            ${s.agents.map((ag) => `
              <article class="p-card" style="padding:24px;">
                <div class="p-card-icon" style="margin-bottom:12px;">${pitchIcon(ag.icon, 42)}</div>
                <div style="font-size:1.45rem;font-weight:800;">${esc(ag.name)}</div>
                <div style="font-size:1.15rem;color:var(--muted);margin-top:4px;">${esc(ag.role)}</div>
              </article>
            `).join('')}
          </div>
        `;

      case 'klyra-box':
        return `
          <h2 class="slide-title">${esc(s.title)}</h2>
          <div class="grid-2">
            <article class="p-card is-accent">
              <div class="box-photo-slot" id="klyra-box-photo-slot">
                <img src="${esc(s.gpuBox.photoPath)}" alt="${esc(s.gpuBox.photoPlaceholder)}" width="540" height="220" />
              </div>
              <div class="mono" style="color:var(--accent);font-weight:700;font-size:1.05rem;margin-bottom:6px;">${esc(s.gpuBox.badge)}</div>
              <h3 class="p-card-title">${esc(s.gpuBox.title)}</h3>
              <div class="box-specs">${esc(s.gpuBox.specs)}</div>
            </article>
            <article class="p-card" style="display:flex;flex-direction:column;justify-content:center;">
              <div class="p-card-icon">${pitchIcon('laptop', 52)}</div>
              <div class="mono" style="color:var(--accent);font-weight:700;font-size:1.05rem;margin-bottom:6px;">${esc(s.startBox.badge)}</div>
              <h3 class="p-card-title">${esc(s.startBox.title)}</h3>
              <div class="box-specs" style="color:var(--text);">${esc(s.startBox.specs)}</div>
            </article>
          </div>
          ${s.enterpriseNote ? `<div class="license-note">${pitchIcon('server', 18)}<span>${esc(s.enterpriseNote)}</span></div>` : ''}
        `;

      case 'qanday':
        return `
          <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px;">
            <h2 class="slide-title" style="margin-bottom:10px;">${esc(s.title)}</h2>
            <button type="button" id="flow-toggle-btn" class="hud-btn">
              ${pitchIcon('pause', 16)}
              <span>Pauza</span>
            </button>
          </div>
          <div class="flow-track" id="flow-track">
            ${s.steps.map((st, idx) => `
              <div class="flow-step${idx === 0 ? ' is-lit' : ''}" data-step="${idx}">
                <div class="flow-icon">${pitchIcon(st.icon, 44)}</div>
                <div class="flow-label">${esc(st.label)}</div>
              </div>
            `).join('')}
          </div>
        `;

      case 'demo':
        return `
          <div class="demo-wrap">
            <div>
              <h2 class="slide-title">${esc(s.title)}</h2>
              <p class="slide-lead">${esc(s.subtitle)}</p>
              <a class="demo-cta" href="${demoTargetHref()}" target="_blank" rel="noopener">
                <span>${esc(s.ctaText)}</span>
                ${pitchIcon('arrow-right', 26)}
              </a>
            </div>
            <div class="qr-box">
              ${makeQrSvg(content.telegramBotUrl)}
              <div class="qr-caption">${esc(s.qrLabel)}</div>
            </div>
          </div>
        `;

      case 'live-metrics': {
        const m = liveMetrics || {};
        let rawAvg = m.avg_response_ms ?? m.avg_ms;
        if (rawAvg && typeof rawAvg === 'object') {
          const vals = Object.values(rawAvg).map(Number).filter((v) => Number.isFinite(v) && v >= 0);
          rawAvg = vals.length > 0 ? vals.reduce((a, b) => a + b, 0) / vals.length : null;
        }
        const avgMs = rawAvg != null && Number.isFinite(Number(rawAvg)) ? Number(rawAvg) : null;
        const avgStr = avgMs != null ? (avgMs >= 1000 ? `${(avgMs / 1000).toFixed(1)}s` : `${Math.round(avgMs)}ms`) : '—';
        const verStr = m.verified_pct != null ? `${m.verified_pct}%` : '—';
        const retStr = (m.retries ?? m.retry_count) != null ? String(m.retries ?? m.retry_count) : '—';
        const modStr = [m.model || m.current_model, m.host || m.llm_host].filter(Boolean).join(' · ') || '—';
        return `
          <h2 class="slide-title">${esc(s.title)}</h2>
          <p class="slide-lead" style="margin-bottom:28px;">${esc(s.subtitle)}</p>
          <div class="grid-4">
            <article class="p-card">
              <div class="stat-number">${esc(avgStr)}</div>
              <p class="p-card-body">O'rtacha javob</p>
            </article>
            <article class="p-card">
              <div class="stat-number">${esc(verStr)}</div>
              <p class="p-card-body">Tekshirilgan</p>
            </article>
            <article class="p-card">
              <div class="stat-number">${esc(retStr)}</div>
              <p class="p-card-body">Qayta urinish</p>
            </article>
            <article class="p-card">
              <div class="stat-number" style="font-size:1.7rem;">${esc(modStr)}</div>
              <p class="p-card-body">Model / Host</p>
            </article>
          </div>
        `;
      }

      case 'xavfsizlik':
        return `
          <h2 class="slide-title">${esc(s.title)}</h2>
          <div class="sec-badge">${pitchIcon('shield', 24)}<span>${esc(s.badge)}</span></div>
          <div class="layer-list">
            ${s.layers.map((l) => `
              <div class="layer-item">
                <span class="layer-num">${esc(l.num)}</span>
                <span>${esc(l.text)}</span>
              </div>
            `).join('')}
          </div>
          ${s.licenseNote ? `<div class="license-note">${pitchIcon('check-circle', 18)}<span>${esc(s.licenseNote)}</span></div>` : ''}
        `;

      case 'universal':
        return `
          <h2 class="slide-title">${esc(s.title)}</h2>
          <div class="univ-pill-row">
            ${s.flow.map((item, i) => `
              <span class="univ-pill">${esc(item)}</span>
              ${i < s.flow.length - 1 ? `<span class="p-icon-accent">${pitchIcon('arrow-right', 28)}</span>` : ''}
            `).join('')}
          </div>
          <p class="slide-lead">${esc(s.subtitle)}</p>
          <div class="tree-preview">
            <div class="tree-node" style="border:1px solid var(--accent-border);">
              <span class="p-icon-accent">${pitchIcon('crown', 26)}</span>
              <span>${esc(s.treeRoot)}</span>
            </div>
            <div class="tree-branches">
              ${s.treeBranches.map((b) => `<span class="tree-node">${esc(b)}</span>`).join('')}
            </div>
          </div>
        `;

      case 'biznes-model':
        return `
          <h2 class="slide-title">${esc(s.title)}</h2>
          <div class="grid-3">
            ${s.tiers.map((tier) => `
              <article class="p-card${tier.featured ? ' is-accent' : ''}">
                <h3 class="p-card-title">${esc(tier.name)}</h3>
                <div class="stat-number" style="font-size:1.6rem;">${esc(tier.price)}</div>
                <p class="p-card-body" style="font-size:1.25rem;">${esc(tier.desc)}</p>
              </article>
            `).join('')}
          </div>
          <div style="margin-top:24px;display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:14px;">
            <span style="font-size:1.2rem;color:var(--muted);">${esc(s.streams)}</span>
            <span style="font-size:1.25rem;font-weight:800;color:var(--text);">“${esc(s.quote)}”</span>
          </div>
        `;

      case 'raqobat':
        return `
          <h2 class="slide-title">${esc(s.title)}</h2>
          <table class="comp-table">
            <thead>
              <tr>
                ${s.headers.map((h, i) => `
                  <th class="${i === 3 ? 'is-klyra' : ''}">
                    ${i === 3
                      ? `<span style="display:inline-flex;align-items:center;gap:10px;">${esc(h)}<span style="color:#86efac;">${pitchIcon('check-circle', 24)}</span></span>`
                      : esc(h)}
                  </th>
                `).join('')}
              </tr>
            </thead>
            <tbody>
              ${s.rows.map((r) => `
                <tr>
                  ${r.map((cell, i) => `<td class="${i === 3 ? 'is-klyra' : ''}">${esc(cell)}</td>`).join('')}
                </tr>
              `).join('')}
            </tbody>
          </table>
          ${s.licenseNote ? `<div class="license-note">${pitchIcon('check-circle', 18)}<span>${esc(s.licenseNote)}</span></div>` : ''}
        `;

      case 'roadmap':
        return `
          <h2 class="slide-title">${esc(s.title)}</h2>
          <div class="grid-4">
            ${s.milestones.map((m, i) => `
              <article class="p-card${i === 0 ? ' is-accent' : ''}">
                <div class="mono" style="color:var(--accent);font-weight:700;font-size:1.1rem;margin-bottom:8px;">${esc(m.phase)}</div>
                <h3 class="p-card-title" style="font-size:1.5rem;">${esc(m.title)}</h3>
                <p class="p-card-body" style="font-size:1.2rem;">${esc(m.desc)}</p>
              </article>
            `).join('')}
          </div>
        `;

      case 'jamoa':
        return `
          <div style="display:flex;align-items:center;gap:16px;margin-bottom:14px;">
            ${logoSvg()}
            <h2 class="slide-title" style="margin:0;">${esc(s.title)}</h2>
          </div>
          <div class="grid-4" style="margin-top:26px;">
            ${s.members.map((m) => `
              <article class="p-card">
                <div class="avatar-circle">${esc(m.initials)}</div>
                <div style="font-size:1.35rem;font-weight:800;">${esc(m.name)}</div>
                <div style="font-size:1.15rem;color:var(--muted);margin-top:6px;">${esc(m.role)}</div>
              </article>
            `).join('')}
          </div>
        `;

      case 'rahmat':
        return `
          <div class="demo-wrap">
            <div>
              <h2 class="slide-title">${esc(s.title)}</h2>
              <p class="slide-lead">${esc(s.tagline)}</p>
              <div style="margin-top:28px;display:flex;flex-direction:column;gap:14px;font-size:1.35rem;font-weight:600;">
                ${s.contacts.map((c) => `
                  <div style="display:flex;align-items:center;gap:12px;">
                    <span class="p-icon-accent">${pitchIcon(c.icon, 24)}</span>
                    <span>${esc(c.text)}</span>
                  </div>
                `).join('')}
              </div>
            </div>
            <div class="qr-box">
              ${makeQrSvg(content.telegramBotUrl)}
              <div class="qr-caption">@${esc(content.telegramBotUsername)}</div>
            </div>
          </div>
        `;

      default:
        return '';
    }
  }

  function wireKlyraBoxPhotoFallback() {
    const slot = document.getElementById('klyra-box-photo-slot');
    const slide = activeSlides.find((s) => s.id === 'klyra-box');
    if (!slot || !slide) return;
    const img = slot.querySelector('img');
    if (!img) return;
    img.addEventListener('error', () => {
      slot.innerHTML = `<span class="p-icon-accent">${pitchIcon('server', 52)}</span><span>${esc(slide.gpuBox.photoPlaceholder)}</span>`;
    });
  }

  let observer = null;
  function observeSlides() {
    if (observer) observer.disconnect();
    const slides = deck.querySelectorAll('.slide');
    observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting && entry.intersectionRatio >= 0.55) {
          entry.target.classList.add('is-visible');
          updateHud(Number(entry.target.getAttribute('data-index')));
        }
      });
    }, { root: deck, threshold: [0.55] });
    slides.forEach((s) => observer.observe(s));
  }

  function buildDeck() {
    deck.innerHTML = activeSlides.map((s, idx) => `
      <section class="slide${idx === currentIndex ? ' is-visible' : ''}" data-index="${idx}" id="slide-${esc(s.id)}">
        <div class="slide-inner">${renderSlideBody(s)}</div>
      </section>
    `).join('');

    dotsNav.innerHTML = activeSlides.map((s, idx) => `
      <button type="button" class="dot-btn${idx === currentIndex ? ' is-active' : ''}" data-index="${idx}" title="${esc(s.title)}" aria-label="Slayd ${idx + 1}: ${esc(s.title)}"></button>
    `).join('');

    dotsNav.querySelectorAll('.dot-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        goToSlide(Number(btn.getAttribute('data-index')));
      });
    });

    const flowBtn = document.getElementById('flow-toggle-btn');
    if (flowBtn) {
      flowBtn.addEventListener('click', () => {
        flowPaused = !flowPaused;
        flowBtn.innerHTML = `${pitchIcon(flowPaused ? 'play' : 'pause', 16)}<span>${flowPaused ? 'Davom' : 'Pauza'}</span>`;
      });
    }

    wireKlyraBoxPhotoFallback();
    observeSlides();
    updateHud(currentIndex);
  }

  async function probeLiveMetricsSlide() {
    if (location.protocol === 'file:') return;
    try {
      const res = await fetch('/api/demo/metrics', { credentials: 'same-origin' });
      if (!res.ok) return;
      const m = await res.json();
      if (!m || typeof m !== 'object') return;
      if (m.avg_response_ms == null && m.verified_pct == null && !m.model) return;
      liveMetrics = m;
      activeSlides = [...content.slides];
      buildDeck();
    } catch (_) {}
  }

  function updateHud(idx) {
    currentIndex = idx;
    const total = activeSlides.length;
    counterEl.textContent = `${String(idx + 1).padStart(2, '0')} / ${String(total).padStart(2, '0')}`;
    dotsNav.querySelectorAll('.dot-btn').forEach((btn, i) => {
      btn.classList.toggle('is-active', i === idx);
    });
  }

  function goToSlide(idx) {
    const slides = deck.querySelectorAll('.slide');
    const clamped = Math.max(0, Math.min(slides.length - 1, idx));
    updateHud(clamped);
    slides[clamped].scrollIntoView({ behavior: 'smooth' });
  }

  function toggleFullscreen() {
    if (!document.fullscreenElement) {
      document.documentElement.requestFullscreen?.().catch(() => {});
    } else {
      document.exitFullscreen?.().catch(() => {});
    }
  }

  function startFlowAnimation() {
    if (flowTimer) clearInterval(flowTimer);
    flowTimer = setInterval(() => {
      if (flowPaused) return;
      const steps = document.querySelectorAll('#flow-track .flow-step');
      if (!steps.length) return;
      flowStep = (flowStep + 1) % steps.length;
      steps.forEach((el, i) => el.classList.toggle('is-lit', i <= flowStep));
    }, 900);
  }

  function bindKeys() {
    document.getElementById('prev-slide-btn').addEventListener('click', () => goToSlide(currentIndex - 1));
    document.getElementById('next-slide-btn').addEventListener('click', () => goToSlide(currentIndex + 1));
    document.getElementById('fullscreen-btn').addEventListener('click', toggleFullscreen);

    document.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowRight' || e.key === 'ArrowDown' || e.key === 'PageDown' || e.key === ' ') {
        e.preventDefault();
        goToSlide(currentIndex + 1);
      } else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp' || e.key === 'PageUp') {
        e.preventDefault();
        goToSlide(currentIndex - 1);
      } else if (e.key === 'Home') {
        e.preventDefault();
        goToSlide(0);
      } else if (e.key === 'End') {
        e.preventDefault();
        goToSlide(activeSlides.length - 1);
      } else if (e.key === 'f' || e.key === 'F') {
        e.preventDefault();
        toggleFullscreen();
      }
    });
  }

  buildDeck();
  bindKeys();
  startFlowAnimation();
  probeLiveMetricsSlide();
})();
