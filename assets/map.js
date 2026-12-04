/* Narrows · interactive map of the six chokepoints (charte VF).
   Base map: Natural Earth 1:50m (public domain), hosted with the site (assets/geo/basemap.json).
   - drag to pan, Ctrl/⌘ + wheel or pinch to zoom, + / − / reset buttons, corridor views
   - click (or Enter on) a chokepoint: detail panel with 26-week history against the normal
   - chokepoint = diamond in its status colour; value label only when it signals
   No library: Mercator projection, smoothing and drawing are written here. */
{
  const box = document.getElementById('map');
  const dataEl = document.getElementById('map-data');
  const panel = document.getElementById('map-detail');
  if (box && dataEl) {
    const D = JSON.parse(dataEl.textContent);
    const C = { ink: '#16233A', sea: '#BFCEDC', seaLine: '#CCD8E3', land: '#F7F4EE', coast: '#8C8576', border: '#D9D1C3',
                below: '#C62828', normal: '#737D8C', above: '#16233A', card: '#FAF8F4', rule: '#DCD5C8', sec: '#3D5270' };
    const R = Math.PI / 180;
    const mx = (lon) => lon * R;
    const my = (lat) => Math.log(Math.tan(Math.PI / 4 + Math.max(-80, Math.min(80, lat)) * R / 2));
    const esc = (t) => String(t).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
    const f = (n) => n.toFixed(1);

    // sea lanes (lon, lat), drawn as smooth curves
    const TRUNK = [[122.2, 30.4], [121.4, 25.6], [117.9, 21.4], [113.4, 15], [109.6, 9.5], [105.6, 4.4], [103.5, 1.25], [100.9, 2.6], [97.8, 5.4], [94.5, 6.2], [88, 5.9], [81.2, 5.4]];
    const SUEZ = [[81.2, 5.4], [72, 8.4], [62, 12.4], [52, 12.6], [46.5, 11.9], [43.45, 12.6], [41.6, 15.4], [38.9, 19.8], [36.4, 24.2], [34.2, 27.6], [32.55, 29.95], [32.35, 31.3], [28, 33.2], [21, 34.6], [15, 36.3], [11.4, 37.4], [6, 37.6], [0, 36.6], [-5.6, 35.95], [-9.4, 36.9], [-9.9, 40], [-9.6, 43.4], [-6.2, 47.6], [-2.2, 49.7], [1.8, 51.1], [4.0, 51.95]];
    const GENOA = [[11.4, 37.4], [11.6, 39.6], [10.4, 42.2], [8.95, 44.3]];
    const CAPE = [[81.2, 5.4], [74, -2], [64, -13], [52, -24], [41, -32.5], [30, -35.6], [20, -35.3], [16.5, -33.4], [12.6, -27], [8.3, -16], [3.6, -5.5], [-2.6, 2.6], [-12, 5.4], [-18.2, 11.8], [-18.8, 20], [-16.2, 27], [-12.6, 33], [-9.4, 36.9]];
    const GULF = [[64, 13.5], [59.7, 20.8], [57.8, 24.4], [56.45, 26.45], [54.6, 26.3], [52.4, 27]];

    const S = Object.fromEntries(D.straits.map((s) => [s.key, s]));
    const widthFor = (k) => { const s = S[k]; return s ? 1.3 + 3.9 * Math.sqrt(Math.min(s.n, 230) / 230) : 1.6; };
    const dashedFor = (k) => S[k] && S[k].state === 'below';

    let base = null, W = 0, H = 0, k0 = 1, z = 1, cx = 0, cy = 0, sel = null, ready = false;
    const B = (lon, lat) => [mx(lon) * k0, -my(lat) * k0];
    const P = (lon, lat) => { const b = B(lon, lat); return [(b[0] - cx) * z + W / 2, (b[1] - cy) * z + H / 2]; };
    const ALL = D.views.all;
    const ext = () => [mx(ALL[0]) * k0, -my(ALL[3]) * k0, mx(ALL[2]) * k0, -my(ALL[1]) * k0];

    function clampView() {
      const [x0, y0, x1, y1] = ext(), hw = W / 2 / z, hh = H / 2 / z;
      cx = x1 - x0 < 2 * hw ? (x0 + x1) / 2 : Math.max(x0 + hw, Math.min(x1 - hw, cx));
      cy = y1 - y0 < 2 * hh ? (y0 + y1) / 2 : Math.max(y0 + hh, Math.min(y1 - hh, cy));
    }
    function minZ() { const [x0, y0, x1, y1] = ext(); return Math.max(W / (x1 - x0), H / (y1 - y0)); }
    function fit(v) {
      const x0 = mx(v[0]) * k0, x1 = mx(v[2]) * k0, y0 = -my(v[3]) * k0, y1 = -my(v[1]) * k0;
      z = Math.max(minZ(), Math.min(12, Math.min(W / (x1 - x0), H / (y1 - y0))));
      cx = (x0 + x1) / 2; cy = (y0 + y1) / 2; clampView();
    }
    function size() {
      const keep = ready ? [cx / k0, cy / k0, z] : null;
      W = Math.max(300, box.clientWidth);
      k0 = W / ((ALL[2] - ALL[0]) * R);
      H = Math.round((my(ALL[3]) - my(ALL[1])) * k0);
      if (keep) { cx = keep[0] * k0; cy = keep[1] * k0; z = Math.max(minZ(), keep[2]); clampView(); } else { fit(ALL); ready = true; }
    }

    const curve = (ll) => {
      const p = ll.map((q) => P(q[0], q[1]));
      let d = 'M' + f(p[0][0]) + ',' + f(p[0][1]);
      for (let i = 0; i < p.length - 1; i++) {
        const p0 = p[i - 1] || p[i], p1 = p[i], p2 = p[i + 1], p3 = p[i + 2] || p2;
        d += 'C' + f(p1[0] + (p2[0] - p0[0]) / 6) + ',' + f(p1[1] + (p2[1] - p0[1]) / 6) + ' ' + f(p2[0] - (p3[0] - p1[0]) / 6) + ',' + f(p2[1] - (p3[1] - p1[1]) / 6) + ' ' + f(p2[0]) + ',' + f(p2[1]);
      }
      return d;
    };
    const rings = (rs, close) => rs.map((r) => r.map((q, i) => { const p = P(q[0], q[1]); return (i ? 'L' : 'M') + f(p[0]) + ',' + f(p[1]); }).join('') + (close ? 'Z' : '')).join('');

    function render() {
      const small = W < 560, fs = small ? 10.5 : 12;
      let s = `<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="group" aria-label="${esc(D.aria)}">`;
      s += `<rect width="${W}" height="${H}" fill="${C.sea}"/>`;
      if (base) {
        const land = rings(base.land, true);
        s += `<path d="${land}" fill="none" stroke="${C.seaLine}" stroke-width="7" stroke-linejoin="round"/>`;
        s += `<path d="${land}" fill="${C.land}" stroke="${C.coast}" stroke-width=".7" stroke-linejoin="round"/>`;
        s += `<path d="${rings(base.lakes, true)}" fill="${C.sea}" stroke="${C.coast}" stroke-width=".5"/>`;
        s += `<path d="${rings(base.borders, false)}" fill="none" stroke="${C.border}" stroke-width=".8"/>`;
      }
      for (let lon = -20; lon <= 140; lon += 20) { const a = P(lon, 0); s += `<line x1="${f(a[0])}" y1="0" x2="${f(a[0])}" y2="${H}" stroke="${C.ink}" stroke-opacity=".05"/>`; }
      for (let lat = -40; lat <= 60; lat += 20) { const a = P(0, lat); s += `<line x1="0" y1="${f(a[1])}" x2="${W}" y2="${f(a[1])}" stroke="${C.ink}" stroke-opacity=".05"/>`; }
      D.seas.forEach((q) => {
        if ((q.small && z < 1.8) || (q.zoom && z < q.zoom)) return;
        const [x, y] = P(q.lon, q.lat);
        s += `<text x="${f(x)}" y="${f(y)}" text-anchor="middle" font-family="Geist Mono, monospace" font-size="${small ? 9 : 10.5}" letter-spacing="2" fill="${C.sec}" fill-opacity=".6"${q.small ? ` transform="rotate(-58 ${f(x)} ${f(y)})"` : ''}>${esc(q.n)}</text>`;
      });
      const lane = (ll, key, mult = 1) => `<path d="${curve(ll)}" fill="none" stroke="${C.ink}" stroke-width="${f(widthFor(key) * mult)}" stroke-linecap="round" stroke-linejoin="round"${dashedFor(key) ? ' stroke-dasharray="7 5"' : ''}/>`;
      s += `<g opacity=".88">` + lane(CAPE, 'cape') + lane(GULF, 'hormuz') + lane(SUEZ, 'suez') + lane(GENOA, 'suez', .7) + lane(TRUNK, 'malacca') + `</g>`;
      D.ports.forEach((p) => {
        const [x, y] = P(p.lon, p.lat);
        s += `<circle cx="${f(x)}" cy="${f(y)}" r="3.4" fill="${C.card}" stroke="${C.ink}" stroke-width="1.6"/>`;
        const right = p.lon > 100, below = small && right;
        s += `<text class="port" x="${f(x + (below ? 2 : right ? 8 : -8))}" y="${f(y + (below ? 17 : 4))}" text-anchor="${below || !right ? 'end' : 'start'}" font-family="Geist, sans-serif" font-size="${fs}" font-weight="500" fill="${C.ink}">${esc(p.name)}</text>`;
      });
      (D.notes || []).forEach((n, i) => {
        const [x, y] = P(n.lon, n.lat), on = sel === 'n' + i;
        s += `<g class="cp" data-note="${i}" tabindex="0" role="button" aria-label="${esc(n.title)}"><circle cx="${f(x)}" cy="${f(y)}" r="11" fill="#fff" stroke="${on ? C.below : C.rule}" stroke-width="${on ? 2.5 : 1}"/>`
          + `<g transform="translate(${f(x)} ${f(y)}) scale(.1) translate(-100 -100)"><path d="M182 100 L115 115 L100 100 L115 85 Z M100 182 L85 115 L100 100 L115 115 Z M18 100 L85 85 L100 100 L85 115 Z" fill="${C.ink}"/><path d="M100 18 L115 85 L100 100 L85 85 Z" fill="${C.below}"/></g></g>`;
      });
      D.straits.forEach((st) => {
        const [x, y] = P(st.lon, st.lat), r = small ? 6.5 : 8, on = sel === st.key;
        s += `<g class="cp" data-key="${st.key}" tabindex="0" role="button" aria-pressed="${on}" aria-label="${esc(st.name + ', ' + st.n_txt + ' ' + D.txt.ships + ', ' + st.gap + ' ' + D.txt.vs)}">`;
        s += `<circle cx="${f(x)}" cy="${f(y)}" r="20" fill="transparent"/>`;
        if (on) s += `<rect x="${f(x - r * 1.1)}" y="${f(y - r * 1.1)}" width="${f(r * 2.2)}" height="${f(r * 2.2)}" transform="rotate(45 ${f(x)} ${f(y)})" fill="none" stroke="${C.ink}" stroke-width="1.5"/>`;
        s += `<rect x="${f(x - r * .72)}" y="${f(y - r * .72)}" width="${f(r * 1.44)}" height="${f(r * 1.44)}" transform="rotate(45 ${f(x)} ${f(y)})" fill="${st.state === 'normal' ? C.card : C[st.state]}" stroke="${st.state === 'normal' ? C.normal : C.card}" stroke-width="2"/>`;
        if (!(small && !st.signal && !on)) {
          const icon = { below: '▼', normal: '', above: '▲' }[st.state];
          const label = st.signal ? `${st.name}  ${icon} ${st.gap}` : st.name;
          const SM = { suez: [8, -15, 'start'], hormuz: [10, 19, 'start'] }[st.key];
          const [dx, dy, anc] = small && SM ? SM : [st.dx, st.dy, st.anchor];
          s += `<text class="lbl" data-state="${st.signal ? st.state : 'normal'}" x="${f(x + dx)}" y="${f(y + dy)}" text-anchor="${anc}" font-family="Geist Mono, monospace" font-size="${fs}" font-weight="500" fill="${st.signal && st.state === 'below' ? C.below : C.ink}">${esc(label)}</text>`;
        }
        s += `</g>`;
      });
      s += `</svg>`;
      box.innerHTML = s;
      const clamp = (t) => {
        const b = t.getBBox(); let sh = 0;
        if (b.x < 6) sh = 6 - b.x; else if (b.x + b.width > W - 6) sh = W - 6 - b.x - b.width;
        if (sh) t.setAttribute('x', +t.getAttribute('x') + sh);
        let sv = 0;
        if (b.y < 6) sv = 6 - b.y; else if (b.y + b.height > H - 6) sv = H - 6 - b.y - b.height;
        if (sv) t.setAttribute('y', +t.getAttribute('y') + sv);
      };
      box.querySelectorAll('text.port').forEach(clamp);
      box.querySelectorAll('text.lbl').forEach((t) => {
        clamp(t);
        const b = t.getBBox(), st = t.dataset.state;
        const bg = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
        bg.setAttribute('x', b.x - 5); bg.setAttribute('y', b.y - 3); bg.setAttribute('width', b.width + 10); bg.setAttribute('height', b.height + 6);
        bg.setAttribute('fill', '#fff'); bg.setAttribute('stroke', st === 'below' ? C.below : st === 'above' ? C.ink : C.rule);
        t.parentNode.insertBefore(bg, t);
      });
    }

    // ---- detail panel
    function spark(h, w) {
      if (!h || h.length < 2) return '';
      const ht = 140, pl = 34, pr = 10, pt = 8, pb = 20;
      const vals = h.flatMap((q) => [q.v, q.nl]), lo = Math.max(0, Math.min(...vals) * 0.85), hi = Math.max(...vals) * 1.08;
      const X = (i) => pl + (w - pl - pr) * i / (h.length - 1), Y = (v) => pt + (ht - pt - pb) * (1 - (v - lo) / (hi - lo || 1));
      const line = (key) => h.map((q, i) => (i ? 'L' : 'M') + f(X(i)) + ',' + f(Y(q[key]))).join('');
      let g = `<svg width="${w}" height="${ht}" viewBox="0 0 ${w} ${ht}" class="spark" role="img" aria-label="${esc(D.txt.hist)}">`;
      [lo, (lo + hi) / 2, hi].forEach((v) => { g += `<line x1="${pl}" x2="${w - pr}" y1="${f(Y(v))}" y2="${f(Y(v))}" stroke="${C.rule}"/><text x="${pl - 6}" y="${f(Y(v) + 3)}" text-anchor="end" font-size="10" font-family="Geist Mono, monospace" fill="${C.sec}">${Math.round(v)}</text>`; });
      [0, Math.floor((h.length - 1) / 2), h.length - 1].forEach((i) => { g += `<text x="${f(X(i))}" y="${ht - 5}" text-anchor="${i === 0 ? 'start' : i === h.length - 1 ? 'end' : 'middle'}" font-size="10" font-family="Geist Mono, monospace" fill="${C.sec}">${esc(D.week)} ${h[i].w}</text>`; });
      g += `<path d="${line('nl')}" fill="none" stroke="${C.normal}" stroke-width="1.5" stroke-dasharray="4 3"/>`;
      g += `<path d="${line('v')}" fill="none" stroke="${C.ink}" stroke-width="2" stroke-linejoin="round"/>`;
      const l = h[h.length - 1]; g += `<circle cx="${f(X(h.length - 1))}" cy="${f(Y(l.v))}" r="3.5" fill="${C.ink}"/>`;
      return g + `</svg>`;
    }
    function showStrait(key) {
      const st = S[key]; if (!panel || !st) return;
      const icon = { below: '▼', normal: '●', above: '▲' }[st.state];
      const h = st.hist || [], w = h.length ? h[h.length - 1].w : '';
      const plain = D.txt.plain.replace('{name}', st.name).replace('{n}', st.n_txt).replace('{w}', w).replace('{gap}', st.gap);
      panel.innerHTML = `<div class="dhead"><div class="dt"><span class="label">${esc(st.corridor)}</span><h3>${esc(st.name)}</h3></div>
        <div class="dtags"><span class="st ${st.state}">${icon} ${esc(st.state_txt)}</span><span class="lvl ${st.level}">${esc(st.level_txt)}</span></div></div>
        <div class="dbody"><div class="dkpis">
          <div class="kpi"><span class="label">${esc(D.txt.kpi_ships)}</span><span class="v">${esc(st.n_txt)}</span></div>
          <div class="kpi"><span class="label">${esc(D.txt.kpi_gap)}</span><span class="v c ${st.state}">${esc(st.gap)}</span></div>
          <div class="kpi"><span class="label">${esc(D.txt.kpi_normal)}</span><span class="v sm">${esc(st.normal_txt)}</span></div>
          <div class="kpi"><span class="label">${esc(D.txt.kpi_box)}</span><span class="v sm">${esc(st.box_txt)}</span></div>
          <div class="kpi"><span class="label">${esc(D.txt.kpi_wk)}</span><span class="v sm">${esc(st.wk)}</span></div>
          <div class="kpi"><span class="label">${esc(D.txt.kpi_yr)}</span><span class="v sm">${esc(st.yr)}</span></div>
        </div>
        <div class="dhist"><div class="dhl"><span class="label">${esc(D.txt.hist)}</span><span class="label"><i class="k1"></i>${esc(D.txt.hist_leg)}<i class="k2"></i>${esc(D.txt.hist_norm)}</span></div><div class="sparkbox"></div></div></div>
        <div class="plain"><span class="lbl">${esc(D.txt.plain_lbl)}</span><p>${esc(plain)}</p></div>
        <p class="label" style="margin:0">${esc(D.txt.src)} · ${esc(D.week)} ${esc(w)}</p>`;
      panel.hidden = false;
      const sb = panel.querySelector('.sparkbox'); if (sb) sb.innerHTML = spark(h, Math.max(240, sb.clientWidth));
    }
    function select(key) { sel = key; render(); showStrait(key); }

    // ---- interaction
    let drag = null; const pts = new Map();
    box.addEventListener('pointerdown', (e) => {
      if (e.button > 0) return;
      pts.set(e.pointerId, [e.clientX, e.clientY]);
      if (pts.size === 1) drag = { x: e.clientX, y: e.clientY, cx, cy, moved: 0, t: e.target };
      if (pts.size === 2) { const [a, b] = [...pts.values()]; drag = { pinch: Math.hypot(a[0] - b[0], a[1] - b[1]), z0: z }; }
    });
    box.addEventListener('pointermove', (e) => {
      if (!pts.has(e.pointerId)) return;
      pts.set(e.pointerId, [e.clientX, e.clientY]);
      if (drag && drag.pinch && pts.size === 2) { const [a, b] = [...pts.values()]; zoomTo(drag.z0 * Math.hypot(a[0] - b[0], a[1] - b[1]) / drag.pinch, W / 2, H / 2); return; }
      if (!drag || drag.pinch) return;
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.moved = Math.max(drag.moved, Math.abs(dx) + Math.abs(dy));
      if (drag.moved > 4) {
        if (!box.classList.contains('dragging')) { box.classList.add('dragging'); try { box.setPointerCapture(e.pointerId); } catch (err) { /* ignore */ } }
        cx = drag.cx - dx / z; cy = drag.cy - dy / z; clampView(); render();
      }
    });
    const up = (e) => {
      const was = drag; pts.delete(e.pointerId); box.classList.remove('dragging');
      if (pts.size === 0) {
        if (was && !was.pinch && was.moved <= 4) { const g = was.t && was.t.closest && was.t.closest('.cp'); if (g && g.dataset.key) select(g.dataset.key); }
        drag = null;
      }
    };
    box.addEventListener('pointerup', up); box.addEventListener('pointercancel', up);
    function zoomTo(nz, px, py) {
      nz = Math.max(minZ(), Math.min(12, nz));
      const bx = (px - W / 2) / z + cx, by = (py - H / 2) / z + cy;
      z = nz; cx = bx - (px - W / 2) / z; cy = by - (py - H / 2) / z; clampView(); render();
    }
    box.addEventListener('wheel', (e) => {
      if (!(e.ctrlKey || e.metaKey)) return;  // a plain scroll keeps scrolling the page
      e.preventDefault(); const r = box.getBoundingClientRect();
      zoomTo(z * Math.exp(-e.deltaY * 0.0022), e.clientX - r.left, e.clientY - r.top);
    }, { passive: false });
    box.addEventListener('dblclick', (e) => { const r = box.getBoundingClientRect(); zoomTo(z * 1.8, e.clientX - r.left, e.clientY - r.top); });
    box.addEventListener('keydown', (e) => {
      const g = e.target.closest && e.target.closest('.cp');
      if (g && g.dataset.key && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); const k = g.dataset.key; select(k); box.querySelector(`.cp[data-key="${k}"]`)?.focus(); }
    });
    const viewBtns = [...document.querySelectorAll('[data-map-view]')];
    viewBtns.forEach((b) => b.addEventListener('click', () => {
      fit(D.views[b.dataset.mapView] || ALL); render();
      viewBtns.forEach((x) => x.setAttribute('aria-pressed', x === b ? 'true' : 'false'));
    }));
    document.querySelectorAll('[data-map-zoom]').forEach((b) => b.addEventListener('click', () => zoomTo(z * (b.dataset.mapZoom === 'in' ? 1.6 : 1 / 1.6), W / 2, H / 2)));
    document.querySelectorAll('[data-select]').forEach((a) => a.addEventListener('click', (e) => { e.preventDefault(); select(a.dataset.select); box.scrollIntoView({ block: 'center', behavior: 'smooth' }); }));

    size(); render();
    new ResizeObserver(() => { if (Math.abs(box.clientWidth - W) > 1) { size(); render(); } }).observe(box);
    fetch('/assets/geo/basemap.json').then((r) => (r.ok ? r.json() : Promise.reject(r.status))).then((g) => { base = g; render(); }).catch(() => {});
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(render);
    const g2n = (t) => Math.abs(parseFloat(String(t).replace('−', '-').replace(',', '.')) || 0);
    const first = [...D.straits].sort((a, b) => (b.signal - a.signal) || (g2n(b.gap) - g2n(a.gap)))[0];
    if (first) select(first.key);
  }
}
