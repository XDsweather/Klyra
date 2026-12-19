(function () {
  const api = window.KlyraAPI;
  const { icon } = window.KlyraIcons;

  const sections = {
    start: document.getElementById('step-start'),
    auth: document.getElementById('step-auth'),
    business: document.getElementById('step-business'),
    done: document.getElementById('step-done'),
  };

  const stepper = document.getElementById('w-stepper');
  const ORDER = ['start', 'auth', 'business', 'done'];

  let selectedTemplate = 'clothes';
  let selectedBizType = 'Kiyim do‘koni';
  let catalogSource = 'template';
  let chosenFile = null;
  let activeUser = null;

  function querySuffix() {
    return api.getModeQuery();
  }

  function dashboardHref() {
    return `./index.html${querySuffix()}`;
  }

  function showStep(name) {
    Object.entries(sections).forEach(([k, el]) => {
      if (el) el.hidden = k !== name;
    });
    const topLoginBtn = document.getElementById('w-top-login-btn');
    if (topLoginBtn) {
      topLoginBtn.hidden = name === 'business' || name === 'done';
    }
    if (stepper) {
      stepper.hidden = name === 'start';
      const idx = ORDER.indexOf(name);
      stepper.querySelectorAll('.w-step').forEach((el) => {
        const key = el.getAttribute('data-go-step') || el.getAttribute('data-step-ind');
        const stepIdx = ORDER.indexOf(key);
        el.classList.toggle('is-active', stepIdx === idx);
        el.classList.toggle('is-done', stepIdx >= 0 && stepIdx < idx);
      });
    }
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  function switchAuthTab(tab) {
    const isReg = tab === 'register';
    document.getElementById('tab-register').classList.toggle('is-active', isReg);
    document.getElementById('tab-register').setAttribute('aria-selected', String(isReg));
    document.getElementById('tab-login').classList.toggle('is-active', !isReg);
    document.getElementById('tab-login').setAttribute('aria-selected', String(!isReg));
    document.getElementById('w-register-form').hidden = !isReg;
    document.getElementById('w-login-form').hidden = isReg;
    const focusEl = document.getElementById(isReg ? 'reg-name' : 'log-password');
    if (focusEl) setTimeout(() => focusEl.focus(), 40);
  }

  function showUserPill(user) {
    activeUser = user || null;
    const pill = document.getElementById('w-welcome-user');
    if (!pill) return;
    if (user && user.name) {
      pill.textContent = `Xush kelibsiz, ${user.name}!`;
      pill.hidden = false;
    } else {
      pill.hidden = true;
    }
  }

  function showErr(id, msg) {
    const el = document.getElementById(id);
    if (!el) return;
    if (msg) {
      el.textContent = msg;
      el.hidden = false;
    } else {
      el.hidden = true;
      el.textContent = '';
    }
  }

  function bindPasswordToggles() {
    document.querySelectorAll('.w-pw-toggle').forEach((btn) => {
      btn.addEventListener('click', () => {
        const input = document.getElementById(btn.getAttribute('data-target'));
        if (!input) return;
        const showing = input.type === 'text';
        input.type = showing ? 'password' : 'text';
        btn.innerHTML = icon(showing ? 'eye' : 'eye-off', 16);
      });
    });
  }

  function bindFileDrop() {
    const dropzone = document.getElementById('w-xlsx-dropzone');
    const input = document.getElementById('w-xlsx-input');
    const badge = document.getElementById('w-xlsx-badge');

    function setFile(file) {
      chosenFile = file;
      if (file) {
        badge.textContent = `${file.name} (${Math.max(1, Math.round(file.size / 1024))} KB)`;
        badge.hidden = false;
      } else {
        badge.hidden = true;
        badge.textContent = '';
      }
    }

    input.addEventListener('change', () => {
      setFile(input.files && input.files[0] ? input.files[0] : null);
    });
    dropzone.addEventListener('dragover', (e) => {
      e.preventDefault();
      dropzone.classList.add('is-dragover');
    });
    dropzone.addEventListener('dragleave', () => {
      dropzone.classList.remove('is-dragover');
    });
    dropzone.addEventListener('drop', (e) => {
      e.preventDefault();
      dropzone.classList.remove('is-dragover');
      if (e.dataTransfer && e.dataTransfer.files[0]) {
        setFile(e.dataTransfer.files[0]);
      }
    });
  }

  async function init() {
    await api.init();

    const modeBadge = document.getElementById('w-mode-badge');
    if (modeBadge) {
      const mock = api.isMock();
      modeBadge.textContent = mock ? 'DEMO' : 'JONLI';
      modeBadge.classList.toggle('is-live', !mock);
    }

    const pitchLink = document.getElementById('w-pitch-link');
    if (pitchLink && location.protocol === 'file:') {
      pitchLink.href = '../pitch/index.html';
    }
    const brandLink = document.getElementById('w-brand-link');
    if (brandLink) {
      brandLink.href = `./welcome.html${querySuffix()}`;
    }
    const goDashLink = document.getElementById('w-go-dashboard');
    if (goDashLink) {
      goDashLink.href = dashboardHref();
    }

    // Navigation buttons
    document.getElementById('w-start-btn').addEventListener('click', () => {
      switchAuthTab('register');
      showStep('auth');
    });
    document.getElementById('w-login-btn').addEventListener('click', () => {
      switchAuthTab('login');
      showStep('auth');
    });
    const oneClickBtn = document.getElementById('w-oneclick-demo-btn');
    if (oneClickBtn) {
      oneClickBtn.addEventListener('click', async () => {
        oneClickBtn.disabled = true;
        try {
          const res = await api.login('klyra2026');
          if (res && res.ok) {
            sessionStorage.setItem('klyra_unlocked', '1');
            location.href = dashboardHref();
          } else {
            switchAuthTab('login');
            showStep('auth');
            showErr('log-err', 'Demo parol o‘zgartirilgan — o‘z parolingizni kiriting.');
          }
        } catch (_) {
          switchAuthTab('login');
          showStep('auth');
        } finally {
          oneClickBtn.disabled = false;
        }
      });
    }
    document.getElementById('w-top-login-btn').addEventListener('click', () => {
      switchAuthTab('login');
      showStep('auth');
    });
    document.querySelectorAll('[data-go-step]').forEach((btn) => {
      btn.addEventListener('click', () => showStep(btn.getAttribute('data-go-step')));
    });

    document.getElementById('tab-register').addEventListener('click', () => switchAuthTab('register'));
    document.getElementById('tab-login').addEventListener('click', () => switchAuthTab('login'));

    const fillDemoBtn = document.getElementById('w-fill-demo-btn');
    if (fillDemoBtn) {
      fillDemoBtn.addEventListener('click', () => {
        document.getElementById('log-contact').value = 'aziz@navoitech.uz';
        document.getElementById('log-password').value = 'klyra2026';
        showErr('log-err', '');
      });
    }

    bindPasswordToggles();
    bindFileDrop();

    // Business type cards
    document.querySelectorAll('.w-type-card').forEach((card) => {
      card.addEventListener('click', () => {
        document.querySelectorAll('.w-type-card').forEach((c) => c.classList.toggle('is-selected', c === card));
        selectedTemplate = card.getAttribute('data-template') || 'clothes';
        selectedBizType = card.getAttribute('data-type') || 'Kiyim do‘koni';
      });
    });

    // Catalog source toggle
    document.querySelectorAll('.w-source-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        catalogSource = btn.getAttribute('data-source') || 'template';
        document.querySelectorAll('.w-source-btn').forEach((b) => b.classList.toggle('is-active', b === btn));
        document.getElementById('w-template-note').hidden = catalogSource !== 'template';
        document.getElementById('w-xlsx-wrap').hidden = catalogSource !== 'xlsx';
      });
    });

    // Skip business setup -> dashboard
    document.getElementById('w-skip-to-dash').addEventListener('click', () => {
      location.href = dashboardHref();
    });

    // Register handler
    document.getElementById('w-register-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      showErr('reg-err', '');
      const btn = document.getElementById('reg-submit-btn');
      btn.disabled = true;
      const name = document.getElementById('reg-name').value.trim();
      const contact = document.getElementById('reg-contact').value.trim();
      const password = document.getElementById('reg-password').value;

      try {
        const res = await api.register(name, contact, password);
        if (res && res.ok) {
          sessionStorage.setItem('klyra_unlocked', '1');
          showUserPill(res.user || { name, contact });
          showStep('business');
          const bizNameInput = document.getElementById('biz-name');
          if (bizNameInput) setTimeout(() => bizNameInput.focus(), 50);
        } else {
          showErr('reg-err', (res && res.detail) || 'Ro‘yxatdan o‘tishda xatolik yuz berdi.');
        }
      } catch (err) {
        showErr('reg-err', err.message || 'Server bilan aloqa yo‘q.');
      } finally {
        btn.disabled = false;
      }
    });

    // Login handler
    document.getElementById('w-login-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      showErr('log-err', '');
      const btn = document.getElementById('log-submit-btn');
      btn.disabled = true;
      const contact = document.getElementById('log-contact').value.trim();
      const password = document.getElementById('log-password').value;
      const wantsBiz = document.getElementById('log-add-biz').checked;

      try {
        const res = await api.login(password, contact);
        if (res && res.ok) {
          sessionStorage.setItem('klyra_unlocked', '1');
          if (wantsBiz) {
            showUserPill(res.user || null);
            showStep('business');
          } else {
            location.href = dashboardHref();
          }
        } else {
          showErr('log-err', 'Email/telefon yoki parol noto‘g‘ri.');
        }
      } catch (err) {
        showErr('log-err', err.message || 'Kirishda xatolik yuz berdi.');
      } finally {
        btn.disabled = false;
      }
    });

    // Business setup handler
    document.getElementById('w-biz-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      showErr('biz-err', '');
      const btn = document.getElementById('biz-submit-btn');
      btn.disabled = true;

      const name = document.getElementById('biz-name').value.trim();
      const hours = document.getElementById('biz-hours').value.trim();
      const tone = document.getElementById('biz-tone').value;

      try {
        let res;
        if (catalogSource === 'xlsx') {
          if (!chosenFile && !api.isMock()) {
            showErr('biz-err', 'Iltimos, .xlsx katalog faylini tanlang yoki “Tayyor namunadan boshlash” ni tanlang.');
            btn.disabled = false;
            return;
          }
          const fd = new FormData();
          fd.set('name', name);
          fd.set('type', selectedBizType);
          fd.set('tone', tone);
          fd.set('hours', hours);
          if (chosenFile) {
            fd.set('file', chosenFile);
          } else {
            fd.set('file', new Blob(['mock'], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' }), 'katalog.xlsx');
          }
          res = await api.onboard(fd);
        } else {
          const seedDemo = Boolean(document.getElementById('biz-seed-demo')?.checked);
          res = await api.setupBusiness({
            name,
            type: selectedBizType,
            tone,
            hours,
            template: selectedTemplate,
            seed_demo: seedDemo,
          });
        }

        if (res && res.ok) {
          document.getElementById('w-done-title').textContent = `“${name}” tayyor!`;
          document.getElementById('w-done-desc').textContent =
            `${res.products_count ?? 4} ta mahsulot/xizmat yuklandi va barcha AI agentlar faollashtirildi. Dashboard ochilmoqda…`;
          showStep('done');
          setTimeout(() => {
            location.href = dashboardHref();
          }, 950);
        } else {
          showErr('biz-err', 'Biznesni ulashda xatolik yuz berdi.');
        }
      } catch (err) {
        showErr('biz-err', err.message || 'Biznesni ulashda xatolik yuz berdi.');
      } finally {
        btn.disabled = false;
      }
    });

    // Honor URL ?step=auth|business if present
    const params = new URLSearchParams(location.search);
    const step = params.get('step');
    if (step === 'auth') {
      switchAuthTab(params.get('tab') === 'register' ? 'register' : 'login');
      showStep('auth');
    } else if (step === 'business') {
      if (api.isMock() && !sessionStorage.getItem('klyra_unlocked')) {
        switchAuthTab('register');
        showStep('auth');
      } else {
        const me = await api.me().catch(() => null);
        if (me && me.user) {
          showUserPill(me.user);
          showStep('business');
        } else {
          switchAuthTab('register');
          showStep('auth');
        }
      }
    } else {
      showStep('start');
    }
  }

  init();
})();
