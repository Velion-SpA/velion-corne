#!/usr/bin/env node
// Check the source keymap against the approved layout and macOS Latin American map.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import vm from 'node:vm';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const context = { window: {} };
vm.runInNewContext(readFileSync(resolve(root, 'layout.js'), 'utf8'), context);
const layers = context.window.CORNE_LAYOUT.layers;
const source = readFileSync(resolve(root, 'firmware/velion/keymap.c'), 'utf8');
const config = readFileSync(resolve(root, 'firmware/velion/config.h'), 'utf8');
const defineNumber = (name) => {
  const match = config.match(new RegExp(`^#define\\s+${name}\\s+(\\d+)\\s*$`, 'm'));
  assert.ok(match, `missing numeric ${name} in firmware/velion/config.h`);
  return Number(match[1]);
};
const maxBrightness = defineNumber('RGB_MATRIX_MAXIMUM_BRIGHTNESS');
const defaultBrightness = defineNumber('RGB_MATRIX_DEFAULT_VAL');
assert.ok(maxBrightness <= 150, `RGB_MATRIX_MAXIMUM_BRIGHTNESS ${maxBrightness} exceeds the safe limit of 150`);
assert.ok(maxBrightness >= defaultBrightness, `RGB_MATRIX_MAXIMUM_BRIGHTNESS ${maxBrightness} is below RGB_MATRIX_DEFAULT_VAL ${defaultBrightness}`);
const expected = {
  '!': 'MAC_EXLM', '@': 'MAC_AT', '#': 'MAC_HASH', '$': 'MAC_DLR', '%': 'MAC_PERC',
  '&': 'MAC_AMPR', '|': 'MAC_PIPE', '\\': 'MAC_BSLS', '~': 'MAC_TILD', '^': 'MAC_CIRC',
  '`': 'MAC_GRV', '"': 'MAC_DQUO', "'": 'MAC_QUOT', ';': 'MAC_SCLN', ':': 'MAC_COLN',
  '*': 'MAC_ASTR', '/': 'MAC_SLSH', '+': 'MAC_PLUS', '-': 'MAC_MINS', '=': 'MAC_EQL',
  ',': 'KC_COMM', '.': 'KC_DOT', '¡': 'MAC_IEXL', '¿': 'MAC_IQUE', '?': 'MAC_QUES',
  '<': 'MAC_LABK', '>': 'MAC_RABK', '(': 'MAC_LPRN', ')': 'MAC_RPRN', '_': 'MAC_UNDS',
  '{': 'MAC_LCBR', '}': 'MAC_RCBR', '[': 'MAC_LBRC', ']': 'MAC_RBRC', '°': 'MAC_DEG',
  'ñ': 'KC_SCLN', '´': 'KC_LBRC',
};
for (const c of 'abcdefghijklmnopqrstuvwxyz0123456789') expected[c] = `KC_${c.toUpperCase()}`;
// Pin the macro definitions too: merely naming a macro correctly is not sufficient.
const definitions = {
  MAC_EXLM:'S(KC_1)', MAC_AT:'A(KC_Q)', MAC_HASH:'S(KC_3)', MAC_DLR:'S(KC_4)', MAC_PERC:'S(KC_5)',
  MAC_AMPR:'S(KC_6)', MAC_PIPE:'KC_GRV', MAC_BSLS:'A(KC_MINS)', MAC_TILD:'A(KC_SCLN)', MAC_CIRC:'S(A(KC_QUOT))',
  MAC_GRV:'S(A(KC_GRV))', MAC_DQUO:'S(KC_2)', MAC_QUOT:'KC_MINS', MAC_SCLN:'S(KC_COMM)', MAC_COLN:'S(KC_DOT)',
  MAC_ASTR:'S(KC_RBRC)', MAC_SLSH:'S(KC_7)', MAC_PLUS:'KC_RBRC', MAC_MINS:'KC_SLSH', MAC_EQL:'S(KC_0)',
  MAC_IEXL:'A(KC_1)', MAC_IQUE:'KC_EQL', MAC_QUES:'S(KC_MINS)', MAC_LABK:'KC_NUBS', MAC_RABK:'S(KC_NUBS)',
  MAC_LPRN:'S(KC_8)', MAC_RPRN:'S(KC_9)', MAC_UNDS:'S(KC_SLSH)', MAC_LCBR:'KC_QUOT', MAC_RCBR:'KC_NUHS',
  MAC_LBRC:'S(KC_QUOT)', MAC_RBRC:'S(KC_NUHS)', MAC_DEG:'S(KC_GRV)',
};
for (const [name, value] of Object.entries(definitions)) {
  const match = source.match(new RegExp(`^#define\\s+${name}\\s+([^\\r\\n]+)`, 'm'));
  assert.ok(match, `missing ${name}`);
  assert.equal(match[1].replace(/\s+/g, ''), value, name);
}
const matches = [...source.matchAll(/\[(\d+)\]\s*=\s*LAYOUT\s*\(/g)];
assert.equal(layers.length, 6);
assert.equal(matches.length, 6, 'six numeric LAYOUT layers required');
let printable = 0;
for (let n = 0; n < 6; n++) {
  const match = matches[n];
  assert.equal(Number(match[1]), n, 'layer order');
  let depth = 1, end = match.index + match[0].length;
  const start = end;
  for (; end < source.length && depth; end++) {
    if (source[end] === '(') depth++;
    if (source[end] === ')') depth--;
  }
  assert.equal(depth, 0, `layer ${n}: unclosed LAYOUT`);
  const body = source.slice(start, end - 1).replace(/\/\*[\s\S]*?\*\/|\/\/[^\n]*/g, '');
  const keys = []; let part = '', nested = 0;
  for (const ch of body) {
    if (ch === '(') nested++;
    if (ch === ')') nested--;
    if (ch === ',' && nested === 0) { keys.push(part.trim()); part = ''; } else part += ch;
  }
  keys.push(part.trim());
  assert.equal(keys.length, 42, `layer ${n} key count`);
  const labels = ['r0', 'r1', 'r2', 'th'].flatMap(row => Array.from(layers[n][row]));
  assert.equal(labels.length, 42);
  labels.forEach((entry, pos) => {
    if (entry === null) assert.equal(keys[pos], 'KC_TRNS', `layer ${n} position ${pos} transparent`);
    else if (entry === '') assert.equal(keys[pos], 'KC_NO', `layer ${n} position ${pos} disabled`);
    else {
      if (typeof entry === 'object' && entry.kind === 'layer') {
        const heldKey = pos === 37 ? 'TH_LEFT' : 'TH_RIGHT';
        assert.equal(keys[pos], entry.held ? 'KC_TRNS' : heldKey, `layer ${n} position ${pos}: thumb layer key`);
      }
      if (typeof entry === 'object' && entry.out) {
        const controls = { '\t': 'KC_TAB', ' ': 'KC_SPC', '\n': 'KC_ENT' };
        if (controls[entry.out]) assert.equal(keys[pos], controls[entry.out], `layer ${n} position ${pos}: control output`);
      }
      const label = typeof entry === 'string' ? entry : entry.dead ? entry.label : null;
      if (label !== null) {
        assert.ok(expected[label], `unmapped character ${label}`);
        assert.equal(keys[pos], expected[label], `layer ${n} position ${pos}: ${label}`);
        printable++;
      }
    }
  });
}
console.log(`OK: 6 layers, 252 positions, ${printable} printable/dead-key mappings and ${Object.keys(definitions).length} Mac symbol definitions`);
