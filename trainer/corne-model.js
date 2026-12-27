/* Resolve outputs from the shared layout, preferring base, held layers, then toggles. */
(function () {
  const layout = window.CORNE_LAYOUT, layers = layout.layers, index = Object.create(null);
  const rows = ['r0', 'r1', 'r2', 'th'];
  function position(row, i) { return row + '-' + i; }
  function finger(key) { const [row, n] = key.split('-'); return row === 'th' ? layout.fingers.th[+n] : layout.fingers.cols[+n]; }
  function label(value) { return typeof value === 'string' ? value : value && value.label || ''; }
  function put(char, step) { if (char && !index[char]) index[char] = [step]; }
  const order = [0].concat(layers.map((l, i) => i).filter(i => layers[i].access.type === 'hold'), layers.map((l, i) => i).filter(i => layers[i].access.type === 'toggle'));
  order.forEach(i => {
    const layer = layers[i];
    rows.forEach(row => layer[row].forEach((value, n) => {
      if (value == null || value === '') return;
      const key = position(row, n), access = layer.access;
      const step = { key, layer: i, hold: access.type === 'hold' ? access.key.replace('th', 'th-') : null, toggle: access.type === 'toggle' ? (access.key || '').replace('th', 'th-') : null };
      if (typeof value === 'string') put(value, step);
      else {
        if (value.out) put(value.out, step);
        if (value.dead) put('´', Object.assign({ dead: true }, step));
        if (value.kind === 'nav' && ['↑', '↓', '←', '→'].includes(value.label)) put(value.label, step);
      }
    }));
  });
  function resolve(char) {
    if (index[char]) return index[char].map(x => Object.assign({}, x));
    const normalized = char.normalize('NFD');
    if (normalized.length === 2 && normalized[1] === '\u0301' && index['´']) {
      const next = resolve(normalized[0]);
      return next ? [Object.assign({}, index['´'][0])].concat(next) : null;
    }
    const lower = char.toLocaleLowerCase('es');
    if (lower !== char && index[lower]) {
      const step = Object.assign({}, index[lower][0]);
      step.shift = finger(step.key).startsWith('L-') ? 'r2-11' : 'r2-0';
      return [step];
    }
    return null;
  }
  window.CorneModel = { layout, rows, finger, label, resolve };
})();
