/* Ordered lessons: each unit unlocks one lesson at a time. */
(function () {
  const units = [
    ['Fila central', ['asdf jklñ asdf jklñ', 'aa ss dd ff jj kk ll ññ', 'asdf fdsa jklñ ñlkj']],
    ['Fila superior', ['qwer tyui op qwer tyui op', 'que rio por quiere', 'tu equipo quiere otro']],
    ['Fila inferior', ['zxcv bnm zxcv bnm', 'ven vamos con calma', 'un buen camino comienza']],
    ['Pulgares', ['a a a\ns s s\nd d d', 'hola mundo\nhola corne', 'una linea\notra linea\nuna mas']],
    ['Mayúsculas', ['A S D F J K L Ñ', 'Ana mira La Luna', 'Camila y Jose van al Mercado']],
    ['Puntos y tildes', ['a, e. i-o a, e. i-o', 'á é í ó ú á é í ó ú', 'mamá, café. música, limón.']],
    ['La Ñ', ['ñ ñ ñ Ñ Ñ Ñ', 'niño niña mañana año', 'Ñuñoa, España y otoño.']],
    ['Números', ['123 456 789 0', '147 258 369 0', '2024 123 456 789']],
    ['Símbolos al mantener', ['() [] {} <>', '¡hola! ¿cómo? @usuario', 'a_b (x) [y] {z}']],
    ['Símbolos de Capa 1', ['# $ % & | \\', '^ ~ ` " \' ; :', 'dato: "sí"; x & y | z']],
    ['Flechas', ['↑ ↓ ← →', '↑ ↑ ↓ ↓ ← →', '← ↑ → ↓ ← ↑ → ↓']],
    ['Palabras', ['casa mesa agua pan amigo', 'bicicleta parque ventana nube', 'desayuno trabajo familia música']],
    ['Frases cotidianas', ['Hoy tomamos once en casa.', '¿Vamos a caminar por el barrio?', 'Mañana llevo pan y palta.']],
    ['Párrafos', ['La mañana está tranquila. Preparo café y abro la ventana. El aire fresco entra a la casa.', 'Después del trabajo nos juntamos en la plaza. Cada persona trae algo rico para compartir.', 'En el sur llueve de repente, pero siempre aparece un momento para salir y mirar el paisaje.']],
    ['Código', ['if (x > 0) { x = x - 1; }', 'const saludo = "hola";\nprint(saludo);', 'for (i = 0; i < 10; i++) {\n  print(i);\n}']]
  ];
  const lessons = [];
  units.forEach((unit, u) => unit[1].forEach((text, j) => lessons.push({ id: lessons.length + 1, unit: unit[0], title: unit[0] + ' · ' + (j + 1), text, goal: 12 + Math.floor(u * 1.5) })));
  window.CorneLessons = { units, lessons };
})();
