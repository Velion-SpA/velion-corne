// Single source of truth for the Corne layout. Loaded with a classic <script> tag
// (works over file://) by mockup.html and the typing trainer; the QMK keymap is
// written to match it.
//
// Key positions per layer:
//   r0, r1, r2: 12 keys each, left half left-to-right then right half left-to-right.
//   th: 6 thumb keys: L outer, L middle, L inner (1.5u, under the OLED),
//                     R inner (1.5u, under the OLED), R middle, R outer.
// Key values:
//   null            transparent: falls through to the base layer key.
//   ""              no function.
//   "x"             types that character (label = character).
//   { label, out?, hold?, holdOut?, dead?, combo?, tap?, holdLayer?, kind? }
//     out       character typed on tap (omitted for non-printing keys).
//     hold      label of the function while held (tap-hold key).
//     dead      true for macOS dead keys (´ then a vowel makes á).
//     combo     macOS shortcut it sends, e.g. "⌘⇧4".
//     tap       layer key: layer index a tap toggles to.
//     holdLayer layer key: layer index active while held.
//     kind      "mod" | "nav" | "fn" | "media" | "rgb" | "boot" | "layer" | "system".
(function () {
  const mod = (label, hold) => ({ label, kind: "mod", ...(hold ? { hold } : {}) });
  const nav = (label, combo) => ({ label, kind: "nav", ...(combo ? { combo } : {}) });
  const fn = (label) => ({ label, kind: "fn" });
  const sys = (label, combo) => ({ label, combo, kind: "system" });
  const media = (label) => ({ label, kind: "media" });
  const rgb = (label) => ({ label, kind: "rgb" });
  const layerKey = (label, tap, holdLayer, hold) => ({ label, tap, holdLayer, hold, kind: "layer" });

  const LEFT_LAYER = (tapTo, tapLabel) => layerKey(tapLabel, tapTo, 4, "Números");
  const RIGHT_LAYER = (tapTo, tapLabel) => layerKey(tapLabel, tapTo, 5, "Símbolos");

  const layers = [
    {
      id: "base", name: "Base", color: "#8b93a7", access: { type: "default" },
      description: "QWERTY con Ñ. Mantén ⇧ izquierdo solo (~0,5 s) y suelta para activar/desactivar Bloq Mayús.",
      r0: [{ label: "Tab", out: "\t", kind: "mod" }, "q", "w", "e", "r", "t", "y", "u", "i", "o", "p", mod("⌫")],
      r1: [mod("Ctrl"), "a", "s", "d", "f", "g", "h", "j", "k", "l", "ñ", { label: "´", dead: true, kind: "dead" }],
      r2: [{ label: "⇧", hold: "Bloq Mayús", kind: "mod" }, "z", "x", "c", "v", "b", "n", "m", ",", ".", "-", mod("⇧")],
      th: [mod("⌘"), LEFT_LAYER(1, "Navegación"), { label: "Space", out: " " }, { label: "Enter", out: "\n" }, RIGHT_LAYER(2, "Sistema"), mod("⌥")],
    },
    {
      id: "nav", name: "Capa 1 — Navegación", color: "#38bdf8",
      access: { type: "toggle", from: 0, key: "th1", note: "Toca el pulgar medio izquierdo" },
      description: "Flechas en I J K L. Inicio/Fin de línea = ⌘← / ⌘→ (en Mac Home/End no mueven el cursor en la mayoría de las apps).",
      r0: [{ label: "Esc", kind: "nav" }, "!", "@", "#", "$", "%", nav("Re Pág"), nav("Inicio línea", "⌘←"), nav("↑"), nav("Fin línea", "⌘→"), nav("Supr"), nav("⌫")],
      r1: [null, "&", "|", "\\", "~", "^", nav("Av Pág"), nav("←"), nav("↓"), nav("→"), null, null],
      r2: [null, "`", "\"", "'", ";", ":", nav("Palabra ←", "⌥←"), nav("Palabra →", "⌥→"), nav("Inicio doc", "⌘↑"), nav("Fin doc", "⌘↓"), null, null],
      th: [null, LEFT_LAYER(0, "Base"), null, null, RIGHT_LAYER(3, "Capa 3"), null],
    },
    {
      id: "system", name: "Capa 2 — Sistema", color: "#c084fc",
      access: { type: "toggle", from: 0, key: "th4", note: "Toca el pulgar medio derecho" },
      description: "F1–F12, capturas de pantalla, atajos de macOS, multimedia y la tecla BOOT.",
      r0: [{ label: "BOOT", kind: "boot" }, fn("F1"), fn("F2"), fn("F3"), fn("F4"), fn("F5"), fn("F6"), fn("F7"), fn("F8"), fn("F9"), fn("F10"), fn("F11")],
      r1: [sys("Captura área", "⌘⇧4"), sys("Captura pantalla", "⌘⇧3"), sys("Capturar / grabar", "⌘⇧5"), sys("Área → portapapeles", "⌘⌃⇧4"), sys("Spotlight", "⌘Space"), sys("Emojis", "⌘⌃Space"),
           sys("Mission Control"), sys("Launchpad"), media("☀ −"), media("☀ +"), sys("Bloquear", "⌘⌃Q"), fn("F12")],
      r2: [sys("Deshacer", "⌘Z"), sys("Cortar", "⌘X"), sys("Copiar", "⌘C"), sys("Pegar", "⌘V"), sys("Rehacer", "⌘⇧Z"), sys("Pegar sin formato", "⌘⌥⇧V"),
           media("⏮"), media("⏯"), media("⏭"), media("🔉"), media("🔊"), media("🔇")],
      th: [null, LEFT_LAYER(3, "Capa 3"), null, null, RIGHT_LAYER(0, "Base"), null],
    },
    {
      id: "numpad", name: "Capa 3 — Numpad fijo + luces", color: "#f59e0b",
      access: { type: "toggle", from: [1, 2], note: "Desde Capa 1 toca el pulgar medio derecho, o desde Capa 2 el izquierdo" },
      description: "Numpad fijo en la mano izquierda (0 en el pulgar grande) para tipear muchos números seguidos. Controles de las luces a la derecha.",
      r0: [null, "*", "7", "8", "9", "-", rgb("Luces on/off"), rgb("Efecto ←"), rgb("Efecto →"), "", "", ""],
      r1: [null, "/", "4", "5", "6", "+", rgb("Color ←"), rgb("Color →"), rgb("Brillo −"), rgb("Brillo +"), "", ""],
      r2: [null, ".", "1", "2", "3", "=", rgb("Satur. −"), rgb("Satur. +"), rgb("Veloc. −"), rgb("Veloc. +"), "", ""],
      th: [",", LEFT_LAYER(0, "Base"), "0", null, RIGHT_LAYER(0, "Base"), null],
    },
    {
      id: "numbers", name: "Números (mantener)", color: "#34d399",
      access: { type: "hold", key: "th1", note: "Mantén el pulgar medio izquierdo; al soltar vuelves" },
      description: "Mientras mantienes el pulgar medio izquierdo: numpad en la mano derecha, 0 en el pulgar grande derecho.",
      r0: [null, null, null, null, null, null, "*", "7", "8", "9", "-", null],
      r1: [null, null, null, null, null, null, "/", "4", "5", "6", "+", "="],
      r2: [null, null, null, null, null, null, ",", "1", "2", "3", ".", null],
      th: [null, { label: "Números", kind: "layer", held: true }, null, "0", null, null],
    },
    {
      id: "symbols", name: "Símbolos (mantener)", color: "#fb7185",
      access: { type: "hold", key: "th4", note: "Mantén el pulgar medio derecho; al soltar vuelves" },
      description: "Mientras mantienes el pulgar medio derecho: signos y paréntesis en la mano izquierda.",
      r0: [null, "¡", "!", "¿", "?", "@", null, null, null, null, null, null],
      r1: [null, "<", ">", "(", ")", "_", null, null, null, null, null, null],
      r2: [null, "{", "}", "[", "]", "°", null, null, null, null, null, null],
      th: [null, null, null, null, { label: "Símbolos", kind: "layer", held: true }, null],
    },
  ];

  // Finger per column (0..11 across both halves) and per thumb key.
  const fingers = {
    cols: ["L-pinky", "L-pinky", "L-ring", "L-middle", "L-index", "L-index", "R-index", "R-index", "R-middle", "R-ring", "R-pinky", "R-pinky"],
    th: ["L-thumb", "L-thumb", "L-thumb", "R-thumb", "R-thumb", "R-thumb"],
  };
  // Home position: index fingers rest on F and J.
  const home = { left: ["r1", 1, 4], right: ["r1", 7, 10] };

  window.CORNE_LAYOUT = { version: 2, keyboard: "crkbd/rev1", hostLayout: "macOS Latin American", layers, fingers, home };
})();
