(function () {
  const { t, getAgentMeta } = window.KlyraI18n;
  const { icon, agentBadge } = window.KlyraIcons;
  const { escapeHtml, showToast, refreshHeader } = window.KlyraShell;
  const api = window.KlyraAPI;

  let selectedFile = null;

  async function submitOnboarding(formData) {
    const submitBtn = document.getElementById('ob-submit-btn');
    const errEl = document.getElementById('ob-err');
    errEl.hidden = true;
    submitBtn.disabled = true;
    try {
      const res = await api.onboard(formData);
      if (res && res.ok) {
        await refreshHeader();
        showSuccess(res, String(formData.get('name') || ''));
        showToast(t('onboard_ready'), 'ok');
      } else {
        throw new Error('Onboarding amalga oshmadi');
      }
    } catch (err) {
      errEl.textContent = err.message;
      errEl.hidden = false;
    } finally {
      submitBtn.disabled = false;
    }
  }

  function showSuccess(res, bizName) {
    document.getElementById('onboard-form-wrap').hidden = true;
    const sec = document.getElementById('onboard-success');
    sec.hidden = false;
    document.getElementById('ob-success-summary').textContent =
      `"${bizName}" uchun ${res.products_count ?? 0} ta mahsulot/taom bazaga yuklandi va barcha agentlar faollashtirildi.`;

    const listEl = document.getElementById('ob-agents-list');
    const agents = Array.isArray(res.agents) ? res.agents : [];
    listEl.innerHTML = agents.map((ag) => {
      const meta = getAgentMeta(ag);
      return `<div class="agent-pill">${agentBadge(ag, 14)}<span>${escapeHtml(meta.label)}</span></div>`;
    }).join('');

    const goDash = document.getElementById('ob-go-dash');
    goDash.href = `./index.html${api.getModeQuery()}`;
  }

  async function init() {
    await window.KlyraShell.boot('onboarding');
    if(window.workspace?.registered){
      const {wizard}=await import('./wizard.js');
      return wizard();
    }
    window.KlyraChatWidget.renderWidget();

    const dropzone = document.getElementById('xlsx-dropzone');
    const fileInput = document.getElementById('xlsx-file-input');
    const badgeEl = document.getElementById('xlsx-file-badge');
    const form = document.getElementById('onboard-form');
    const errEl = document.getElementById('ob-err');

    function setFile(file) {
      selectedFile = file;
      if (file) {
        badgeEl.innerHTML = `${icon('paperclip', 14)}<span>${escapeHtml(file.name)} (${Math.max(1, Math.round(file.size / 1024))} KB)</span>`;
        badgeEl.hidden = false;
      } else {
        badgeEl.innerHTML = '';
        badgeEl.hidden = true;
      }
    }

    fileInput.addEventListener('change', () => {
      setFile(fileInput.files && fileInput.files[0] ? fileInput.files[0] : null);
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
      if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0]) {
        setFile(e.dataTransfer.files[0]);
      }
    });

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      if (!selectedFile && !api.isMock()) {
        errEl.textContent = 'Iltimos, avval .xlsx katalog faylini tanlang.';
        errEl.hidden = false;
        return;
      }
      const fd = new FormData(form);
      if (selectedFile) {
        fd.set('file', selectedFile);
      } else {
        fd.set('file', new Blob(['mock'], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' }), 'store_clothes.xlsx');
      }
      await submitOnboarding(fd);
    });

    const demoCafeBtn = document.getElementById('demo-cafe-btn');
    if (demoCafeBtn && api.isMock()) {
      demoCafeBtn.hidden = false;
      demoCafeBtn.addEventListener('click', async () => {
        document.getElementById('ob-name').value = 'Navoiy Oshxonasi';
        document.getElementById('ob-type').value = 'Kafe / Restoran';
        document.getElementById('ob-hours').value = '08:00–23:00';
        const fd = new FormData(form);
        fd.set('file', new Blob(['mock-cafe'], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' }), 'cafe_menu.xlsx');
        await submitOnboarding(fd);
      });
    }

    document.getElementById('ob-reset-btn').addEventListener('click', () => {
      document.getElementById('onboard-success').hidden = true;
      document.getElementById('onboard-form-wrap').hidden = false;
      setFile(null);
      form.reset();
    });
  }

  init();
})();
