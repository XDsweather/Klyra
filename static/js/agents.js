(function () {
  const { t, getAgentMeta, formatTime } = window.KlyraI18n;
  const { agentBadge } = window.KlyraIcons;
  const { escapeHtml } = window.KlyraShell;
  const api = window.KlyraAPI;

  const AGENT_SPECS = {
    manager: {
      role: 'Markaziy Orkestrator',
      desc: "Barcha so'rovlarni qabul qiladi, sub-agentga yo'naltiradi, natijani 2 bosqichda (kod + LLM kritik) tekshiradi va xavfli amallarni rahbar tasdig'iga yuboradi.",
      tools: ['route_task', 'verify_db', 'request_approval', 'chain_followup'],
    },
    sales: {
      role: 'Sotuvchi Agent',
      desc: "Mahsulot/menyu savollariga javob beradi, o'lcham va qoldiqni tekshiradi, buyurtma yig'adi. Chegirma yoki narx o'zgartirish huquqi yo'q.",
      tools: ['search_products', 'check_stock', 'create_order', 'customer_crm'],
    },
    marketing: {
      role: 'Marketing Agent',
      desc: "UZ+RU reklama postlari tayyorlaydi, xarid qilmagan mijozlarga eslatma taklif qiladi. Har bir nashr rahbar tasdig'idan o'tadi.",
      tools: ['draft_post', 'suggest_followup'],
    },
    vision: {
      role: 'Kamera / Vision Agent',
      desc: "YOLOv8n orqali kaska, jilet, taqiqlangan zona va tungi harakatni kuzatadi. Yuzlarni avtomatik xiralashtiradi.",
      tools: ['detect_ppe', 'blur_faces', 'emit_alert'],
    },
    warehouse: {
      role: 'Ombor Agent',
      desc: "Kirim-chiqim va minimal zaxira chegarasini nazorat qiladi. Kam qoldiqda qayta buyurtma ogohlantirishi yuboradi.",
      tools: ['get_stock', 'update_stock', 'low_stock_alert'],
    },
    archive: {
      role: 'Hujjat Arxivi (RAG)',
      desc: "PDF/DOCX hujjatlardan rolga qarab qidiradi. Foydalanuvchi roli kod darajasida tekshiriladi va sahifa iqtibosi qaytariladi.",
      tools: ['search_chunks_by_role', 'cite_source', 'draft_docx'],
    },
    reporter: {
      role: 'Hisobotchi Agent',
      desc: "Kunlik/haftalik buyurtmalar, tushum, tekshiruv foizi, bloklangan hujumlar va tejalgan soatlarni jamlaydi.",
      tools: ['aggregate_kpis', 'send_owner_report'],
    },
    guard: {
      role: "Xavfsizlik Qo'riqchisi",
      desc: "Har bir mijoz xabarini marshrutlashdan oldin tekshiradi (safe / suspicious / attack) va prompt-injection hujumlarini bloklaydi.",
      tools: ['classify_prompt', 'rate_limit', 'log_injection'],
    },
  };

  let feedRows = [];
  let selectedName = 'manager';

  function renderNode(node) {
    if (!node || String(node.name).toLowerCase() === 'vision') return '';
    const meta = getAgentMeta(node.name);
    const isSelected = node.name === selectedName ? ' is-selected' : '';
    const children = (Array.isArray(node.children) ? node.children : []).filter(
      (ch) => ch && String(ch.name).toLowerCase() !== 'vision'
    );

    const childrenHtml = children.length > 0
      ? `<div class="org-children">
           ${children.map((ch) => `<div class="org-branch">${renderNode(ch)}</div>`).join('')}
         </div>`
      : '';

    return `
      <div class="org-node-wrap">
        <button type="button" class="org-node-btn${isSelected}" data-agent="${escapeHtml(node.name)}">
          ${agentBadge(node.name, 15, '', node.icon)}
          <span>${escapeHtml(meta.label)}</span>
        </button>
        ${childrenHtml}
      </div>
    `;
  }

  function renderInspector(agentName) {
    selectedName = agentName;
    const wrap = document.getElementById('agent-inspector');
    const meta = getAgentMeta(agentName);
    const spec = AGENT_SPECS[String(agentName).toLowerCase()] || {
      role: "Bo'lim agenti",
      desc: "Korxona iyerarxiyasidagi ixtisoslashgan agent.",
      tools: ['execute_task'],
    };

    const recent = feedRows
      .filter((r) => r.from_agent === agentName || r.to_agent === agentName)
      .filter((r) => r.from_agent !== 'vision' && r.to_agent !== 'vision')
      .slice(-5)
      .reverse();

    const recentHtml = recent.length > 0
      ? recent.map((r) => `
          <div style="padding:10px 12px;border-radius:8px;background:var(--bg-inset);margin-top:8px;">
            <div class="mono" style="font-size:0.76rem;color:var(--text-muted);">${escapeHtml(formatTime(r.ts))} · ${escapeHtml(t(`status_${r.status}`))}</div>
            <div style="font-size:var(--text-sm);color:var(--text-secondary);margin-top:4px;">${escapeHtml(r.text)}</div>
          </div>
        `).join('')
      : `<div class="empty-state">So'nggi vazifalar topilmadi.</div>`;

    wrap.innerHTML = `
      <div style="display:flex;align-items:center;gap:12px;margin-bottom:14px;">
        ${agentBadge(agentName, 18)}
        <div>
          <h4 style="margin:0;font-size:1.15rem;font-weight:800;">${escapeHtml(meta.label)}</h4>
          <div style="color:var(--text-secondary);font-size:var(--text-sm);font-weight:700;">${escapeHtml(spec.role)}</div>
        </div>
      </div>
      <p style="margin:0 0 14px;color:var(--text-secondary);line-height:1.55;">${escapeHtml(spec.desc)}</p>
      <div style="font-size:var(--text-sm);font-weight:700;color:var(--text-muted);margin-bottom:8px;">Ruxsat etilgan vositalar (whitelist):</div>
      <div style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:18px;">
        ${spec.tools.map((tool) => `<span class="badge mono">${escapeHtml(tool)}</span>`).join('')}
      </div>
      <div style="font-size:var(--text-sm);font-weight:700;color:var(--text-muted);">So'nggi faollik:</div>
      ${recentHtml}
    `;

    document.querySelectorAll('.org-node-btn').forEach((btn) => {
      btn.classList.toggle('is-selected', btn.getAttribute('data-agent') === agentName);
    });
  }

  async function init() {
    await window.KlyraShell.boot('agents');
    window.KlyraChatWidget.renderWidget();

    const treeEl = document.getElementById('org-tree');
    try {
      const [tree, feed] = await Promise.all([
        api.getAgentsTree(),
        api.getFeed(0).catch(() => []),
      ]);
      feedRows = Array.isArray(feed) ? feed : [];
      treeEl.innerHTML = renderNode(tree);

      treeEl.querySelectorAll('.org-node-btn').forEach((btn) => {
        btn.addEventListener('click', () => {
          renderInspector(btn.getAttribute('data-agent'));
        });
      });

      renderInspector((tree && tree.name) || 'manager');
    } catch (err) {
      treeEl.innerHTML = `<div class="empty-state">${escapeHtml(err.message)}</div>`;
    }
  }

  init();
})();
