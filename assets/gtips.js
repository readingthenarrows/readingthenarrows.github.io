/* Technical words: the first time each appears in the page text, it gets a dotted underline and a small card
   (name, one sentence, today's figure, link to its Lexique note). Hover on desktop, tap on phone. */
(function () {
  const el = document.getElementById('gtips');
  if (!el || document.body.dataset.page === 'glossary') return;
  let T; try { T = JSON.parse(el.textContent); } catch (e) { return; }
  const up = el.dataset.up || '', more = el.dataset.more || '→';
  const root = document.getElementById('main'); if (!root) return;
  const skip = 'A,BUTTON,B,.narrows-intro,.chev,.kpi4,.scard,.bg,.wk,.fr1,.fr2,.fr3,H1,H2,H3,SVG,SCRIPT,STYLE,TEXTAREA,INPUT,LABEL,.gl,.tag,.label,.ticker,.maptop,.mapbox,.buypanel,.frh,.pb,dialog,table,.nogl,summary';
  const esc = (s) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const tip = document.createElement('div'); tip.className = 'gtip'; tip.hidden = true; document.body.appendChild(tip);
  let cur = null;
  const show = (a) => {
    const g = T[+a.dataset.g]; cur = a;
    tip.innerHTML = `<b>${esc(g.n)}</b><span>${esc(g.s)}</span>` + (g.v ? `<span class="gv"><b>${esc(g.v)}</b>${g.c ? ' <i>' + esc(g.c) + '</i>' : ''}</span>` : '')
      + `<a href="${up}${g.u}">${esc(more)} →</a>`;
    tip.hidden = false;
    const r = a.getBoundingClientRect(), w = Math.min(320, innerWidth - 24);
    tip.style.width = w + 'px';
    tip.style.left = Math.max(12, Math.min(r.left + scrollX, scrollX + innerWidth - w - 12)) + 'px';
    tip.style.top = (r.bottom + scrollY + 8) + 'px';
  };
  const hide = () => { tip.hidden = true; cur = null; };
  T.forEach((g, i) => {
    const re = new RegExp('(^|[^\\p{L}])(' + g.t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')(?![\\p{L}])', 'iu');
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, { acceptNode: (n) => (n.parentElement && n.parentElement.closest(skip)) ? NodeFilter.FILTER_REJECT : (re.test(n.data) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP) });
    const n = w.nextNode(); if (!n) return;
    const m = n.data.match(re), at = m.index + m[1].length;
    const after = n.splitText(at); after.splitText(m[2].length);
    const s = document.createElement('span'); s.className = 'gl'; s.tabIndex = 0; s.dataset.g = i; s.textContent = after.data;
    after.replaceWith(s);
  });
  root.addEventListener('mouseover', (e) => { const a = e.target.closest('.gl'); if (a && matchMedia('(hover:hover)').matches) show(a); });
  root.addEventListener('click', (e) => { const a = e.target.closest('.gl'); if (a) { e.preventDefault(); cur === a ? hide() : show(a); } });
  root.addEventListener('focusin', (e) => { const a = e.target.closest('.gl'); if (a) show(a); });
  document.addEventListener('mouseover', (e) => { if (cur && !e.target.closest('.gl') && !e.target.closest('.gtip') && matchMedia('(hover:hover)').matches) hide(); });
  document.addEventListener('click', (e) => { if (cur && !e.target.closest('.gl') && !e.target.closest('.gtip')) hide(); });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') hide(); });
})();
