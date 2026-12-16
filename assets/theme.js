/* Narrows · day / night. Always opens in day mode, whatever the device setting; night only if the reader picks it, kept on this device. */
(() => {
  const root = document.documentElement;
  const isDark = () => root.dataset.theme === 'dark';
  const sync = () => {
    document.querySelectorAll('[data-theme-toggle]').forEach((b) => {
      b.setAttribute('aria-pressed', String(isDark()));
      b.setAttribute('aria-label', isDark() ? b.dataset.lday : b.dataset.lnight);
    });
    const bar = document.querySelector('meta[name="theme-color"]');
    if (bar) bar.content = isDark() ? '#0F1A2C' : '#F1ECE3';
  };
  document.querySelectorAll('[data-theme-toggle]').forEach((b) => b.addEventListener('click', () => {
    root.dataset.theme = isDark() ? 'light' : 'dark';
    try { localStorage.setItem('narrows-theme', root.dataset.theme); } catch (e) { /* storage off: choice lasts for this page */ }
    sync(); window.dispatchEvent(new Event('narrows:theme'));
  }));
  sync();
})();
