(function () {
  const lines = [];
  function test(name, fn) {
    try { if (!fn()) throw new Error('assertion failed'); lines.push('PASS ' + name); }
    catch (error) { lines.push('FAIL ' + name + ': ' + error.message); }
  }
  const resolve = c => window.CorneModel.resolve(c);
  test('a: base sin mantener', () => { const x = resolve('a')[0]; return x.layer === 0 && !x.hold && x.key === 'r1-1'; });
  test('A: Shift derecho', () => { const x = resolve('A')[0]; return x.layer === 0 && x.shift === 'r2-11'; });
  test('7: Números, pulgar izquierdo y mano derecha', () => { const x = resolve('7')[0]; return x.layer === 4 && x.hold === 'th-1' && x.key === 'r0-7'; });
  test('(: Símbolos, pulgar derecho y mano izquierda', () => { const x = resolve('(')[0]; return x.layer === 5 && x.hold === 'th-4' && x.key === 'r1-3'; });
  test('á: tecla muerta y a', () => { const x = resolve('á'); return x.length === 2 && x[0].dead && x[0].key === 'r1-11' && x[1].key === 'r1-1'; });
  test('@: prefiere Símbolos sobre Capa 1', () => { const x = resolve('@')[0]; return x.layer === 5 && x.hold === 'th-4'; });
  test('todas las lecciones tienen caracteres resolubles', () => window.CorneLessons.lessons.every(l => Array.from(l.text).every(c => !!resolve(c))));
  test('hay al menos 40 lecciones', () => window.CorneLessons.lessons.length >= 40);
  test('modo detener: error no avanza y acierto termina', () => { let result; const e = new TypingEngine('a', {stop:true}, () => {}, r => { result = r; }); e.key('b'); const stayed = e.pos === 0 && e.errors.a === 1; e.key('a'); return stayed && result.correct === 1 && result.attempts === 2 && result.accuracy === 50; });
  test('modo continuar: error avanza', () => { let result; const e = new TypingEngine('a', {stop:false}, () => {}, r => { result = r; }); e.key('b'); return e.pos === 1 && result.accuracy === 0 && result.events[0].expected === 'a'; });
  test('tilde compuesta cuenta como un carácter', () => { let result; const e = new TypingEngine('á', {stop:true}, () => {}, r => { result = r; }); e.key('a\u0301'); return result.correct === 1 && result.attempts === 1; });
  test('flechas se resuelven en I J K L', () => ['↑','←','↓','→'].map(c => resolve(c)[0].key).join(',') === 'r0-8,r1-7,r1-8,r1-9');
  test('paquete de hora WebHID: 32 bytes sin report ID', () => { const expected = [7, 0, 1, 13, 5, 9, ...Array(26).fill(0)]; const packet = CorneHid.timePacket(new Date(2025, 0, 2, 13, 5, 9)); return packet instanceof Uint8Array && packet.length === 32 && expected.every((byte, i) => packet[i] === byte); });
  test('sin WebHID: mensaje explica navegadores y archivo local', () => { const message = CorneHid.unsupportedMessage(undefined); return /Chrome/.test(message) && /Edge/.test(message) && /Safari/.test(message) && /Firefox/.test(message) && /archivo local/.test(message); });
  document.getElementById('results').textContent = lines.join('\n');
})();
