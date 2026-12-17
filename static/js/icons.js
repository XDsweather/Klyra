(function () {
  const AGENT_ICONS = {
    manager: 'crown',
    sales: 'message-circle',
    marketing: 'megaphone',
    vision: 'cctv',
    warehouse: 'package',
    archive: 'library',
    reporter: 'bar-chart-3',
    guard: 'shield',
  };

  function icon(name, size = 18, cls = '') {
    const safeName = String(name || 'bot').replace(/[^a-z0-9-]/gi, '');
    const href =
      location.protocol === 'file:' && document.getElementById(safeName)
        ? `#${safeName}`
        : `vendor/icons.svg#${safeName}`;
    const c = cls ? `ic ${cls}` : 'ic';
    return `<svg class="${c}" width="${size}" height="${size}" aria-hidden="true"><use href="${href}"/></svg>`;
  }

  function agentIconName(agentId) {
    const key = String(agentId || '').toLowerCase().trim();
    return AGENT_ICONS[key] || 'bot';
  }

  function agentBadge(agentId, size = 15, extraClass = '', explicitIcon = '') {
    const key = String(agentId || '').toLowerCase().trim();
    const safeKey = key in AGENT_ICONS ? key : 'default';
    const iconName = /^[a-z0-9-]+$/i.test(String(explicitIcon || '')) ? explicitIcon : agentIconName(key);
    const cls = extraClass ? `agent-dot agent-${safeKey} ${extraClass}` : `agent-dot agent-${safeKey}`;
    return `<span class="${cls}" aria-hidden="true">${icon(iconName, size)}</span>`;
  }

  window.icon = icon;
  window.KlyraIcons = {
    AGENT_ICONS,
    icon,
    agentIconName,
    agentBadge,
  };
})();
