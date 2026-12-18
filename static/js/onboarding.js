(function () {
  const { formatUZS } = window.KlyraI18n;
  const { icon } = window.KlyraIcons;
  const { escapeHtml, showToast, refreshHeader } = window.KlyraShell;
  const api = window.KlyraAPI;

  let selectedFile = null;
  let currentBiz = null;

  function ensureSelectOption(selectEl, value) {
    if (!selectEl || !value) return;
    const exists = Array.from(selectEl.options).some((opt) => opt.value === value);
    if (!exists) {
      const opt = document.createElement('option');
      opt.value = value;
      opt.textContent = value;
      selectEl.appendChild(opt);
    }
    selectEl.value = value;
  }

  function fillProfileForm(biz) {
    if (!biz) return;
    currentBiz = biz;
    const nameEl = document.getElementById('ob-name');
    const typeEl = document.getElementById('ob-type');
    const toneEl = document.getElementById('ob-tone');
    const hoursEl = document.getElementById('ob-hours');
    if (nameEl) nameEl.value = biz.name || '';
    if (typeEl) ensureSelectOption(typeEl, biz.type || 'Kiyim do‘koni');
    if (toneEl) ensureSelectOption(toneEl, biz.tone || 'Do‘stona va tezkor');
    if (hoursEl) hoursEl.value = biz.hours || '09:00-20:00';
  }

  function renderCatalog(items) {
    const tbody = document.getElementById('cat-tbody');
    const countEl = document.getElementById('cat-count');
    const rows = Array.isArray(items) ? items : [];
    if (countEl) countEl.textContent = String(rows.length);
    if (!tbody) return;

    if (rows.length === 0) {
      tbody.innerHTML = `<tr><td colspan="5"><div class="empty-state">${icon('package', 22)}<span>Katalogda mahsulot yo‘q. Yuqoridagi “+ Mahsulot qo‘shish” tugmasini bosing.</span></div></td></tr>`;
      return;
    }

    tbody.innerHTML = rows.map((p) => {
      const thr = Number(p.low_stock_threshold ?? 3);
      const stock = Number(p.stock ?? 0);
      const isOut = stock <= 0;
      const isLow = !isOut && stock <= thr;
      const rowCls = isOut ? ' class="is-out-row"' : (isLow ? ' class="is-low-row"' : '');
      const statusBadge = isOut
        ? '<span class="badge badge-danger">Tugagan</span>'
        : isLow
          ? '<span class="badge badge-warn">Kam qoldiq</span>'
          : '<span class="badge badge-ok">Mavjud</span>';

      return `
        <tr${rowCls}>
          <td><strong>${escapeHtml(p.name)}</strong></td>
          <td>${escapeHtml(p.category)}</td>
          <td class="mono">${escapeHtml(formatUZS(p.price))}</td>
          <td>
            <div class="stock-stepper">
              <button type="button" class="stock-btn js-stock-step" data-id="${escapeHtml(p.id)}" data-delta="-1" aria-label="Kamaytirish"${stock <= 0 ? ' disabled' : ''}>−</button>
              <span class="stock-val mono">${escapeHtml(stock)}</span>
              <button type="button" class="stock-btn js-stock-step" data-id="${escapeHtml(p.id)}" data-delta="1" aria-label="Oshirish">+</button>
            </div>
          </td>
          <td>${statusBadge}</td>
        </tr>
      `;
    }).join('');

    tbody.querySelectorAll('.js-stock-step').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const id = btn.getAttribute('data-id');
        const delta = Number(btn.getAttribute('data-delta'));
        btn.disabled = true;
        try {
          const res = await api.adjustProductStock(id, delta);
          if (res && res.ok) {
            await loadCatalog();
          } else {
            showToast('Qoldiqni yangilab bo‘lmadi.', 'warn');
            btn.disabled = false;
          }
        } catch (err) {
          showToast(err.message, 'danger');
          btn.disabled = false;
        }
      });
    });
  }

  async function loadCatalog() {
    try {
      const items = await api.getProducts();
      renderCatalog(items);
    } catch (err) {
      showToast(err.message || 'Katalogni yuklab bo‘lmadi', 'danger');
    }
  }

  async function loadAll() {
    const [biz, items] = await Promise.all([
      api.getBusiness().catch(() => null),
      api.getProducts().catch(() => []),
    ]);
    fillProfileForm(biz);
    renderCatalog(items);
  }

  async function init() {
    await window.KlyraShell.boot('onboarding');
    window.KlyraChatWidget.renderWidget();

    // Template download button hides or warns in file:// mock mode
    const tplBtn = document.getElementById('download-template-btn');
    if (tplBtn && api.isMock()) {
      tplBtn.addEventListener('click', (e) => {
        e.preventDefault();
        showToast('Namuna .xlsx faqat jonli server rejimida yuklab olinadi.', 'warn');
      });
    }

    // Add product collapsible form
    const toggleBtn = document.getElementById('toggle-add-product');
    const addForm = document.getElementById('add-product-form');
    const cancelBtn = document.getElementById('cancel-add-product');
    const npErr = document.getElementById('np-err');

    toggleBtn.addEventListener('click', () => {
      addForm.hidden = !addForm.hidden;
      npErr.hidden = true;
      if (!addForm.hidden) {
        document.getElementById('np-name').focus();
      }
    });
    cancelBtn.addEventListener('click', () => {
      addForm.hidden = true;
      addForm.reset();
      npErr.hidden = true;
    });

    addForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      npErr.hidden = true;
      const saveBtn = document.getElementById('save-new-product');
      saveBtn.disabled = true;
      try {
        const payload = {
          name: document.getElementById('np-name').value.trim(),
          category: document.getElementById('np-category').value.trim(),
          price: Number(document.getElementById('np-price').value),
          stock: Number(document.getElementById('np-stock').value),
          description: document.getElementById('np-desc').value.trim(),
        };
        const res = await api.addProduct(payload);
        if (res && res.ok) {
          showToast(`“${payload.name}” katalogga qo‘shildi`, 'ok');
          addForm.reset();
          addForm.hidden = true;
          await loadCatalog();
          window.KlyraChatWidget.refreshChips();
        } else {
          throw new Error('Mahsulot qo‘shib bo‘lmadi.');
        }
      } catch (err) {
        npErr.textContent = err.message;
        npErr.hidden = false;
      } finally {
        saveBtn.disabled = false;
      }
    });

    // Excel dropzone + update
    const dropzone = document.getElementById('xlsx-dropzone');
    const fileInput = document.getElementById('xlsx-file-input');
    const badgeEl = document.getElementById('xlsx-file-badge');
    const excelForm = document.getElementById('excel-upload-form');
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

    excelForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      errEl.hidden = true;
      if (!selectedFile && !api.isMock()) {
        errEl.textContent = 'Iltimos, avval .xlsx katalog faylini tanlang.';
        errEl.hidden = false;
        return;
      }
      const btn = document.getElementById('ob-submit-btn');
      btn.disabled = true;
      const fd = new FormData();
      fd.set('name', document.getElementById('ob-name').value.trim() || (currentBiz && currentBiz.name) || 'Klyra Biznes');
      fd.set('type', document.getElementById('ob-type').value);
      fd.set('tone', document.getElementById('ob-tone').value);
      fd.set('hours', document.getElementById('ob-hours').value.trim() || '09:00-20:00');
      if (selectedFile) {
        fd.set('file', selectedFile);
      } else {
        fd.set('file', new Blob(['mock'], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' }), 'katalog.xlsx');
      }
      try {
        const res = await api.onboard(fd);
        if (res && res.ok) {
          showToast(`Katalog yangilandi: ${res.products_count ?? 0} ta mahsulot`, 'ok');
          setFile(null);
          fileInput.value = '';
          await refreshHeader();
          await loadAll();
          window.KlyraChatWidget.refreshChips();
        } else {
          throw new Error('Katalogni yangilab bo‘lmadi');
        }
      } catch (err) {
        errEl.textContent = err.message;
        errEl.hidden = false;
      } finally {
        btn.disabled = false;
      }
    });

    // Business profile save
    const profileForm = document.getElementById('profile-form');
    const profErr = document.getElementById('prof-err');
    profileForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      profErr.hidden = true;
      const saveBtn = document.getElementById('prof-save-btn');
      saveBtn.disabled = true;
      try {
        const payload = {
          name: document.getElementById('ob-name').value.trim(),
          type: document.getElementById('ob-type').value,
          tone: document.getElementById('ob-tone').value,
          hours: document.getElementById('ob-hours').value.trim(),
        };
        const res = await api.updateBusinessProfile(payload);
        if (res && res.ok) {
          fillProfileForm(res.business || payload);
          await refreshHeader();
          showToast('Biznes profili saqlandi', 'ok');
        } else {
          throw new Error('Profilni saqlab bo‘lmadi.');
        }
      } catch (err) {
        profErr.textContent = err.message;
        profErr.hidden = false;
      } finally {
        saveBtn.disabled = false;
      }
    });

    await loadAll();
  }

  init();
})();
