/* Narrows · map of the six chokepoints (charte VF).
   Real coastlines (Natural Earth 1:50m via world-atlas), smoothed lanes, chokepoint = diamond in its
   status colour, value label only when the strait signals, name only when normal.
   No library: Mercator projection, TopoJSON decoding and Catmull-Rom curves are written here. */
{
  const box = document.getElementById('map');
  const dataEl = document.getElementById('map-data');
  if (box && dataEl) {
    const D = JSON.parse(dataEl.textContent);
    const LAND_URL = 'https://cdn.jsdelivr.net/npm/world-atlas@2.0.2/land-50m.json';
    const C = { ink: '#16233A', sea: '#BFCEDC', land: '#F7F4EE', coast: '#8C8576', below: '#C62828', normal: '#737D8C', above: '#16233A', card: '#FAF8F4', rule: '#DCD5C8', sec: '#3D5270' };
    const BOUNDS = { w: -22, e: 136, s: -41, n: 58 };
    const rad = (d) => d * Math.PI / 180;
    const my = (lat) => Math.log(Math.tan(Math.PI / 4 + rad(lat) / 2));
    let land = null;

    // Lanes: Shanghai → Malacca → south of Sri Lanka, then three branches (sea waypoints, lon/lat)
    const TRUNK = [[122.3, 30.6], [121, 25], [117.5, 19], [111.5, 11], [105.5, 4.5], [100.3, 3.2], [95.5, 5.8], [88, 5.8], [80.6, 5.2]];
    const SUEZ = [[80.6, 5.2], [71, 9.5], [58, 12.8], [50, 12.2], [43.4, 12.6], [39, 19.5], [34.6, 27.2], [32.4, 30.3], [32.3, 31.6], [25, 33.6], [17, 35.6], [11.6, 37.6], [2, 37.6], [-5.6, 35.95], [-9.8, 37.5], [-9.9, 43.2], [-5.5, 48.2], [1, 50.2], [4.1, 51.95]];
    const GENOA = [[11.6, 37.6], [11.4, 40.5], [9.4, 43.4], [8.9, 44.4]];
    const CAPE = [[80.6, 5.2], [70, -3], [58, -16], [47, -29], [33, -36], [18.6, -34.8], [13, -28], [6, -12], [-1, -2], [-12, 4], [-19, 14], [-17.5, 26], [-13, 35], [-9.8, 37.5]];
    const GULF = [[71, 9.5], [62, 20], [57.6, 25.2], [56.4, 26.5], [53.8, 26.4], [51.4, 27.3]];

    const S = Object.fromEntries(D.straits.map((s) => [s.key, s]));
    const widthFor = (k) => { const s = S[k]; return s ? 1.2 + 3.8 * Math.sqrt(Math.min(s.n, 230) / 230) : 1.5; };
    const dashedFor = (k) => S[k] && S[k].state === 'below';

    function topoRings(topo) {
      const tr = topo.transform, arcs = topo.arcs.map((arc) => {
        let x = 0, y = 0;
        return arc.map((p) => { x += p[0]; y += p[1]; return tr ? [x * tr.scale[0] + tr.translate[0], y * tr.scale[1] + tr.translate[1]] : [p[0], p[1]]; });
      });
      const ring = (ids) => { const out = []; ids.forEach((i) => { const a = i < 0 ? arcs[~i].slice().reverse() : arcs[i]; a.forEach((p, j) => { if (j || !out.length) out.push(p); }); }); return out; };
      const rings = [];
      const geom = (g) => {
        if (!g) return;
        if (g.type === 'GeometryCollection') g.geometries.forEach(geom);
        else if (g.type === 'Polygon') g.arcs.forEach((r) => rings.push(ring(r)));
        else if (g.type === 'MultiPolygon') g.arcs.forEach((poly) => poly.forEach((r) => rings.push(ring(r))));
      };
      Object.values(topo.objects).forEach(geom);
      return rings;
    }

    function draw() {
      const W = Math.max(300, box.clientWidth);
      const k = W / rad(BOUNDS.e - BOUNDS.w);
      const H = Math.round((my(BOUNDS.n) - my(BOUNDS.s)) * k);
      const P = (lon, lat) => [(rad(lon - BOUNDS.w)) * k, (my(BOUNDS.n) - my(lat)) * k];
      const small = W < 560;
      const f = (n) => n.toFixed(1);
      const pathOf = (pts) => pts.map((p, i) => (i ? 'L' : 'M') + f(p[0]) + ',' + f(p[1])).join('') + 'Z';
      const curve = (ll) => {
        const p = ll.map((q) => P(q[0], q[1]));
        let d = 'M' + f(p[0][0]) + ',' + f(p[0][1]);
        for (let i = 0; i < p.length - 1; i++) {
          const p0 = p[i - 1] || p[i], p1 = p[i], p2 = p[i + 1], p3 = p[i + 2] || p2;
          d += 'C' + f(p1[0] + (p2[0] - p0[0]) / 6) + ',' + f(p1[1] + (p2[1] - p0[1]) / 6) + ' ' + f(p2[0] - (p3[0] - p1[0]) / 6) + ',' + f(p2[1] - (p3[1] - p1[1]) / 6) + ' ' + f(p2[0]) + ',' + f(p2[1]);
        }
        return d;
      };
      const esc = (t) => String(t).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
      const lane = (ll, key, extra = 1) => `<path d="${curve(ll)}" fill="none" stroke="${C.ink}" stroke-width="${f(widthFor(key) * extra)}" stroke-linecap="round" stroke-linejoin="round"${dashedFor(key) ? ' stroke-dasharray="7 5"' : ''} opacity=".9"/>`;

      let svg = `<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(D.aria)}">`;
      svg += `<rect width="${W}" height="${H}" fill="${C.sea}"/>`;
      if (land) {
        let d = '';
        land.forEach((r) => { if (r.length > 2) d += pathOf(r.map((q) => P(q[0], Math.max(-85, Math.min(85, q[1]))))); });
        svg += `<path d="${d}" fill="${C.land}" stroke="${C.coast}" stroke-width=".6" stroke-linejoin="round"/>`;
      }
      // graticule, very light
      for (let lon = -20; lon <= 120; lon += 20) { const a = P(lon, BOUNDS.s), b = P(lon, BOUNDS.n); svg += `<line x1="${f(a[0])}" y1="0" x2="${f(b[0])}" y2="${H}" stroke="${C.ink}" stroke-opacity=".06"/>`; }
      for (let lat = -40; lat <= 50; lat += 20) { const a = P(BOUNDS.w, lat); svg += `<line x1="0" y1="${f(a[1])}" x2="${W}" y2="${f(a[1])}" stroke="${C.ink}" stroke-opacity=".06"/>`; }
      // lanes
      svg += lane(CAPE, 'cape') + lane(GULF, 'hormuz') + lane(SUEZ, 'suez') + lane(GENOA, 'suez', .7) + lane(TRUNK, 'malacca');
      // ports
      D.ports.forEach((p) => {
        const [x, y] = P(p.lon, p.lat);
        svg += `<circle cx="${f(x)}" cy="${f(y)}" r="3.2" fill="${C.card}" stroke="${C.ink}" stroke-width="1.5"/>`;
        if (!small || p.name === 'Shanghai' || p.name === 'Rotterdam') {
          const right = p.lon > 100;
          const below = small && right;
          svg += `<text class="port" x="${f(x + (below ? 2 : right ? 8 : -8))}" y="${f(y + (below ? 17 : 4))}" text-anchor="${below ? 'end' : right ? 'start' : 'end'}" font-family="Geist, sans-serif" font-size="${small ? 10 : 12}" fill="${C.sec}">${esc(p.name)}</text>`;
        }
      });
      // chokepoints: diamond in status colour, label (value only when it signals)
      D.straits.forEach((s) => {
        const [x, y] = P(s.lon, s.lat), r = small ? 6 : 8, col = C[s.state];
        svg += `<g class="cp" tabindex="0" role="img" aria-label="${esc(s.name + ' ' + s.n_txt + ' ' + D.txt.ships + ', ' + s.gap + ' ' + D.txt.vs)}">`;
        svg += `<title>${esc(s.name)} · ${esc(s.n_txt)} ${esc(D.txt.ships)} · ${esc(s.gap)} ${esc(D.txt.vs)}</title>`;
        svg += `<rect x="${f(x - r * .72)}" y="${f(y - r * .72)}" width="${f(r * 1.44)}" height="${f(r * 1.44)}" transform="rotate(45 ${f(x)} ${f(y)})" fill="${s.state === 'normal' ? C.card : col}" stroke="${s.state === 'normal' ? C.normal : C.card}" stroke-width="2"/>`;
        const icon = { below: '▼', normal: '', above: '▲' }[s.state];
        const label = s.signal ? `${s.name}  ${icon} ${s.gap}` : s.name;
        const SM = { suez: [6, -14, 'start'], hormuz: [10, 18, 'start'] }[s.key];
        const [ddx, ddy, anc] = small && SM ? SM : [s.dx * (small ? .8 : 1), s.dy * (small ? .8 : 1), s.anchor];
        const lx = x + ddx, ly = y + ddy;
        if (small && !s.signal) { svg += `</g>`; return; }
        svg += `<text class="lbl" data-anchor="${anc}" x="${f(lx)}" y="${f(ly)}" text-anchor="${anc}" font-family="Geist Mono, monospace" font-size="${small ? 10 : 12}" font-weight="500" fill="${s.signal ? (s.state === 'below' ? C.below : C.ink) : C.sec}">${esc(label)}</text>`;
        svg += `</g>`;
      });
      svg += `</svg>`;
      box.innerHTML = svg;
      // white boxes behind labels so they never sit on a line
      const clamp = (t) => {  // keep every label inside the map
        const b = t.getBBox(); let sh = 0;
        if (b.x < 6) sh = 6 - b.x; else if (b.x + b.width > W - 6) sh = W - 6 - b.x - b.width;
        if (sh) t.setAttribute('x', +t.getAttribute('x') + sh);
      };
      box.querySelectorAll('text.port').forEach(clamp);
      box.querySelectorAll('text.lbl').forEach((t) => {
        clamp(t);
        const b = t.getBBox(), pad = 4;
        const bg = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
        bg.setAttribute('x', b.x - pad); bg.setAttribute('y', b.y - pad / 2); bg.setAttribute('width', b.width + pad * 2); bg.setAttribute('height', b.height + pad);
        bg.setAttribute('fill', C.card); bg.setAttribute('stroke', C.rule);
        t.parentNode.insertBefore(bg, t);
      });
    }

    const ro = new ResizeObserver(() => draw());
    ro.observe(box);
    fetch(LAND_URL).then((r) => (r.ok ? r.json() : Promise.reject(r.status))).then((topo) => { land = topoRings(topo); draw(); })
      .catch(() => { box.dataset.noland = '1'; });
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(draw);
  }
}
