
(() => {
  const DATA = JSON.parse(document.getElementById('data-json').textContent);
  const draws = new Map();
  const listeners = [];
  const run = (name) => {
    const d = draws.get(name); if (!d) return;
    document.querySelectorAll('[data-draw="' + name + '"]').forEach((el) => {
      try {
        if (typeof d.fn === 'function') d.fn(el);
        else { if (!d.made.has(el)) { el.replaceChildren(); d.made.set(el, d.fn.mount(el)); } d.fn.update(el, d.made.get(el)); }
      } catch (e) { console.error(name, e); }
    });
  };
  window.dash = {
    colors: ['#16233A', '#1E4FD8', '#E08A00', '#7B1FA2'],
    calc() {}, loader() {},
    data: (id) => (DATA[id] ? { status: 'ok', data: DATA[id] } : { status: 'missing', data: [] }),
    draw: (name, fn) => { if (fn) draws.set(name, { fn, made: new Map() }); else run(name); },
    onData: (fn) => listeners.push(fn),
    params: () => ({}), setParams() {}, resetParams() {}, setLink() {}, refresh() {},
  };
  window.__narrowsStart = () => {
    listeners.forEach((f) => f());
    draws.forEach((_, n) => run(n));
    let w = window.innerWidth, t = 0;
    window.addEventListener('resize', () => {
      if (Math.abs(window.innerWidth - w) < 2) return;
      w = window.innerWidth; clearTimeout(t);
      t = setTimeout(() => { listeners.forEach((f) => f()); draws.forEach((_, n) => run(n)); }, 120);
    });
  };
})();
