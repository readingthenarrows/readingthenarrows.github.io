// Method page: traffic chart, horizon / measure toggles, step menu.
(function () {
  const $ = id => document.getElementById(id), data = $('mdata'), FR = data.dataset.lang === 'fr';
  const straits = JSON.parse(data.textContent).straits;
  const num = x => (x < 0 ? '−' : '') + Math.abs(x).toLocaleString(FR ? 'fr-FR' : 'en-GB', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const pct = x => (x > 0 ? '+' : '') + num(x) + (FR ? ' %' : '%');
  const day = d => new Date(d + 'T12:00:00Z').toLocaleDateString(FR ? 'fr-FR' : 'en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' }).replace('Sept', 'Sep');
  const short = d => day(d).replace(/\s\d{4}$/, '');
  const seg = (id, fn, start) => {
    const bs = [...$(id).querySelectorAll('button')];
    const pick = i => { bs.forEach((b, k) => b.setAttribute('aria-pressed', String(k === i))); fn(i); };
    bs.forEach((b, i) => b.onclick = () => pick(i));
    pick(start);
  };
  const only = (sel, key, i) => document.querySelectorAll(sel).forEach(e => e.hidden = +e.dataset[key] !== i);

  // 01: weekly traffic against the normal week
  const plot = $('mplot'), H = 220, L = 34, R = 8, T = 10, B = 24;
  let port = 0, count = 26, at = 0, W = 600, X, Y, over = false;
  const spark = v => {
    const lo = Math.min(...v), hi = Math.max(...v);
    return '<svg viewBox="0 0 90 32" aria-hidden="true"><polyline fill="none" stroke="currentColor" stroke-width="1.3" points="' +
      v.map((y, i) => (i * 90 / (v.length - 1)).toFixed(1) + ',' + (30 - (y - lo) * 28 / (hi - lo || 1)).toFixed(1)).join(' ') + '"/></svg>';
  };
  $('mports').innerHTML = straits.map(s => '<button type="button"><span>' + s.name + '</span><strong class="' + s.state + '">' + s.icon + ' ' + s.gap_txt + '</strong>' + spark(s.v.slice(-26)) + '</button>').join('');

  function draw() {
    const s = straits[port], n = s.v.length, from = n - count;
    W = Math.max(280, plot.clientWidth);
    const vals = s.v.slice(from).concat(s.n.slice(from));
    let lo = Math.min(...vals), hi = Math.max(...vals);
    const pad = (hi - lo) * .12 || 1; lo = Math.max(0, lo - pad); hi += pad;
    X = i => L + (W - L - R) * (i - from) / (count - 1);
    Y = v => T + (H - T - B) * (1 - (v - lo) / (hi - lo));
    const path = a => a.slice(from).map((v, i) => (i ? 'L' : 'M') + X(i + from).toFixed(1) + ' ' + Y(v).toFixed(1)).join('');
    const step = [0.5, 1, 2, 5, 10, 20, 50, 100].find(k => (hi - lo) / k <= 4) || 100;
    let g = '';
    for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) g += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + Y(v) + '" y2="' + Y(v) + '" stroke="var(--rule)"/><text x="' + (L - 6) + '" y="' + (Y(v) + 4) + '" text-anchor="end">' + String(+v.toFixed(1)).replace('.', FR ? ',' : '.') + '</text>';
    const ticks = W < 420 ? 3 : 5;
    for (let k = 0; k < ticks; k++) { const i = from + Math.round(k * (count - 1) / (ticks - 1)); g += '<text x="' + X(i) + '" y="' + (H - 6) + '" text-anchor="' + (k === 0 ? 'start' : k === ticks - 1 ? 'end' : 'middle') + '">' + short(s.d[i]) + '</text>'; }
    const back = s.n.slice(from).map((v, i) => [X(i + from), Y(v)]).reverse().map(p => 'L' + p[0].toFixed(1) + ' ' + p[1].toFixed(1)).join('');
    const area = path(s.v) + back + 'Z', edge = y => path(s.n) + 'L' + X(n - 1) + ' ' + y + 'L' + X(from) + ' ' + y + 'Z';
    plot.innerHTML = '<svg viewBox="0 0 ' + W + ' ' + H + '" aria-hidden="true">' + g +
      '<defs><clipPath id="cu"><path d="' + edge(H - B) + '"/></clipPath><clipPath id="co"><path d="' + edge(T) + '"/></clipPath></defs>' +
      '<path class="under" d="' + area + '" clip-path="url(#cu)"/><path class="over" d="' + area + '" clip-path="url(#co)"/>' +
      '<path d="' + path(s.n) + '" fill="none" stroke="var(--normal)" stroke-width="1.5" stroke-dasharray="5 4"/>' +
      '<path d="' + path(s.v) + '" fill="none" stroke="var(--ink)" stroke-width="2" stroke-linejoin="round"/><g id="mcur"></g></svg><div class="ptip" hidden></div>';
    point(at);
  }
  function point(j) {
    const s = straits[port], n = s.v.length;
    at = Math.max(n - count, Math.min(n - 1, j));
    const g = s.g[at], state = Math.abs(g) <= 2 * s.s ? 'normal' : g < 0 ? 'below' : 'above';
    $('mport-name').textContent = s.name;
    $('mday').textContent = (FR ? 'Semaine au ' : 'Week to ') + day(s.d[at]);
    $('mq-v').textContent = num(s.v[at]);
    $('mq-n').textContent = num(s.n[at]);
    $('mq-g').textContent = ({ normal: '● ', below: '▼ ', above: '▲ ' })[state] + pct(g);
    $('mq-g').className = state;
    $('mcur').innerHTML = '<line x1="' + X(at) + '" x2="' + X(at) + '" y1="' + T + '" y2="' + (H - B) + '" stroke="var(--sea-text)" stroke-dasharray="3 3"/><circle cx="' + X(at) + '" cy="' + Y(s.n[at]) + '" r="4" fill="var(--card)" stroke="var(--normal)" stroke-width="1.6"/><circle cx="' + X(at) + '" cy="' + Y(s.v[at]) + '" r="4" fill="var(--ink)"/>';
    const t = plot.querySelector('.ptip');
    t.innerHTML = '<b>' + day(s.d[at]) + '</b><span>' + num(s.v[at]) + (FR ? ' navires/j' : ' ships/day') + '</span><span>' + (FR ? 'Normale ' : 'Normal ') + num(s.n[at]) + '</span><span class="' + state + '">' + pct(g) + '</span>';
    const px = X(at) * plot.clientWidth / W;
    t.style.left = Math.max(0, Math.min(plot.clientWidth - 132, px > plot.clientWidth / 2 ? px - 144 : px + 12)) + 'px';
    t.hidden = !over;
    $('mprev').disabled = at === n - count; $('mnext').disabled = $('mlast').disabled = at === n - 1;
    plot.setAttribute('aria-valuemin', n - count); plot.setAttribute('aria-valuemax', n - 1); plot.setAttribute('aria-valuenow', at);
    plot.setAttribute('aria-valuetext', $('mday').textContent + ' · ' + num(s.v[at]));
  }
  const last = () => straits[port].v.length - 1;
  at = last();
  [...$('mports').children].forEach((b, i) => b.onclick = () => { port = i; at = last(); mark(); draw(); });
  const mark = () => [...$('mports').children].forEach((b, i) => b.setAttribute('aria-pressed', String(i === port)));
  mark();
  seg('mperiod', i => { count = [13, 26, 52][i]; at = last(); draw(); }, 1);
  plot.onpointermove = plot.onpointerdown = e => {
    over = true;
    const r = plot.getBoundingClientRect(), x = (e.clientX - r.left) * W / r.width;
    point(straits[port].v.length - count + Math.round((x - L) * (count - 1) / (W - L - R)));
  };
  plot.onpointerleave = e => { if (e.pointerType === 'mouse') { over = false; point(document.activeElement === plot ? at : last()); } };
  plot.onfocus = () => { over = true; point(at); };
  plot.onblur = () => { over = false; point(at); };
  plot.onkeydown = e => {
    const to = { ArrowLeft: at - 1, ArrowRight: at + 1, Home: 0, End: last() }[e.key];
    if (to !== undefined) { e.preventDefault(); point(to); }
  };
  $('mprev').onclick = () => point(at - 1); $('mnext').onclick = () => point(at + 1); $('mlast').onclick = () => point(last());
  new ResizeObserver(() => { if (Math.abs(plot.clientWidth - W) > 2) draw(); }).observe(plot);

  // 05: forecasts
  let row = 0, hz = 0;
  const choose = () => {
    const rows = [...document.querySelectorAll('.probs[data-h="' + hz + '"] button.pr')], b = rows[row] || rows[0];
    rows.forEach(x => x.setAttribute('aria-pressed', String(x === b)));
    $('mp-name').textContent = b.dataset.name; $('mp-dates').textContent = b.dataset.from + ' – ' + b.dataset.to;
    $('mp-band').textContent = b.dataset.band; $('mp-text').textContent = b.dataset.text; $('mp-st').textContent = b.dataset.st;
  };
  document.querySelectorAll('.probs').forEach(p => p.querySelectorAll('button.pr').forEach((b, i) => b.onclick = () => { row = i; choose(); }));
  seg('mhorizon', i => { hz = i; only('.probs', 'h', i); choose(); }, 0);
  // 06 and 07
  seg('mmetric', i => { only('.dumb', 'm', i); $('mm-title').textContent = document.querySelector('.dumb[data-m="' + i + '"]').dataset.title; }, 0);
  seg('mwhen', i => only('.loss', 'h', i), 1);

  // tooltips on bars and rows
  const tip = document.createElement('div'); tip.className = 'mtip'; tip.hidden = true; document.body.appendChild(tip);
  const hide = () => tip.hidden = true;
  document.querySelectorAll('[data-tip]').forEach(el => {
    const show = () => {
      const [head, ...rest] = el.dataset.tip.split('|');
      tip.replaceChildren(...[head, ...rest].map((t, i) => { const e = document.createElement(i ? 'span' : 'b'); e.textContent = t; return e; }));
      tip.hidden = false;
      const r = el.getBoundingClientRect(), w = tip.offsetWidth;
      tip.style.left = Math.max(8, Math.min(r.left + r.width / 2 - w / 2, innerWidth - w - 8)) + scrollX + 'px';
      tip.style.top = r.top + scrollY - tip.offsetHeight - 6 + 'px';
    };
    el.addEventListener('pointerenter', show); el.addEventListener('focus', show);
    el.addEventListener('pointerleave', hide); el.addEventListener('blur', hide);
  });

  // step menu
  const links = [...document.querySelectorAll('.msteps a')], nav = document.querySelector('.msteps');
  let current = -1;
  const track = () => {
    let i = Math.max(0, links.filter(a => { const t = $(a.hash.slice(1)); return t.offsetParent !== null && t.getBoundingClientRect().top < innerHeight * .4; }).length - 1);
    if (i === current) return;
    current = i;
    links.forEach((a, k) => k === i ? a.setAttribute('aria-current', 'location') : a.removeAttribute('aria-current'));
    const a = links[i];
    if (a && (a.offsetLeft < nav.scrollLeft || a.offsetLeft + a.offsetWidth > nav.scrollLeft + nav.clientWidth)) nav.scrollLeft = a.offsetLeft - 16;
  };
  addEventListener('scroll', track, { passive: true }); track();
})();
