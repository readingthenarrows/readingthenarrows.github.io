/* Narrows · day / night. Follows the device unless the reader picks one; the choice is kept on this device. */
(() => {
  const root = document.documentElement;
  const mq = window.matchMedia('(prefers-color-scheme: dark)');
  const isDark = () => root.dataset.theme ? root.dataset.theme === 'dark' : mq.matches;
  const sync = () => document.querySelectorAll('[data-theme-toggle]').forEach((b) => {
    b.setAttribute('aria-pressed', String(isDark()));
    b.setAttribute('aria-label', isDark() ? b.dataset.lday : b.dataset.lnight);
  });
  const tell = () => { sync(); window.dispatchEvent(new Event('narrows:theme')); };
  document.querySelectorAll('[data-theme-toggle]').forEach((b) => b.addEventListener('click', () => {
    root.dataset.theme = isDark() ? 'light' : 'dark';
    try { localStorage.setItem('narrows-theme', root.dataset.theme); } catch (e) { /* storage off: choice lasts for this page */ }
    tell();
  }));
  mq.addEventListener && mq.addEventListener('change', () => { if (!root.dataset.theme) tell(); });
  sync();
})();
