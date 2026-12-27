import { spawn } from 'node:child_process';
import { mkdtemp, readFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import assert from 'node:assert/strict';

const chromePath = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const pageURL = pathToFileURL(resolve('trainer/index.html')).href;
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
if (Number(process.versions.node.split('.')[0]) < 22 || !globalThis.WebSocket || !globalThis.fetch) throw new Error('Node 22 or newer with WebSocket and fetch is required');

let chrome, profile, socket;
const pending = new Map(); let nextId = 0;
async function waitFor(fn, description, timeout = 10000) {
  const end = Date.now() + timeout; let last;
  while (Date.now() < end) { try { last = await fn(); if (last) return last; } catch (error) { last = error; } await sleep(30); }
  throw new Error(`Timed out waiting for ${description}: ${String(last)}`);
}
async function connect(url) {
  socket = new WebSocket(url);
  await new Promise((resolve, reject) => { socket.addEventListener('open', resolve, { once: true }); socket.addEventListener('error', reject, { once: true }); });
  socket.addEventListener('message', event => { const msg = JSON.parse(event.data); if (!msg.id || !pending.has(msg.id)) return; const task = pending.get(msg.id); pending.delete(msg.id); if (msg.error) task.reject(new Error(`${task.method}: ${msg.error.message}`)); else task.resolve(msg.result); });
  socket.addEventListener('close', () => { for (const task of pending.values()) task.reject(new Error('Chrome connection closed')); pending.clear(); });
}
function cdp(method, params = {}) { return new Promise((resolve, reject) => { const id = ++nextId; pending.set(id, {resolve, reject, method}); socket.send(JSON.stringify({ id, method, params })); }); }
async function evaluate(expression) { const result = await cdp('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true }); if (result.exceptionDetails) throw new Error(result.exceptionDetails.exception?.description || result.exceptionDetails.text); return result.result.value; }
async function exists(selector) { return evaluate(`!!document.querySelector(${JSON.stringify(selector)})`); }
async function click(selector) { assert.ok(await exists(selector), `Missing ${selector}`); await evaluate(`document.querySelector(${JSON.stringify(selector)}).click()`); }
async function route(hash, selector = '#entry') {
  if (await evaluate(`location.hash === ${JSON.stringify(hash)}`) && !(await exists(selector))) {
    if (hash.startsWith('#lesson=') && await exists('#retry')) await click('#retry');
    else { await evaluate(`location.hash = '#map'`); await waitFor(() => exists('a.lesson-card'), 'map before reopening route'); }
  }
  await evaluate(`location.hash = ${JSON.stringify(hash)}`); await waitFor(() => exists(selector), `${hash} ${selector}`);
}
async function key(key, code = key, text = null) {
  const base = { key, code, windowsVirtualKeyCode: key.length === 1 ? key.toUpperCase().charCodeAt(0) : ({Tab:9,Enter:13,Dead:222}[key] || 0) };
  await cdp('Input.dispatchKeyEvent', { type: 'keyDown', ...base });
  if (text !== null) await cdp('Input.dispatchKeyEvent', { type: 'char', ...base, text, unmodifiedText: text });
  await cdp('Input.dispatchKeyEvent', { type: 'keyUp', ...base });
}
async function typeChar(c) { if (c === '\n') return key('Enter', 'Enter'); return key(c, c === ' ' ? 'Space' : `Key${c.toUpperCase()}`, c); }
async function lessonText() { return evaluate(`Array.from(document.querySelectorAll('#text span'), s => s.textContent === '↵\\n' ? '\\n' : s.textContent).join('')`); }
async function typeText(text) { for (const c of Array.from(text)) await typeChar(c); }
async function finishLesson() { const text = await lessonText(); assert.ok(text, 'Lesson must have text'); await typeText(text); await waitFor(() => exists('#replay'), 'lesson results'); return text; }
async function run() {
  profile = await mkdtemp(join(tmpdir(), 'corne-e2e-'));
  chrome = spawn(chromePath, ['--headless=new', '--disable-gpu', '--remote-debugging-port=0', `--user-data-dir=${profile}`, `${pageURL}#map`], { stdio: 'ignore' });
  const port = await waitFor(async () => { if (chrome.exitCode !== null) throw new Error(`Chrome exited ${chrome.exitCode}`); try { return (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0]; } catch { return null; } }, 'Chrome debugger');
  const target = await waitFor(async () => (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'), 'page target');
  await connect(target.webSocketDebuggerUrl); await cdp('Runtime.enable'); await cdp('Page.enable');
  await waitFor(() => exists('a.lesson-card'), 'lesson map');

  const noHid = await cdp('Page.addScriptToEvaluateOnNewDocument', { source: `Object.defineProperty(navigator, 'hid', {value: undefined});` });
  await cdp('Page.reload'); await route('#conectar', '#hid-status');
  assert.match(await evaluate(`document.querySelector('#hid-status').textContent`), /WebHID no está disponible.*Chrome.*Edge.*Safari.*Firefox.*archivo local/);
  assert.equal(await evaluate(`document.querySelector('#hid-connect').disabled`), true);
  console.log('PASS no-WebHID fallback is visible and disables connection');
  await cdp('Page.removeScriptToEvaluateOnNewDocument', {identifier: noHid.identifier});

  const mockHid = await cdp('Page.addScriptToEvaluateOnNewDocument', { source: `
    class FakeDevice extends EventTarget {
      constructor() { super(); this.vendorId=0x4653; this.productId=1; this.collections=[{usagePage:0xff60,usage:0x61}]; this.opened=false; this.sent=[]; }
      async open() { this.opened=true; }
      async sendReport(id, data) { this.sent.push([id, Array.from(data)]); }
      reply(bytes) { const e=new Event('inputreport'); Object.assign(e,{device:this,reportId:0,data:new DataView(new Uint8Array(bytes).buffer)}); this.dispatchEvent(e); }
    }
    const device=new FakeDevice(), hid=new EventTarget();
    hid.granted=false; hid.calls=0; hid.getDevices=async()=>hid.granted?[device]:[];
    hid.requestDevice=async options=>{hid.calls++;hid.options=options;hid.granted=true;return [device];};
    hid.connection=(type)=>{const e=new Event(type);e.device=device;hid.dispatchEvent(e);};
    window.fakeHid=hid; window.fakeDevice=device;
    Object.defineProperty(navigator,'hid',{value:hid});
  ` });
  await cdp('Page.reload'); await waitFor(() => exists('#hid-connect'), 'connection route with mock HID');
  await click('#hid-connect'); await waitFor(() => evaluate('fakeDevice.sent.length === 1'), 'initial clock packet');
  assert.deepEqual(await evaluate('fakeHid.options'), {filters:[{vendorId:0x4653,productId:1,usagePage:0xff60,usage:0x61}]});
  let sent = await evaluate('fakeDevice.sent[0]'); assert.equal(sent[0], 0); assert.equal(sent[1].length,32); assert.deepEqual(sent[1].slice(0,3),[7,0,1]); assert.ok(sent[1].slice(6).every(x=>x===0));
  await evaluate('fakeDevice.reply(fakeDevice.sent[0][1])'); assert.equal(await evaluate(`document.querySelector('#hid-status').textContent`), 'Conectado: el teclado está recibiendo la hora');
  await evaluate('fakeDevice.reply([255])'); assert.equal(await evaluate(`document.querySelector('#hid-status').textContent`), 'El firmware del teclado no soporta datos del computador.');
  await evaluate(`fakeHid.connection('disconnect')`); assert.match(await evaluate(`document.querySelector('#hid-status').textContent`), /desconectado/);
  await evaluate(`fakeHid.connection('connect')`); await waitFor(() => evaluate('fakeDevice.sent.length === 2'), 'automatic reconnection');
  assert.equal(await evaluate('fakeHid.calls'), 1);
  await route('#practice', '#timed'); await waitFor(() => evaluate('fakeDevice.sent.length >= 3'), 'clock refresh on another route', 6500);
  sent = await evaluate('fakeDevice.sent[2]'); assert.equal(sent[0], 0); assert.deepEqual(sent[1].slice(0,3), [7,0,1]);
  console.log('PASS WebHID selection, clock report, echo, old firmware, reconnect and refresh across routes');
  await cdp('Page.removeScriptToEvaluateOnNewDocument', {identifier: mockHid.identifier});
  await cdp('Page.navigate', {url: `${pageURL}#map`}); await waitFor(() => exists('a.lesson-card'), 'lesson map after WebHID checks');

  // Only real keyboard events navigate to and activate the first lesson card.
  let focused = false;
  for (let i = 0; i < 15; i++) { await key('Tab', 'Tab'); if (await evaluate(`document.activeElement.matches('a.lesson-card[href="#lesson=1"]')`)) { focused = true; break; } }
  assert.ok(focused, 'Tab must reach the first lesson card'); await key('Enter', 'Enter'); await waitFor(() => exists('#entry'), 'keyboard-opened lesson');
  assert.equal(await evaluate('location.hash'), '#lesson=1'); console.log('PASS keyboard-only Tab and Enter');

  const first = await finishLesson();
  const results = await evaluate(`({stats: Array.from(document.querySelectorAll('.stat strong'), e => e.textContent), stars: document.querySelector('.intro .stars').textContent})`);
  assert.ok(Number(results.stats[0]) > 0, 'WPM must be positive'); assert.equal(results.stats[1], '100%'); assert.ok(results.stars.includes('★')); console.log('PASS lesson 1 results: positive WPM, 100% accuracy, stars');
  await cdp('Page.reload'); await waitFor(() => exists('#last-attempt'), 'persisted last attempt after reload'); await route('#map', 'a.lesson-card[href="#lesson=2"]');
  assert.ok(await evaluate(`document.querySelector('a.lesson-card[href="#lesson=1"] .stars').textContent.includes('★')`)); console.log('PASS reload persistence and lesson 2 unlocked');
  await route('#lesson=1'); await click('#last-attempt'); await click('#replay');
  await waitFor(async () => (await evaluate(`document.querySelector('#playback').textContent`)) === 'Reproduciendo… ' + first, 'complete playback'); console.log('PASS saved attempt playback');

  await route('#lesson=1'); await typeChar('z');
  let snapshot = await evaluate(`({current: document.querySelector('#text .current').textContent, correct: document.querySelectorAll('#text .correct').length, status: document.querySelector('#lesson-status').textContent})`);
  assert.equal(snapshot.current, 'a'); assert.equal(snapshot.correct, 0); assert.match(snapshot.status, /0 correctas.*0%/); console.log('PASS stop on error does not advance');
  await route('#settings', '[data-setting="stop"]'); await click('[data-setting="stop"]'); await route('#lesson=1'); await typeChar('z');
  snapshot = await evaluate(`({current: document.querySelector('#text .current').textContent, first: document.querySelector('#text span').className, color: getComputedStyle(document.querySelector('#text span')).color, status: document.querySelector('#lesson-status').textContent})`);
  assert.equal(snapshot.current, 's'); assert.match(snapshot.first, /incorrect/); assert.equal(snapshot.color, 'rgb(243, 162, 170)'); assert.match(snapshot.status, /0 correctas.*0%/); console.log('PASS continue on error advances, marks red and lowers accuracy');
  await route('#settings', '[data-setting="stop"]'); await click('[data-setting="stop"]');

  // Unlock the requested lessons through the actual UI, never by editing storage.
  for (let id = 2; id <= 16; id++) { await route(`#lesson=${id}`); await finishLesson(); }
  await route('#lesson=17');
  assert.equal(await evaluate(`document.querySelector('#text .current').textContent`), 'á');
  await key('Dead', 'Quote');
  assert.match(await evaluate(`document.querySelector('#hint').textContent`), /paso 2 de 2/);
  await cdp('Input.imeSetComposition', { text: '´', selectionStart: 1, selectionEnd: 1 });
  await cdp('Input.dispatchKeyEvent', { type:'keyDown', key:'a', code:'KeyA', windowsVirtualKeyCode:65 });
  await cdp('Input.insertText', { text: 'á' });
  await cdp('Input.dispatchKeyEvent', { type:'keyUp', key:'a', code:'KeyA', windowsVirtualKeyCode:65 });
  snapshot = await evaluate(`({current: document.querySelector('#text .current').textContent, correct: document.querySelectorAll('#text .correct').length, status: document.querySelector('#lesson-status').textContent})`);
  assert.equal(snapshot.current, ' '); assert.equal(snapshot.correct, 1); assert.match(snapshot.status, /1 correctas.*100%/); console.log('PASS dead key and IME commit count á once without an error');
  const remaining = (await lessonText()).slice(1); await typeText(remaining);
  if (!(await exists('#replay'))) throw new Error('Accent lesson did not finish: ' + JSON.stringify(await evaluate(`({status: document.querySelector('#lesson-status')?.textContent, current: document.querySelector('#text .current')?.textContent, text: document.querySelector('#text')?.textContent})`)));
  await waitFor(() => exists('#replay'), 'accent lesson results');
  assert.equal(await evaluate(`document.querySelectorAll('.stat strong')[1].textContent`), '100%');
  for (let id = 18; id <= 21; id++) { await route(`#lesson=${id}`); await finishLesson(); }
  await route('#lesson=22');
  const guide = await evaluate(`({hint:document.querySelector('#hint').textContent, held:document.querySelectorAll('#board .key')[37].className, heldText:document.querySelectorAll('#board .key')[37].textContent, right:Array.from(document.querySelectorAll('#board .key')).slice(7,10).map(x=>x.textContent), next:document.querySelector('#board .next-key').textContent})`);
  assert.match(guide.hint, /Mantén pulgar medio izquierdo \(Números\)/); assert.match(guide.held, /held-key/); assert.equal(guide.heldText, 'Números'); assert.deepEqual(guide.right, ['7','8','9']); assert.equal(guide.next, '1'); console.log('PASS numbers guide shows held th1 and right-hand numpad');

  await route('#practice', '#timed'); assert.equal(await evaluate(`document.querySelector('#duration').value`), '30'); await click('#timed'); await waitFor(() => exists('#entry'), 'timed test'); await typeChar('L');
  await cdp('Emulation.setVirtualTimePolicy', { policy:'pauseIfNetworkFetchesPending', budget:31000 });
  await waitFor(() => exists('#replay'), '30-second timed results', 15000); const timed = await evaluate(`Array.from(document.querySelectorAll('.stat strong'), e => e.textContent)`); assert.equal(timed[1], '100%'); assert.ok(parseInt(timed[2],10) >= 30); console.log('PASS 30-second timed test with virtual time');
}
try { await run(); console.log('PASS all 7 browser interaction scenarios'); }
catch (error) { console.error('FAIL ' + (error.stack || error)); process.exitCode = 1; }
finally {
  if (socket) socket.close();
  if (chrome && chrome.exitCode === null && chrome.signalCode === null) { const stopped = new Promise(resolve => chrome.once('exit', resolve)); chrome.kill('SIGTERM'); await Promise.race([stopped, sleep(3000)]); if (chrome.exitCode === null && chrome.signalCode === null) { chrome.kill('SIGKILL'); await stopped; } }
  if (profile) await rm(profile, { recursive:true, force:true });
}
