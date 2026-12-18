(function () {
  const { t } = window.KlyraI18n;
  const { icon } = window.KlyraIcons;
  const { escapeHtml, showToast } = window.KlyraShell;
  const api = window.KlyraAPI;

  let chosenDoc = null;

  async function init() {
    await window.KlyraShell.boot('archive');
    window.KlyraChatWidget.renderWidget();

    const dropzone = document.getElementById('arch-dropzone');
    const fileInput = document.getElementById('arch-file-input');
    const fileBadge = document.getElementById('arch-file-badge');
    const uploadForm = document.getElementById('archive-upload-form');
    const uploadStatus = document.getElementById('arch-upload-status');
    const uploadBtn = document.getElementById('arch-upload-btn');

    function setDoc(file) {
      chosenDoc = file;
      if (file) {
        fileBadge.innerHTML = `${icon('file-text', 14)}<span>${escapeHtml(file.name)}</span>`;
        fileBadge.hidden = false;
      } else {
        fileBadge.innerHTML = '';
        fileBadge.hidden = true;
      }
    }

    fileInput.addEventListener('change', () => {
      setDoc(fileInput.files && fileInput.files[0] ? fileInput.files[0] : null);
    });
    dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('is-dragover'); });
    dropzone.addEventListener('dragleave', () => dropzone.classList.remove('is-dragover'));
    dropzone.addEventListener('drop', (e) => {
      e.preventDefault();
      dropzone.classList.remove('is-dragover');
      if (e.dataTransfer && e.dataTransfer.files[0]) setDoc(e.dataTransfer.files[0]);
    });

    uploadForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const roles = Array.from(uploadForm.querySelectorAll('input[name="roles"]:checked')).map((c) => c.value);
      if (roles.length === 0) {
        showToast('Kamida bitta rol tanlang.', 'warn');
        return;
      }
      if (!chosenDoc && !api.isMock()) {
        showToast('Iltimos, XLSX, CSV, DOCX yoki PDF fayl tanlang.', 'warn');
        return;
      }
      const fd = new FormData();
      if (chosenDoc) {
        fd.set('file', chosenDoc);
      } else {
        fd.set('file', new Blob(['mock'], { type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' }), 'yangi_buyruq.docx');
      }
      fd.set('access_roles', roles.join(','));

      uploadBtn.disabled = true;
      try {
        const res = await api.archiveUpload(fd);
        if (res && res.ok) {
          uploadStatus.innerHTML = `${icon('check-circle', 14)}<span>Yuklandi: ${escapeHtml(res.chunks ?? 0)} ta bo'lak indekslashtirildi.</span>`;
          uploadStatus.hidden = false;
          showToast('Hujjat arxivga qoshildi', 'ok');
          setDoc(null);
        }
      } catch (err) {
        showToast(err.message, 'danger');
      } finally {
        uploadBtn.disabled = false;
      }
    });

    const askForm = document.getElementById('archive-ask-form');
    const qInput = document.getElementById('ask-question');
    const roleSelect = document.getElementById('ask-role');
    const askBtn = document.getElementById('arch-ask-btn');
    const ansBox = document.getElementById('archive-answer-box');
    const ansText = document.getElementById('archive-answer-text');
    const srcWrap = document.getElementById('archive-sources');

    document.querySelectorAll('.js-sample-q').forEach((btn) => {
      btn.addEventListener('click', () => {
        qInput.value = btn.getAttribute('data-q') || '';
        qInput.focus();
      });
    });

    askForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const question = qInput.value.trim();
      const role = roleSelect.value;
      if (!question) return;

      askBtn.disabled = true;
      try {
        const res = await api.archiveAsk(question, role);
        ansBox.hidden = false;
        ansText.textContent = res.answer || 'Hujjatda topilmadi';
        const sources = Array.isArray(res.sources) ? res.sources : [];
        if (sources.length > 0) {
          srcWrap.innerHTML = `<span style="font-size:var(--text-sm);color:var(--text-muted);align-self:center;">${escapeHtml(t('archive_sources_label'))}</span>` +
            sources.map((s) => `<span class="source-chip">${icon('file-text', 13)}<span>${escapeHtml(s.title)} · ${escapeHtml(s.page)}-bet</span></span>`).join('');
        } else {
          srcWrap.innerHTML = `<span class="badge badge-warn">Manba topilmadi (yoki rolga ruxsat yo'q)</span>`;
        }
      } catch (err) {
        showToast(err.message, 'danger');
      } finally {
        askBtn.disabled = false;
      }
    });
  }

  init();
})();
