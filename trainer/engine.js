/* Input state is independent of rendering and works with IME/dead-key input. */
(function () {
  class Engine {
    constructor(text, options, update, finish) { this.chars = Array.from(text); this.options = options; this.update = update; this.finish = finish; this.pos = 0; this.attempts = 0; this.correct = 0; this.errors = {}; this.marks = []; this.events = []; this.started = 0; this.done = false; this.dead = false; this.timer = null; }
    begin() { if (this.started) return; this.started = Date.now(); if (this.options.seconds) this.timer = setTimeout(() => this.end(), this.options.seconds * 1000); }
    key(char) {
      if (this.done || !char) return; this.begin();
      for (const c of Array.from(char.normalize('NFC'))) {
        if (this.pos >= this.chars.length) break;
        const expected = this.chars[this.pos], ok = c === expected; this.attempts++; if (ok) this.correct++; else this.errors[expected] = (this.errors[expected] || 0) + 1;
        this.events.push({ t: Date.now() - this.started, c, ok, expected });
        if (ok || !this.options.stop) { this.marks[this.pos] = ok ? 'correct' : 'incorrect'; this.pos++; }
        this.dead = false; this.update(this, ok);
        if (this.pos >= this.chars.length) { this.end(); break; }
      }
    }
    end() { if (this.done) return; this.done = true; clearTimeout(this.timer); const seconds = Math.max((Date.now()-this.started)/1000, .001); this.finish({ seconds, wpm: Math.round(this.correct / 5 / (seconds / 60)), accuracy: this.attempts ? Math.round(100*this.correct/this.attempts) : 0, errors: this.errors, events: this.events, correct: this.correct, attempts: this.attempts }); }
    dispose() { clearTimeout(this.timer); this.done = true; }
  }
  window.TypingEngine = Engine;
})();
