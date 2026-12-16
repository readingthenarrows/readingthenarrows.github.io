(() => {
  // ---------- language, formats, palette ----------
  const LOC = {
    en: { num: d3.formatLocale({ decimal: '.', thousands: ',', grouping: [3], currency: ['$', ''] }), time: d3, date: '%b %-d, %Y', mon: '%b %y' },
    fr: {
      num: d3.formatLocale({ decimal: ',', thousands: ' ', grouping: [3], currency: ['', ' €'] }),
      time: d3.timeFormatLocale({
        dateTime: '%A %e %B %Y à %X', date: '%d/%m/%Y', time: '%H:%M:%S', periods: ['AM', 'PM'],
        days: ['dimanche', 'lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi'],
        shortDays: ['dim.', 'lun.', 'mar.', 'mer.', 'jeu.', 'ven.', 'sam.'],
        months: ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'],
        shortMonths: ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'],
      }),
      date: '%e %b %Y', mon: '%b %y',
    },
  };
  const TXT = {
    en: { week: 'Week of', value: 'Value', corrWord: 'Correlation', weeksN: 'Weeks used',
      lagLabel: (l) => (l === 0 ? 'Same week' : l > 0 ? `Series ${l} week${l > 1 ? 's' : ''} ahead` : `Series ${-l} week${l < -1 ? 's' : ''} behind`),
      llTake: (s, t, l, c, c0) => (l > 0 ? `${s} moves first: its strongest link with ${t} is ${l} week${l > 1 ? 's' : ''} ahead (correlation ${c}, vs ${c0} in the same week).` : l === 0 ? `${s} and ${t} move in the same week (correlation ${c}); no lead.` : `${s} follows ${t} by ${-l} week${l < -1 ? 's' : ''} (correlation ${c}).`),
      scTake: (s, r, c) => (r < 0 ? `Since 2023: the fewer ships through ${s}, the dearer Asia–Europe freight (correlation ${c}).` : `Since 2023: the more ships via ${s}, the dearer Asia–Europe freight (correlation ${c}).`), contract: 'Front contract', rolled: 'roll from', wow: 'vs previous week', yoy: 'vs a year earlier', since: (d) => `Since ${d}`, sinceLow: (d) => `since ${d}`, vsStart: 'change since the start', interp: 'interpolated', na: 'n/a', during: 'During', period: 'over the period', from: 'from', to: 'to', start: 'Start of period', asof: 'Latest Drewry release', noData: 'No data for this period', ecSince: 'EC futures start in August 2023', pick: 'Select at least one series', dashed: 'dashed', twoMax: 'Two units at most in two-axis mode; hidden: ', shown: (n, t) => `Showing ${n} of ${t} weeks`, ongoing: 'ongoing',
      llAria: (t) => `Early signals for ${t}`, llVal: (c, l, n) => (n ? `${c} \u00b7 ${l} wk` : `${c} \u00b7 ${l} week${l > 1 ? 's' : ''} ahead`), llNone: 'no early signal',
      cxTake: (t, o, ro, rb, re) => `${t} moves with ${o} (${ro}) but not with Brent (${rb}); during the Red Sea detour, EC futures tracked it at ${re}.`,
      scL: (s) => `\u25a0 ${s} traffic vs 2019 (%), left`, scR: 'Shanghai–Rotterdam (index, 2019 = 100), right \u25a0', scTip: (s) => `${s} vs 2019` },
    fr: { week: 'Semaine du', value: 'Valeur', corrWord: 'Corrélation', weeksN: 'Semaines utilisées',
      lagLabel: (l) => (l === 0 ? 'Même semaine' : l > 0 ? `Série en avance de ${l} sem.` : `Série en retard de ${-l} sem.`),
      llTake: (s, t, l, c, c0) => (l > 0 ? `${s.startsWith('Contrat') ? 'Le contrat' + s.slice(7) : s} bouge en premier : son lien le plus fort avec ${t} est à ${l} semaine${l > 1 ? 's' : ''} d’avance (corrélation ${c}, contre ${c0} la même semaine).` : l === 0 ? `${s} et ${t} bougent la même semaine (corrélation ${c}) ; pas d’avance.` : `${s} suit ${t} avec ${-l} semaine${l < -1 ? 's' : ''} de retard (corrélation ${c}).`),
      scTake: (s, r, c) => (r < 0 ? `Depuis 2023 : moins il passe de navires par ${s}, plus le fret Asie–Europe est cher (corrélation ${c}).` : `Depuis 2023 : plus il passe de navires par ${s}, plus le fret Asie–Europe est cher (corrélation ${c}).`), contract: 'Contrat front', rolled: 'relais de', wow: 'vs semaine précédente', yoy: 'vs un an plus tôt', since: (d) => `Depuis le ${d}`, sinceLow: (d) => `depuis le ${d}`, vsStart: 'variation depuis le départ', interp: 'interpolée', na: 'n.d.', during: 'Pendant', period: 'sur la période', from: 'du', to: 'au', start: 'Début de période\u00a0', asof: 'Dernière publication Drewry\u00a0', noData: 'Pas de données sur cette période', ecSince: 'Le contrat EC démarre en août 2023', pick: 'Choisissez au moins une série', dashed: 'pointillés', twoMax: '2 unités maximum en mode 2 axes ; masqué : ', shown: (n, t) => `${n} semaines affichées sur ${t}`, ongoing: 'en cours',
      llAria: (t) => `Signaux avanc\u00e9s pour ${t}`, llVal: (c, l, n) => (n ? `${c} \u00b7 ${l} sem.` : `${c} \u00b7 ${l} sem. d’avance`), llNone: 'pas de signal avanc\u00e9',
      cxTake: (t, o, ro, rb, re) => `${t} bouge avec ${o} (${ro}) mais pas avec le Brent (${rb}) ; pendant le d\u00e9tour par la mer Rouge, le contrat EC le suivait \u00e0 ${re}.`,
      scL: (s) => `\u25a0 Trafic ${s} vs 2019 (%), gauche`, scR: 'Shanghai–Rotterdam (indice, 2019 = 100), droite \u25a0', scTip: (s) => `${s} vs 2019` },
  };
  const COL = {};
  const readCOL = () => {
    const el = document.querySelector('.nr') || document.documentElement, cs = getComputedStyle(el);
    const g = (n, d) => cs.getPropertyValue('--' + n).trim() || d;
    Object.assign(COL, { ink: g('ink', '#16233A'), sea: g('sea', '#3D5270'), sky: g('sky', '#D8DDE4'), up: g('up', '#C62828'), dn: g('dn', '#00796B'), card: g('card', '#FBF9F4'), muted: g('muted', '#5B6474'), line: g('line', 'rgba(22,35,58,.13)') });
    try { PAL[0] = COL.ink; } catch (e) { /* palette not built yet */ }
  };
  readCOL();
  window.addEventListener('narrows:theme', () => { readCOL(); window.dispatchEvent(new Event('resize')); });
  const PAL = [COL.ink, '#1E4FD8', '#E08A00', '#7B1FA2', '#5C7A99', '#A1887F', '#00838F', '#C2185B', '#6D4C41', '#9E9D24', '#455A64', '#F06292', '#4DB6AC', '#8E24AA'];
  const SERIES = {
    rotterdam: { en: 'Shanghai–Rotterdam', fr: 'Shanghai–Rotterdam', unit: '$/40ft', dec: 0 },
    genoa: { en: 'Shanghai–Genoa', fr: 'Shanghai–Gênes', unit: '$/40ft', dec: 0 },
    los_angeles: { en: 'Shanghai–Los Angeles', fr: 'Shanghai–Los Angeles', unit: '$/40ft', dec: 0 },
    ec_front: { en: 'EC futures', fr: 'Contrat EC', unit: 'pts', dec: 1 },
    brent: { en: 'Brent', fr: 'Brent', unit: '$/bbl', dec: 2 },
    maersk: { en: 'Maersk B', fr: 'Maersk B', unit: 'DKK', dec: 0 },
    hapag: { en: 'Hapag-Lloyd', fr: 'Hapag-Lloyd', unit: '€', dec: 2 },
    shanghai_new_york: { en: 'Shanghai–New York', fr: 'Shanghai–New York', unit: '$/40ft', dec: 0 },
    composite: { en: 'WCI composite (8 routes)', fr: 'WCI composite (8 routes)', unit: '$/40ft', dec: 0 },
    rotterdam_shanghai: { en: 'Rotterdam–Shanghai', fr: 'Rotterdam–Shanghai', unit: '$/40ft', dec: 0 },
    los_angeles_shanghai: { en: 'Los Angeles–Shanghai', fr: 'Los Angeles–Shanghai', unit: '$/40ft', dec: 0 },
    new_york_rotterdam: { en: 'New York–Rotterdam', fr: 'New York–Rotterdam', unit: '$/40ft', dec: 0 },
    rotterdam_new_york: { en: 'Rotterdam–New York', fr: 'Rotterdam–New York', unit: '$/40ft', dec: 0 },
    heating_oil: { en: 'Gasoil (ULSD futures)', fr: 'Gazole (futures ULSD)', unit: '$/gal', dec: 3 },
    eurusd: { en: 'EUR/USD', fr: 'EUR/USD', unit: '$', dec: 4 },
    rotterdam_eur: { en: 'Rotterdam in €', fr: 'Rotterdam en €', unit: '€/40ft', dec: 0 },
    genoa_eur: { en: 'Genoa in €', fr: 'Gênes en €', unit: '€/40ft', dec: 0 },
    suez: { en: 'Suez', fr: 'Suez', unit: 'ships/day', dec: 1 },
    bab_el_mandeb: { en: 'Bab el-Mandeb', fr: 'Bab el-Mandeb', unit: 'ships/day', dec: 1 },
    cape: { en: 'Cape of Good Hope', fr: 'Cap de Bonne-Espérance', unit: 'ships/day', dec: 1 },
    malacca: { en: 'Malacca', fr: 'Malacca', unit: 'ships/day', dec: 1 },
    hormuz: { en: 'Hormuz', fr: 'Ormuz', unit: 'ships/day', dec: 1 },
    gibraltar: { en: 'Gibraltar', fr: 'Gibraltar', unit: 'ships/day', dec: 1 },
    bosporus: { en: 'Bosporus', fr: 'Bosphore', unit: 'ships/day', dec: 1 },
    taiwan: { en: 'Taiwan Strait', fr: 'Détroit de Taïwan', unit: 'ships/day', dec: 1 },
  };
  const UNIT_FR = { '$/bbl': '$/baril', 'ships/day': 'navires/j', '$/40ft': '$/40 pieds', '€/40ft': '€/40 pieds' };
  const CMP = ['rotterdam', 'genoa', 'los_angeles', 'shanghai_new_york', 'composite', 'rotterdam_shanghai', 'los_angeles_shanghai', 'new_york_rotterdam', 'rotterdam_new_york', 'ec_front', 'brent', 'heating_oil', 'eurusd', 'maersk', 'hapag'];
  const ST = ['suez', 'bab_el_mandeb', 'cape', 'hormuz', 'malacca', 'gibraltar', 'taiwan'];
  const TCOLS = [
    ['rotterdam', 'freight', 'val'], ['rotterdam_wow', 'freight', 'pct'], ['genoa', 'freight', 'val'], ['genoa_wow', 'freight', 'pct'],
    ['ec_front', 'freight', 'val'], ['ec_front_wow', 'freight', 'pct'],
    ['rotterdam_4w', 'trend', 'pct'], ['rotterdam_13w', 'trend', 'pct'], ['genoa_4w', 'trend', 'pct'], ['genoa_13w', 'trend', 'pct'],
    ['rotterdam_eur', 'eur', 'val'], ['genoa_eur', 'eur', 'val'],
    ['brent', 'markets', 'val'], ['heating_oil', 'markets', 'val'], ['eurusd', 'markets', 'val'], ['maersk', 'markets', 'val'], ['hapag', 'markets', 'val'],
    ['suez', 'straits', 'val'], ['suez_yoy', 'straits', 'npct'], ['bab_el_mandeb', 'straits', 'val'], ['bab_el_mandeb_yoy', 'straits', 'npct'], ['cape', 'straits', 'val'], ['cape_yoy', 'straits', 'npct'],
    ['event_en', 'events', 'txt'],
  ];
  const parse = d3.utcParse('%Y-%m-%d');
  const iso = d3.utcFormat('%Y-%m-%d');
  const DAY = 864e5;

  const NR = (window.NR = {
    lang: document.documentElement.lang === 'fr' ? 'fr' : 'en', period: '2023', range: null,
    cmp: new Set(['rotterdam', 'genoa', 'ec_front']), cmpMode: 'pct',
    st: new Set(['suez', 'bab_el_mandeb', 'cape']), stMode: 'yoy',
    sort: { col: 'week', dir: -1 }, rows: 26, tg: new Set(['freight', 'events']),
    llt: 'rotterdam', cxt: 'rotterdam', scx: 'suez',
  });
  const L = () => LOC[NR.lang];
  const T = () => TXT[NR.lang];
  const label = (k) => SERIES[k][NR.lang];
  const unit = (k) => (NR.lang === 'fr' && UNIT_FR[SERIES[k].unit]) || SERIES[k].unit;
  // Drewry WCI: charts carry an index (2019 average = 100); real $ only for the last weeks (licence)
  const DREWRY = new Set(['rotterdam', 'genoa', 'los_angeles', 'shanghai_new_york', 'composite', 'rotterdam_shanghai', 'los_angeles_shanghai', 'new_york_rotterdam', 'rotterdam_new_york', 'rotterdam_eur', 'genoa_eur']);
  const idxBase = (k) => { const b = dash.data('drewry_index_base'); return (b.status === 'ok' && b.data[k]) || 2019; };
  const unitC = (k) => (DREWRY.has(k) ? (NR.lang === 'fr' ? 'indice, ' + idxBase(k) + ' = 100' : 'index, ' + idxBase(k) + ' = 100') : unit(k));
  const recentLast = (k) => { const d = dash.data('drewry_recent'); if (!ok(d)) return null; let [, l] = firstLast(d.data, k); if (!l) { const h = dash.data('weekly_table'); if (ok(h)) [, l] = firstLast(h.data, k); } return l ? { week: l.week, v: l[k] } : null; };
  const fmtVal = (k, v) => (v === null || v === undefined || isNaN(v) ? '' : L().num.format(',.' + ((SERIES[k] && SERIES[k].dec) || 0) + 'f')(v));
  const fmtDate = (s) => (s ? L().time.utcFormat(L().date)(typeof s === 'string' ? parse(s) : s).trim() : '—');
  const fmtPct = (v) => L().num.format('+.1f')(v) + (NR.lang === 'fr' ? ' %' : '%');
  const signColor = (v) => (v > 0 ? COL.up : v < 0 ? COL.dn : COL.muted);
  const cmpColor = (k) => PAL[CMP.indexOf(k) % PAL.length];
  const stColor = (k) => PAL[ST.indexOf(k) % PAL.length];
  const wide = () => dash.data('weekly_wide');
  const ok = (d) => d.status === 'ok' && Array.isArray(d.data);

  const periodRange = (p, weeks) => {
    const first = weeks[0], last = weeks[weeks.length - 1], lastT = parse(last);
    const from = { all: first, 2019: '2019-01-01', 2023: '2023-01-01', '1y': iso(d3.utcDay.offset(lastT, -365)), '6m': iso(d3.utcDay.offset(lastT, -182)) }[p] || first;
    return [from < first ? first : from, last];
  };
  const curRange = (weeks) => (!weeks.length ? ['', ''] : NR.range || periodRange(NR.period || 'all', weeks));
  const rowsIn = (rows) => { const [s, e] = curRange(rows.map((r) => r.week)); return rows.filter((r) => r.week >= s && r.week <= e); };
  const events = () => {
    const ev = dash.data('events');
    if (!ok(ev)) return [];
    return ev.data.filter((e) => e.date).slice().sort((a, b) => (a.date < b.date ? -1 : 1)).map((e) => ({
      t: parse(e.date), te: e.end_date === 'ongoing' ? 'ongoing' : e.end_date ? parse(e.end_date) : null,
      date: e.date, end: e.end_date, scope: e.scope || 'all', short: NR.lang === 'fr' ? e.short_fr || e.short_en : e.short_en,
      text: NR.lang === 'fr' ? e.text_fr || e.text_en : e.text_en,
    }));
  };

  // ---------- controls: they only listen, set attributes and redraw ----------
  const ALL = ['ll_chart', 'll_take', 'cx_body', 'cx_take', 'sc_chart', 'sc_take', 'ev_body', 'asof', 'kpi_value', 'kpi_chg', 'kpi_date', 'tk_spark', 'range', 'ix_value', 'ix_date', 'ix_chg', 'ix_chart', 'cmp_chart', 'st_chart', 'table_body', 'table_count'];
  const LIVE = ['ix_value', 'ix_date', 'ix_chg', 'ix_chart', 'cmp_chart', 'st_chart'];
  const sync = () => {
    document.querySelectorAll('[data-l]').forEach((el) => { el.hidden = el.dataset.l !== NR.lang; });
    const press = (sel, attr, val) => document.querySelectorAll(sel).forEach((b) => b.setAttribute('aria-pressed', String(b.getAttribute(attr) === val)));
    press('[data-lang]', 'data-lang', NR.lang);
    press('[data-cmpmode]', 'data-cmpmode', NR.cmpMode);
    press('[data-stmode]', 'data-stmode', NR.stMode);
    document.querySelectorAll('[data-period]').forEach((b) => b.setAttribute('aria-pressed', String(!NR.range && b.dataset.period === NR.period)));
    const chips = (sel, set, color) => document.querySelectorAll(sel).forEach((b) => {
      const k = b.getAttribute(sel.slice(1, -1));
      const on = set.has(k);
      b.setAttribute('aria-pressed', String(on));
      const sw = b.querySelector('.nr-sw');
      if (sw) sw.style.background = on ? color(k) : '';
    });
    chips('[data-cmp]', NR.cmp, cmpColor);
    chips('[data-st]', NR.st, stColor);
    press('[data-llt]', 'data-llt', NR.llt);
    press('[data-cxt]', 'data-cxt', NR.cxt);
    press('[data-scx]', 'data-scx', NR.scx);
    document.querySelectorAll('[data-tg]').forEach((b) => b.setAttribute('aria-pressed', String(NR.tg.has(b.dataset.tg))));
    document.querySelectorAll('.nr-table th[data-g]').forEach((th) => { th.hidden = !NR.tg.has(th.dataset.g); });
    document.querySelectorAll('.nr-table th[data-field]').forEach((th) => th.setAttribute('aria-sort', NR.sort.col === th.dataset.field ? (NR.sort.dir > 0 ? 'ascending' : 'descending') : 'none'));
    const total = ok(dash.data('weekly_table')) ? dash.data('weekly_table').data.length : 0;
    document.querySelectorAll('[data-more="52"], [data-more="all"]').forEach((b) => { b.hidden = total > 0 && NR.rows >= total; });
    document.querySelectorAll('[data-more="reset"]').forEach((b) => { b.hidden = NR.rows <= 26; });
  };
  let frame = 0;
  const redraw = (names = ALL) => {
    sync();
    if (frame) cancelAnimationFrame(frame);
    frame = requestAnimationFrame(() => { frame = 0; names.forEach((n) => dash.draw(n)); });
  };
  NR.redraw = redraw;
  const on = (sel, fn) => document.querySelectorAll(sel).forEach((b) => b.addEventListener('click', () => fn(b)));
  on('[data-lang]', (b) => { NR.lang = b.dataset.lang; redraw(); });
  on('[data-period]', (b) => { NR.period = b.dataset.period; NR.range = null; redraw(['range', ...LIVE]); });
  on('[data-cmp]', (b) => { const k = b.dataset.cmp; NR.cmp.has(k) ? NR.cmp.delete(k) : NR.cmp.add(k); redraw(['cmp_chart']); });
  on('[data-st]', (b) => { const k = b.dataset.st; NR.st.has(k) ? NR.st.delete(k) : NR.st.add(k); redraw(['st_chart']); });
  on('[data-cmpmode]', (b) => { NR.cmpMode = b.dataset.cmpmode; redraw(['cmp_chart']); });
  on('[data-stmode]', (b) => { NR.stMode = b.dataset.stmode; redraw(['st_chart']); });
  on('[data-llt]', (b) => { NR.llt = b.dataset.llt; redraw(['ll_chart', 'll_take']); });
  on('[data-cxt]', (b) => { NR.cxt = b.dataset.cxt; redraw(['cx_body', 'cx_take']); });
  on('[data-scx]', (b) => { NR.scx = b.dataset.scx; redraw(['sc_chart', 'sc_take']); });
  on('[data-tg]', (b) => { const g = b.dataset.tg; NR.tg.has(g) ? NR.tg.delete(g) : NR.tg.add(g); redraw(['table_body']); });
  on('[data-more]', (b) => {
    const v = b.dataset.more;
    NR.rows = v === 'all' ? Infinity : v === 'reset' ? 26 : NR.rows + 52;
    redraw(['table_body', 'table_count']);
  });
  document.querySelectorAll('.nr-table th[data-field]').forEach((th) => {
    const sortBy = () => {
      const f = th.dataset.field;
      NR.sort = NR.sort.col === f ? { col: f, dir: -NR.sort.dir } : { col: f, dir: -1 };
      redraw(['table_body']);
    };
    th.addEventListener('click', sortBy);
    th.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); sortBy(); } });
  });
  dash.onData(sync);

  // ---------- chart helpers ----------
  const notReady = (el, d) => {
    el.classList.toggle('dash-skeleton', d.status === 'loading');
    if (ok(d)) return false;
    el.replaceChildren();
    if (d.status === 'error' || d.status === 'missing') { const p = document.createElement('p'); p.className = 'nr-fail'; p.textContent = 'Failed to load'; el.append(p); }
    return true;
  };
  const newSvg = (el, W, H, aria) => d3.select(el).append('svg').attr('width', '100%').attr('height', H).attr('viewBox', `0 0 ${W} ${H}`).attr('role', 'img').attr('aria-label', aria);
  const measure = (svg, texts, cls = 'nr-tick') => {
    const t = svg.append('text').attr('class', cls);
    let w = 0;
    for (const s of texts) { t.text(s); w = Math.max(w, t.node().getComputedTextLength()); }
    t.remove();
    return Math.ceil(w);
  };
  const xAxis = (svg, x, H, m, W) => {
    const [d0, d1] = x.domain();
    const years = (d1 - d0) / (365.25 * DAY);
    const maxT = Math.max(2, Math.floor((W - m.l - m.r) / 78));
    let ticks, fmt;
    if (years > 2.5) { ticks = d3.utcYear.every(Math.max(1, Math.ceil(years / maxT))); fmt = L().time.utcFormat('%Y'); }
    else { const months = years * 12; ticks = d3.utcMonth.every([1, 2, 3, 6, 12].find((n) => months / n <= maxT) || 12); fmt = L().time.utcFormat(L().mon); }
    const g = svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(ticks).tickFormat(fmt).tickSizeOuter(0));
    g.select('.domain').style('stroke', COL.ink).style('opacity', 0.45);
    g.selectAll('.tick line').style('stroke', COL.ink).style('opacity', 0.3);
  };
  const yGrid = (svg, y, ticks, fmt, m, W, side) => {
    const g = svg.append('g');
    for (const t of ticks) {
      if (side !== 'right2') g.append('line').attr('x1', m.l).attr('x2', W - m.r).attr('y1', y(t)).attr('y2', y(t)).style('stroke', COL.line);
      const right = side !== 'left';
      g.append('text').attr('class', 'nr-tick').attr('x', right ? W - m.r + 6 : m.l - 6).attr('y', y(t)).attr('dy', '0.32em').attr('text-anchor', right ? 'start' : 'end').text(fmt(t));
    }
  };
  // Events: a light band over the plot, and a labelled timeline lane just above it (two rows when names would collide).
  const LANE = 44;
  const drawBands = (svg, x, m, H, W, scopes = ['all', 'eu']) => {
    const [d0, d1] = x.domain();
    const g = svg.append('g');
    const rowsEnd = [-Infinity, -Infinity];
    const meas = svg.append('text').attr('class', 'nr-evlab');
    const top = m.t - LANE;
    for (const e of events().filter((ev) => scopes.includes(ev.scope))) {
      const te = e.te === 'ongoing' ? d1 : e.te;
      if (te) { if (te < d0 || e.t > d1) continue; } else if (e.t < d0 || e.t > d1) continue;
      const xa = x(e.t < d0 ? d0 : e.t);
      const xb = te ? x(te > d1 ? d1 : te) : xa;
      meas.text(e.short);
      const w = meas.node().getComputedTextLength();
      let left = te ? xa : xa - w / 2;
      left = Math.min(Math.max(left, m.l), W - m.r - w);
      const s0 = Math.min(left, xa);
      let r = rowsEnd[0] < s0 - 12 ? 0 : W >= 480 && rowsEnd[1] < s0 - 12 ? 1 : -1;
      if (te) g.append('rect').attr('x', xa).attr('y', m.t).attr('width', Math.max(2, xb - xa)).attr('height', H - m.b - m.t).style('fill', COL.sea).style('opacity', 0.07);
      else g.append('line').attr('x1', xa).attr('x2', xa).attr('y1', m.t).attr('y2', H - m.b).style('stroke', COL.sea).style('stroke-dasharray', '2 3').style('opacity', 0.6);
      const ly = top + 11 + Math.max(r, 0) * 20;
      if (te) g.append('rect').attr('x', xa).attr('y', top + 16 + Math.max(r, 0) * 20).attr('width', Math.max(3, xb - xa)).attr('height', 2).attr('rx', 1).style('fill', COL.sea).style('opacity', 0.35);
      else g.append('circle').attr('cx', xa).attr('cy', top + 17.5 + Math.max(r, 0) * 20).attr('r', 3).style('fill', COL.sea);
      if (r < 0) continue;
      rowsEnd[r] = Math.max(left + w, xb);
      g.append('text').attr('class', 'nr-evlab nr-evchip').attr('x', left).attr('y', ly).text(e.short);
    }
    meas.remove();
  };
  const tipEvents = (tip, t, scopes = ['all', 'eu']) => {
    for (const e of events().filter((ev) => scopes.includes(ev.scope))) {
      const te = e.te === 'ongoing' ? new Date(8.64e15) : e.te;
      const hit = te ? t >= d3.utcDay.offset(e.t, -3) && t <= d3.utcDay.offset(te, 3) : Math.abs(e.t - t) <= 3.5 * DAY;
      if (!hit) continue;
      const d = document.createElement('div'); d.className = 'nr-tip-ev';
      const s = document.createElement('strong');
      s.textContent = e.short + ' · ' + fmtDate(e.date) + (e.te ? ' → ' + (e.te === 'ongoing' ? T().ongoing : fmtDate(e.end)) : '');
      const p = document.createElement('span'); p.textContent = e.text;
      d.append(s, p);
      tip.append(d);
    }
  };
  const tipRow = (tip, color, name, value, dashed) => {
    const r = document.createElement('div'); r.className = 'nr-tip-r';
    const sw = document.createElement('i'); sw.className = 'nr-sw';
    sw.style.background = dashed ? `repeating-linear-gradient(90deg, ${color} 0 4px, transparent 4px 6px)` : color;
    const n = document.createElement('span'); n.textContent = name;
    const v = document.createElement('b'); v.textContent = value;
    r.append(sw, n, v);
    tip.append(r);
  };
  const addHover = (el, svg, { x, m, W, H, ts, onShow, scopes }) => {
    const tip = document.createElement('div'); tip.className = 'nr-tip'; tip.hidden = true; el.append(tip);
    const vl = svg.append('line').attr('y1', m.t).attr('y2', H - m.b).style('stroke', COL.ink).style('opacity', 0);
    const dots = svg.append('g');
    const near = d3.bisector((t) => t).center;
    const hide = () => { tip.hidden = true; vl.style('opacity', 0); dots.selectAll('*').remove(); };
    const show = (i) => {
      const X = x(ts[i]);
      vl.attr('x1', X).attr('x2', X).style('opacity', 0.45);
      dots.selectAll('*').remove();
      tip.replaceChildren();
      const h = document.createElement('div'); h.className = 'nr-tip-h'; h.textContent = T().week + ' ' + fmtDate(ts[i]); tip.append(h);
      onShow(i, tip, (cy, color) => dots.append('circle').attr('cx', X).attr('cy', cy).attr('r', 4).style('fill', color).style('stroke', '#fff').style('stroke-width', 1.5));
      tipEvents(tip, ts[i], scopes);
      tip.hidden = false;
      const tw = tip.offsetWidth;
      tip.style.left = (X + 14 + tw > W ? Math.max(0, X - 14 - tw) : X + 14) + 'px';
      tip.style.top = m.t + 4 + 'px';
    };
    svg.append('rect').attr('x', m.l).attr('y', m.t).attr('width', Math.max(0, W - m.l - m.r)).attr('height', Math.max(0, H - m.t - m.b))
      .style('fill', 'transparent').style('touch-action', 'pan-y')
      .on('pointermove pointerdown', (e) => { const [px] = d3.pointer(e); show(near(ts, x.invert(px))); })
      .on('pointerleave', hide);
  };
  const note = (svg, W, H, text) => svg.append('text').attr('x', W / 2).attr('y', H / 2).attr('text-anchor', 'middle').attr('class', 'nr-note').text(text);
  const firstLast = (rows, k) => { let f = null, l = null; for (const r of rows) if (r[k] !== null && r[k] !== undefined) { if (!f) f = r; l = r; } return [f, l]; };
  const def = (p) => p.v !== null && p.v !== undefined;
  // Curve coloured by its slope: each week that rises is red (dearer), each week that falls is green (cheaper).
  const slopeCurve = (svg, pts, x, y, bottom, width = 1.8, fill = 0.16) => {
    const runs = [];
    let run = null;
    for (let i = 1; i < pts.length; i++) {
      const p = pts[i - 1], q = pts[i];
      if (!def(p) || !def(q)) { run = null; continue; }
      const sgn = q.v > p.v ? 1 : q.v < p.v ? -1 : run ? run.sgn : 0;
      if (!run || run.sgn !== sgn) { run = { sgn, pts: [p] }; runs.push(run); }
      run.pts.push(q);
    }
    const color = (sgn) => (sgn > 0 ? COL.up : sgn < 0 ? COL.dn : COL.muted);
    if (fill) {
      const area = d3.area().x((p) => x(p.t)).y0(bottom).y1((p) => y(p.v));
      for (const r of runs) svg.append('path').datum(r.pts).attr('d', area).style('fill', color(r.sgn)).style('opacity', fill);
    }
    const line = d3.line().x((p) => x(p.t)).y((p) => y(p.v));
    for (const r of runs) svg.append('path').datum(r.pts).attr('d', line).style('fill', 'none').style('stroke', color(r.sgn)).style('stroke-width', width).style('stroke-linejoin', 'round').style('stroke-linecap', 'round');
  };

  // ---------- ticker ----------
  const kpiRow = (el) => {
    const k = dash.data('kpi');
    if (!ok(k)) return null;
    const s = el.dataset.k || (el.dataset.where || '').split('=')[1];
    return k.data.find((r) => r.series === s) || null;
  };
  dash.draw('kpi_value', (el) => {
    const r = kpiRow(el);
    el.classList.toggle('dash-skeleton', !r && dash.data('kpi').status === 'loading');
    el.textContent = r ? fmtVal(r.series, r.value) : '—';
  });
  dash.draw('kpi_chg', (el) => {
    const r = kpiRow(el);
    if (!r || r.chg1w_pct === null) { el.textContent = '—'; el.style.color = ''; return; }
    const abs = L().num.format('+,.' + SERIES[r.series].dec + 'f')(r.chg1w);
    el.textContent = abs + '  ' + fmtPct(r.chg1w_pct);
    el.style.color = signColor(r.chg1w_pct);
  });
  dash.draw('kpi_date', (el) => { const r = kpiRow(el); el.textContent = r ? fmtDate(r.date) : '—'; });
  dash.draw('asof', (el) => {
    const k = dash.data('kpi');
    const r = ok(k) ? k.data.find((x) => x.series === 'rotterdam') : null;
    el.textContent = r ? T().asof + ': ' + fmtDate(r.date) : '—';
  });
  dash.draw('tk_spark', (el) => {
    const d = wide();
    el.replaceChildren();
    if (!ok(d)) return;
    const k = el.dataset.k;
    const pts = d.data.filter((r) => r[k] !== null).slice(-13).map((r) => ({ t: parse(r.week), v: r[k] }));
    if (pts.length < 2) return;
    const W = 74, H = 34, m = { t: 3, b: 3 };
    const svg = newSvg(el, W, H, label(k) + ', 13 weeks');
    const base = pts[0].v;
    const x = d3.scaleUtc().domain(d3.extent(pts, (p) => p.t)).range([1, W - 4]);
    const y = d3.scaleLinear().domain(d3.extent([...pts.map((p) => p.v), base])).range([H - m.b, m.t]);
    svg.append('line').attr('x1', 0).attr('x2', W).attr('y1', y(base)).attr('y2', y(base)).style('stroke', COL.muted).style('stroke-dasharray', '1 2').style('opacity', 0.8);
    slopeCurve(svg, pts, x, y, H, 1.4, 0.16);
    const last = pts[pts.length - 1];
    const prev = pts[pts.length - 2];
    svg.append('circle').attr('cx', x(last.t)).attr('cy', y(last.v)).attr('r', 2.2).style('fill', last.v > prev.v ? COL.up : last.v < prev.v ? COL.dn : COL.muted);
  });

  // ---------- period navigator: a plain line with two handles ----------
  dash.draw('range', {
    mount(el) {
      el.replaceChildren();
      const lab = document.createElement('div'); lab.className = 'nr-rg-lab';
      const ls = document.createElement('span'), le = document.createElement('span');
      lab.append(ls, le);
      const nav = document.createElement('div'); nav.className = 'nr-nav';
      const rail = document.createElement('div'); rail.className = 'nr-nav-rail';
      const win = document.createElement('div'); win.className = 'nr-nav-win';
      const hs = document.createElement('div'), he = document.createElement('div');
      for (const [h, n] of [[hs, 'Period start'], [he, 'Period end']]) { h.className = 'nr-nav-h'; h.tabIndex = 0; h.setAttribute('role', 'slider'); h.setAttribute('aria-label', n); }
      nav.append(rail, win, hs, he);
      el.append(lab, nav);
      const made = { weeks: [] };
      const idxOf = (w) => Math.max(0, d3.bisectLeft(made.weeks, w));
      const cur = () => { const [s, e] = curRange(made.weeks); return [idxOf(s), Math.min(made.weeks.length - 1, idxOf(e))]; };
      const MIN = 8;
      const setIdx = (i0, i1, live) => {
        const n = made.weeks.length - 1;
        i0 = Math.max(0, Math.min(n, i0)); i1 = Math.max(0, Math.min(n, i1));
        if (i1 - i0 < MIN) { if (i0 + MIN <= n) i1 = i0 + MIN; else i0 = i1 - MIN; }
        NR.range = [made.weeks[i0], made.weeks[i1]];
        NR.period = null;
        made.place();
        redraw(live ? LIVE : ['range', ...LIVE]);
      };
      made.place = () => {
        const n = made.weeks.length - 1;
        if (n < 1) return;
        const [i0, i1] = cur();
        const p0 = (i0 / n) * 100, p1 = (i1 / n) * 100;
        hs.style.left = p0 + '%'; he.style.left = p1 + '%';
        win.style.left = p0 + '%'; win.style.width = (p1 - p0) + '%';
        ls.textContent = fmtDate(made.weeks[i0]); le.textContent = fmtDate(made.weeks[i1]);
        hs.setAttribute('aria-valuetext', ls.textContent); he.setAttribute('aria-valuetext', le.textContent);
      };
      const idxAt = (cx) => { const r = nav.getBoundingClientRect(); return Math.round(Math.max(0, Math.min(1, (cx - r.left) / r.width)) * (made.weeks.length - 1)); };
      let drag = null;
      const start = (e, which) => {
        if (made.weeks.length < 2) return;
        e.preventDefault(); e.stopPropagation();
        const [i0, i1] = cur();
        drag = { which, x0: e.clientX, i0, i1 };
        e.currentTarget.setPointerCapture(e.pointerId);
      };
      const move = (e) => {
        if (!drag) return;
        const i = idxAt(e.clientX);
        if (drag.which === 's') setIdx(Math.min(i, drag.i1 - MIN), drag.i1, true);
        else if (drag.which === 'e') setIdx(drag.i0, Math.max(i, drag.i0 + MIN), true);
        else {
          const r = nav.getBoundingClientRect(), n = made.weeks.length - 1, span = drag.i1 - drag.i0;
          const a = Math.max(0, Math.min(n - span, drag.i0 + Math.round(((e.clientX - drag.x0) / r.width) * n)));
          setIdx(a, a + span, true);
        }
      };
      const end = () => { if (drag) { drag = null; redraw(['range', ...LIVE]); } };
      hs.addEventListener('pointerdown', (e) => start(e, 's'));
      he.addEventListener('pointerdown', (e) => start(e, 'e'));
      win.addEventListener('pointerdown', (e) => start(e, 'w'));
      for (const h of [hs, he, win]) { h.addEventListener('pointermove', move); h.addEventListener('pointerup', end); h.addEventListener('pointercancel', end); }
      nav.addEventListener('pointerdown', (e) => {
        if (e.target !== nav && e.target !== rail) return;
        if (made.weeks.length < 2) return;
        const i = idxAt(e.clientX); const [i0, i1] = cur(); const span = i1 - i0, n = made.weeks.length - 1;
        const a = Math.max(0, Math.min(n - span, i - Math.round(span / 2)));
        setIdx(a, a + span);
      });
      const key = (which) => (e) => {
        const step = e.shiftKey ? 13 : 1;
        const dir = e.key === 'ArrowLeft' || e.key === 'ArrowDown' ? -step : e.key === 'ArrowRight' || e.key === 'ArrowUp' ? step : 0;
        if (!dir) return;
        e.preventDefault();
        const [i0, i1] = cur();
        if (which === 's') setIdx(Math.min(i0 + dir, i1 - MIN), i1); else setIdx(i0, Math.max(i1 + dir, i0 + MIN));
      };
      hs.addEventListener('keydown', key('s'));
      he.addEventListener('keydown', key('e'));
      return made;
    },
    update(el, made) {
      const d = wide();
      el.classList.toggle('dash-skeleton', d.status === 'loading');
      made.weeks = ok(d) ? d.data.map((r) => r.week) : [];
      made.place();
    },
  });

  // ---------- freight indices: one small chart per series, two per row ----------
  const SCOPE = { rotterdam: ['all', 'eu'], genoa: ['all', 'eu'], ec_front: ['all', 'eu'], rotterdam_shanghai: ['all', 'eu'], los_angeles: ['all', 'la'], los_angeles_shanghai: ['all', 'la'], shanghai_new_york: ['all', 'la'] };
  const ixRows = () => { const d = wide(); return ok(d) ? rowsIn(d.data) : null; };
  const ixLast = (k) => {
    const d = wide();
    if (!ok(d)) return null;
    const [, l] = firstLast(rowsIn(d.data), k);
    if (l) return { week: l.week, v: l[k] };
    const [, any] = firstLast(d.data, k);
    return any ? { week: any.week, v: any[k] } : null;
  };
  dash.draw('ix_value', (el) => {
    const k = el.dataset.k;
    const l = DREWRY.has(k) ? recentLast(k) : ixLast(k);
    if (!l) { el.textContent = '—'; el.removeAttribute('data-where'); return; }
    el.setAttribute('data-where', 'week=' + l.week);
    el.textContent = fmtVal(k, l.v);
  });
  dash.draw('ix_date', (el) => { const l = DREWRY.has(el.dataset.k) ? recentLast(el.dataset.k) : ixLast(el.dataset.k); el.textContent = l ? fmtDate(l.week) : '—'; });
  dash.draw('ix_chg', (el) => {
    const k = el.dataset.k;
    const rows = ixRows();
    const [f, l] = rows ? firstLast(rows, k) : [null, null];
    el.style.color = '';
    if (!f || !l || f === l) { el.textContent = '—'; return; }
    const pct = (l[k] / f[k] - 1) * 100;
    el.textContent = fmtPct(pct) + (DREWRY.has(k) ? ' ' : ' (' + L().num.format('+,.' + SERIES[k].dec + 'f')(l[k] - f[k]) + ') ') + T().sinceLow(fmtDate(f.week));
    el.style.color = signColor(pct);
  });
  dash.draw('ix_chart', (el) => {
    const d = wide();
    if (notReady(el, d)) return;
    el.replaceChildren();
    const k = el.dataset.k;
    const rows = rowsIn(d.data);
    const W = Math.max(260, Math.floor(el.clientWidth || 560));
    const H = Math.round(Math.max(200, Math.min(290, W * 0.5)));
    const svg = newSvg(el, W, H, label(k) + ' — ' + T().vsStart);
    const pts = rows.map((r) => ({ t: parse(r.week), v: r[k], interp: !!r[k + '_interp'] }));
    const valid = pts.filter(def);
    if (valid.length < 2) {
      note(svg, W, H, k === 'ec_front' ? T().ecSince : T().noData);
      return;
    }
    const base = valid[0].v, last = valid[valid.length - 1];
    const y = d3.scaleLinear().domain(d3.extent([...valid.map((p) => p.v), base])).nice();
    const ticks = y.ticks(Math.max(3, Math.round(H / 55)));
    const ft = L().num.format(',~f');
    const tagTxt = fmtVal(k, last.v);
    const m = { t: LANE + 6, r: Math.max(measure(svg, ticks.map(ft)), measure(svg, [tagTxt], 'nr-tag') + 10) + 12, b: 24, l: 4 };
    const x = d3.scaleUtc().domain([parse(rows[0].week), parse(rows[rows.length - 1].week)]).range([m.l, W - m.r]);
    y.range([H - m.b, m.t]);
    yGrid(svg, y, ticks, ft, m, W, 'right');
    xAxis(svg, x, H, m, W);
    const scopes = SCOPE[k] || ['all'];
    drawBands(svg, x, m, H, W, scopes);
    if (k === 'ec_front') {
      for (let i = 1; i < rows.length; i++) {
        const a = rows[i - 1].ec_contract, b = rows[i].ec_contract;
        if (!a || !b || a === b) continue;
        const X = x(parse(rows[i].week));
        svg.append('line').attr('x1', X).attr('x2', X).attr('y1', H - m.b - 6).attr('y2', H - m.b).style('stroke', COL.ink).style('stroke-width', 1.5).style('opacity', 0.7);
      }
    }
    svg.append('line').attr('x1', m.l).attr('x2', W - m.r).attr('y1', y(base)).attr('y2', y(base)).style('stroke', COL.ink).style('stroke-dasharray', '4 3').style('opacity', 0.5);
    svg.append('path').datum(pts).attr('d', d3.area().defined(def).x((p) => x(p.t)).y0(H - m.b).y1((p) => y(p.v))).style('fill', COL.ink).style('opacity', 0.07);
    svg.append('path').datum(pts).attr('d', d3.line().defined(def).x((p) => x(p.t)).y((p) => y(p.v))).style('fill', 'none').style('stroke', COL.ink).style('stroke-width', 2).style('stroke-linejoin', 'round').style('stroke-linecap', 'round');
    const peak = valid.reduce((a, p) => (p.v > a.v ? p : a), valid[0]);
    if (peak !== last) {
      const px = x(peak.t), anchor = px > W - m.r - 50 ? 'end' : px < m.l + 50 ? 'start' : 'middle';
      svg.append('circle').attr('cx', px).attr('cy', y(peak.v)).attr('r', 3.5).style('fill', COL.ink).style('stroke', COL.card).style('stroke-width', 2);
      svg.append('text').attr('class', 'nr-peak').attr('x', px).attr('y', y(peak.v) - 7).attr('text-anchor', anchor).text('max ' + fmtVal(k, peak.v));
    }
    const before = valid[valid.length - 2];
    const c = last.v > before.v ? COL.up : last.v < before.v ? COL.dn : COL.muted;
    svg.append('circle').attr('cx', x(last.t)).attr('cy', y(last.v)).attr('r', 3.5).style('fill', c).style('stroke', '#fff').style('stroke-width', 1.5);
    const tw = measure(svg, [tagTxt], 'nr-tag') + 10;
    const ty = Math.max(m.t, Math.min(H - m.b - 18, y(last.v) - 9));
    svg.append('rect').attr('x', W - m.r + 2).attr('y', ty).attr('width', tw).attr('height', 18).attr('rx', 2).style('fill', c);
    svg.append('text').attr('class', 'nr-tag').attr('x', W - m.r + 7).attr('y', ty + 9).attr('dy', '0.35em').text(tagTxt);
    addHover(el, svg, {
      x, m, W, H, ts: pts.map((p) => p.t),
      onShow: (i, tip, dot) => {
        const p = pts[i];
        if (!def(p)) { tipRow(tip, COL.sky, label(k), T().na); return; }
        let j = i - 1;
        while (j >= 0 && !def(pts[j])) j--;
        const q = j >= 0 ? pts[j] : null;
        const wow = q && i - j === 1 ? (p.v / q.v - 1) * 100 : null;
        const cc = wow === null ? COL.muted : signColor(wow);
        dot(y(p.v), cc);
        tipRow(tip, cc, T().value, fmtVal(k, p.v) + ' ' + unitC(k) + (p.interp ? ' · ' + T().interp : ''));
        if (wow !== null) tipRow(tip, cc, T().wow, fmtPct(wow));
        tipRow(tip, signColor(p.v - base), T().since(fmtDate(valid[0].t)), fmtPct((p.v / base - 1) * 100));
        if (k === 'ec_front' && rows[i].ec_contract) {
          const prevC = rows[i - 1] && rows[i - 1].ec_contract;
          tipRow(tip, COL.ink, T().contract, rows[i].ec_contract + (prevC && prevC !== rows[i].ec_contract ? ' (' + T().rolled + ' ' + prevC + ')' : ''));
        }
      },
      scopes,
    });
  });

  // ---------- multi-series charts ----------
  const multiChart = (el, keys, colorOf, mode, field, opt = {}) => {
    const d = wide();
    if (notReady(el, d)) return;
    el.replaceChildren();
    const rows = rowsIn(d.data);
    const W = Math.max(280, Math.floor(el.clientWidth || 600));
    const H = Math.round(Math.max(260, Math.min(400, W * 0.42)));
    const svg = newSvg(el, W, H, keys.map(label).join(', ') || T().pick);
    if (!keys.length) { note(svg, W, H, T().pick); return; }
    const uOf = (k) => (mode === 'vs19' || mode === 'yoy' ? '%' : unit(k));
    const units = [...new Set(keys.map(uOf))];
    const hidden = mode === 'dual' ? keys.filter((k) => units.indexOf(uOf(k)) > 1) : [];
    const series = keys.filter((k) => !hidden.includes(k)).map((k) => {
      let base = null;
      const axis = mode === 'dual' ? units.indexOf(uOf(k)) : 0;
      const col = field(k);
      const pts = rows.map((r) => {
        const raw = r[col];
        let v = null;
        if (raw !== null && raw !== undefined) { if (mode === 'pct') { if (base === null) base = raw; v = (raw / base - 1) * 100; } else v = raw; }
        return { t: parse(r.week), v, raw, interp: !!r[k + '_interp'] };
      });
      // the line can show a moving average; the tooltip keeps the real weekly value
      const line = !opt.smooth ? pts : pts.map((p, i) => {
        if (p.v === null) return p;
        const win = pts.slice(Math.max(0, i - opt.smooth + 1), i + 1).filter((q) => q.v !== null);
        return { t: p.t, v: d3.mean(win, (q) => q.v) };
      });
      return { k, axis, color: colorOf(k), pts, line, dashed: axis === 1 };
    });
    const valsOf = (a) => series.filter((s) => s.axis === a).flatMap((s) => s.pts.map((p) => p.v)).filter((v) => v !== null);
    if (!valsOf(0).length && !valsOf(1).length) { note(svg, W, H, T().noData); return; }
    const pctLike = mode === 'pct' || mode === 'vs19' || mode === 'yoy';
    const mk = (vals) => {
      let [lo, hi] = d3.extent(vals.length ? vals : [0, 1]);
      if (pctLike) { lo = Math.min(lo, 0); hi = Math.max(hi, 0); }
      if (lo === hi) { lo -= 1; hi += 1; }
      return d3.scaleLinear().domain([lo, hi]).nice();
    };
    const y0 = mk(valsOf(0));
    const two = mode === 'dual' && units.length > 1;
    const y1 = two ? mk(valsOf(1)) : null;
    const nT = Math.max(3, Math.round(H / 60));
    const fmtAx = pctLike ? (v) => L().num.format(v ? '+,~f' : 'd')(v) + (NR.lang === 'fr' ? ' %' : '%') : L().num.format(',~f');
    const t0 = y0.ticks(nT), t1 = two ? y1.ticks(nT) : [];
    const direct = !two && W >= 640;
    const endW = direct ? measure(svg, series.map((s) => label(s.k)), 'nr-end') + 14 : 0;
    const m = { t: LANE + 30, r: two ? measure(svg, t1.map(L().num.format(',~f'))) + 14 : Math.max(14, endW), b: 26, l: measure(svg, t0.map(fmtAx)) + 10 };
    const x = d3.scaleUtc().domain(d3.extent(rows, (r) => parse(r.week))).range([m.l, W - m.r]);
    y0.range([H - m.b, m.t]);
    if (two) y1.range([H - m.b, m.t]);
    yGrid(svg, y0, t0, fmtAx, m, W, 'left');
    if (two) yGrid(svg, y1, t1, L().num.format(',~f'), m, W, 'right2');
    const title = (xx, anchor, text) => svg.append('text').attr('class', 'nr-axt').attr('x', xx).attr('y', 12).attr('text-anchor', anchor).text(text);
    const fr = NR.lang === 'fr';
    const names = (a) => series.filter((s) => s.axis === a).map((s) => label(s.k)).join(', ');
    if (mode === 'dual') {
      title(0, 'start', '\u2190 ' + (W < 640 ? units[0] : names(0) + ' (' + units[0] + ')'));
      if (two) title(W, 'end', (W < 640 ? units[1] : names(1) + ' (' + units[1] + ', ' + T().dashed + ')') + ' \u2192');
    } else if (opt.smooth && rows.length) {
      const lastW = (fr ? 'semaine ' : 'week ') + (document.querySelector('.ddate')?.dataset.traffic || '');
      title(0, 'start', W < 640 ? (fr ? 'Moy. 4 sem. · ' : '4-wk avg · ') + lastW : (fr ? 'Moyenne sur 4 semaines · dernière publiée : ' : '4-week average · latest week published: ') + lastW);
    } else if (mode === 'pct' && rows.length) {
      title(0, 'start', (fr ? '0 % = niveau du ' : '0 % = level on ') + fmtDate(rows[0].week));
    }
    if (pctLike) svg.append('line').attr('x1', m.l).attr('x2', W - m.r).attr('y1', y0(0)).attr('y2', y0(0)).style('stroke', COL.ink).style('opacity', 0.45);
    xAxis(svg, x, H, m, W);
    drawBands(svg, x, m, H, W);
    const yOf = (s) => (s.axis === 1 ? y1 : y0);
    const DASH = [null, '9 4', '2 4', '10 3 2 3', '5 2', '1 3', '14 4'];
    for (const [si, s] of series.entries()) {
      const ys = yOf(s);
      svg.append('path').datum(s.line).attr('d', d3.line().defined((p) => p.v !== null).x((p) => x(p.t)).y((p) => ys(p.v)))
        .style('fill', 'none').style('stroke', s.color).style('stroke-width', 2.2).style('stroke-linejoin', 'round').style('stroke-linecap', 'round').style('stroke-dasharray', mode === 'dual' ? (s.dashed ? '5 3' : null) : DASH[si % DASH.length]);
    }
    if (direct) {
      const ends = series.map((s) => { const p = [...s.line].reverse().find((q) => q.v !== null); return p ? { s, x: x(p.t), y: yOf(s)(p.v) } : null; }).filter(Boolean).sort((a, b) => a.y - b.y);
      ends.forEach((e, i) => { e.ly = i ? Math.max(e.y, ends[i - 1].ly + 14) : e.y; });
      for (const e of ends) {
        svg.append('circle').attr('cx', e.x).attr('cy', e.y).attr('r', 3.5).style('fill', e.s.color).style('stroke', COL.card).style('stroke-width', 2);
        svg.append('text').attr('class', 'nr-end').attr('x', W - m.r + 9).attr('y', e.ly).attr('dy', '0.32em').style('fill', e.s.color).text(label(e.s.k));
      }
    }
    if (hidden.length) svg.append('text').attr('class', 'nr-note').attr('x', m.l + 6).attr('y', H - m.b - 8).text(T().twoMax + hidden.map(label).join(', '));
    addHover(el, svg, {
      x, m, W, H, ts: rows.map((r) => parse(r.week)),
      onShow: (i, tip, dot) => {
        for (const s of series) {
          const p = s.pts[i];
          let txt = T().na;
          if (p.raw !== null && p.raw !== undefined) {
            dot(yOf(s)(p.v), s.color);
            if (mode === 'pct') txt = fmtVal(s.k, p.raw) + ' ' + unitC(s.k) + ' · ' + fmtPct(p.v);
            else if (mode === 'vs19' || mode === 'yoy') {
              const ships = rows[i][s.k];
              txt = (ships !== null && ships !== undefined ? fmtVal(s.k, ships) + ' ' + unit(s.k) + ' · ' : '') + fmtPct(p.v) + ' ' + (mode === 'yoy' ? 'N-1' : 'vs 2019');
            } else txt = fmtVal(s.k, p.raw) + ' ' + unitC(s.k);
            if (p.interp) txt += ' · ' + T().interp;
          }
          tipRow(tip, s.color, label(s.k), txt, s.dashed);
        }
      },
    });
  };
  dash.draw('cmp_chart', (el) => multiChart(el, CMP.filter((k) => NR.cmp.has(k)), cmpColor, NR.cmpMode, (k) => k));
  dash.draw('st_chart', (el) => multiChart(el, ST.filter((k) => NR.st.has(k)), stColor, NR.stMode === 'ships' ? 'value' : NR.stMode, (k) => (NR.stMode === 'ships' ? k : k + '_' + NR.stMode), { smooth: 4 }));

  // ---------- weekly table ----------
  const tableRows = () => {
    const d = dash.data('weekly_table');
    if (!ok(d)) return null;
    const { col, dir } = NR.sort;
    return d.data.slice().sort((a, b) => {
      const p = a[col], q = b[col];
      const pn = p === null || p === undefined, qn = q === null || q === undefined;
      if (pn && qn) return 0;
      if (pn) return 1;
      if (qn) return -1;
      return (p < q ? -1 : p > q ? 1 : 0) * dir;
    });
  };
  dash.draw('table_body', (tb) => {
    const rows = tableRows();
    if (!rows) { tb.replaceChildren(); return; }
    const frag = document.createDocumentFragment();
    for (const r of rows.slice(0, NR.rows)) {
      const tr = document.createElement('tr');
      tr.dataset.key = r.week;
      const td0 = document.createElement('td'); td0.textContent = fmtDate(r.week); tr.append(td0);
      let lastG = null;
      for (const [k, g, kind] of TCOLS) {
        const td = document.createElement('td');
        td.hidden = !NR.tg.has(g);
        const v = r[k];
        const cls = [];
        if (g !== lastG) cls.push('nr-gap');
        lastG = g;
        if (kind === 'txt') { td.textContent = (NR.lang === 'fr' ? r.event_fr : r.event_en) || ''; cls.push('nr-ev'); }
        else if (kind === 'val') { td.textContent = fmtVal(k, v); if (r[k + '_interp']) cls.push('nr-interp'); }
        else {
          cls.push('nr-wow');
          td.textContent = v === null || v === undefined ? '' : fmtPct(v);
          if (kind === 'pct' && v !== null && v !== undefined) td.style.color = signColor(v);
        }
        td.className = cls.join(' ');
        tr.append(td);
      }
      frag.append(tr);
    }
    tb.replaceChildren(frag);
  });
  dash.draw('table_count', (el) => {
    const rows = tableRows();
    el.textContent = rows ? T().shown(Math.min(NR.rows, rows.length), rows.length) : '—';
  });

  // ---------- what moves freight ----------
  const smallSvg = (el, H, aria) => { const W = Math.max(260, Math.floor(el.clientWidth || 560)); return { W, svg: newSvg(el, W, H, aria) }; };
  const tipBox = (el) => { const t = document.createElement('div'); t.className = 'nr-tip'; t.hidden = true; el.append(t); return t; };
  const placeTip = (tip, X, Y, W) => { tip.hidden = false; const tw = tip.offsetWidth; tip.style.left = (X + 14 + tw > W ? Math.max(0, X - 14 - tw) : X + 14) + 'px'; tip.style.top = Math.max(0, Y - 10) + 'px'; };
  const fmtR = (r) => (r === null || r === undefined ? '—' : L().num.format('+.2f')(r));
  const SAME = '#1E4FD8', OPP = '#E08A00';

  // 1. Early signals: for each indicator, its strongest link with freight 1 to 8 weeks later, next to its link in the same week.
  const LLS = ['ec_front', 'maersk', 'hapag', 'brent', 'heating_oil', 'suez', 'cape'];
  const NM = { en: { ec_front: 'EC futures', maersk: 'Maersk', hapag: 'Hapag-Lloyd', brent: 'Brent', heating_oil: 'Gasoil', suez: 'Suez traffic', cape: 'Cape traffic', rotterdam: 'Rotterdam', genoa: 'Genoa', los_angeles: 'Los Angeles' }, fr: { ec_front: 'Contrat EC', maersk: 'Maersk', hapag: 'Hapag-Lloyd', brent: 'Brent', heating_oil: 'Gazole', suez: 'Trafic Suez', cape: 'Trafic Cap', rotterdam: 'Rotterdam', genoa: 'Gênes', los_angeles: 'Los Angeles' } };
  const nm = (k) => NM[NR.lang][k] || label(k);
  const llSummary = () => {
    const d = dash.data('leadlag');
    if (!ok(d)) return null;
    return LLS.map((s) => {
      const rows = d.data.filter((r) => r.target === NR.llt && r.series === s && r.corr !== null);
      const lead = rows.filter((r) => r.lag >= 1 && r.lag <= 8).reduce((a, r) => (!a || Math.abs(r.corr) > Math.abs(a.corr) ? r : a), null);
      const zero = rows.find((r) => r.lag === 0);
      return { s, lead, zero };
    }).filter((x) => x.lead).sort((a, b) => Math.abs(b.lead.corr) - Math.abs(a.lead.corr));
  };
  dash.draw('ll_chart', (el) => {
    const d = dash.data('leadlag');
    if (notReady(el, d)) return;
    el.replaceChildren();
    const rows = llSummary();
    const rowH = 30, top = 22;
    const H = top + rows.length * rowH + 8;
    const { W, svg } = smallSvg(el, H, T().llAria(label(NR.llt)));
    if (!rows.length) { note(svg, W, H, T().noData); return; }
    const narrow = W < 420;
    const lw = measure(svg, rows.map((r) => nm(r.s)), 'nr-rowlab') + 12;
    const vw = measure(svg, [...rows.map((r) => T().llVal(fmtR(r.lead.corr), r.lead.lag, narrow)), T().llNone], 'nr-tick') + 12;
    const lim = Math.max(0.4, d3.max(rows, (r) => Math.max(Math.abs(r.lead.corr), Math.abs((r.zero && r.zero.corr) || 0))));
    const x = d3.scaleLinear().domain([0, lim]).range([lw, W - vw]);
    for (const t of x.ticks(narrow ? 2 : 4)) {
      svg.append('line').attr('x1', x(t)).attr('x2', x(t)).attr('y1', top - 4).attr('y2', H - 6).style('stroke', COL.line);
      svg.append('text').attr('class', 'nr-tick').attr('x', x(t)).attr('y', top - 8).attr('text-anchor', 'middle').text(L().num.format('.1f')(t));
    }
    const tip = tipBox(el);
    rows.forEach((r, i) => {
      const yy = top + i * rowH;
      const weak = Math.abs(r.lead.corr) < 0.1;
      const col = weak ? COL.sky : r.lead.corr >= 0 ? SAME : OPP;
      const g = svg.append('g');
      g.append('rect').attr('x', 0).attr('y', yy).attr('width', W).attr('height', rowH).style('fill', 'transparent');
      g.append('text').attr('class', 'nr-rowlab').attr('x', lw - 8).attr('y', yy + rowH / 2).attr('dy', '0.32em').attr('text-anchor', 'end').text(nm(r.s));
      g.append('rect').attr('x', x(0)).attr('y', yy + 8).attr('width', Math.max(1, x(Math.abs(r.lead.corr)) - x(0))).attr('height', rowH - 16).attr('rx', 2).style('fill', col);
      if (r.zero && r.zero.corr !== null) {
        const zx = x(Math.min(lim, Math.abs(r.zero.corr)));
        g.append('line').attr('x1', zx).attr('x2', zx).attr('y1', yy + 4).attr('y2', yy + rowH - 4).style('stroke', COL.ink).style('stroke-width', 2);
      }
      g.append('text').attr('class', 'nr-tick').attr('x', W - vw + 8).attr('y', yy + rowH / 2).attr('dy', '0.32em').style('fill', weak ? COL.muted : COL.ink).style('font-weight', weak ? 400 : 600)
        .text(weak ? T().llNone : T().llVal(fmtR(r.lead.corr), r.lead.lag, narrow));
      g.on('pointerenter', () => {
        tip.replaceChildren();
        const h = document.createElement('div'); h.className = 'nr-tip-h'; h.textContent = label(r.s) + ' → ' + label(NR.llt); tip.append(h);
        tipRow(tip, col, T().lagLabel(r.lead.lag), fmtR(r.lead.corr));
        tipRow(tip, COL.ink, T().lagLabel(0), fmtR(r.zero && r.zero.corr));
        tipRow(tip, COL.muted, T().weeksN, String(r.lead.n));
        placeTip(tip, x(Math.abs(r.lead.corr)), yy, W);
      }).on('pointerleave', () => { tip.hidden = true; });
    });
  });
  dash.draw('ll_take', (el) => {
    const rows = llSummary();
    const best = rows && rows.find((r) => r.lead.corr > 0);
    el.textContent = best ? T().llTake(label(best.s), label(NR.llt), best.lead.lag, fmtR(best.lead.corr), fmtR(best.zero && best.zero.corr)) : '—';
  });

  // 2. Crisis by crisis: correlation of weekly changes with the chosen freight index, one column per period.
  const CXP = ['pre', 'covid', 'post', 'redsea', 'all'];
  const CXK = ['rotterdam', 'genoa', 'ec_front', 'brent', 'heating_oil', 'maersk', 'hapag'];
  const cxColor = (r) => (r === null || r === undefined ? 'transparent' : r >= 0 ? d3.interpolateRgb(COL.card, SAME)(Math.min(1, r) * 0.85) : d3.interpolateRgb(COL.card, OPP)(Math.min(1, -r) * 0.85));
  dash.draw('cx_body', (tb) => {
    const d = dash.data('corr_matrix');
    if (!ok(d)) { tb.replaceChildren(); return; }
    const frag = document.createDocumentFragment();
    for (const b of CXK.filter((k) => k !== NR.cxt)) {
      const tr = document.createElement('tr');
      tr.dataset.key = b;
      const th = document.createElement('td'); th.textContent = nm(b); tr.append(th);
      for (const p of CXP) {
        const cell = d.data.find((q) => q.period === p && q.a === NR.cxt && q.b === b);
        const r = cell ? cell.corr : null;
        const td = document.createElement('td');
        td.className = 'nr-cx';
        td.textContent = r === null || r === undefined ? '—' : L().num.format('+.2f')(r);
        td.style.background = cxColor(r);
        td.style.color = r !== null && r !== undefined && Math.abs(r) > 0.55 ? '#fff' : r === null || r === undefined ? COL.muted : COL.ink;
        td.title = cell ? T().weeksN + ': ' + cell.n : '';
        tr.append(td);
      }
      frag.append(tr);
    }
    tb.replaceChildren(frag);
  });
  dash.draw('cx_take', (el) => {
    const d = dash.data('corr_matrix');
    if (!ok(d)) { el.textContent = '—'; return; }
    const g = (p, b) => { const c = d.data.find((q) => q.period === p && q.a === NR.cxt && q.b === b); return c ? c.corr : null; };
    const other = NR.cxt === 'rotterdam' ? 'genoa' : 'rotterdam';
    el.textContent = T().cxTake(label(NR.cxt), label(other), fmtR(g('all', other)), fmtR(g('all', 'brent')), fmtR(g('redsea', 'ec_front')));
  });

  // 3. Traffic and price over time since 2023: ships vs 2019 (left axis) against Shanghai -> Rotterdam (right axis).
  dash.draw('sc_chart', (el) => {
    const d = wide();
    if (notReady(el, d)) return;
    el.replaceChildren();
    const k = NR.scx + '_vs19';
    const rows = d.data.filter((r) => r.week >= '2023-01-01');
    const H = 390;
    const { W, svg } = smallSvg(el, H, label(NR.scx) + ' vs Rotterdam');
    const tr = rows.map((r) => ({ t: parse(r.week), v: r[k] }));
    const pr = rows.map((r) => ({ t: parse(r.week), v: r.rotterdam }));
    if (tr.filter(def).length < 5) { note(svg, W, H, T().noData); return; }
    const fr = NR.lang === 'fr';
    const yP = d3.scaleLinear().domain([0, d3.max(pr.filter(def), (p) => p.v)]).nice();
    const yT = d3.scaleLinear().domain(d3.extent([...tr.filter(def).map((p) => p.v), 0])).nice();
    const fT = (v) => L().num.format(v ? '+~f' : 'd')(v) + (NR.lang === 'fr' ? ' %' : '%');
    const fP = L().num.format(',~f');
    const tP = yP.ticks(4), tT = yT.ticks(3);
    const m = { t: LANE + 24, r: 14, b: 26, l: Math.max(measure(svg, tP.map(fP)), measure(svg, tT.map(fT))) + 10 };
    const x = d3.scaleUtc().domain(d3.extent(rows, (r) => parse(r.week))).range([m.l, W - m.r]);
    const split = m.t + Math.round((H - m.b - m.t) * 0.56);
    yP.range([split - 14, m.t]); yT.range([H - m.b, split + 24]);
    yGrid(svg, yP, tP, fP, m, W, 'left');
    yGrid(svg, yT, tT, fT, m, W, 'left');
    xAxis(svg, x, H, m, W);
    drawBands(svg, x, m, H, W, ['all', 'eu']);
    const ttl = (yy, text) => svg.append('text').attr('class', 'nr-axt').attr('x', 0).attr('y', yy).text(text);
    ttl(12, fr ? 'Prix Shanghai–Rotterdam (indice, 2019 = 100)' : 'Shanghai–Rotterdam price (index, 2019 = 100)');
    ttl(split + 12, fr ? 'Navires ' + label(NR.scx) + ', écart à 2019' : label(NR.scx) + ' ships, gap to 2019');
    svg.append('path').datum(pr).attr('d', d3.area().defined(def).x((p) => x(p.t)).y0(yP(0)).y1((p) => yP(p.v))).style('fill', COL.ink).style('opacity', 0.07);
    svg.append('path').datum(pr).attr('d', d3.line().defined(def).x((p) => x(p.t)).y((p) => yP(p.v))).style('fill', 'none').style('stroke', COL.ink).style('stroke-width', 2.2).style('stroke-linejoin', 'round');
    for (const [sign, color] of [[1, COL.dn], [-1, COL.up]]) {
      svg.append('path').datum(tr).attr('d', d3.area().defined(def).x((p) => x(p.t)).y0(yT(0)).y1((p) => yT(sign * Math.max(0, sign * p.v)))).style('fill', color).style('opacity', 0.55);
    }
    svg.append('line').attr('x1', m.l).attr('x2', W - m.r).attr('y1', yT(0)).attr('y2', yT(0)).style('stroke', COL.ink).style('opacity', 0.5);
    addHover(el, svg, {
      x, m, W, H, ts: rows.map((r) => parse(r.week)),
      onShow: (i, tip, dot) => {
        const a = tr[i], b = pr[i];
        if (def(b)) { dot(yP(b.v), COL.ink); tipRow(tip, COL.ink, 'Shanghai–Rotterdam', fmtVal('rotterdam', b.v) + ' ' + unitC('rotterdam')); }
        if (def(a)) { dot(yT(a.v), a.v < 0 ? COL.up : COL.dn); tipRow(tip, a.v < 0 ? COL.up : COL.dn, T().scTip(label(NR.scx)), fmtPct(a.v)); }
        const ships = rows[i][NR.scx];
        if (ships !== null && ships !== undefined) tipRow(tip, COL.muted, unit(NR.scx), fmtVal(NR.scx, ships));
      },
      scopes: ['all', 'eu'],
    });
  });
  dash.draw('sc_take', (el) => {
    const d = dash.data('traffic_price');
    const r = ok(d) ? d.data.find((q) => q.strait === NR.scx) : null;
    el.textContent = r && r.corr !== null ? T().scTake(label(NR.scx), r.corr, fmtR(r.corr)) : '—';
  });

  dash.draw('ev_body', (tb) => {
    const d = dash.data('event_moves');
    if (!ok(d)) { tb.replaceChildren(); return; }
    const order = { rotterdam: 0, genoa: 1, ec_front: 2, los_angeles: 3 };
    const rows = d.data.slice().sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : order[a.index] - order[b.index]));
    const frag = document.createDocumentFragment();
    let lastDate = null;
    for (const r of rows) {
      const tr = document.createElement('tr');
      tr.dataset.key = r.id;
      if (r.date !== lastDate) tr.className = 'nr-evrow';
      const cells = [r.date !== lastDate ? (NR.lang === 'fr' ? r.event_fr : r.event_en) : '', r.date !== lastDate ? fmtDate(r.date) : '', label(r.index), fmtVal(r.index, r.base) + ' ' + unitC(r.index)];
      lastDate = r.date;
      cells.forEach((t, i) => { const td = document.createElement('td'); td.textContent = t; if (i === 0) td.className = 'nr-evname'; tr.append(td); });
      for (const h of ['h1', 'h4', 'h12']) {
        const td = document.createElement('td');
        const v = r[h];
        td.textContent = v === null || v === undefined ? '' : fmtPct(v);
        if (v !== null && v !== undefined) { td.style.color = signColor(v); td.style.background = v > 0 ? 'rgba(198,40,40,' + Math.min(0.22, Math.abs(v) / 300) + ')' : 'rgba(0,121,107,' + Math.min(0.22, Math.abs(v) / 300) + ')'; }
        td.className = 'nr-wow';
        tr.append(td);
      }
      frag.append(tr);
    }
    tb.replaceChildren(frag);
  });
})();
