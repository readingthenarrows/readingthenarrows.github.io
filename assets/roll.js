/* Figures roll once, like a terminal, when they come on screen. The HTML already holds the real value:
   without script or with reduced motion the figures simply stand. */
(() => {
  const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function build(el) {
    const text = el.textContent.trim();
    if (!/\d/.test(text)) return;
    el.setAttribute('aria-label', text);
    el.setAttribute('role', 'img');
    const frag = document.createDocumentFragment(), strips = [];
    for (const ch of text) {
      const s = document.createElement('span');
      s.setAttribute('aria-hidden', 'true');
      if (/\d/.test(ch)) {
        s.className = 'mo-cr__col';
        const strip = document.createElement('span'), turns = Math.min(3, 1 + strips.length);
        strip.className = 'mo-cr__strip';
        for (let d = 0; d <= turns * 10; d++) { const c = document.createElement('span'); c.textContent = String((+ch + d) % 10); strip.append(c); }
        s.append(strip); strips.push([strip, turns]);
      } else { s.className = 'mo-cr__ch'; s.textContent = ch; }
      frag.append(s);
    }
    el.textContent = ''; el.classList.add('mo-cr'); el.append(frag);
    strips.forEach(([strip, turns], i) => {
      const a = strip.animate([{ transform: 'translateY(0)' }, { transform: `translateY(${-turns * 10}em)` }], { duration: 1100 + i * 140, easing: 'cubic-bezier(.2,.8,.2,1)', fill: 'forwards' });
      a.finished.then(() => a.cancel(), () => {});
      setTimeout(() => a.cancel(), 2600);   // a hidden tab pauses animations: never leave a wrong digit on screen
    });
  }
  const io = !still && 'IntersectionObserver' in window && 'animate' in Element.prototype
    ? new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { io.unobserve(e.target); build(e.target); } }), { threshold: 0.6 }) : null;
  window.nroll = (root) => { if (io) (root || document).querySelectorAll('[data-roll]:not(.mo-cr)').forEach((el) => io.observe(el)); };
  window.nroll(document);
})();
