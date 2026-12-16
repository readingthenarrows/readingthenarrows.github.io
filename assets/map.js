/* Narrows · interactive map of the six chokepoints (charte VF).
   Base map: Natural Earth 1:50m, with 1:10m detail around each chokepoint when zoomed in
   (public domain, hosted with the site in assets/geo/).
   Drag to pan, Ctrl/⌘ + wheel or pinch to zoom, + / − and corridor views.
   Click a chokepoint or a news rose: its detail opens under the map.
   No library: projection, smoothing and drawing are written here. */
{
  const box = document.getElementById('map');
  const dataEl = document.getElementById('map-data');
  const panel = document.getElementById('map-detail');
  const wrap = box && box.parentElement;
  const top = document.getElementById('map-top');
  if (box && dataEl && top) {
    const D = JSON.parse(dataEl.textContent);
    let C = {};
    const readC = () => {
      const cs = getComputedStyle(document.documentElement);
      const g = (n, d) => cs.getPropertyValue('--m-' + n).trim() || d;
      C = { ink: g('ink', '#16233A'), sea: g('sea', '#A8BCCE'), b1: g('b1', '#B3C5D5'), b2: g('b2', '#BFCFDD'), b3: g('b3', '#CCD9E5'), shallow: g('b3', '#CCD9E5'),
            land: g('land', '#F7F4EE'), coast: g('coast', '#8C8576'), border: g('border', '#D6CDBE'), below: g('below', '#C62828'), normal: g('normal', '#737D8C'),
            above: g('above', '#1F4E8C'), card: g('card', '#FAF8F4'), rule: g('rule', '#DCD5C8'), sec: g('sec', '#3D5270'), stone: g('stone', '#F1ECE3'), red: g('red', '#C62828') };
    };
    readC();
    const R = Math.PI / 180, EARTH = 6371;
    const mx = (lon) => lon * R;
    const my = (lat) => Math.log(Math.tan(Math.PI / 4 + Math.max(-80, Math.min(80, lat)) * R / 2));
    const esc = (t) => String(t).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
    const f = (n) => n.toFixed(1);
    const ROSE = () => `<path d="M182 100 L115 115 L100 100 L115 85 Z M100 182 L85 115 L100 100 L115 115 Z M18 100 L85 85 L100 100 L85 115 Z" fill="${C.ink}"/><path d="M100 18 L115 85 L100 100 L85 85 Z" fill="${C.below}"/>`;

    // Main container lanes (lon, lat), following the usual routes and traffic separation schemes
    const TRUNK = [[121.9, 30.9], [122.7, 29.3], [121.2, 25.4], [118.4, 22.3], [115.2, 19.4], [111.6, 14.6], [109.9, 10.6], [106.9, 6.6], [104.7, 2.3], [104.1, 1.25], [103.4, 1.12], [102.2, 2.1], [100.9, 2.75], [99.5, 3.95], [97.9, 5.25], [95.6, 6.1], [91, 5.95], [84, 5.6], [80.6, 5.6]];
    const SUEZ = [[80.6, 5.6], [76, 7.1], [70, 10], [62, 12.7], [54, 13.3], [48.5, 12.4], [45, 11.95], [43.45, 12.6], [42.5, 14.4], [40.4, 17.8], [38, 21.4], [35.6, 25.3], [33.9, 27.7], [32.56, 29.93], [32.36, 30.35], [32.3, 30.6], [32.33, 30.9], [32.31, 31.3], [32.3, 31.55], [29.6, 32.7], [26, 33.6], [22, 34.4], [18, 35.7], [14.8, 36.5], [12, 37.3], [9.5, 37.6], [5, 37.5], [0, 36.6], [-3.5, 36.05], [-5.6, 35.95], [-7.6, 36.2], [-9.4, 37], [-9.95, 38.8], [-9.9, 42.9], [-6.8, 46.9], [-5.4, 48.6], [-2, 49.9], [1.4, 50.95], [3.1, 51.6], [4.05, 51.95]];
    const GENOA = [[12, 37.3], [11.5, 38.7], [10.6, 40.8], [9.85, 42.9], [8.93, 44.35]];
    const CAPE = [[80.6, 5.6], [74, 0], [66, -9], [57, -19], [50, -27.5], [44.5, -31], [36, -34.2], [28, -35.0], [20, -35.15], [18.55, -34.55], [17.6, -33.6], [16.3, -32], [13.8, -28], [11.4, -20], [8.4, -12], [4, -3.4], [-1, 1.4], [-8.5, 3.2], [-15, 8.6], [-18.1, 13.4], [-18.8, 18.5], [-18.4, 23.2], [-16.2, 27.3], [-12.6, 32.4], [-10.2, 36.1], [-9.4, 37]];
    const GULF = [[68, 11], [62.4, 17.6], [59.9, 22.4], [57.7, 24.9], [56.45, 26.5], [55.9, 26.1], [55.3, 25.4], [55.03, 25.01]];
    const GULF2 = [[55.9, 26.1], [54, 26.5], [52, 26.9], [50.2, 26.5]];
    // secondary lanes: thin, no arrows
    const SEC = [[[114.05, 22.5], [115.2, 19.4]], [[121.85, 29.87], [122.7, 29.3]], [[129.04, 35.1], [126, 32.5], [122.7, 29.3]],
      [[-5.6, 35.95], [-3, 36.6], [-0.32, 39.44]], [[0, 36.6], [2.17, 41.35]], [[5, 37.5], [4.87, 43.4]], [[22, 34.4], [23.62, 37.94]],
      [[-2, 49.9], [0.11, 49.48]], [[4.05, 51.95], [4.4, 51.23]], [[4.05, 51.95], [6, 53.6], [8.57, 53.55], [9.97, 53.55]], [[12, 37.3], [15.9, 38.44]]];

    const S = Object.fromEntries(D.straits.map((s) => [s.key, s]));

    let hov = null, base = null, detail = null, detailWanted = false, W = 0, H = 0, k0 = 1, z = 1, cx = 0, cy = 0, sel = null, ready = false;
    const ALL = D.views.all;
    const P = (lon, lat) => [(mx(lon) * k0 - cx) * z + W / 2, (-my(lat) * k0 - cy) * z + H / 2];
    const ext = () => [mx(ALL[0]) * k0, -my(ALL[3]) * k0, mx(ALL[2]) * k0, -my(ALL[1]) * k0];
    const minZ = () => { const [x0, y0, x1, y1] = ext(); return Math.max(W / (x1 - x0), H / (y1 - y0)); };
    function clampView() {
      const [x0, y0, x1, y1] = ext(), hw = W / 2 / z, hh = H / 2 / z;
      cx = x1 - x0 < 2 * hw ? (x0 + x1) / 2 : Math.max(x0 + hw, Math.min(x1 - hw, cx));
      cy = y1 - y0 < 2 * hh ? (y0 + y1) / 2 : Math.max(y0 + hh, Math.min(y1 - hh, cy));
    }
    function fit(v) {
      const x0 = mx(v[0]) * k0, x1 = mx(v[2]) * k0, y0 = -my(v[3]) * k0, y1 = -my(v[1]) * k0;
      z = Math.max(minZ(), Math.min(14, Math.min(W / (x1 - x0), H / (y1 - y0)) * 0.94));
      cx = (x0 + x1) / 2; cy = (y0 + y1) / 2; clampView();
    }
    function size() {
      const keep = ready ? [cx / k0, cy / k0, z] : null;
      W = Math.max(240, box.clientWidth);
      k0 = W / ((ALL[2] - ALL[0]) * R);
      H = Math.round((my(ALL[3]) - my(ALL[1])) * k0);
      if (W < 560) H = Math.round(W * 0.95);
      if (D.focus) H = Math.round(W * (W < 560 ? 0.8 : 0.56));
      if (keep) { cx = keep[0] * k0; cy = keep[1] * k0; z = Math.max(minZ(), keep[2]); clampView(); }
      else { fit(D.focus || (W < 560 ? D.views.phone : ALL)); ready = true; }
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
    const visible = (b) => { const a = P(b[0], b[3]), c = P(b[2], b[1]); return !(c[0] < 0 || a[0] > W || c[1] < 0 || a[1] > H); };
    const nice = (km) => { const p = Math.pow(10, Math.floor(Math.log10(km))); return [1, 2, 5, 10].map((m) => m * p).filter((v) => v <= km).pop(); };

    function render() {
      queueMicrotask(updatePin);
      const small = W < 560, fs = small ? 9 : 10, zoomed = z >= 2.2;
      let s = `<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="group" aria-label="${esc(D.aria)}"><defs>`;
      if (zoomed && detail) detail.zones.forEach((zn, i) => { const a = P(zn.box[0], zn.box[3]), c = P(zn.box[2], zn.box[1]); s += `<clipPath id="zc${i}"><rect x="${f(a[0])}" y="${f(a[1])}" width="${f(c[0] - a[0])}" height="${f(c[1] - a[1])}"/></clipPath>`; });
      s += `</defs><rect width="${W}" height="${H}" fill="${C.sea}"/>`;
      if (base) {
        const land = rings(base.land, true), k = zoomed ? 1.6 : 1;
        s += `<path d="${land}" fill="none" stroke="${C.b1}" stroke-width="${22 * k}" stroke-linejoin="round"/>`
          + `<path d="${land}" fill="none" stroke="${C.b2}" stroke-width="${12 * k}" stroke-linejoin="round"/>`
          + `<path d="${land}" fill="none" stroke="${C.b3}" stroke-width="${5 * k}" stroke-linejoin="round"/>`;
        s += `<path d="${land}" fill="${C.land}" stroke="${C.coast}" stroke-width=".7" stroke-linejoin="round"/>`;
        if (zoomed && detail) {
          detail.zones.forEach((zn, i) => {
            if (!visible(zn.box)) return;
            const dl = rings(zn.land, true), a = P(zn.box[0], zn.box[3]), c = P(zn.box[2], zn.box[1]);
            s += `<g clip-path="url(#zc${i})"><rect x="${f(a[0])}" y="${f(a[1])}" width="${f(c[0] - a[0])}" height="${f(c[1] - a[1])}" fill="${C.sea}"/>`
              + `<path d="${dl}" fill="none" stroke="${C.b1}" stroke-width="35" stroke-linejoin="round"/><path d="${dl}" fill="none" stroke="${C.b2}" stroke-width="19" stroke-linejoin="round"/><path d="${dl}" fill="none" stroke="${C.b3}" stroke-width="8" stroke-linejoin="round"/><path d="${dl}" fill="${C.land}" stroke="${C.coast}" stroke-width=".7" stroke-linejoin="round"/></g>`;
          });
        }
        s += `<path d="${rings(base.lakes, true)}" fill="${C.sea}" stroke="${C.coast}" stroke-width=".5"/>`;
        s += `<path d="${rings([[[32.3, 31.32], [32.33, 30.9], [32.3, 30.6], [32.36, 30.35], [32.56, 29.93]]], false)}" fill="none" stroke="${C.sea}" stroke-width="${zoomed ? 3.5 : 2}" stroke-linecap="round"/>`;
        s += `<path d="${rings(base.borders, false)}" fill="none" stroke="${C.border}" stroke-width=".8" stroke-dasharray="${zoomed ? '' : ''}"/>`;
      }
      for (let lon = -20; lon <= 140; lon += 20) { const a = P(lon, 0); s += `<line x1="${f(a[0])}" y1="0" x2="${f(a[0])}" y2="${H}" stroke="${C.ink}" stroke-opacity=".05"/>`; }
      for (let lat = -40; lat <= 60; lat += 20) { const a = P(0, lat); s += `<line x1="0" y1="${f(a[1])}" x2="${W}" y2="${f(a[1])}" stroke="${C.ink}" stroke-opacity=".05"/>`; }
      D.seas.forEach((q) => {
        if (q.zoom && z < q.zoom * (small ? 1.3 : 1)) return;
        const [x, y] = P(q.lon, q.lat);
        s += `<text class="sea" x="${f(x)}" y="${f(y)}" text-anchor="middle" font-family="Geist Mono, monospace" font-size="${small ? 9 : 10}" letter-spacing="2.2" fill="${C.sec}" fill-opacity=".62"${q.rot ? ` transform="rotate(${q.rot} ${f(x)} ${f(y)})"` : ''}>${esc(q.n)}</text>`;
      });
      // lanes: white casing under ink, no arrows
      const focus = focusRoute();
      const lane = (ll, route) => {
        const d = curve(ll), st = route ? (D.routes || {})[route] : null, col = st ? C[st] : C.sec;
        const lit = focus && focus === route, dim = focus && focus !== route;
        return `<path d="${d}" fill="none" stroke="${C.card}" stroke-opacity="${dim ? .3 : .75}" stroke-width="${lit ? 6 : 3.6}" stroke-linecap="round" stroke-linejoin="round"/>`
          + `<path d="${d}" fill="none" stroke="${col}" stroke-opacity="${dim ? .25 : .85}" stroke-width="${lit ? 3.2 : 1.6}" stroke-linecap="round" stroke-linejoin="round"/>`;
      };
      SEC.forEach((ll) => { s += `<path d="${curve(ll)}" fill="none" stroke="${C.sec}" stroke-opacity=".55" stroke-width="1" stroke-dasharray="3 3" stroke-linecap="round"/>`; });
      s += lane(CAPE, 'cape') + lane(GULF, 'gulf_hormuz') + lane(GULF2, 'gulf_hormuz') + lane(SUEZ, 'red_sea_suez') + lane(GENOA, 'red_sea_suez') + lane(TRUNK, null);
      buildLaneGeom();
      s += `</svg>`;
      box.innerHTML = s;
      box.querySelectorAll('text.sea').forEach((t) => { const b = t.getBBox(); if (b.x < 4 || b.x + b.width > W - 4 || b.y < 4 || b.y + b.height > H - 30) t.remove(); });
      s = `<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="group" aria-label="${esc(D.aria)}">`;
      // ports
      D.ports.forEach((p) => {
        if (p.zoom && z < p.zoom) return;
        const hideLabel = small && p.name === 'Singapore' && z < 1.6;
        const [x, y] = P(p.lon, p.lat);
        if (x < 2 || x > W - 2 || y < 2 || y > H - 2) return;
        const major = !p.zoom;
        s += `<rect x="${f(x - (major ? 3.5 : 2.6))}" y="${f(y - (major ? 3.5 : 2.6))}" width="${major ? 7 : 5.2}" height="${major ? 7 : 5.2}" fill="${major ? C.ink : C.card}" stroke="${C.ink}" stroke-width="1.2"/>`;
        if (hideLabel) return;
        const side = p.side || (p.lon > 100 ? 'r' : 'l');
        const tx = side === 'r' ? x + 8 : x - 8, ty = y + 4 + (p.dy || 0);
        s += `<text class="port" x="${f(tx)}" y="${f(ty)}" text-anchor="${side === 'r' ? 'start' : 'end'}" font-family="Geist, sans-serif" font-size="${major ? fs + 0.5 : fs - 0.5}" font-weight="${major ? 600 : 500}" fill="${major ? C.ink : C.sec}" paint-order="stroke" stroke="${C.land}" stroke-width="3" stroke-linejoin="round">${esc(p.name)}</text>`;
      });
      // news roses
      const perStrait = {};
      (D.notes || []).forEach((n, i) => {
        if (!n.rose) return;
        const sk = n.own ? 'own' + i : n.strait, sp = n.own ? null : S[n.strait], kk = perStrait[sk] = (perStrait[sk] || 0) + 1;
        const side = sp && (sp.anchor === 'start' || (small && (sp.key === 'suez' || sp.key === 'hormuz'))) ? -1 : 1;
        const [sx, sy] = sp ? P(sp.lon, sp.lat) : P(n.lon, n.lat), x = sx + side * (15 + (kk - 1) * 22), y = sy - 15;
        const on = sel === 'n' + i || hov === 'n' + i, r = (small ? 9 : 10) + (hov === 'n' + i ? 2 : 0);
        s += `<g class="cp" data-note="${i}" tabindex="0" role="button" aria-pressed="${on}" aria-label="${esc(n.date_txt + ' · ' + n.title)}"><title>${esc(n.date_txt + ' · ' + n.title)}</title>`
          + `<line x1="${f(sx)}" y1="${f(sy)}" x2="${f(x)}" y2="${f(y)}" stroke="${C.ink}" stroke-width=".8"/>`
          + (sel === 'n' + i ? `<circle cx="${f(x)}" cy="${f(y)}" r="${r}" fill="none" stroke="${C.below}" stroke-width="1.5"><animate attributeName="r" values="${r};${r + 9}" dur="1.6s" repeatCount="indefinite"/><animate attributeName="stroke-opacity" values=".8;0" dur="1.6s" repeatCount="indefinite"/></circle>` : '')
          + `<circle cx="${f(x)}" cy="${f(y)}" r="${r + 4}" fill="transparent"/><circle cx="${f(x)}" cy="${f(y)}" r="${r}" fill="${C.card}" stroke="${on ? C.below : C.ink}" stroke-width="${on ? 2.5 : 1}"/>`
          + `<g transform="translate(${f(x)} ${f(y)}) scale(${(r * 1.5 / 172).toFixed(3)}) translate(-100 -100)">${ROSE()}</g></g>`;
      });
      // chokepoints: diamond in status colour, label boxed, joined by a short leader line
      D.straits.forEach((st) => {
        const [x, y] = P(st.lon, st.lat), r = small ? 5.5 : 6.5, on = sel === st.key;
        s += `<g class="cp" data-key="${st.key}" tabindex="0" role="button" aria-pressed="${on}" aria-label="${esc(st.name + ', ' + st.n_txt + ' ' + D.txt.ships + ', ' + st.gap + ' ' + D.txt.vs)}"><title>${esc(st.name)} · ${esc(st.n_txt)} ${esc(D.txt.ships)} · ${esc(st.gap)} ${esc(D.txt.vs)}</title>`;
        s += `<circle cx="${f(x)}" cy="${f(y)}" r="18" fill="transparent"/>`;
        const inView = x > 4 && x < W - 4 && y > 4 && y < H - 4;
        if (inView && !(small && !st.signal && !on)) {
          const icon = { below: '▼', normal: '', above: '▲' }[st.state];
          const label = st.signal ? `${st.name}  ${icon} ${st.gap}` : st.name;
          const SM = { suez: [8, -10, 'start'], hormuz: [8, 16, 'start'] }[st.key];
          const [dx, dy, anc] = small && SM ? SM : [st.dx, st.dy, st.anchor];
          s += `<text class="lbl" data-state="${st.signal ? st.state : 'normal'}" data-x="${f(x)}" data-y="${f(y)}" x="${f(x + dx)}" y="${f(y + dy)}" text-anchor="${anc}" font-family="Geist Mono, monospace" font-size="${fs}" font-weight="500" fill="${st.signal && st.state === 'below' ? C.below : C.ink}">${esc(label)}</text>`;
        }
        if (on) s += `<rect x="${f(x - r * 1.15)}" y="${f(y - r * 1.15)}" width="${f(r * 2.3)}" height="${f(r * 2.3)}" transform="rotate(45 ${f(x)} ${f(y)})" fill="none" stroke="${C.ink}" stroke-width="1.6"/>`;
        s += `<rect class="cpd" x="${f(x - r * .72)}" y="${f(y - r * .72)}" width="${f(r * 1.44)}" height="${f(r * 1.44)}" transform="rotate(45 ${f(x)} ${f(y)})" fill="${st.state === 'normal' ? C.card : C[st.state]}" stroke="${st.state === 'normal' ? C.normal : '#fff'}" stroke-width="2"/>`;
        s += `</g>`;
      });
      // scale bar and credit
      const lat = (2 * Math.atan(Math.exp(cy / k0 * -1)) - Math.PI / 2) / R;
      const kmPerPx = EARTH * Math.cos(lat * R) / (k0 * z), km = nice(kmPerPx * (small ? 70 : 110)), px = km / kmPerPx;
      s += `<g font-family="Geist Mono, monospace" font-size="10" fill="${C.sec}"><rect x="10" y="${H - 30}" width="${f(px + 16)}" height="22" fill="${C.card}" fill-opacity=".85"/><path d="M18 ${H - 14}v-4M${f(18 + px)} ${H - 14}v-4M18 ${H - 14}H${f(18 + px)}" stroke="${C.ink}" stroke-width="1.2" fill="none"/><text x="18" y="${H - 20}">${km.toLocaleString(D.lang)} km</text></g>`;
      s += `</svg>`;
      top.innerHTML = s;
      const keepIn = (t) => {
        const b = t.getBBox(); let sh = 0, sv = 0;
        if (b.x < 6) sh = 6 - b.x; else if (b.x + b.width > W - 6) sh = W - 6 - b.x - b.width;
        if (b.y < 6) sv = 6 - b.y; else if (b.y + b.height > H - 36) sv = H - 36 - b.y - b.height;
        if (sh) t.setAttribute('x', +t.getAttribute('x') + sh);
        if (sv) t.setAttribute('y', +t.getAttribute('y') + sv);
      };
      top.querySelectorAll('text.port').forEach(keepIn);
      top.querySelectorAll('text.lbl').forEach((t) => {
        keepIn(t);
        const b = t.getBBox(), st = t.dataset.state, x = +t.dataset.x, y = +t.dataset.y;
        const bx = b.x - 4, by = b.y - 2.5, bw = b.width + 8, bh = b.height + 5;
        const nx = Math.max(bx, Math.min(bx + bw, x)), ny = Math.max(by, Math.min(by + bh, y));
        const ns = 'http://www.w3.org/2000/svg';
        const ln = document.createElementNS(ns, 'line');
        ln.setAttribute('x1', x); ln.setAttribute('y1', y); ln.setAttribute('x2', nx); ln.setAttribute('y2', ny);
        ln.setAttribute('stroke', st === 'below' ? C.below : C.ink); ln.setAttribute('stroke-width', '1');
        const bg = document.createElementNS(ns, 'rect');
        bg.setAttribute('x', bx); bg.setAttribute('y', by); bg.setAttribute('width', bw); bg.setAttribute('height', bh);
        bg.setAttribute('fill', C.card); bg.setAttribute('stroke', st === 'below' ? C.below : st === 'above' ? C.above : C.rule);
        t.parentNode.insertBefore(ln, t.parentNode.firstChild.nextSibling);
        t.parentNode.insertBefore(bg, t);
      });
      // labels never overlap: strait labels and roses first, then ports in rank order, sea names last
      // (D.ports is sorted by PortWatch container calls); a label that would collide is dropped, its square stays
      const hit = (a, b) => a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height;
      const pad = (b, p) => ({ x: b.x - p, y: b.y - p, width: b.width + 2 * p, height: b.height + 2 * p });
      const taken = [...top.querySelectorAll('text.lbl, g.cp[data-note] > circle:last-of-type')].map((e) => pad(e.getBBox(), 2));
      top.querySelectorAll('text.port').forEach((t) => {
        const b = pad(t.getBBox(), 1.5);
        if (taken.some((o) => hit(b, o))) t.remove(); else taken.push(b);
      });
      const o0 = top.getBoundingClientRect();
      box.querySelectorAll('text.sea').forEach((t) => { const r = t.getBoundingClientRect(), b = { x: r.left - o0.left, y: r.top - o0.top, width: r.width, height: r.height }; if (taken.some((o) => hit(b, o))) t.remove(); });
      if (zoomed && !detail && !detailWanted) {
        detailWanted = true;
        fetch('/assets/geo/detail.json?v=' + (D.v || '')).then((r) => (r.ok ? r.json() : Promise.reject(r.status))).then((g) => { detail = g; render(); }).catch(() => {});
      }
    }

    // ---- detail panel
    function spark(h, w, mark, state) {
      if (!h || h.length < 2) return '';
      const ht = 210, pl = 34, pr = 14, pt = 14, pb = 24;
      const vals = h.flatMap((q) => [q.v, q.nl]);
      const min = Math.min(...vals), max = Math.max(...vals);
      const step = [1, 2, 5, 10, 20, 25, 50, 100].find((k) => (max - min) / k <= 3) || 200;
      const lo = Math.max(0, Math.floor(min * 0.9 / step) * step), hi = Math.ceil(max * 1.05 / step) * step;
      const X = (i) => pl + (w - pl - pr) * i / (h.length - 1), Y = (v) => pt + (ht - pt - pb) * (1 - (v - lo) / (hi - lo || 1));
      const line = (key) => h.map((q, i) => (i ? 'L' : 'M') + f(X(i)) + ',' + f(Y(q[key]))).join('');
      const txt = (x, y, t, anchor, extra) => `<text x="${x}" y="${y}" text-anchor="${anchor}" font-size="11" font-family="Geist Mono, monospace" fill="${C.sec}"${extra || ''}>${t}</text>`;
      let g = `<svg width="${w}" height="${ht}" viewBox="0 0 ${w} ${ht}" class="spark" role="img" aria-label="${esc(D.txt.hist)}">`;
      for (let v = lo; v <= hi; v += step) g += `<line x1="${pl}" x2="${w - pr}" y1="${f(Y(v))}" y2="${f(Y(v))}" stroke="${C.rule}"/>` + txt(pl - 8, f(Y(v) + 4), v, 'end');
      [0, Math.floor((h.length - 1) / 2), h.length - 1].forEach((i) => { g += txt(f(X(i)), ht - 6, `${esc(D.week)} ${h[i].w}`, i === 0 ? 'start' : i === h.length - 1 ? 'end' : 'middle'); });
      if (mark != null) { const i = h.findIndex((q) => q.d >= mark); if (i >= 0) { const xx = X(i); g += `<line x1="${f(xx)}" x2="${f(xx)}" y1="${pt}" y2="${ht - pb}" stroke="${C.below}" stroke-width="1.5"/><rect x="${f(xx - 4)}" y="${pt - 8}" width="8" height="8" transform="rotate(45 ${f(xx)} ${pt - 4})" fill="${C.below}"/>`; } }
      const col = state ? C[state] : C.ink;
      g += `<path d="${line('nl')}" fill="none" stroke="${C.normal}" stroke-width="2" stroke-dasharray="5 4"/>`;
      g += `<path d="${line('v')}" fill="none" stroke="${col}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>`;
      const l = h[h.length - 1];
      g += `<circle cx="${f(X(h.length - 1))}" cy="${f(Y(l.v))}" r="4.5" fill="${col}" stroke="${C.card || '#FAF8F4'}" stroke-width="2"/>`;
      g += `<g class="xh" visibility="hidden"><line y1="${pt}" y2="${ht - pb}" stroke="${C.ink}" stroke-opacity=".4"/><circle r="4.5" fill="${col}" stroke="${C.card || '#FAF8F4'}" stroke-width="2"/></g>`;
      return g + `</svg>`;
    }
    const nf = (v) => v.toLocaleString(document.documentElement.lang || 'en', { maximumFractionDigits: 1 });
    const gapTxt = (q) => { if (!q.nl) return ''; const p = Math.round(100 * (q.v / q.nl - 1)); return (p > 0 ? '+' : p < 0 ? '−' : '') + Math.abs(p) + (document.documentElement.lang === 'fr' ? '\u00a0%' : '%'); };
    const fillSpark = (h, mark, state) => {
      const sb = panel.querySelector('.sparkbox'); if (!sb || !h || h.length < 2) return;
      const w = Math.max(240, sb.clientWidth), l = h[h.length - 1], pl = 34, pr = 14;
      const line = (q) => `<b>${nf(q.v)}</b> ${esc(D.txt.hist_leg)} · ${nf(q.nl)} ${esc(D.txt.hist_norm)} · <b>${gapTxt(q)}</b>`;
      const rest = `<span>${esc(D.week)} ${l.w}</span> ${line(l)}`;
      sb.innerHTML = `<p class="sval" aria-live="polite">${rest}</p>` + spark(h, w, mark, state);
      const svg = sb.querySelector('svg'), xh = svg.querySelector('.xh'), out = sb.querySelector('.sval');
      const dots = svg.querySelector('path:last-of-type').getAttribute('d').slice(1).split('L').map((p) => p.split(',').map(Number));
      svg.addEventListener('pointermove', (e) => {
        const r = svg.getBoundingClientRect(), i = Math.max(0, Math.min(h.length - 1, Math.round(((e.clientX - r.left) * w / r.width - pl) / ((w - pl - pr) / (h.length - 1)))));
        xh.setAttribute('visibility', 'visible'); xh.setAttribute('transform', `translate(${dots[i][0]} 0)`); xh.querySelector('circle').setAttribute('cy', dots[i][1]);
        out.innerHTML = `<span>${esc(D.week)} ${h[i].w}</span> ${line(h[i])}`;
      });
      svg.addEventListener('pointerleave', () => { xh.setAttribute('visibility', 'hidden'); out.innerHTML = rest; });
    };
    function showStrait(key) {
      const st = S[key]; if (!panel || !st) return;
      const h = st.hist || [], w = h.length ? h[h.length - 1].w : '';
      const wd = h.length ? new Date(h[h.length - 1].d + 'T00:00:00Z').toLocaleDateString(D.lang === 'fr' ? 'fr-FR' : 'en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' }) : '';
      const title = D.txt['t_' + st.state].replace('{name}', st.name).replace('{n}', st.n_txt).replace('{gap}', st.gap.replace(/^[+\u2212-]/, ''));
      panel.innerHTML = `<div class="dhead"><div class="dt"><span class="label">${esc(st.corridor)}</span><h3>${esc(title)}</h3></div>
        <button type="button" class="dclose" aria-label="${esc(D.txt.close)}">×</button></div>
        <div class="k3 kterm">
          <div class="k"><span class="label">${esc(D.txt.k_now)} ${esc(w)} (${esc(wd)})</span><span class="big" data-roll>${esc(st.n_txt)}</span><span class="foot">${esc(D.txt.kpi_box)} : ${esc(st.box_txt)}</span></div>
          <div class="k"><span class="label">${esc(D.txt.k_norm)}</span><span class="big muted" data-roll>${esc(st.normal_txt)}</span><span class="foot">${esc(D.txt.k_norm_def)}</span></div>
          <div class="k"><span class="label">${esc(D.txt.k_gap)}</span><span class="big c ${st.state}" data-roll>${esc(st.gap)}</span><span class="foot">${esc(D.txt.kpi_wk)} ${esc(st.wk)} · ${esc(D.txt.kpi_yr)} ${esc(st.yr)}</span></div>
        </div>
        <div class="dhist"><div class="dhl"><span class="label">${esc(D.txt.hist)}</span><span class="label"><span class="lk"><i class="k1 ${st.state}"></i>${esc(D.txt.hist_leg)}</span> <span class="lk"><i class="k2"></i>${esc(D.txt.hist_norm)}</span></span></div><div class="sparkbox"></div></div>`;
      const nn = (D.notes || []).find((x) => x.strait === key && !x.own);
      if (nn) panel.insertAdjacentHTML('beforeend', `<a class="dnote" href="${esc((D.up || '') + nn.url)}">${esc(nn.date_txt)} · ${esc(nn.title)} →</a>`);
      panel.hidden = false; fillSpark(h, null, st.state); if (window.nroll) window.nroll(panel);
      panel.querySelector('.dclose').onclick = () => { sel = null; panel.hidden = true; render(); };
    }
    // pinned card for a selected news note: stays on the map while the mouse moves, follows pan and zoom, links to the note
    let pin = null;
    function updatePin() {
      const on = sel != null && String(sel).startsWith('n') && !D.compact;
      if (!on) { if (pin) pin.hidden = true; return; }
      const i = +String(sel).slice(1), n = D.notes[i]; if (!n) return;
      if (!pin) {
        pin = document.createElement('div'); pin.className = 'mappin'; wrap.appendChild(pin);
        pin.addEventListener('pointerdown', (e) => e.stopPropagation());
        pin.addEventListener('click', (e) => { if (e.target.closest('.mpx')) { e.preventDefault(); sel = null; render(); if (panel) panel.hidden = true; } });
      }
      if (pin.dataset.i !== String(i)) {
        pin.dataset.i = i;
        pin.innerHTML = `<button type="button" class="mpx" aria-label="×">×</button><span class="label">${esc(n.date_txt)} · ${esc(n.corridor)}</span><b>${esc(n.title)}</b><span class="fx ${n.fx_dir}">${esc(n.fx_txt)}</span><a href="${esc((D.up || '') + n.url)}">${esc(D.txt.read)} →</a>`;
      }
      const [x, y] = P(n.lon, n.lat); pin.hidden = false;
      const w = pin.offsetWidth, h = pin.offsetHeight;
      let left = x + 16, top = y - h / 2;
      if (left + w > W - 8) left = x - w - 16;
      pin.style.left = Math.max(8, left) + 'px'; pin.style.top = Math.max(8, Math.min(H - h - 8, top)) + 'px';
    }
    function showNote(i) {
      const n = D.notes[i]; if (!panel || !n) return;
      const st = S[n.strait] || {};
      if (D.compact) {
        panel.innerHTML = `<div class="dhist"><div class="dhl"><span class="label">${esc(n.chart_lbl)}</span><span class="label"><span class="lk"><i class="k1"></i>${esc(D.txt.hist_leg)}</span> <span class="lk"><i class="k2"></i>${esc(n.chart_norm)}</span></span></div><div class="sparkbox"></div></div><p class="label" style="margin:0">${esc(D.txt.mark)}</p>`;
        panel.hidden = false; fillSpark(n.hist || st.hist, n.date); return;
      }
      panel.innerHTML = `<div class="dhead"><div class="dt"><span class="label">${esc(n.date_txt)} · ${esc(n.corridor)} · ${esc(n.type)}</span><h3>${esc(n.title)}</h3></div>
        <div class="dtags"><span class="fx ${n.fx_dir}">${esc(n.fx_txt)}</span></div></div>
        <div class="dbody"><div class="nsum"><p>${esc(n.summary)}</p><p class="nfx"><b>${esc(D.txt.traffic_fx)}</b> ${esc(n.traffic_fx)}</p>
          <a class="btn" href="${esc((D.up || '') + n.url)}">${esc(D.txt.read)} →</a></div>
        <div class="dhist"><div class="dhl"><span class="label">${esc(n.chart_lbl)}</span><span class="label"><span class="lk"><i class="k1"></i>${esc(D.txt.hist_leg)}</span> <span class="lk"><i class="k2"></i>${esc(n.chart_norm)}</span></span></div><div class="sparkbox"></div><p class="label" style="margin:0">${esc(D.txt.mark)}</p></div></div>
        <p class="label" style="margin:0">${esc(n.sources_line)}</p>`;
      panel.hidden = false; fillSpark(n.hist || st.hist, n.date);
    }
    function focusRoute() { if (!sel || !String(sel).startsWith('n')) return null; const n = D.notes[+String(sel).slice(1)]; return n && (D.routes || {})[n.corridor_key] ? n.corridor_key : null; }
    function select(key) {
      sel = key; render();
      if (String(key).startsWith('n')) {
        showNote(+key.slice(1));
        const n = D.notes[+key.slice(1)], st = n && (n.own ? { lon: n.lon, lat: n.lat } : S[n.strait]);
        if (st && !D.compact) { z = Math.max(minZ(), Math.min(14, Math.max(z, minZ() * 2.4))); cx = mx(st.lon) * k0; cy = -my(st.lat) * k0; clampView(); render(); }
      } else showStrait(key);
    }

    // ---- interaction
    let drag = null; const pts = new Map();
    wrap.addEventListener('pointerdown', (e) => {
      if (e.button > 0) return;
      pts.set(e.pointerId, [e.clientX, e.clientY]);
      if (pts.size === 1) drag = { x: e.clientX, y: e.clientY, cx, cy, moved: 0, t: e.target };
      if (pts.size === 2) { const [a, b] = [...pts.values()]; drag = { pinch: Math.hypot(a[0] - b[0], a[1] - b[1]), z0: z }; }
    });
    wrap.addEventListener('pointermove', (e) => {
      if (!pts.has(e.pointerId)) return;
      pts.set(e.pointerId, [e.clientX, e.clientY]);
      if (drag && drag.pinch && pts.size === 2) { const [a, b] = [...pts.values()]; zoomTo(drag.z0 * Math.hypot(a[0] - b[0], a[1] - b[1]) / drag.pinch, W / 2, H / 2); return; }
      if (!drag || drag.pinch) return;
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.moved = Math.max(drag.moved, Math.abs(dx) + Math.abs(dy));
      if (drag.moved > 4) {
        if (!wrap.classList.contains('dragging')) { wrap.classList.add('dragging'); try { wrap.setPointerCapture(e.pointerId); } catch (err) { /* ignore */ } }
        cx = drag.cx - dx / z; cy = drag.cy - dy / z; clampView(); render();
      }
    });
    const up = (e) => {
      const was = drag; pts.delete(e.pointerId); wrap.classList.remove('dragging');
      if (pts.size === 0) {
        if (was && !was.pinch && was.moved <= 4) {
          const g = was.t && was.t.closest && was.t.closest('.cp');
          if (g && g.dataset.key) select(g.dataset.key); else if (g && g.dataset.note != null) select('n' + g.dataset.note);
        }
        drag = null;
      }
    };
    wrap.addEventListener('pointerup', up); wrap.addEventListener('pointercancel', up);
    const tip = document.getElementById('map-tip');
    wrap.addEventListener('pointermove', (e) => {
      if (!tip || e.pointerType === 'touch' || (drag && drag.moved > 4)) return;
      const g = e.target.closest && e.target.closest('.cp');
      const key = g ? (g.dataset.key || 'n' + g.dataset.note) : null;
      if (key !== hov) { hov = key; render(); }
      if (!g || (g.dataset.note != null && sel === 'n' + g.dataset.note)) { tip.hidden = true; wrap.style.cursor = g ? 'pointer' : ''; return; }
      wrap.style.cursor = 'pointer';
      if (g.dataset.key) { const st = S[g.dataset.key]; tip.innerHTML = `<span class="label">${esc(st.corridor)}</span><b>${esc(st.name)}</b> · <span class="num">${esc(st.n_txt)}</span> ${esc(D.txt.ships)}<br><span class="st ${st.state}">${{ below: '▼', normal: '●', above: '▲' }[st.state]} ${esc(st.gap)} ${esc(D.txt.vs)}</span>`; }
      else { const n = D.notes[+g.dataset.note]; tip.innerHTML = `<span class="label">${esc(n.date_txt)} · ${esc(n.corridor)}</span><b>${esc(n.title)}</b><br><span class="fx ${n.fx_dir}">${esc(n.fx_txt)}</span>`; }
      const r = wrap.getBoundingClientRect(); tip.hidden = false;
      const tx = Math.min(e.clientX - r.left + 14, W - tip.offsetWidth - 6), ty = e.clientY - r.top + 14 + tip.offsetHeight > H ? e.clientY - r.top - tip.offsetHeight - 10 : e.clientY - r.top + 14;
      tip.style.left = tx + 'px'; tip.style.top = ty + 'px';
    });
    wrap.addEventListener('pointerleave', () => { if (tip) tip.hidden = true; if (hov) { hov = null; render(); } });
    function zoomTo(nz, px, py) {
      nz = Math.max(minZ(), Math.min(14, nz));
      const bx = (px - W / 2) / z + cx, by = (py - H / 2) / z + cy;
      z = nz; cx = bx - (px - W / 2) / z; cy = by - (py - H / 2) / z; clampView(); render();
    }
    wrap.addEventListener('wheel', (e) => {
      if (!(e.ctrlKey || e.metaKey)) return;  // a plain scroll keeps scrolling the page
      e.preventDefault(); const r = wrap.getBoundingClientRect();
      zoomTo(z * Math.exp(-e.deltaY * 0.0022), e.clientX - r.left, e.clientY - r.top);
    }, { passive: false });
    wrap.addEventListener('dblclick', (e) => { const r = wrap.getBoundingClientRect(); zoomTo(z * 1.8, e.clientX - r.left, e.clientY - r.top); });
    wrap.addEventListener('keydown', (e) => {
      const g = e.target.closest && e.target.closest('.cp');
      if (!g || !(e.key === 'Enter' || e.key === ' ')) return;
      e.preventDefault();
      const k = g.dataset.key || ('n' + g.dataset.note); select(k);
      top.querySelector(g.dataset.key ? `.cp[data-key="${k}"]` : `.cp[data-note="${g.dataset.note}"]`)?.focus();
    });
    document.querySelectorAll('[data-map-zoom]').forEach((b) => b.addEventListener('click', () => {
      const v = b.dataset.mapZoom;
      if (v === 'reset') { fit(D.focus || (W < 560 ? D.views.phone : ALL)); render(); } else zoomTo(z * (v === 'in' ? 1.6 : 1 / 1.6), W / 2, H / 2);
    }));
    document.querySelectorAll('[data-hover]').forEach((a) => {
      a.addEventListener('mouseenter', () => { hov = a.dataset.hover; render(); });
      a.addEventListener('mouseleave', () => { hov = null; render(); });
    });
    document.querySelectorAll('[data-select]').forEach((a) => a.addEventListener('click', (e) => {
      e.preventDefault(); select(a.dataset.select);
      document.querySelector('.mapcard')?.scrollIntoView({ block: 'start', behavior: 'smooth' });
    }));

    // ---- moving ships: flows estimated from chokepoint traffic (ships/day × voyage time at 16 knots)
    const cvs = document.getElementById('map-ships'), ctx2 = cvs && cvs.getContext('2d');
    const KM_DAY = 711, SHIPS_PER_DOT = 25, SEC_PER_DAY = 6;  // 1 day at sea = 6 s on screen at full view
    const hav = (a, b) => { const p1 = a[1] * R, p2 = b[1] * R, dl = (b[0] - a[0]) * R, dp = p2 - p1; return 2 * EARTH * Math.asin(Math.sqrt(Math.sin(dp / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2)); };
    const geoLen = (ll) => ll.slice(1).reduce((t, q, i) => t + hav(ll[i], q), 0);
    const flowOf = { trunk: () => ((S.suez?.n || 0) + (S.cape?.n || 0)) / 2, suez: () => (S.suez?.n || 0) / 2, genoa: () => 0.3 * (S.suez?.n || 0) / 2, cape: () => (S.cape?.n || 0) / 2, gulf: () => (S.hormuz?.n || 0) / 2 };
    const ROUTE_OF = { sec: null, trunk: null, suez: 'red_sea_suez', genoa: 'red_sea_suez', cape: 'cape', gulf: 'gulf_hormuz' };
    const LANES = [['trunk', TRUNK], ['suez', SUEZ], ['genoa', GENOA], ['cape', CAPE], ['gulf', GULF], ...SEC.map((ll) => ['sec', ll])].map(([k, ll]) => {
      const km = geoLen(ll), n = k === 'sec' ? 1 : Math.max(0, Math.round(flowOf[k]() * km / KM_DAY / SHIPS_PER_DOT));
      const ships = []; for (let i = 0; i < n; i++) ships.push({ o: (i + 0.6 * Math.sin(i * 12.9898) ** 2) / Math.max(1, n), dir: k === 'gulf' ? -1 : 1 });
      return { k, ll, km, ships, pts: null, cum: null, ph: 0 };
    });
    function buildLaneGeom() {
      LANES.forEach((L) => {
        const p = L.ll.map((q) => P(q[0], q[1])), pts = [];
        for (let i = 0; i < p.length - 1; i++) {
          const p0 = p[i - 1] || p[i], p1 = p[i], p2 = p[i + 1], p3 = p[i + 2] || p2;
          const c1 = [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6], c2 = [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6];
          for (let j = 0; j < 12; j++) { const t = j / 12, u = 1 - t; pts.push([u * u * u * p1[0] + 3 * u * u * t * c1[0] + 3 * u * t * t * c2[0] + t * t * t * p2[0], u * u * u * p1[1] + 3 * u * u * t * c1[1] + 3 * u * t * t * c2[1] + t * t * t * p2[1]]); }
        }
        pts.push(p[p.length - 1]);
        const cum = [0]; for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
        L.pts = pts; L.cum = cum;
      });
      if (cvs) { const dpr = window.devicePixelRatio || 1; cvs.width = W * dpr; cvs.height = H * dpr; cvs.style.width = W + 'px'; cvs.style.height = H + 'px'; ctx2.setTransform(dpr, 0, 0, dpr, 0, 0); drawShips(performance.now()); }
    }
    function at(L, frac) {
      const tot = L.cum[L.cum.length - 1], d = frac * tot; let lo = 0, hi = L.cum.length - 1;
      while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (L.cum[mid] < d) lo = mid; else hi = mid; }
      const a = L.pts[lo], b = L.pts[hi], seg = (L.cum[hi] - L.cum[lo]) || 1, t = (d - L.cum[lo]) / seg;
      return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, (b[0] - a[0]) / seg, (b[1] - a[1]) / seg];
    }
    const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
    let visibleNow = true, tPrev = performance.now();
    function drawShips(now) {
      if (!ctx2 || !LANES[0].pts) return;
      // advance each lane by elapsed time; divided by the zoom so ships keep the same on-screen speed when zooming,
      // and feeder lanes run at a third of the speed so their single ship drifts rather than darts
      const dt = still ? 0 : Math.min(0.1, (now - tPrev) / 1000); tPrev = now;
      const len = W < 560 ? 10 : 13, wid = W < 560 ? 3.2 : 4.2;
      LANES.forEach((L) => { L.ph = (L.ph + dt / SEC_PER_DAY * KM_DAY / L.km / Math.max(1, z) * (L.k === 'sec' ? 0.3 : 1)) % 1; });
      ctx2.clearRect(0, 0, W, H);
      const fr0 = focusRoute();
      LANES.forEach((L) => {
        const step = L.ph;
        ctx2.globalAlpha = fr0 && ROUTE_OF[L.k] !== fr0 && L.k !== 'trunk' ? 0.25 : 1;
        L.ships.forEach((sh) => {
          let fr = (sh.o + step) % 1; if (sh.dir < 0) fr = 1 - fr;
          const [x, y, dx, dy] = at(L, fr), off = 0;
          const px = x - dy * off, py = y + dx * off;
          if (px < -10 || py < -10 || px > W + 10 || py > H + 10) return;
          ctx2.save(); ctx2.translate(px, py); ctx2.rotate(Math.atan2(dy * sh.dir, dx * sh.dir));
          const h = len / 2, w = wid / 2;
          ctx2.beginPath(); ctx2.moveTo(h, 0); ctx2.lineTo(h - 3, -w); ctx2.lineTo(-h, -w); ctx2.lineTo(-h, w); ctx2.lineTo(h - 3, w); ctx2.closePath();
          ctx2.fillStyle = C.ink; ctx2.fill(); ctx2.lineWidth = 1; ctx2.strokeStyle = C.card; ctx2.stroke();
          ctx2.beginPath(); ctx2.moveTo(h, 0); ctx2.lineTo(h - 3, -w); ctx2.lineTo(h - 3, w); ctx2.closePath(); ctx2.fillStyle = C.red; ctx2.fill();
          ctx2.fillStyle = C.stone; ctx2.fillRect(-h + 1.2, -w + 0.9, 1.6, wid - 1.8);
          ctx2.restore();
        });
      });
      ctx2.globalAlpha = 1;
    }
    window.addEventListener('narrows:theme', () => { readC(); render(); });
    function loop(now) { if (visibleNow) drawShips(now); if (!still) requestAnimationFrame(loop); }
    if (cvs) {
      new IntersectionObserver((es) => { visibleNow = es[0].isIntersecting; }).observe(box);
      requestAnimationFrame(loop);
    }

    size(); render();
    new ResizeObserver(() => { if (Math.abs(box.clientWidth - W) > 1) { size(); render(); } }).observe(box);
    fetch('/assets/geo/basemap.json?v=' + (D.v || '')).then((r) => (r.ok ? r.json() : Promise.reject(r.status))).then((g) => { base = g; render(); }).catch(() => {});
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(render);
    if (D.start) select(D.start);
  }
}

