(function () {
  const { showToast } = window.KlyraShell;

  async function init() {
    await window.KlyraShell.boot('tariffs');
    window.KlyraChatWidget.renderWidget();

    document.querySelectorAll('.js-choose-tariff').forEach((btn) => {
      btn.addEventListener('click', () => {
        const tier = btn.getAttribute('data-tier');
        showToast(`${tier} tarifi bo'yicha so'rov belgilandi (demo).`, 'ok');
      });
    });
  }

  init();
})();
