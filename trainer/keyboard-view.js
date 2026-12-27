(function () {
  const model = window.CorneModel, stagger = [.3, .3, .1, 0, .1, .2];
  const names = { 'L-pinky': 'meñique izquierdo', 'L-ring': 'anular izquierdo', 'L-middle': 'medio izquierdo', 'L-index': 'índice izquierdo', 'L-thumb': 'pulgar izquierdo', 'R-pinky': 'meñique derecho', 'R-ring': 'anular derecho', 'R-middle': 'medio derecho', 'R-index': 'índice derecho', 'R-thumb': 'pulgar derecho' };
  function nice(key) { const [row, i] = key.split('-'); const value = model.layout.layers[0][row][+i]; return model.label(value).toUpperCase(); }
  function hint(char, stepIndex) {
    const sequence = model.resolve(char); if (!sequence) return 'Este carácter no está disponible en el layout.';
    const step = sequence[stepIndex || 0], parts = [];
    if (step.hold) parts.push('Mantén pulgar medio ' + (step.hold === 'th-1' ? 'izquierdo (Números)' : 'derecho (Símbolos)'));
    if (step.toggle) parts.push('Activa ' + model.layout.layers[step.layer].name + ' con el pulgar medio izquierdo');
    if (step.shift) parts.push('Mantén ⇧ con el ' + names[model.finger(step.shift)]);
    parts.push((step.dead ? 'toca la tecla muerta ´' : 'toca ' + nice(step.key)) + ' con el dedo ' + names[model.finger(step.key)]);
    return parts.join(' + ') + (sequence.length > 1 ? ' · paso ' + ((stepIndex || 0) + 1) + ' de ' + sequence.length : '');
  }
  function render(container, char, stepIndex, heat) {
    const sequence = model.resolve(char || ''), step = sequence && sequence[stepIndex || 0], layer = model.layout.layers[step ? step.layer : 0], base = model.layout.layers[0];
    const board = document.createElement('div'); board.className = 'board'; board.setAttribute('aria-label', 'Teclado Corne: ' + layer.name);
    model.rows.forEach(row => base[row].forEach((_, i) => {
      let x, y, h = 1;
      if (row === 'th') { const thumbs = [[4,3.7],[5,3.7],[6,3.2],[9.6,3.2],[10.6,3.7],[11.6,3.7]]; [x,y] = thumbs[i]; if (i === 2 || i === 3) h = 1.5; }
      else { const r = +row[1]; x = i < 6 ? i : 10.6 + i - 6; y = r + (i < 6 ? stagger[i] : stagger[11-i]); }
      const key = row + '-' + i, value = layer[row][i] == null ? base[row][i] : layer[row][i];
      const el = document.createElement('div'); el.className = 'key'; el.style.left = (x / 16.6 * 100) + '%'; el.style.top = (y / 4.8 * 100) + '%'; el.style.width = (0.94 / 16.6 * 100) + '%'; el.style.height = ((h - .06) / 4.8 * 100) + '%';
      el.textContent = model.label(value) || '·'; if (el.textContent.length > 6) el.classList.add('long-label'); el.title = names[model.finger(key)] || '';
      if (step && step.key === key) el.classList.add('next-key');
      if (step && (step.hold === key || step.shift === key || step.toggle === key)) el.classList.add('held-key');
      if (heat && heat[key] && heat[key].total) { const ratio = heat[key].wrong / heat[key].total; el.style.backgroundColor = 'rgba(248,113,113,' + (.15 + ratio * .65) + ')'; el.title += ' · ' + Math.round((1-ratio)*100) + '% precisión'; }
      board.appendChild(el);
    }));
    container.replaceChildren(board);
  }
  function hands(container, char, stepIndex) {
    const seq = model.resolve(char || ''), step = seq && seq[stepIndex || 0], active = step ? [model.finger(step.key), step.hold && model.finger(step.hold), step.shift && model.finger(step.shift)] : [];
    const svg = document.createElementNS('http://www.w3.org/2000/svg','svg'); svg.setAttribute('viewBox','0 0 320 120'); svg.setAttribute('role','img'); svg.setAttribute('aria-label','Dedos destacados para la siguiente tecla');
    ['L','R'].forEach((side, hand) => {
      const fingers = hand ? ['thumb','index','middle','ring','pinky'] : ['pinky','ring','middle','index','thumb'];
      fingers.forEach((finger, i) => { const rect = document.createElementNS(svg.namespaceURI,'rect'); const heights = [48,67,78,65,45], x = hand * 170 + i * 27, height = heights[i]; rect.setAttribute('x', x); rect.setAttribute('y', 88-height); rect.setAttribute('width',22); rect.setAttribute('height',height+20); rect.setAttribute('rx',11); rect.setAttribute('class', active.includes(side+'-'+finger) ? 'finger active '+finger : 'finger'); svg.appendChild(rect); });
    }); container.replaceChildren(svg);
  }
  window.KeyboardView = { render, hands, hint };
})();
